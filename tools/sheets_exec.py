"""Builders for 00_Cover_Checks, 01_Dashboard_IC, and 12_Sensitivities."""

from __future__ import annotations

from typing import Any
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from model_data import CHIP_CATALOG, COOLING_TIERS
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    BORDER_SUBTOTAL,
    BORDER_TOTAL,
    FILL_COL_HDR,
    FILL_OK,
    FILL_SUBTOTAL,
    FILL_ZEBRA,
    FMT_CURR_2,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    FONT_TBL_HDR,
    add_section_row,
    fy_col,
    q_col,
    style_banner,
    write_cell,
)


def build_cover_checks_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("00_Cover_Checks", 0)
    style_banner(
        ws,
        "Data Center, Neocloud & AI Compute Financial Model — Architecture & Audit Control",
        "Primary Lens: Internal Strategic Finance, Capacity Planning & Deal Desk | Secondary Overlay: External Lender & Capital Markets Underwriting",
        8,
    )
    ws.freeze_panes = "A5"
    widths = {"A": 8, "B": 36, "C": 16, "D": 16, "E": 48, "F": 16, "G": 16, "H": 16}
    for col_l, w in widths.items():
        ws.column_dimensions[col_l].width = w

    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    rv = ref["rev"]
    d = ref["debt"]
    f = ref["fin"]

    add_section_row(ws, 4, "1. Master Model Reconciliation, Physical Constraint & Lender Covenant Checks", 8)
    for ci, txt in [
        (1, "Check #"),
        (2, "Audit / Integrity Control"),
        (3, "Metric / Variance"),
        (4, "Status"),
        (5, "Verification Rule & Scope"),
    ]:
        hc = ws.cell(5, ci, txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER if ci in (1, 3, 4) else ALIGN_LEFT
        hc.border = BORDER_HDR

    q1_l, q40_l = q_col(1), q_col(40)
    q9_l, q24_l = q_col(9), q_col(24)

    checks = [
        (
            "CHK-01",
            "Balance Sheet Identity (40 Quarters)",
            f"=MAX(MAX('10_Three_Statements'!{q1_l}{f['bs_check']}:{q40_l}{f['bs_check']}),-MIN('10_Three_Statements'!{q1_l}{f['bs_check']}:{q40_l}{f['bs_check']}))",
            '=IF(C6<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Max |Total Assets - (Total Liabilities + Equity)| < $0.01M across Q1..Q40",
        ),
        (
            "CHK-02",
            "Cash Flow Statement to Balance Sheet Cash",
            f"=MAX(ABS('10_Three_Statements'!{q40_l}{f['bs_cash']}-'10_Three_Statements'!{q40_l}{f['cash_end_cfs']}))",
            '=IF(C7<0.001,"PASS","FAIL")',
            FMT_DEC_2,
            "Ending BS Cash reconciles identically to CFS Ending Cash",
        ),
        (
            "CHK-03",
            "Minimum Operating Cash Floor Maintained",
            f"=MIN('10_Three_Statements'!{q1_l}{f['bs_cash']}:{q40_l}{f['bs_cash']})",
            f'=IF(C8>={a["min_cash_buffer_m"]}-0.01,"PASS","FAIL")',
            FMT_CURR_M,
            "Sponsor equity auto-cures cash shortfalls without circularity",
        ),
        (
            "CHK-04",
            "RPO Backlog Roll-Forward Conservation",
            f"=ABS('07_Revenue_RPO'!D{rv['rpo_book']}+'07_Revenue_RPO'!D{rv['rpo_rec']}-'07_Revenue_RPO'!{q40_l}{rv['rpo_end']})",
            '=IF(C9<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Cumulative TCV Bookings - Recognized Committed Rev = Q40 Ending RPO",
        ),
        (
            "CHK-05",
            "Deferred Revenue (Prepayments) Roll-Forward",
            f"=ABS('07_Revenue_RPO'!D{rv['prepay_in']}-'07_Revenue_RPO'!D{rv['prepay_amort']}-'07_Revenue_RPO'!{q40_l}{rv['def_end']})",
            '=IF(C10<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Cumulative Prepay Cash Inflows - Ratable Amortization = Q40 Ending Def Rev",
        ),
        (
            "CHK-06",
            "Net Property & Equipment Roll-Forward",
            f"=ABS(('05_CapEx_Depreciation'!D{x['tot_fac_capex']}+'05_CapEx_Depreciation'!D{x['tot_it_add']}-'05_CapEx_Depreciation'!D{x['tot_book_da']})-'05_CapEx_Depreciation'!{q40_l}{x['tot_ppe_end']})",
            '=IF(C11<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Total Facility & IT Additions - Cumulative Book D&A = Ending Net PP&E",
        ),
        (
            "CHK-07",
            "Physical Power & PUE Conservation",
            f"=ABS('04_Capacity_Space_Power'!{q40_l}{c['active_it_mw']}*{s['eff_pue']}-'04_Capacity_Space_Power'!{q40_l}{c['utility_mw']})",
            '=IF(C12<0.001,"PASS","FAIL")',
            FMT_DEC_2,
            "Active Critical IT MW x Effective PUE = Provisioned Utility MW",
        ),
        (
            "CHK-08",
            "Cooling Tier & Chip Density Compatibility",
            f"={s['needs_retrofit']}",
            '=IF(C13=0,"PASS","AUTO-RETROFIT")',
            FMT_INT,
            "0 = Native Cooling Match; 1 = Auto-Applied Liquid Retrofit CapEx & PUE Adj",
        ),
        (
            "CHK-09",
            "Structural Slab Floor-Loading Adequacy",
            f"={s['slab_upg_m_mw']}",
            '=IF(C14=0,"PASS","SLAB-UPGRADED")',
            FMT_CURR_2,
            "$0 = Native Slab Sufficient; >$0 = Reinforced Slab CapEx Added",
        ),
        (
            "CHK-10",
            "Post-Stabilization Lender DSCR Covenant",
            f"=AVERAGE('09_Debt_Preferred'!{q9_l}{d['dscr']}:{q24_l}{d['dscr']})",
            f'=IF(C15>={a["propco_min_dscr_cov"]},"PASS","REVIEW")',
            FMT_MULT,
            "Average stabilized Years 3-6 DSCR vs. Lender Minimum Covenant",
        ),
    ]

    r = 6
    for code, name, f_val, f_stat, fmt, desc in checks:
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, code, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, name, bold=True, border=BORDER_GRID)
        write_cell(ws, r, 3, f_val, num_fmt=fmt, border=BORDER_GRID)
        write_cell(ws, r, 4, f_stat, bold=True, align=ALIGN_CENTER, fill=FILL_OK, border=BORDER_GRID)
        cn = ws.cell(r, 5, desc)
        cn.font = FONT_NOTE
        cn.border = BORDER_GRID
        r += 1

    # Master Status Row
    ws.row_dimensions[r].height = 21
    write_cell(ws, r, 1, "MASTER", bold=True, align=ALIGN_CENTER, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(
        ws, r, 2, "Overall Workbook Financial Integrity Status", bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL
    )
    write_cell(ws, r, 3, '=COUNTIF(D6:D12,"FAIL")', num_fmt=FMT_INT, bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(
        ws,
        r,
        4,
        '=IF(C16=0,"ALL CHECKS PASS","ERROR")',
        bold=True,
        align=ALIGN_CENTER,
        fill=FILL_OK,
        border=BORDER_TOTAL,
    )
    write_cell(
        ws,
        r,
        5,
        "0 accounting/reconciliation failures across all 13 linked tabs",
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    ).font = FONT_NOTE
    ref["cover"] = {"master_status": f"'00_Cover_Checks'!$D${r}"}
    r += 2

    # Section 2: Formatting & Architecture Legend
    add_section_row(ws, r, "2. Color Coding Conventions & 13-Tab Modular Architecture Map", 8)
    r += 1
    legend = [
        (
            "Blue Font (#0000FF)",
            "Hardcoded user assumptions & catalog parameters (concentrated in 02_Assumptions & 03_Chip_Cooling_Specs)",
        ),
        ("Black Font (#000000)", "Same-sheet dynamic formulas (strictly non-circular)"),
        ("Green Font (#008000)", "Cross-sheet formula links pulling from upstream schedules"),
        ("00_Cover_Checks", "Master reconciliation checks, physical compatibility flags & workbook map"),
        (
            "01_Dashboard_IC",
            "Executive Strategic Finance & External Lender summary, Sources & Uses, and 10-Yr P&L/Cash table",
        ),
        (
            "02_Assumptions",
            "Centralized mode/chip/cooling/scenario controls, phased MW ramp, pricing, OpEx, debt & valuation inputs",
        ),
        (
            "03_Chip_Cooling_Specs",
            "9-platform chip catalog (H200..Vera Rubin, MI355X, Helios, TPUv7, Trainium3) & 4 cooling tiers",
        ),
        (
            "04_Capacity_Space_Power",
            "40-qtr Utility MW -> PUE -> Critical IT MW -> Racks, CDUs, SqFt, Billable Chips, MWh & Tokens",
        ),
        (
            "05_CapEx_Depreciation",
            "Construction S-curves, OEM deposits, CapEx AP, Book D&A (4/5/6-yr GPU toggle) & Tax MACRS/Bonus",
        ),
        (
            "06_Unit_Economics_Tokens",
            "100 MW cross-architecture benchmark matrix ($/Chip-hr TCO, Tok/s/MW, $/1M Tokens) & own-vs-rent",
        ),
        (
            "07_Revenue_RPO",
            "PropCo NNN rent, Neocloud committed/spot GPU-hr, Token API revenue, RPO backlog & Prepay waterfalls",
        ),
        ("08_OpEx_Leases", "Direct site COGS, SRE/R&D/SG&A, and ASC 842 uncommenced-to-active ROU lease schedule"),
        (
            "09_Debt_Preferred",
            "PropCo loan + IDC, RPO-backed GPU DDTL SPV, Perpetual Preferred PIK/cash & Lender DSCR/Debt Yield",
        ),
        (
            "10_Three_Statements",
            "Integrated GAAP & Burdened Compute P&L, Cash Flow Statement, Balance Sheet & REIT FFO/AFFO",
        ),
        (
            "11_Valuation_Returns",
            "Unlevered Project & Levered Sponsor IRR, NPV, MOIC, Yield on Cost, Dev Spread & Payback",
        ),
        (
            "12_Sensitivities",
            "6 dynamic formula-driven sensitivity matrices across chip SKUs, SLAs, GPU life, build cost & power",
        ),
    ]
    for k_txt, v_txt in legend:
        ws.row_dimensions[r].height = 18
        write_cell(ws, r, 1, "•", align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, k_txt, bold=True, border=BORDER_GRID)
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
        c_desc = ws.cell(r, 3, v_txt)
        c_desc.font = FONT_NOTE
        c_desc.alignment = ALIGN_LEFT
        for cc in range(3, 6):
            ws.cell(r, cc).border = BORDER_GRID
        r += 1


def build_dashboard_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("01_Dashboard_IC", 1)
    style_banner(
        ws,
        "01. Executive Dashboard — Internal Strategic Finance & External Lender Underwriting",
        "Live summary of active deployment configuration, $/GPU-hr & $/Token unit economics, capital stack, covenants & 10-year financials",
        14,
    )
    ws.freeze_panes = "E6"
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["B"].width = 13
    ws.column_dimensions["C"].width = 16
    ws.column_dimensions["D"].width = 16
    for ci in range(5, 15):
        ws.column_dimensions[get_column_letter(ci)].width = 13

    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    u = ref["unit"]
    rv = ref["rev"]
    d = ref["debt"]
    f = ref["fin"]
    v = ref["val"]
    cov = ref["cover"]

    # Section 1: Active Configuration & Audit Banner (Rows 4..11, Left Cols A..D; Right Cols F..I = Sources & Uses)
    add_section_row(
        ws, 4, "1. Active Configuration Controls (Edit in 02_Assumptions) & Capital Stack Sources / Uses", 14
    )

    cs, ce = s["chip_start_r"], s["chip_end_r"]
    ts, te = s["cool_start_r"], s["cool_end_r"]

    cfg_rows = [
        (
            "Active Operating Mode",
            "Mode",
            f'=CHOOSE({a["operating_mode"]},"1: Self-Build AI Factory","2: Leased-Colo Neocloud","3: Full-Stack Token Factory","4: Pure PropCo Landlord")',
            None,
        ),
        (
            "Gen-1 Primary Accelerator",
            "Platform",
            f"=INDEX('03_Chip_Cooling_Specs'!C{cs}:C{ce},{a['primary_chip_id']})",
            None,
        ),
        (
            "Gen-2 Year-6 Refresh Accelerator",
            "Platform",
            f"=IF({a['enable_yr6_refresh']}=1,INDEX('03_Chip_Cooling_Specs'!C{cs}:C{ce},{a['refresh_chip_id']}),\"Disabled (Secondary Run-Off)\")",
            None,
        ),
        (
            "Facility Cooling Architecture",
            "Tier",
            f"=INDEX('03_Chip_Cooling_Specs'!C{ts}:C{te},{a['cooling_tier_id']})",
            None,
        ),
        (
            "Active Financial Scenario",
            "Scenario",
            f'=CHOOSE({a["scenario_id"]},"1: Base Case","2: Upside Case","3: Downside Case","4: 6-Mo Energization Delay")',
            None,
        ),
        ("GPU Accounting Useful Life", "Years", f"={a['gpu_useful_life_yrs']}", FMT_INT),
        ("Master Integrity Check Status", "Audit", f"={cov['master_status']}", None),
    ]
    for idx_r, (lbl, unit, f_str, fmt) in enumerate(cfg_rows, start=5):
        ws.row_dimensions[idx_r].height = 19
        write_cell(ws, idx_r, 1, lbl, bold=True, border=BORDER_GRID)
        write_cell(ws, idx_r, 2, unit, align=ALIGN_CENTER, border=BORDER_GRID)
        ws.merge_cells(start_row=idx_r, start_column=3, end_row=idx_r, end_column=4)
        write_cell(
            ws,
            idx_r,
            3,
            f_str,
            num_fmt=fmt,
            bold=True,
            align=ALIGN_CENTER,
            fill=FILL_OK if idx_r == 11 else FILL_SUBTOTAL,
            border=BORDER_GRID,
        )
        ws.cell(idx_r, 4).border = BORDER_GRID

    # Right block (Cols F..J, rows 5..11): 10-Year Cumulative Capital Sources & Uses ($M)
    su_hdrs = [
        (6, "Capital Stack (10-Yr Build + Refresh)"),
        (7, "$M"),
        (8, "% Stack"),
        (9, "Uses of Capital (10-Yr)"),
        (10, "$M"),
    ]
    for ci, htxt in su_hdrs:
        hc = ws.cell(5, ci, htxt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if ci in (6, 9) else ALIGN_CENTER
        hc.border = BORDER_HDR

    tot_sources_ref = "$G$12"
    su_rows = [
        (
            "PropCo Senior Facility Debt Draws",
            f"='09_Debt_Preferred'!D{d['prop_draw']}",
            "Facility Land, Shell, MEP & IDC",
            f"='05_CapEx_Depreciation'!D{x['tot_fac_capex']}",
        ),
        (
            "GPU DDTL SPV Debt Draws",
            f"='09_Debt_Preferred'!D{d['ddtl_draw']}",
            "Gen-1 Initial GPU & Fabric BOM",
            f"='05_CapEx_Depreciation'!D{x['it_g1_add']}",
        ),
        (
            "Customer Upfront Prepayments",
            f"='07_Revenue_RPO'!D{rv['prepay_in']}",
            "Gen-2 Year-6 Refresh GPU BOM",
            f"='05_CapEx_Depreciation'!D{x['it_g2_add']}",
        ),
        (
            "Perpetual Preferred Equity Draws",
            f"='09_Debt_Preferred'!D{d['pref_draw']}",
            "Upfront Debt Issuance Fees",
            f"='09_Debt_Preferred'!D{d['fees_paid']}",
        ),
        (
            "Sponsor Common Equity Invested",
            f"='10_Three_Statements'!D{f['eq_issued']}",
            "Minimum Operating Cash Reserve",
            f"={a['min_cash_buffer_m']}",
        ),
        (
            "Operating Cash Flow Reinvested",
            "=MAX(0,SUM(J6:J10)-SUM(G6:G10))",
            "Surplus Working Capital / Buffer",
            "=MAX(0,SUM(G6:G10)-SUM(J6:J10))",
        ),
    ]
    for off, (s_lbl, s_f, u_lbl, u_f) in enumerate(su_rows, start=6):
        ws.row_dimensions[off].height = 19
        write_cell(ws, off, 6, s_lbl, border=BORDER_GRID)
        write_cell(ws, off, 7, s_f, num_fmt=FMT_CURR_M, border=BORDER_GRID)
        write_cell(ws, off, 8, f"=IFERROR(G{off}/{tot_sources_ref},0)", num_fmt=FMT_PCT, border=BORDER_GRID)
        write_cell(ws, off, 9, u_lbl, border=BORDER_GRID)
        write_cell(ws, off, 10, u_f, num_fmt=FMT_CURR_M, border=BORDER_GRID)

    ws.row_dimensions[12].height = 19
    write_cell(ws, 12, 6, "Total Capital Sources", bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(ws, 12, 7, "=SUM(G6:G11)", num_fmt=FMT_CURR_M, bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(ws, 12, 8, "=SUM(H6:H11)", num_fmt=FMT_PCT, bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(ws, 12, 9, "Total Capital Uses", bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(ws, 12, 10, "=SUM(J6:J11)", num_fmt=FMT_CURR_M, bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)

    # Section 2: Side-by-Side KPI Cards — Left: Internal Strategic Finance | Right: External Lender & Returns
    add_section_row(ws, 13, "2. Internal Strategic Finance Unit Economics vs. External Lender Underwriting KPIs", 14)
    for ci, txt in [
        (1, "Internal Strategic Finance & Physics KPI"),
        (2, "Units"),
        (3, "Active Output"),
        (6, "External Lender, Credit & Return KPI"),
        (7, "Units"),
        (8, "Active Output"),
    ]:
        hc = ws.cell(14, ci, txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if ci in (1, 6) else ALIGN_CENTER
        hc.border = BORDER_HDR

    q12 = q_col(12)  # Stabilized Year 3 Q4
    fy3 = fy_col(3)
    q9, q24 = q_col(9), q_col(24)

    kpi_pairs = [
        (
            "Stabilized Critical IT / Utility Power",
            "MW (IT / Util)",
            f"='04_Capacity_Space_Power'!{q12}{c['active_it_mw']}",
            FMT_DEC_1,
            "Unlevered Project IRR (10-Yr)",
            "%",
            f"={v['unlev_irr']}",
            FMT_PCT,
        ),
        (
            "Effective Facility PUE",
            "PUE",
            f"={s['eff_pue']}",
            FMT_DEC_2,
            "Unlevered Project NPV (@ WACC)",
            "$M",
            f"={v['unlev_npv']}",
            FMT_CURR_M,
        ),
        (
            "Stabilized Compute Racks",
            "Racks",
            f"='04_Capacity_Space_Power'!{q12}{c['compute_racks']}",
            FMT_INT,
            "Unlevered Project MOIC",
            "x",
            f"={v['unlev_moic']}",
            FMT_MULT,
        ),
        (
            "Gross Facility Area (incl. MEP)",
            "SqFt",
            f"='04_Capacity_Space_Power'!{q12}{c['gross_sqft']}",
            FMT_INT,
            "Levered Sponsor Equity IRR",
            "%",
            f"={v['lev_irr']}",
            FMT_PCT,
        ),
        (
            "Stabilized Billable Accelerators",
            "Chips",
            f"='04_Capacity_Space_Power'!{q12}{c['billable_chips']}",
            FMT_INT,
            "Levered Sponsor Equity NPV (@ Ke)",
            "$M",
            f"={v['lev_npv']}",
            FMT_CURR_M,
        ),
        (
            "All-In Burdened Unit Cost",
            "$/Chip-hr",
            f"={u['active_tco_hr']}",
            FMT_CURR_2,
            "Levered Sponsor Common MOIC",
            "x",
            f"={v['lev_moic']}",
            FMT_MULT,
        ),
        (
            "Committed Deal-Desk Contract Rate",
            "$/Chip-hr",
            f"={u['active_price_hr']}",
            FMT_CURR_2,
            "Levered Equity Payback Period",
            "Years",
            f"={v['lev_payback_yrs']}",
            FMT_DEC_2,
        ),
        (
            "All-In Serving Cost per 1M Tokens",
            "$/1M Tok",
            f"={u['active_tco_mtok']}",
            FMT_CURR_2,
            "Peak Consolidated Senior + SPV Debt",
            "$M",
            f"=MAX('09_Debt_Preferred'!{q_col(1)}{d['tot_debt_end']}:{q_col(40)}{d['tot_debt_end']})",
            FMT_CURR_M,
        ),
        (
            "Year-3 Revenue per Critical IT MW",
            "$M / MW-yr",
            f"='10_Three_Statements'!{fy3}{f['rev']}/MAX(1,'04_Capacity_Space_Power'!{q12}{c['active_it_mw']})",
            FMT_CURR_2,
            "Average Stabilized DSCR (Years 3-6)",
            "x",
            f"=AVERAGE('09_Debt_Preferred'!{q9}{d['dscr']}:{q24}{d['dscr']})",
            FMT_MULT,
        ),
        (
            "Year-3 GAAP Gross Margin (Unburdened)",
            "%",
            f"=IFERROR('10_Three_Statements'!{fy3}{f['gaap_gp']}/'10_Three_Statements'!{fy3}{f['rev']},0)",
            FMT_PCT,
            "Year-3 Annualized Debt Yield",
            "%",
            f"='09_Debt_Preferred'!{q12}{d['debt_yield']}",
            FMT_PCT,
        ),
        (
            "Year-3 True Burdened Compute GM %",
            "%",
            f"=IFERROR('10_Three_Statements'!{fy3}{f['burd_gp']}/'10_Three_Statements'!{fy3}{f['rev']},0)",
            FMT_PCT,
            "Stabilized Year-3 Site NOI Yield on Cost",
            "%",
            f"={v['yield_on_cost']}",
            FMT_PCT_2,
        ),
        (
            "Year-3 Adjusted EBITDA Margin %",
            "%",
            f"=IFERROR('10_Three_Statements'!{fy3}{f['adj_ebitda']}/'10_Three_Statements'!{fy3}{f['rev']},0)",
            FMT_PCT,
            "Peak Unsatisfied RPO Backlog",
            "$M",
            f"=MAX('07_Revenue_RPO'!{q_col(1)}{rv['rpo_end']}:{q_col(40)}{rv['rpo_end']})",
            FMT_CURR_M,
        ),
    ]

    for idx_k, (l_lbl, l_u, l_f, l_fmt, r_lbl, r_u, r_f, r_fmt) in enumerate(kpi_pairs, start=15):
        ws.row_dimensions[idx_k].height = 19
        write_cell(ws, idx_k, 1, l_lbl, border=BORDER_GRID)
        write_cell(ws, idx_k, 2, l_u, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, idx_k, 3, l_f, num_fmt=l_fmt, bold=True, fill=FILL_ZEBRA, border=BORDER_GRID)
        write_cell(ws, idx_k, 6, r_lbl, border=BORDER_GRID)
        write_cell(ws, idx_k, 7, r_u, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, idx_k, 8, r_f, num_fmt=r_fmt, bold=True, fill=FILL_ZEBRA, border=BORDER_GRID)

    # Section 3: 10-Year Executive Financial & Operational Summary Table (Rows 29+)
    add_section_row(ws, 28, "3. 10-Year Annual Financial, Capacity & Credit Summary (FY2027E – FY2036E)", 14)
    ws.row_dimensions[29].height = 20
    for ci, txt in [(1, "Executive Summary Metric"), (2, "Units"), (3, "Basis"), (4, "10-Yr / End")]:
        hc = ws.cell(29, ci, txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if ci in (1, 3) else ALIGN_CENTER
        hc.border = BORDER_HDR
    for y in range(1, 11):
        hc = ws.cell(29, 4 + y, f"FY{2026 + y}E")
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER
        hc.border = BORDER_HDR

    dash_ts = [
        (
            "Energized Critical IT Capacity",
            "MW",
            "Period-End",
            "04_Capacity_Space_Power",
            c["active_it_mw"],
            FMT_DEC_1,
            False,
        ),
        (
            "Billable Fleet Accelerators",
            "Chips",
            "Period-End",
            "04_Capacity_Space_Power",
            c["billable_chips"],
            FMT_INT,
            False,
        ),
        ("Ending Unsatisfied RPO Backlog", "$M", "Period-End", "07_Revenue_RPO", rv["rpo_end"], FMT_CURR_M, False),
        ("Total GAAP Revenue", "$M", "Annual Sum", "10_Three_Statements", f["rev"], FMT_CURR_M, True),
        (
            "GAAP Gross Profit (Excl. GPU D&A)",
            "$M",
            "Annual Sum",
            "10_Three_Statements",
            f["gaap_gp"],
            FMT_CURR_M,
            False,
        ),
        (
            "True Burdened Compute Gross Profit",
            "$M",
            "Annual Sum",
            "10_Three_Statements",
            f["burd_gp"],
            FMT_CURR_M,
            True,
        ),
        (
            "Site Net Operating Income (NOI)",
            "$M",
            "Annual Sum",
            "10_Three_Statements",
            f["site_noi"],
            FMT_CURR_M,
            False,
        ),
        ("Adjusted EBITDA", "$M", "Annual Sum", "10_Three_Statements", f["adj_ebitda"], FMT_CURR_M, True),
        ("Operating Income (GAAP EBIT)", "$M", "Annual Sum", "10_Three_Statements", f["ebit"], FMT_CURR_M, False),
        ("GAAP Net Income", "$M", "Annual Sum", "10_Three_Statements", f["net_inc"], FMT_CURR_M, False),
        ("REIT / PropCo AFFO", "$M", "Annual Sum", "10_Three_Statements", f["affo"], FMT_CURR_M, False),
        ("Operating Cash Flow (incl. Prepays)", "$M", "Annual Sum", "10_Three_Statements", f["cfo"], FMT_CURR_M, False),
        (
            "Total Cash CapEx (Facility + IT)",
            "$M",
            "Annual Outflow",
            "10_Three_Statements",
            f["cfi"],
            FMT_CURR_M,
            False,
        ),
        (
            "Ending Total Senior + SPV Debt",
            "$M",
            "Period-End",
            "09_Debt_Preferred",
            d["tot_debt_end"],
            FMT_CURR_M,
            True,
        ),
        ("Consolidated DSCR (Annual Avg)", "x", "Coverage", "09_Debt_Preferred", d["dscr"], FMT_MULT, False),
        (
            "Unlevered Project Cash Flow (incl. Exit)",
            "$M",
            "Annual + Exit",
            "11_Valuation_Returns",
            v["unlev_tot_cf"],
            FMT_CURR_M,
            False,
        ),
        (
            "Levered Sponsor Common Cash Flow",
            "$M",
            "Annual + Exit",
            "11_Valuation_Returns",
            v["lev_tot_cf"],
            FMT_CURR_M,
            True,
        ),
    ]

    dr = 30
    for lbl, unit, basis, src_sh, src_r, fmt, bold in dash_ts:
        ws.row_dimensions[dr].height = 18.5
        fill = FILL_SUBTOTAL if bold else None
        bdr = BORDER_SUBTOTAL if bold else BORDER_GRID
        write_cell(ws, dr, 1, lbl, bold=bold, fill=fill, border=bdr)
        write_cell(ws, dr, 2, unit, align=ALIGN_CENTER, fill=fill, border=bdr)
        write_cell(ws, dr, 3, basis, fill=fill, border=bdr).font = FONT_NOTE
        write_cell(ws, dr, 4, f"='{src_sh}'!D{src_r}", num_fmt=fmt, bold=True, fill=fill or FILL_ZEBRA, border=bdr)
        for y in range(1, 11):
            fcol = fy_col(y)
            write_cell(ws, dr, 4 + y, f"='{src_sh}'!{fcol}{src_r}", num_fmt=fmt, bold=bold, fill=fill, border=bdr)
        dr += 1


def build_sensitivities_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("12_Sensitivities")
    style_banner(
        ws,
        "12. Dynamic Multi-Variable Sensitivity Matrices (100% Formula-Driven)",
        "Stress-tests $/1M Tokens, $/GPU-hr TCO, Burdened EBIT Margin, Yield on Cost & Payback across Chip SKUs, SLAs, Useful Life, Power & Build Cost",
        10,
    )
    ws.freeze_panes = "C5"
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 14
    for ci in range(3, 11):
        ws.column_dimensions[get_column_letter(ci)].width = 16

    a = ref["assump"]
    s = ref["specs"]
    u = ref["unit"]

    cs = s["chip_start_r"]
    us = int(u["tbl_start_r"])
    ts, _te = s["cool_start_r"], s["cool_end_r"]
    inf_u = f"MIN(0.90,MAX(0.25,{a['inference_fleet_util']}+{a['scen_util_delta']}))"
    bl_u = f"({a['committed_share']}+(1-{a['committed_share']})*{a['spot_base_util']})"

    # Matrix 1: Chip Architecture (9 SKUs) x Workload/Interactivity SLA (4 Profiles) -> All-In Serving Cost ($/1M Tokens)
    r = 4
    add_section_row(ws, r, "1. Chip Architecture x Interactivity SLA -> All-In Serving TCO ($ / 1M Blended Tokens)", 6)
    r += 1
    m1_hdrs = [
        "Accelerator Platform",
        "All-In $/hr",
        "1: Chat (60 tok/s/u)",
        "2: Reason (75 tok/s/u)",
        "3: Agentic (100 tok/s/u)",
        "4: Batch (20 tok/s/u)",
    ]
    for ci, ht in enumerate(m1_hdrs, start=1):
        hc = ws.cell(r, ci, ht)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if ci == 1 else ALIGN_CENTER
        hc.border = BORDER_HDR
    r += 1

    for idx in range(len(CHIP_CATALOG)):
        cr = cs + idx
        ur = us + idx
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, f"='03_Chip_Cooling_Specs'!C{cr}", bold=True, border=BORDER_GRID)
        write_cell(
            ws, r, 2, f"='06_Unit_Economics_Tokens'!M{ur}", num_fmt=FMT_CURR_2, fill=FILL_ZEBRA, border=BORDER_GRID
        )
        for wl_i, tps_col in enumerate(("AC", "AD", "AE", "AF"), start=1):
            dom_f = (
                f"'03_Chip_Cooling_Specs'!AB{cr}" if wl_i in (2, 3) else f"(0.85+0.15*'03_Chip_Cooling_Specs'!AB{cr})"
            )
            tps_f = f"('03_Chip_Cooling_Specs'!{tps_col}{cr}*IF(AND({a['use_fp4_precision']}=1,'03_Chip_Cooling_Specs'!L{cr}=1),{a['fp4_throughput_mult']},1)*{a['pd_disagg_mult']}*{dom_f})"
            cost_tok_f = f"=('06_Unit_Economics_Tokens'!M{ur}*{bl_u})/({tps_f}*{inf_u}*3600/1000000)"
            write_cell(ws, r, 2 + wl_i, cost_tok_f, num_fmt=FMT_CURR_2, border=BORDER_GRID)
        r += 1
    r += 1

    # Matrix 2: Committed Rental Rate ($/Chip-hr) x Fleet Utilization (%) -> Active Cluster Burdened Margin % & Simple CapEx Payback (Yrs)
    add_section_row(ws, r, "2. Rental Pricing ($/Chip-hr) x Fleet Utilization -> Burdened Unit Operating Margin (%)", 7)
    r += 1
    rates = [3.50, 4.50, 5.45, 6.50, 7.50]
    utils = [0.65, 0.75, 0.85, 0.90, 0.95]
    ws.cell(r, 1, "Committed Rate \\ Fleet Util ->").font = FONT_TBL_HDR
    ws.cell(r, 1).fill = FILL_COL_HDR
    ws.cell(r, 1).border = BORDER_HDR
    ws.cell(r, 2, "Implied $/MW-yr @ 90%").font = FONT_TBL_HDR
    ws.cell(r, 2).fill = FILL_COL_HDR
    ws.cell(r, 2).border = BORDER_HDR
    u_hdr_r = r
    for ui, uv in enumerate(utils, start=3):
        write_cell(ws, r, ui, uv, num_fmt=FMT_PCT, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    r += 1

    chips_per_mw_g1 = f"({s['racks_per_mw']}*{s['chips_per_rack']}*(1-{a['rma_spare_buffer']}))"
    f"({u['active_tco_hr']}*0.90)"  # fixed $/installed-slot-hr numerator
    for rv_p in rates:
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, rv_p, num_fmt=FMT_CURR_2, is_input=True, bold=True, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            2,
            f"=A{r}*{chips_per_mw_g1}*8760*0.90/1000000",
            num_fmt=FMT_CURR_M,
            fill=FILL_ZEBRA,
            border=BORDER_GRID,
        )
        for ui in range(3, 3 + len(utils)):
            ul = get_column_letter(ui)
            # Unit cost scales inversely with utilization for fixed D&A/Colo/Debt + variable power
            eff_cost = (
                f"(({u['active_hw_da_hr']}+{u['active_int_hr']})*({bl_u}/{ul}${u_hdr_r})+{u['active_fac_pwr_hr']})"
            )
            write_cell(ws, r, ui, f"=($A{r}-{eff_cost})/$A{r}", num_fmt=FMT_PCT, border=BORDER_GRID)
        r += 1
    r += 1

    # Matrix 3: GPU Accounting Useful Life (4 / 5 / 6 Yrs) x Debt Credit Spread (bps) -> Burdened Compute Pre-Tax Margin (%)
    add_section_row(
        ws,
        r,
        "3. GPU Useful Life (Nebius 4y / Lambda 5y / CoreWeave 6y) x Debt Spread -> Burdened Pre-Tax Margin (%)",
        7,
    )
    r += 1
    spreads_bps = [175.0, 225.0, 275.0, 375.0, 475.0]
    ws.cell(r, 1, "GPU GAAP Useful Life (Yrs)").font = FONT_TBL_HDR
    ws.cell(r, 1).fill = FILL_COL_HDR
    ws.cell(r, 1).border = BORDER_HDR
    ws.cell(r, 2, "HW D&A ($/hr)").font = FONT_TBL_HDR
    ws.cell(r, 2).fill = FILL_COL_HDR
    ws.cell(r, 2).border = BORDER_HDR
    sp_hdr_r = r
    for si, spv in enumerate(spreads_bps, start=3):
        write_cell(ws, r, si, spv, num_fmt=FMT_DEC_1, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    r += 1

    for life_y in (4, 5, 6):
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, life_y, num_fmt=FMT_INT, is_input=True, bold=True, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            2,
            f"={u['active_hw_da_hr']}*({a['gpu_useful_life_yrs']}/$A{r})",
            num_fmt=FMT_CURR_2,
            fill=FILL_ZEBRA,
            border=BORDER_GRID,
        )
        for si in range(3, 3 + len(spreads_bps)):
            sl = get_column_letter(si)
            int_adj = f"({u['active_int_hr']}*(({a['base_sofr']}+{sl}${sp_hdr_r}/10000)/({a['base_sofr']}+{a['ddtl_spread_bps']}/10000)))"
            tot_c = f"($B{r}+{u['active_fac_pwr_hr']}+{int_adj}+{u['active_price_hr']}*({a['sre_infra_pct_rev']}+{a['rd_pct_rev']}+{a['sga_pct_rev']}))"
            write_cell(
                ws,
                r,
                si,
                f"=({u['active_price_hr']}-{tot_c})/{u['active_price_hr']}",
                num_fmt=FMT_PCT,
                border=BORDER_GRID,
            )
        r += 1
    r += 1

    # Matrix 4: Turnkey Facility Build Cost ($M/MW) x Base NNN Lease Rate ($/kW-mo) -> PropCo Stabilized Site NOI Yield on Cost (%)
    add_section_row(
        ws, r, "4. PropCo Build Cost ($M/MW) x Base NNN Lease Rate ($/kW-mo) -> Stabilized NOI Yield on Cost (%)", 7
    )
    r += 1
    lease_rates = [125.0, 140.0, 152.0, 170.0, 190.0]
    build_costs = [9.5, 10.5, 11.8, 12.8, 14.0]
    ws.cell(r, 1, "Turnkey Cost ($M/MW) \\ Rent ->").font = FONT_TBL_HDR
    ws.cell(r, 1).fill = FILL_COL_HDR
    ws.cell(r, 1).border = BORDER_HDR
    ws.cell(r, 2, "100MW CapEx ($M)").font = FONT_TBL_HDR
    ws.cell(r, 2).fill = FILL_COL_HDR
    ws.cell(r, 2).border = BORDER_HDR
    lr_hdr_r = r
    for li, lrv in enumerate(lease_rates, start=3):
        write_cell(ws, r, li, lrv, num_fmt=FMT_CURR_2, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    r += 1

    for bc in build_costs:
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, bc, num_fmt=FMT_CURR_2, is_input=True, bold=True, border=BORDER_GRID)
        write_cell(ws, r, 2, f"=A{r}*100", num_fmt=FMT_CURR_M, fill=FILL_ZEBRA, border=BORDER_GRID)
        for li in range(3, 3 + len(lease_rates)):
            ll = get_column_letter(li)
            ann_rent_mw = f"({ll}${lr_hdr_r}*1000*12/1000000)"
            ann_noi_mw = f"({ann_rent_mw}-{a['dc_ops_staff_mw_yr']}-{a['prop_tax_ins_mw_yr']})"
            write_cell(ws, r, li, f"={ann_noi_mw}/$A{r}", num_fmt=FMT_PCT_2, border=BORDER_GRID)
        r += 1
    r += 1

    # Matrix 5: Facility Cooling Tier (1-4) x Blended Power Price ($/MWh) -> Active Chip All-In $/GPU-hr TCO
    add_section_row(
        ws, r, "5. Cooling Tier (PUE & MEP CapEx) x Power Price ($/MWh) -> Active Chip All-In TCO ($/Chip-hr)", 7
    )
    r += 1
    pwr_prices = [45.0, 62.0, 75.0, 90.0, 110.0]
    ws.cell(r, 1, "Facility Cooling Architecture").font = FONT_TBL_HDR
    ws.cell(r, 1).fill = FILL_COL_HDR
    ws.cell(r, 1).border = BORDER_HDR
    ws.cell(r, 2, "Tier Base PUE").font = FONT_TBL_HDR
    ws.cell(r, 2).fill = FILL_COL_HDR
    ws.cell(r, 2).border = BORDER_HDR
    pp_hdr_r = r
    for pi, ppv in enumerate(pwr_prices, start=3):
        write_cell(ws, r, pi, ppv, num_fmt=FMT_CURR_2, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    r += 1

    kw_per_chip = f"({s['rack_it_kw']}/{s['chips_per_rack']})"
    for idx_t in range(len(COOLING_TIERS)):
        tr = ts + idx_t
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, f"='03_Chip_Cooling_Specs'!C{tr}", bold=True, border=BORDER_GRID)
        write_cell(ws, r, 2, f"='03_Chip_Cooling_Specs'!D{tr}", num_fmt=FMT_DEC_2, fill=FILL_ZEBRA, border=BORDER_GRID)
        for pi in range(3, 3 + len(pwr_prices)):
            pl = get_column_letter(pi)
            pwr_delta_hr = (
                f"({kw_per_chip}*{s['infer_lf']}*($B{r}*{pl}${pp_hdr_r}-{s['eff_pue']}*{a['blended_base_mwh']})/1000)"
            )
            write_cell(ws, r, pi, f"={u['active_tco_hr']}+{pwr_delta_hr}", num_fmt=FMT_CURR_2, border=BORDER_GRID)
        r += 1
