"""Quarterly P&L, treasury, and equity cash flows for the corporate workbook."""

from collections.abc import Callable
from typing import Any, Protocol

from openpyxl.worksheet.worksheet import Worksheet

from xl_styles import (
    COL_Q_START,
    FMT_CURR_M,
    FMT_PCT,
    fy_col,
    fy_end_q_cell,
    fy_q_range,
    q_col,
    set_row_height,
    write_cell,
)


class PortfolioSum(Protocol):
    """Address a portfolio sum by source metric, period, and ownership scope."""

    def __call__(self, metric: str, period: int, /, *, mode_filter: str, quarterly: bool = False) -> str: ...


FINANCIAL_ROWS = (
    ("cons_campus_rev", "Consolidated Campus Segment Revenue", "Wholly owned and consolidated VIE campus revenue"),
    ("cons_ex_pwr_rev", "  Memo: Consolidated Ex-Power Revenue", "Drives variable HoldCo G&A"),
    ("jv_mgmt_fees", "Plus: Unconsolidated JV Asset & Development Mgmt Fees", "HoldCo fee % of gross JV revenue"),
    ("corp_tot_rev", "Total Consolidated Corporate Revenue", "Campus revenue plus JV management fees"),
    ("seg_adj_ebitda", "Total Consolidated Segment Adjusted EBITDA", "Before HoldCo R&D and G&A"),
    ("holdco_opex", "Less: Unallocated HoldCo Platform R&D & Executive G&A", "Fixed costs plus % of ex-power revenue"),
    ("corp_adj_ebitda", "Consolidated Corporate Adjusted EBITDA", "Segment EBITDA plus JV fees less HoldCo OpEx"),
    ("corp_ebitda_margin", "Consolidated Corporate Adjusted EBITDA Margin", "Adjusted EBITDA divided by revenue"),
    ("cons_da_sbc", "Less: Campus D&A, ESA Amort, ARO Accretion & HoldCo SBC", "Consolidated D&A and HoldCo SBC"),
    (
        "jv_eq_inc",
        "Memo: After-Tax Equity in Earnings of Unconsolidated JVs",
        "Share of each JV's own after-tax common income",
    ),
    (
        "corp_ebit",
        "Consolidated Corporate GAAP Operating Income (EBIT)",
        "Adjusted EBITDA less campus D&A and HoldCo SBC",
    ),
    (
        "cons_spv_int",
        "Less: Ring-Fenced SPV Debt Interest & Fee Amortization",
        "PropCo and GPU loan interest and fee amortization",
    ),
    (
        "holdco_fin_cost",
        "Less: HoldCo Convertible Coupon & L/C Revolver Fees",
        "Quarterly coupon and issued/undrawn L/C fees",
    ),
    ("corp_ebt", "Consolidated Pre-Tax Income (EBT)", "Corporate EBIT less SPV and HoldCo financing costs"),
    (
        "nol_used",
        "Federal NOL Carryforward Utilized (IRC Sec. 172 Cap)",
        "Set cap to zero to stop use",
    ),
    (
        "nol_end",
        "Ending Corporate Federal NOL Carryforward Pool",
        "Opening carryforward plus annual losses less NOL used",
    ),
    ("corp_tax", "Consolidated Corporate Cash Income Taxes", "Estimated from book EBT in Q4"),
    (
        "corp_net_inc",
        "Consolidated Net Income Attributable to Parent",
        "After book tax, JV and NCI",
    ),
    ("gross_escrow", "Gross Consolidated Campus Cash Utility Escrows", "Before HoldCo revolving L/C substitution"),
    ("lc_sub_escrow", "Less: HoldCo Revolving L/C Utility Escrow Substitution", "Cash escrow replaced by HoldCo L/Cs"),
    ("net_escrow", "Net Trapped Corporate Utility Restricted Cash", "Quarter-end cash escrow after L/C substitution"),
    (
        "corp_tot_debt",
        "Total Debt & Preferred (SPV Non-Recourse + HoldCo Convert)",
        "Closing balances of consolidated debt and preferred",
    ),
    (
        "vie_nci_cf",
        "Less: VIE Noncontrolling Interest Cash Flow Attribution",
        "Partner share of distributions less contributions",
    ),
    (
        "corp_fcfe",
        "Annual Levered Free Cash Flow to Corporate Equity (FCFE)",
        "Distributions less calls",
    ),
    (
        "corp_tot_eq_cf",
        "Total Corporate Equity Cash Flow (incl. FY36 Terminal Exit)",
        "D shows parent NPV",
    ),
)
CLOSING_ROWS = {"gross_escrow", "lc_sub_escrow", "net_escrow", "corp_tot_debt", "nol_end"}
SUBTOTAL_ROWS = {"corp_tot_rev", "corp_adj_ebitda", "corp_ebit", "corp_ebt", "net_escrow", "corp_fcfe"}
CASH_FLOW_BRIDGE = (
    ("arch_cash_int", "Consolidated Campus Cash Interest", "Cash interest paid on campus debt", "cons"),
    (
        "arch_wc",
        "Consolidated Campus Working Capital and Prepayments",
        "Net cash impact of AR, AP and customer prepayments",
        "cons",
    ),
    (
        "arch_lease_cfo",
        "Consolidated Campus Lease Cash Flow Adjustment",
        "Operating lease expense adjustment to cash payments",
        "cons",
    ),
    ("arch_capex", "Consolidated Campus Cash CapEx", "Campus investing outflow before restricted cash", "cons"),
    (
        "arch_financing",
        "Consolidated Campus Financing Before Common Equity",
        "Debt, fees and preferred cash flows",
        "cons",
    ),
    (
        "arch_eq_dist",
        "Sponsor Share of JV Cash Distributions",
        "Share of each JV's standalone equity distributions",
        "jv_stake",
    ),
    (
        "arch_eq_contrib",
        "Sponsor Share of JV Equity Contributions",
        "Share of each JV's standalone equity funding",
        "jv_stake",
    ),
    ("net_nol_dta", "Net NOL deferred tax asset", "After valuation allowance", ""),
    ("book_tax", "Book tax expense", "Cash tax less rise in asset", ""),
    ("arch_tax", "Campus cash tax", "Replaced with group tax", "cons"),
    ("arch_cash_end", "Campus unrestricted cash", "Held at consolidated sites", "cons"),
    ("cons_dist", "Campus distributions", "Before minority interest", ""),
    ("cons_calls", "Campus equity funding", "Before minority interest", ""),
    ("parent_flow", "Parent cash before funding", "Net cash from all holdings", ""),
    ("convert_draw", "HoldCo note draw", "Borrowing at inception", ""),
    ("claims", "Parent claims", "Note plus L/C substitution", ""),
    ("available", "Cash before common flows", "Opening cash + inflows net", ""),
    ("calls", "Parent common contributions", "Cash needed for deficits", ""),
    ("distributions", "Parent common distributions", "Surplus above claims", ""),
    ("parent_cash", "Parent cash before sale", "After calls and payouts", ""),
    ("cons_sale", "Consolidated site proceeds", "Net of claims at each site", ""),
    ("nci_sale", "Minority sale proceeds", "Share for VIE partners", ""),
    ("jv_sale", "JV sale proceeds", "Parent share after site claims", ""),
    ("sale_residual", "Parent residual at sale", "Site proceeds + cash − claims", ""),
    ("shortfall", "Unpaid parent claims", "Shortfall after sale", ""),
    ("sale", "Common sale proceeds", "After settling parent claims", ""),
    ("residual", "Cash bridge difference", "Absolute error, target zero", ""),
)
BRIDGE_STOCKS = {"net_nol_dta", "arch_cash_end", "claims", "available", "parent_cash"}


def write_corporate_financials(
    ws: Worksheet,
    start_row: int,
    bridge_start_row: int,
    controls: dict[str, Any],
    tax_rate: str,
    write_annual_row: Callable[..., int],
    portfolio_sum: PortfolioSum,
) -> None:
    """Roll quarterly results up to fiscal years; value parent equity at quarter-end."""
    rows = {key: start_row + index for index, (key, _, _) in enumerate(FINANCIAL_ROWS)}
    bridge = {metric: bridge_start_row + index for index, (metric, _, _, _) in enumerate(CASH_FLOW_BRIDGE)}
    result_row = rows["corp_tot_eq_cf"]
    margin_row = rows["corp_ebitda_margin"]
    rate = controls["corp_ke"]
    invalid = f"{controls['profile_errors']}>0"
    quarterly_npv = f"NPV((1+{rate})^0.25-1,{q_col(1)}{result_row}:{q_col(40)}{result_row})"

    def annual(key: str, year: int, col: str, previous: str | None) -> str:
        """Sum flows, take closing stocks, and calculate tax at the fiscal-year close."""
        ebt = f"{col}{rows['corp_ebt']}"
        nol_used = f"{col}{rows['nol_used']}"
        if key in {"corp_fcfe", "corp_tot_eq_cf"}:
            return f'=IF({invalid},"Check slots",SUM({fy_q_range(year, rows[key])}))'
        if key == "nol_used":
            opening = controls["open_nol"] if previous is None else f"{previous}{rows['nol_end']}"
            return f"=MIN({opening},MAX(0,{ebt})*{controls['nol_cap_pct']})"
        if key == "nol_end":
            opening = controls["open_nol"] if previous is None else f"{previous}{rows['nol_end']}"
            return f"={opening}+MAX(0,-{ebt})-{nol_used}"
        if key == "corp_tax":
            return f"=MAX(0,{ebt}-{nol_used})*{tax_rate}"
        if key == "corp_ebitda_margin":
            return _margin(col, rows)
        if key in CLOSING_ROWS:
            return f"={fy_end_q_cell(year, rows[key])}"
        return f"=SUM({fy_q_range(year, rows[key])})"

    for key, label, note in FINANCIAL_ROWS:
        aggregation = "end" if key in CLOSING_ROWS else "sum"
        if key in {"gross_escrow", "lc_sub_escrow"}:
            aggregation = "max"
        elif key == "corp_ebitda_margin":
            aggregation = f"custom:{_margin('D', rows)}"
        elif key == "corp_tot_eq_cf":
            aggregation = f'custom:=IF({invalid},"Check slots",{quarterly_npv})'
        elif key == "corp_fcfe":
            aggregation = f'custom:=IF({invalid},"Check slots",SUM(E{rows[key]}:N{rows[key]}))'
        write_annual_row(
            rows[key],
            key,
            label,
            "%" if rows[key] == margin_row else "$M",
            note,
            lambda year, col, prev, key=key: annual(key, year, col, prev),
            FMT_PCT if rows[key] == margin_row else FMT_CURR_M,
            aggregation,
            is_sub=key in SUBTOTAL_ROWS,
            is_tot=key in {"corp_net_inc", "corp_tot_eq_cf"},
        )

    for metric, label, note, mode in CASH_FLOW_BRIDGE:
        row = bridge[metric]
        write_annual_row(
            row,
            f"corp_cash_{metric}",
            label,
            "$M",
            note,
            lambda year, _col, _prev, row=row, key=metric: (
                f"={fy_end_q_cell(year, row)}" if key in BRIDGE_STOCKS else f"=SUM({fy_q_range(year, row)})"
            ),
            FMT_CURR_M,
            "end" if metric in BRIDGE_STOCKS else "sum",
        )
        if not mode:
            continue
        for quarter in range(1, 41):
            formula = portfolio_sum(metric, quarter, mode_filter=mode, quarterly=True)
            write_cell(ws, row, COL_Q_START + quarter - 1, f"={formula}", num_fmt=FMT_CURR_M)

    locations = rows | bridge
    for quarter in range(1, 41):
        for key, formula in _quarterly_results(quarter, locations, controls, portfolio_sum, tax_rate).items():
            write_cell(
                ws,
                locations[key],
                COL_Q_START + quarter - 1,
                formula,
                num_fmt=FMT_PCT if locations[key] == margin_row else FMT_CURR_M,
            )
    set_row_height(ws, result_row + 1, 8.0)


def _margin(col: str, rows: dict[str, int]) -> str:
    """Calculate a corporate margin from revenue and EBITDA on the same period basis."""
    revenue = f"{col}{rows['corp_tot_rev']}"
    return f"=IF({revenue}>0.1,{col}{rows['corp_adj_ebitda']}/{revenue},0)"


def _quarterly_results(
    quarter: int,
    rows: dict[str, int],
    controls: dict[str, Any],
    portfolio_sum: PortfolioSum,
    tax_rate: str,
) -> dict[str, str]:
    """Model financing and deconsolidation on the same quarter as campus operations."""
    col = q_col(quarter)
    year = (quarter - 1) // 4 + 1
    fy = fy_col(year)
    active_portfolio = f"AND($G${controls['port_tot_row']}>0,{controls['profile_errors']}=0)"

    def line(key: str) -> str:
        """Look up a quarterly line in the financials or reconciliation."""
        return f"{col}{rows[key]}"

    def campus(metric: str, mode: str = "cons") -> str:
        """Sum the selected campus results for this quarter."""
        return f"({portfolio_sum(metric, quarter, mode_filter=mode, quarterly=True)})"

    net_rate = f"(1-{controls['va_flag']})*{tax_rate}"
    prior_dta = f"{q_col(quarter - 1)}{rows['net_nol_dta']}" if quarter > 1 else f"{controls['open_nol']}*{net_rate}"
    convert = f"IF({active_portfolio},{controls['conv_prin']},0)"
    fixed_opex = f"IF({active_portfolio},({controls['hc_rd_base']}+{controls['hc_ga_base']})/4,0)"
    escrow = line("net_escrow")
    opening_escrow = "0" if quarter == 1 else f"{q_col(quarter - 1)}{rows['net_escrow']}"
    lc = line("lc_sub_escrow")
    lc_limit = controls["lc_limit"]
    finance_cost = (
        f"({convert}*{controls['conv_rate']}+{lc}*{controls['lc_iss_bps']}/10000"
        f"+MAX(0,{lc_limit}-{lc})*{controls['lc_und_bps']}/10000)/4"
    )
    jv_cash = f"{line('arch_eq_dist')}-{line('arch_eq_contrib')}"

    def previous(key: str) -> str:
        """Read the prior close with a zero opening balance in Q1."""
        return f"{q_col(quarter - 1)}{rows[key]}" if quarter > 1 else "0"

    def sale(mode: str) -> str:
        """Settle the slot-local SPV waterfall once, at the parent exit."""
        if quarter != 40:
            return "=0"
        return f"={portfolio_sum('arch_exit_eq', 10, mode_filter=mode)}"

    parent_flow = (
        f"={line('cons_dist')}-{line('cons_calls')}-{line('vie_nci_cf')}+{jv_cash}"
        f"+{line('jv_mgmt_fees')}-{line('holdco_opex')}-{line('holdco_fin_cost')}"
        f"+{line('arch_tax')}-{line('corp_tax')}+{lc}-{previous('lc_sub_escrow')}"
    )
    balance = (
        f"{line('corp_adj_ebitda')}-{line('arch_cash_int')}-{line('holdco_fin_cost')}-{line('corp_tax')}"
        f"+{line('arch_wc')}+{line('arch_lease_cfo')}-{line('arch_capex')}"
        f"+{opening_escrow}-{escrow}+{line('arch_financing')}+{jv_cash}-{line('vie_nci_cf')}"
        f"+{previous('arch_cash_end')}-{line('arch_cash_end')}+{line('convert_draw')}"
        f"+{line('calls')}-{line('distributions')}+{previous('parent_cash')}-{line('parent_cash')}"
    )
    sale_residual = (
        f"={line('cons_sale')}-{line('nci_sale')}+{line('jv_sale')}+{line('parent_cash')}-{line('claims')}"
        if quarter == 40
        else "=0"
    )
    invalid = f"{controls['profile_errors']}>0"
    return {
        "cons_dist": f"={campus('arch_eq_dist')}",
        "cons_calls": f"={campus('arch_eq_contrib')}",
        "parent_flow": parent_flow,
        "convert_draw": f"={convert}" if quarter == 1 else "=0",
        "claims": f"={convert}+{lc}",
        "available": f"={previous('parent_cash')}+{line('parent_flow')}+{line('convert_draw')}",
        "calls": f"=MAX(0,-{line('available')})",
        "distributions": f"=MAX(0,{line('available')}-{line('claims')})",
        "parent_cash": f"={line('available')}+{line('calls')}-{line('distributions')}",
        "cons_sale": sale("cons"),
        "nci_sale": sale("vie_nci"),
        "jv_sale": sale("jv_stake"),
        "sale_residual": sale_residual,
        "shortfall": f"=MAX(0,-{line('sale_residual')})",
        "sale": f"=MAX(0,{line('sale_residual')})",
        "residual": f"=ABS({balance})+ABS({line('sale_residual')}-{line('sale')}+{line('shortfall')})",
        "cons_campus_rev": f"={campus('arch_rev')}",
        "cons_ex_pwr_rev": f"={campus('arch_ex_rev')}",
        "jv_mgmt_fees": f"={campus('arch_rev', 'jv')}*{controls['jv_fee_pct']}",
        "corp_tot_rev": f"={line('cons_campus_rev')}+{line('jv_mgmt_fees')}",
        "seg_adj_ebitda": f"={campus('arch_ebitda')}",
        "holdco_opex": f"={fixed_opex}+{line('cons_ex_pwr_rev')}*{controls['hc_ga_pct']}",
        "corp_adj_ebitda": f"={line('seg_adj_ebitda')}+{line('jv_mgmt_fees')}-{line('holdco_opex')}",
        "corp_ebitda_margin": _margin(col, rows),
        "cons_da_sbc": f"={campus('arch_da')}+{line('cons_campus_rev')}*{controls['hc_sbc_pct']}",
        "jv_eq_inc": f"={campus('arch_net_inc', 'jv_stake')}",
        "corp_ebit": f"={line('corp_adj_ebitda')}-{line('cons_da_sbc')}",
        "cons_spv_int": f"={campus('arch_int')}",
        "holdco_fin_cost": f"={finance_cost}",
        "corp_ebt": f"={line('corp_ebit')}-{line('cons_spv_int')}-{line('holdco_fin_cost')}",
        "nol_used": f"={fy}{rows['nol_used']}" if quarter % 4 == 0 else "=0",
        "nol_end": f"={fy_col(year if quarter % 4 == 0 else year - 1)}{rows['nol_end']}"
        if quarter % 4 == 0 or year > 1
        else f"={controls['open_nol']}",
        "corp_tax": f"={fy}{rows['corp_tax']}" if quarter % 4 == 0 else "=0",
        "net_nol_dta": f"={line('nol_end')}*{net_rate}",
        "book_tax": f"={line('corp_tax')}+{prior_dta}-{line('net_nol_dta')}",
        "corp_net_inc": f"={line('corp_ebt')}-{line('book_tax')}+{line('jv_eq_inc')}-{campus('arch_net_inc', 'vie_nci')}",
        "gross_escrow": f"={campus('arch_restr')}",
        "lc_sub_escrow": f"=MIN({lc_limit},{line('gross_escrow')}*{controls['lc_sub_pct']})",
        "net_escrow": f"=MAX(0,{line('gross_escrow')}-{lc})",
        "corp_tot_debt": f"={campus('arch_debt')}+{convert}",
        "vie_nci_cf": f"={campus('arch_eq_dist', 'vie_nci')}-{campus('arch_eq_contrib', 'vie_nci')}",
        "corp_fcfe": f'=IF({invalid},"Check slots",{line("distributions")}-{line("calls")})',
        "corp_tot_eq_cf": f'=IF({invalid},"Check slots",{line("corp_fcfe")}+{line("sale")})',
    }
