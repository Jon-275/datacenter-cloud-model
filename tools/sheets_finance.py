"""Builders for Revenue & RPO, OpEx & Leases, Debt & Preferred, Three Statements, and Valuation & Returns."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from campus_contracts import ADVANCE_WARNING, EXCESS_TOLERANCE_M
from contracts import ACCOUNTING, PHYSICS, WorkbookRegistry, qsheet
from irr_policy import (
    BISECTION_STEPS,
    CERTIFICATE_STEPS,
    COEFFICIENT_TOL,
    MAX_PERIOD_FACTOR,
    MIN_PERIOD_FACTOR,
    RESIDUAL_TOL,
    coefficient_weights,
)
from xl_styles import (
    ALIGN_CENTER,
    BORDER_GRID,
    FILL_SUBTOTAL,
    FMT_CURR_2,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_MULT,
    FMT_PAYBACK,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    HT_DATA_ROW,
    add_section_row,
    fy_col,
    q_col,
    set_row_height,
    setup_timeseries_headers,
    write_cell,
    write_ts_row,
)


SH_PRENTP = "Pre-NTP & Queue Security"
SH_CAP = "Capacity & Power"
SH_CAPEX = "CapEx & D&A"
SH_REV = "Revenue & RPO"
SH_OPEX = "OpEx & Leases"
SH_DEBT = "Debt & Preferred"
SH_FIN = "Three Statements"
SH_VAL = "Valuation & Returns"


def build_opex_leases_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build OpEx & Leases (created first so power_cost & water_cost rows exist for PropCo pass-through)."""
    ws = wb.create_sheet(SH_OPEX)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Operating Expenses & ASC 842 Data Center Lease Schedule",
        "Direct data center cash COGS, Technology & Infrastructure, R&D, SG&A, and escalated ASC 842 ROU lease accounting",
        reg=reg,
    )
    o_map: dict[str, int] = {}
    ref["opex"] = o_map
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    qi = f"${reg.q_header_row(SH_OPEX)}" if reg is not None else "$5"
    q_cap = qsheet(SH_CAP)

    r = 6
    add_section_row(ws, r, "1. Direct Data Center Operating Costs (Cost of Revenue)", reg=reg)
    r += 1

    o_map["power_rate"] = write_ts_row(
        ws,
        r,
        "Effective Blended Power Tariff (Grid + BTM)",
        "$ / MWh",
        "Escalates annually from Year-1 blended rate",
        lambda q, cl, pl: f"={a['blended_base_mwh']}*(1+{a['power_annual_esc']})^{int((q - 1) // 4)}",
        FMT_CURR_2,
        "avg",
        reg=reg,
        ns="opex",
        key="power_rate",
    )
    r += 1
    o_map["power_cost"] = write_ts_row(
        ws,
        r,
        "Metered Electricity Expense",
        "$M",
        "Metered MWh x Blended Power Rate / 1e6",
        lambda q, cl, pl: f"={q_cap}!{cl}{c['metered_mwh']}*{cl}{o_map['power_rate']}/1000000",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="power_cost",
    )
    r += 1
    o_map["water_cost"] = write_ts_row(
        ws,
        r,
        "Cooling Water, Glycol & Loop Treatment",
        "$M",
        "Metered MWh x Water/Loop $/MWh",
        lambda q, cl, pl: f"={q_cap}!{cl}{c['metered_mwh']}*{a['water_chem_mwh']}/1000000",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="water_cost",
    )
    r += 1

    # Escalated ASC 842 straight-line GAAP lease expense over exact lease term (EC-08)
    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    dcc = a["campus_dc_count"]
    p1m, p2m, p3m = f"({dcc}*{a['phase1_mw']})", f"({dcc}*{a['phase2_mw']})", f"({dcc}*{a['phase3_mw']})"
    lt_q = f"MAX(1,{a['colo_lease_term_qtrs']})"
    qd = f"({a['asc842_discount_rate']}/4)"
    gq = f"((1+{a['propco_annual_escalator']})^0.25-1)"
    tot_esc_fac = f"IF(ABS({gq})<0.000001,{lt_q},((1+{gq})^{lt_q}-1)/{gq})"
    sl_mult = f"({tot_esc_fac}/{lt_q})"
    pv_fac = f"IF(ABS({qd}-{gq})<0.000001,{lt_q}/(1+{qd}),(1-((1+{gq})/(1+{qd}))^{lt_q})/({qd}-{gq}))"

    o_map["colo_rent"] = write_ts_row(
        ws,
        r,
        "Third-Party Turnkey Colocation Lease Expense (Mode 2)",
        "$M",
        "ASC 842 straight-line lease cost over Colo Lease Term",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,("
            f"IF(AND({cl}{qi}>={p1q},{cl}{qi}<{p1q}+{lt_q}),{p1m},0)"
            f"+IF(AND({cl}{qi}>={p2q},{cl}{qi}<{p2q}+{lt_q}),{p2m},0)"
            f"+IF(AND({cl}{qi}>={p3q},{cl}{qi}<{p3q}+{lt_q}),{p3m},0))"
            f"*1000*{a['colo_rent_kw_mo']}*3/1000000*{sl_mult})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="colo_rent",
    )
    r += 1
    o_map["dc_staff"] = write_ts_row(
        ws,
        r,
        "Data Center Technicians, Ops & Physical Security",
        "$M",
        "Active IT MW x $/MW-yr / 4",
        lambda q, cl, pl: f"={q_cap}!{cl}{c['active_it_mw']}*{a['dc_ops_staff_mw_yr']}/4",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="dc_staff",
    )
    r += 1
    o_map["rma_maint"] = write_ts_row(
        ws,
        r,
        "Hardware RMA, Optics & Spare Maintenance",
        "$M",
        "Active Gross IT BOM x Annual RMA % / 4",
        lambda q, cl, pl: (
            f"=IF({a['has_opco']}=0,0,({q_cap}!{cl}{c['g1_tot_mw']}*{s['it_capex_per_mw']}+{q_cap}!{cl}{c['g2_tot_mw']}*{s['it_capex_per_mw_g2']})*{a['rma_maint_pct_it']}/4)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="rma_maint",
    )
    r += 1
    o_map["prop_tax_ins"] = write_ts_row(
        ws,
        r,
        "Property Taxes & Facility Insurance",
        "$M",
        "Incurred when owning facility (has_propco=1)",
        lambda q, cl, pl: f"=IF({a['has_propco']}=0,0,{q_cap}!{cl}{c['active_it_mw']}*{a['prop_tax_ins_mw_yr']}/4)",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="prop_tax_ins",
    )
    r += 1
    o_map["direct_cash_cogs"] = write_ts_row(
        ws,
        r,
        "Total Direct Cost of Revenue (excl. Facility D&A)",
        "$M",
        "Sum of direct site costs (excl. D&A)",
        lambda q, cl, pl: f"=SUM({cl}{o_map['power_cost']}:{cl}{o_map['prop_tax_ins']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="opex",
        key="direct_cash_cogs",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "2. Operating Expenses Below Gross Profit (SRE, R&D, SG&A & Pre-NTP/L/C)", reg=reg)
    r += 1
    for pkey in ("sre_staff", "rd_exp", "sga_exp", "prentp_lc_exp", "tot_cash_opex", "tot_cash_costs"):
        o_map[pkey] = r
        if reg is not None:
            reg.register_ts_row("opex", pkey, SH_OPEX, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    add_section_row(
        ws,
        r,
        "3. ASC 842 Operating Lease Schedule (Escalated PV -> ROU Asset & Liability Amortization)",
        reg=reg,
    )
    r += 1
    o_map["uncomm_leases"] = write_ts_row(
        ws,
        r,
        "Off-B/S Undiscounted Leases Not Yet Commenced",
        "$M",
        "Signed escalated colo leases prior to tranche RFS (ASC 842)",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,("
            f"IF({cl}{qi}<{p1q},{p1m},0)+IF({cl}{qi}<{p2q},{p2m},0)+IF({cl}{qi}<{p3q},{p3m},0))"
            f"*1000*{a['colo_rent_kw_mo']}*3*{tot_esc_fac}/1000000)"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="opex",
        key="uncomm_leases",
    )
    r += 1
    o_map["colo_cash_rent"] = write_ts_row(
        ws,
        r,
        "Cash Colocation Lease Payments (Escalated)",
        "$M",
        "Contractual cash rent paid per active lease quarter",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,("
            f"IF(AND({cl}{qi}>={p1q},{cl}{qi}<{p1q}+{lt_q}),{p1m}*(1+{gq})^({cl}{qi}-{p1q}),0)"
            f"+IF(AND({cl}{qi}>={p2q},{cl}{qi}<{p2q}+{lt_q}),{p2m}*(1+{gq})^({cl}{qi}-{p2q}),0)"
            f"+IF(AND({cl}{qi}>={p3q},{cl}{qi}<{p3q}+{lt_q}),{p3m}*(1+{gq})^({cl}{qi}-{p3q}),0))"
            f"*1000*{a['colo_rent_kw_mo']}*3/1000000)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="colo_cash_rent",
    )
    r += 1
    o_map["rou_add"] = write_ts_row(
        ws,
        r,
        "New ROU Asset / Lease Liability Additions at RFS",
        "$M",
        "Closed-form geometric PV of escalated lease stream at RFS",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,("
            f"IF({cl}{qi}={p1q},{p1m},0)+IF({cl}{qi}={p2q},{p2m},0)+IF({cl}{qi}={p3q},{p3m},0))"
            f"*1000*{a['colo_rent_kw_mo']}*3/1000000*{pv_fac})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="rou_add",
    )
    r += 1

    for pkey in (
        "lease_liab_beg",
        "lease_imp_int",
        "lease_liab_repay",
        "lease_liab_end",
        "rou_beg",
        "rou_amort",
        "rou_end",
        "cfo_lease_adj",
    ):
        o_map[pkey] = r
        if reg is not None:
            reg.register_ts_row("opex", pkey, SH_OPEX, r)
        r += 1

    write_ts_row(
        ws,
        o_map["lease_liab_beg"],
        "Beginning Operating Lease Liability",
        "$M",
        "Prior quarter ending liability",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{o_map['lease_liab_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="opex",
        key="lease_liab_beg",
    )
    write_ts_row(
        ws,
        o_map["lease_imp_int"],
        "Imputed Operating Lease Interest",
        "$M",
        "(Beg Liab + ROU Add) x DiscountRate/4",
        lambda q, cl, pl: f"=IF({a['is_leased_colo']}=0,0,({cl}{o_map['lease_liab_beg']}+{cl}{o_map['rou_add']})*{qd})",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="lease_imp_int",
    )
    write_ts_row(
        ws,
        o_map["lease_liab_repay"],
        "Operating Lease Principal Reduction",
        "$M",
        "Escalated Cash Rent - Imputed Lease Interest",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,MIN({cl}{o_map['lease_liab_beg']}+{cl}{o_map['rou_add']},"
            f"{cl}{o_map['colo_cash_rent']}-{cl}{o_map['lease_imp_int']}))"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="lease_liab_repay",
    )
    write_ts_row(
        ws,
        o_map["lease_liab_end"],
        "Ending Operating Lease Liability",
        "$M",
        "Amortizes cleanly to $0.0M at exact lease expiry",
        lambda q, cl, pl: (
            f"=MAX(0,{cl}{o_map['lease_liab_beg']}+{cl}{o_map['rou_add']}-{cl}{o_map['lease_liab_repay']})"
        ),
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="opex",
        key="lease_liab_end",
    )
    write_ts_row(
        ws,
        o_map["rou_beg"],
        "Beginning Operating Lease ROU Asset",
        "$M",
        "Prior quarter ending ROU asset",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{o_map['rou_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="opex",
        key="rou_beg",
    )
    write_ts_row(
        ws,
        o_map["rou_amort"],
        "Operating Lease ROU Asset Amortization",
        "$M",
        "Straight-Line Lease Expense - Imputed Lease Interest",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,MIN({cl}{o_map['rou_beg']}+{cl}{o_map['rou_add']},"
            f"{cl}{o_map['colo_rent']}-{cl}{o_map['lease_imp_int']}))"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="rou_amort",
    )
    write_ts_row(
        ws,
        o_map["rou_end"],
        "Ending Operating Lease Right-of-Use (ROU) Asset",
        "$M",
        "Flows to Balance Sheet Assets",
        lambda q, cl, pl: f"=MAX(0,{cl}{o_map['rou_beg']}+{cl}{o_map['rou_add']}-{cl}{o_map['rou_amort']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="opex",
        key="rou_end",
    )
    write_ts_row(
        ws,
        o_map["cfo_lease_adj"],
        "Non-Cash ASC 842 Lease Timing Adjustment (CFO)",
        "$M",
        "ROU Amortization - Lease Liability Principal Reduction",
        lambda q, cl, pl: f"={cl}{o_map['rou_amort']}-{cl}{o_map['lease_liab_repay']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="cfo_lease_adj",
    )


def _rental_revenue_terms(
    a: dict[str, str], s: dict[str, str], g1_in: str, g1_post: str, g2_in: str, g2_post: str, spot_util: str
) -> tuple[str, str]:
    """Build the committed and spot revenue expressions for a set of rental cohorts."""
    g1_chips_per_mw = f"({s['racks_per_mw']}*{s['chips_per_rack']}*(1-{a['rma_spare_buffer']}))"
    g2_chips_per_mw = f"({s['racks_per_mw_g2']}*{s['chips_per_rack_g2']}*(1-{a['rma_spare_buffer']}))"
    sec_ret = f"MIN(0.95,MAX(0.20,{a['secondary_rate_retain']}+{a['scen_retain_delta']}))"
    committed = (
        f"({g1_in}*{g1_chips_per_mw}*{a['eff_g1_commit_rate_hr']}"
        f"+{g2_in}*{g2_chips_per_mw}*{a['eff_g2_commit_rate_hr']})*{a['committed_share']}*2190/1000000"
    )
    spot = (
        f"(({g1_in}*{g1_chips_per_mw}*{s['spot_rate_hr']}*{a['scen_price_mult']}"
        f"+{g2_in}*{g2_chips_per_mw}*{s['spot_rate_hr_g2']}*{a['scen_price_mult']})*(1-{a['committed_share']})"
        f"+({g1_post}*{g1_chips_per_mw}*{a['eff_g1_commit_rate_hr']}"
        f"+{g2_post}*{g2_chips_per_mw}*{a['eff_g2_commit_rate_hr']})*{sec_ret})*{spot_util}*2190/1000000"
    )
    return committed, spot


def build_revenue_rpo_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_REV)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Multi-Layer Commercial Revenue, RPO Backlog & Customer Prepayment Waterfall",
        "Models PropCo NNN leases, Neocloud committed take-or-pay vs. spot GPU-hrs, Token API revenue, RPO & Deferred Revenue",
        reg=reg,
    )
    rv: dict[str, Any] = {}
    ref["rev"] = rv
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    o = ref["opex"]
    q_cap = qsheet(SH_CAP)
    q_capex = qsheet(SH_CAPEX)
    q_opex = qsheet(SH_OPEX)
    q_rev = qsheet(SH_REV)

    r = 6
    add_section_row(
        ws, r, "1. Layer 1 — Data Center Landlord (PropCo) Lease & Pass-Through Revenue (Active in Mode 4)", reg=reg
    )
    r += 1
    rv["propco_rent"] = write_ts_row(
        ws,
        r,
        "Base Triple-Net (NNN) Facility Lease Revenue",
        "$M",
        "Active IT MW x $/kW-mo x Annual Escalator x 3 mos",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=0,0,{q_cap}!{cl}{c['active_it_mw']}*1000*{a['propco_lease_kw_mo']}*{a['scen_price_mult']}*(1+{a['propco_annual_escalator']})^{int((q - 1) // 4)}*3/1000000)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="propco_rent",
    )
    r += 1
    # Pass both electricity and water/loop treatment through in NNN recovery (EC-10)
    rv["propco_pwr_pass"] = write_ts_row(
        ws,
        r,
        "Tenant Metered Utility Pass-Through Revenue",
        "$M",
        "(Electricity + Water/Loop Expense) x Pass-Through %",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=0,0,({q_opex}!{cl}{o['power_cost']}+{q_opex}!{cl}{o['water_cost']})*{a['propco_nnn_passthrough']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="propco_pwr_pass",
    )
    r += 1
    rv["propco_xconn"] = write_ts_row(
        ws,
        r,
        "Interconnection & Cross-Connect Revenue",
        "$M",
        "Compute Racks x $/rack-mo x 3 mos",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=0,0,{q_cap}!{cl}{c['compute_racks']}*{a['cross_connect_rack_mo']}*3/1000000)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="propco_xconn",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(
        ws, r, "2. Layer 2 & Layer 3 — Neocloud Compute Rental & Managed Token API Revenue (Modes 1-3)", reg=reg
    )
    r += 1
    g1_chips_per_mw = f"({s['racks_per_mw']}*{s['chips_per_rack']}*(1-{a['rma_spare_buffer']}))"
    g2_chips_per_mw = f"({s['racks_per_mw_g2']}*{s['chips_per_rack_g2']}*(1-{a['rma_spare_buffer']}))"

    def rental_revenue_f(cl: str, stream: int) -> str:
        """Apply the shared rental expressions to the current quarter."""
        terms = _rental_revenue_terms(
            a,
            s,
            *(f"{q_cap}!{cl}{c[key]}" for key in ("g1_in_mw", "g1_post_mw", "g2_in_mw", "g2_post_mw", "spot_util")),
        )
        return f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,{terms[stream]})"

    rv["comm_rev"] = write_ts_row(
        ws,
        r,
        "Committed Take-or-Pay Compute Revenue",
        "$M",
        "Contracted Gen-1 & Gen-2 chips x 2,190h x Eff Committed Rate",
        lambda q, cl, pl: rental_revenue_f(cl, 0),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="comm_rev",
    )
    r += 1
    rv["spot_rev"] = write_ts_row(
        ws,
        r,
        "On-Demand / Spot & Secondary-Life Compute Revenue",
        "$M",
        "Spot pool + post-contract secondary fleet revenue",
        lambda q, cl, pl: rental_revenue_f(cl, 1),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="spot_rev",
    )
    r += 1
    rv["token_rev"] = write_ts_row(
        ws,
        r,
        "Managed Token Factory API Revenue (Mode 3)",
        "$M",
        "Bn Tokens Produced x 1,000 x Blended $/1M Tokens",
        lambda q, cl, pl: (
            f"=IF({a['is_token_mode']}=0,0,{q_cap}!{cl}{c['tokens_bn']}*1000*{a['blended_tok_price']}/1000000)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="token_rev",
    )
    r += 1
    rv["tot_rev"] = write_ts_row(
        ws,
        r,
        "Total Consolidated GAAP Revenue",
        "$M",
        "Sum of active revenue streams across Layers 1-3",
        lambda q, cl, pl: (
            f"=SUM({cl}{rv['propco_rent']}:{cl}{rv['propco_xconn']})+SUM({cl}{rv['comm_rev']}:{cl}{rv['token_rev']})"
        ),
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="rev",
        key="tot_rev",
    )
    r += 1
    # Ex-pass-through revenue row driving % Rev OpEx & Maint CapEx (EC-10)
    rv["ex_pwr_rev"] = write_ts_row(
        ws,
        r,
        "Revenue Excl. Metered Utility Pass-Through",
        "$M",
        "Total GAAP Revenue - PropCo Utility Pass-Through",
        lambda q, cl, pl: f"={cl}{rv['tot_rev']}-{cl}{rv['propco_pwr_pass']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="rev",
        key="ex_pwr_rev",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(
        ws, r, "3. Remaining Performance Obligations (RPO Backlog) & Customer Prepayment Waterfall", reg=reg
    )
    r += 1
    ct_q = a["contract_term_qtrs"]

    # Bookings & upfront prepayments occur 1 qtr ahead of RFS, PLUS Q1 captures immediate RFS=1 tranches (EC-02)
    def bookings_f(q1: int, _cl: str, _pl: str | None) -> str:
        if q1 >= 40:
            return "=0"
        if q1 == 1:
            g1_src = f"({q_capex}!O{x['it_g1_add']}+{q_capex}!P{x['it_g1_add']})"
            g2_src = f"({q_capex}!O{x['it_g2_add']}+{q_capex}!P{x['it_g2_add']})"
        else:
            nxt_col = q_col(q1 + 1)
            g1_src = f"{q_capex}!{nxt_col}{x['it_g1_add']}"
            g2_src = f"{q_capex}!{nxt_col}{x['it_g2_add']}"
        mw_g1_src = f"({g1_src}/MAX(0.001,{s['it_capex_per_mw']}))"
        mw_g2_src = f"({g2_src}/MAX(0.001,{s['it_capex_per_mw_g2']}))"
        q_rev1 = f"({mw_g1_src}*{g1_chips_per_mw}*{a['committed_share']}*2190*{a['eff_g1_commit_rate_hr']}/1000000)"
        q_rev2 = f"({mw_g2_src}*{g2_chips_per_mw}*{a['committed_share']}*2190*{a['eff_g2_commit_rate_hr']}/1000000)"
        return f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,({q_rev1}+{q_rev2})*{ct_q})"

    for pkey in ("rpo_beg", "rpo_book", "rpo_rec", "rpo_end", "rpo_curr_24m"):
        rv[pkey] = r
        if reg is not None:
            reg.register_ts_row("rev", pkey, SH_REV, r)
        r += 1

    write_ts_row(
        ws,
        rv["rpo_beg"],
        "Beginning Unsatisfied RPO Backlog",
        "$M",
        "Prior quarter ending RPO",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{rv['rpo_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="rev",
        key="rpo_beg",
    )
    write_ts_row(
        ws,
        rv["rpo_book"],
        "New Committed Contract Bookings (TCV)",
        "$M",
        "Signed 1 qtr ahead of cluster RFS (or Q1 if RFS=1)",
        bookings_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="rpo_book",
    )
    write_ts_row(
        ws,
        rv["rpo_rec"],
        "Less: Committed Revenue Recognized",
        "$M",
        "Ratable recognition over contract term",
        lambda q, cl, pl: f"=-{cl}{rv['comm_rev']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="rpo_rec",
    )
    write_ts_row(
        ws,
        rv["rpo_end"],
        "Ending Unsatisfied RPO Backlog",
        "$M",
        "Contracted remaining performance obligations",
        lambda q, cl, pl: f"=MAX(0,{cl}{rv['rpo_beg']}+{cl}{rv['rpo_book']}+{cl}{rv['rpo_rec']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="rev",
        key="rpo_end",
    )
    write_ts_row(
        ws,
        rv["rpo_curr_24m"],
        "  of which: Current RPO (Next 24 Months)",
        "$M",
        "Committed revenue scheduled in next 8 quarters",
        lambda q, cl, pl: (
            "=0"
            if q == 40
            else f"=MIN({cl}{rv['rpo_end']},SUM({q_col(q + 1)}{rv['comm_rev']}:{q_col(min(40, q + 8))}{rv['comm_rev']}))"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="rev",
        key="rpo_curr_24m",
    )
    set_row_height(ws, r, 8.0)
    r += 1

    # Immediate Q1 RFS + Full 40-quarter lookback in Customer Prepayments (EC-02 & EC-03)
    def prepay_in_f(q1: int, _cl: str, _pl: str | None) -> str:
        if q1 >= 40:
            return "=0"
        if q1 == 1:
            it_src = f"({q_capex}!O{x['tot_it_add']}+{q_capex}!P{x['tot_it_add']})"
        else:
            it_src = f"{q_capex}!{q_col(q1 + 1)}{x['tot_it_add']}"
        return f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,{it_src}*{a['committed_share']}*{a['customer_prepay_pct']})"

    # Bound each generation separately. A surplus on one contract cannot offset another.
    rental_off = f"OR({a['has_opco']}=0,{a['is_token_mode']}=1)"
    amort, excess = [], []
    for gen, chips, cost in (
        ("g1", g1_chips_per_mw, s["it_capex_per_mw"]),
        ("g2", g2_chips_per_mw, s["it_capex_per_mw_g2"]),
    ):
        rate = a[f"eff_{gen}_commit_rate_hr"]
        quarterly = f"({chips}*{rate}*{PHYSICS.hours_per_quarter:g}/1000000)"
        upfront = f"({cost}*{a['customer_prepay_pct']})"
        amort.append((c[f"{gen}_in_mw"], f"MIN({quarterly},{upfront}/MAX(1,{ct_q}))"))
        booked_mw = f"({q_capex}!D{x[f'it_{gen}_add']}/MAX(0.001,{cost}))"
        excess.append(f"{booked_mw}*MAX(0,{upfront}-{quarterly}*{ct_q})")

    def prepay_amort_f(_q1: int, cl: str, _pl: str | None) -> str:
        """Apply only a covered contract quarter's earned consideration."""
        total = "+".join(f"{q_cap}!{cl}{row}*{amount}" for row, amount in amort)
        return f"=IF({rental_off},0,({total})*{a['committed_share']})"

    for pkey in ("def_beg", "prepay_in", "prepay_amort", "def_end", "cash_billed_rev"):
        rv[pkey] = r
        if reg is not None:
            reg.register_ts_row("rev", pkey, SH_REV, r)
        r += 1

    write_ts_row(
        ws,
        rv["def_beg"],
        "Beginning Deferred Revenue (Customer Prepayments)",
        "$M",
        "Prior quarter ending deferred revenue",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{rv['def_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="rev",
        key="def_beg",
    )
    write_ts_row(
        ws,
        rv["prepay_in"],
        "Plus: Upfront Customer Prepayment Cash Inflows",
        "$M",
        "% of committed IT CapEx collected pre-RFS (or Q1 if RFS=1)",
        prepay_in_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="prepay_in",
    )
    write_ts_row(
        ws,
        rv["prepay_amort"],
        "Less: Deferred Revenue Amortized to GAAP Revenue",
        "$M",
        "Exact 40-qtr cohort amortization over contract window",
        prepay_amort_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="prepay_amort",
    )
    write_ts_row(
        ws,
        rv["def_end"],
        "Ending Deferred Revenue Liability (Curr + Non-Curr)",
        "$M",
        "Flows to Balance Sheet Liabilities (0 post-contract)",
        lambda q, cl, pl: f"=MAX(0,{cl}{rv['def_beg']}+{cl}{rv['prepay_in']}-{cl}{rv['prepay_amort']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="rev",
        key="def_end",
    )
    write_ts_row(
        ws,
        rv["cash_billed_rev"],
        "Net Cash-Billed Revenue (Excl. Prepay Amortization)",
        "$M",
        "Drives Accounts Receivable (DSO)",
        lambda q, cl, pl: f"=MAX(0,{cl}{rv['tot_rev']}-{cl}{rv['prepay_amort']})",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="rev",
        key="cash_billed_rev",
    )

    rv["advance_excess_m"] = f"D{r}"
    write_cell(ws, r, 1, "Advances above contract value", bold=True, border=BORDER_GRID)
    write_cell(ws, r, 2, "$M", border=BORDER_GRID)
    write_cell(ws, r, 3, "Retained as a liability at exit", border=BORDER_GRID)
    write_cell(
        ws,
        r,
        4,
        f"=IF({rental_off},0,({'+'.join(excess)})*{a['committed_share']})",
        num_fmt=FMT_CURR_M,
        border=BORDER_GRID,
    )
    set_row_height(ws, r, HT_DATA_ROW)
    if reg is not None:
        reg.register_cell("rev", "advance_excess_m", SH_REV, "D", r, editable=False)

    # Finalize OpEx rows in OpEx & Leases using ex_pwr_rev for NNN neutrality (EC-10)
    ws_op = wb[SH_OPEX]
    write_ts_row(
        ws_op,
        o["sre_staff"],
        "Cloud Platform SRE & Infrastructure Staff",
        "$M",
        "% of Ex-Power Revenue (in Tech & Infrastructure)",
        lambda q, cl, pl: f"=IF({a['has_opco']}=0,0,{q_rev}!{cl}{rv['ex_pwr_rev']}*{a['sre_infra_pct_rev']})",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="sre_staff",
    )
    write_ts_row(
        ws_op,
        o["rd_exp"],
        "Research & Software Development (R&D)",
        "$M",
        "Fixed base + % of Ex-Power Revenue ($0 in Pure PropCo)",
        lambda q, cl, pl: (
            f"=IF({a['has_opco']}=0,0,{a['rd_base_qtr_m']}+{q_rev}!{cl}{rv['ex_pwr_rev']}*{a['rd_pct_rev']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="rd_exp",
    )
    p = ref.get("prentp")
    has_pr = isinstance(p, dict) and SH_PRENTP in wb.sheetnames
    q_pr = qsheet(SH_PRENTP)
    write_ts_row(
        ws_op,
        o["sga_exp"],
        "Sales, General & Administrative (SG&A)",
        "$M",
        "Fixed base + % of Ex-Power Revenue",
        lambda q, cl, pl: f"={a['sga_base_qtr_m']}+{q_rev}!{cl}{rv['ex_pwr_rev']}*{a['sga_pct_rev']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="sga_exp",
    )
    write_ts_row(
        ws_op,
        o["prentp_lc_exp"],
        "Pre-NTP Site Pursuit & Standby L/C Commitment Fees",
        "$M",
        "Expensed Q1 pursuit + Utility/Lease Standby L/C fees",
        lambda q, cl, pl: f"={q_pr}!{cl}{p['prentp_exp']}+{q_pr}!{cl}{p['lc_fee']}" if has_pr else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="opex",
        key="prentp_lc_exp",
    )
    write_ts_row(
        ws_op,
        o["tot_cash_opex"],
        "Total Cash Operating Expenses (Below Gross Profit)",
        "$M",
        "SRE + R&D + SG&A + Pre-NTP/L/C",
        lambda q, cl, pl: f"=SUM({cl}{o['sre_staff']}:{cl}{o['prentp_lc_exp']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="opex",
        key="tot_cash_opex",
    )
    write_ts_row(
        ws_op,
        o["tot_cash_costs"],
        "Total Consolidated Operating Costs (excl. D&A)",
        "$M",
        "Direct COGS + Cash OpEx (Drives AP)",
        lambda q, cl, pl: f"={cl}{o['direct_cash_cogs']}+{cl}{o['tot_cash_opex']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="opex",
        key="tot_cash_costs",
    )


def build_debt_preferred_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_DEBT)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "External Lender & Capital Markets Schedule: Project Debt, GPU DDTL & Preferred",
        "Facility loan, construction interest, GPU financing, preferred equity and covenants",
        reg=reg,
    )
    d: dict[str, int] = {}
    ref["debt"] = d
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    qi = f"${reg.q_header_row(SH_DEBT)}" if reg is not None else "$5"
    q_cap = qsheet(SH_CAP)
    q_capex = qsheet(SH_CAPEX)

    r = 6
    add_section_row(ws, r, "1. PropCo Construction-to-Permanent Facility Loan (4-Way Sized Senior Tranche)", reg=reg)
    r += 1

    eff_pref_expr = f"IF(AND({a['has_propco']}=1,{a['enable_pref_equity']}=1),{a['pref_share_of_fac']},0)"
    prop_q_rate = f"(({a['base_sofr']}+({a['propco_spread_bps']}+{a['scen_spread_bps']})/10000)/4)"
    last_active_rfs = a["last_active_rfs_q"]

    for pkey in ("prop_beg", "cap_idc", "prop_draw", "prop_repay", "prop_end", "prop_cash_int"):
        d[pkey] = r
        if reg is not None:
            reg.register_ts_row("debt", pkey, SH_DEBT, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    # Exact un-energized MW fraction for IDC capitalization (EC-07)
    def in_build_f(cl: str) -> str:
        return f"MAX(0,1-{q_cap}!{cl}{c['active_it_mw']}/MAX(0.001,{a['total_campus_mw']}))"

    write_ts_row(
        ws,
        d["prop_beg"],
        "Beginning PropCo Facility Debt",
        "$M",
        "Prior quarter ending balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{d['prop_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="debt",
        key="prop_beg",
    )
    write_ts_row(
        ws,
        d["cap_idc"],
        "Capitalized Interest During Construction (IDC)",
        "$M",
        "Beg Debt x Rate x Un-Energized Campus MW Share",
        lambda q, cl, pl: f"={cl}{d['prop_beg']}*{prop_q_rate}*{in_build_f(cl)}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="cap_idc",
    )
    # Uses 4-way constrained eff_propco_ltc from Chip & Cooling Specs (EC-05)
    write_ts_row(
        ws,
        d["prop_draw"],
        "Plus: PropCo Facility Debt Draws",
        "$M",
        "4-Way Sized LTC % x (Base Facility Spend + IDC)",
        lambda q, cl, pl: f"=({q_capex}!{cl}{x['raw_fac_spend']}+{cl}{d['cap_idc']})*{s['eff_propco_ltc']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="prop_draw",
    )
    write_ts_row(
        ws,
        d["prop_repay"],
        "Less: Scheduled Term Loan Principal Amortization",
        "$M",
        "Amortizes after the last active phase is ready for service",
        lambda q, cl, pl: (
            f"=IF(AND({cl}{qi}>{last_active_rfs},{cl}{d['prop_beg']}>0),MIN({cl}{d['prop_beg']},{cl}{d['prop_beg']}/MAX(1,{a['propco_amort_qtrs']}-({cl}{qi}-{last_active_rfs}-1))),0)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="prop_repay",
    )
    write_ts_row(
        ws,
        d["prop_end"],
        "Ending PropCo Facility Debt",
        "$M",
        "Flows to Balance Sheet Senior Debt",
        lambda q, cl, pl: f"={cl}{d['prop_beg']}+{cl}{d['prop_draw']}-{cl}{d['prop_repay']}",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="debt",
        key="prop_end",
    )
    write_ts_row(
        ws,
        d["prop_cash_int"],
        "PropCo Cash Interest Expense",
        "$M",
        "Energized campus share expensed on Income Statement",
        lambda q, cl, pl: f"={cl}{d['prop_beg']}*{prop_q_rate}*(1-{in_build_f(cl)})",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="prop_cash_int",
    )

    add_section_row(ws, r, "2. GPU-Backed Delayed Draw Term Loan (DDTL / SPV Compute Tranche)", reg=reg)
    r += 1
    ddtl_q_rate = f"(({a['base_sofr']}+({a['ddtl_spread_bps']}+{a['scen_spread_bps']})/10000)/4)"
    ddtl_am_q = s["eff_ddtl_amort_q"]
    draw_note = (
        f'=IF({a["is_token_mode"]}=1,"Hardware financing against IT additions",'
        f"IF(AND({a['has_opco']}=1,{ddtl_am_q}=0,{a['ddtl_advance_rate']}>0),"
        '"No GPU loan for 1Q term","Advance rate x unprepaid hardware additions"))'
    )

    for pkey in ("ddtl_beg", "ddtl_draw", "ddtl_repay", "ddtl_end", "ddtl_cash_int"):
        d[pkey] = r
        if reg is not None:
            reg.register_ts_row("debt", pkey, SH_DEBT, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    write_ts_row(
        ws,
        d["ddtl_beg"],
        "Beginning GPU DDTL SPV Debt",
        "$M",
        "Prior quarter ending balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{d['ddtl_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="debt",
        key="ddtl_beg",
    )
    write_ts_row(
        ws,
        d["ddtl_draw"],
        "Plus: DDTL Draws Against Net Unprepaid IT CapEx",
        "$M",
        draw_note,
        lambda q, cl, pl: (
            f"=IF({ddtl_am_q}=0,0,{q_capex}!{cl}{x['tot_it_add']}*(1-IF({a['is_token_mode']}=1,0,{a['committed_share']}*{a['customer_prepay_pct']}))*{a['ddtl_advance_rate']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="ddtl_draw",
    )

    # Full 40-quarter lookback for DDTL repayment (EC-03)
    def ddtl_rep_f(q1: int, cl: str, _pl: str | None) -> str:
        if q1 == 1:
            return "=0"
        terms = [f"IF({q1 - past_q}<={ddtl_am_q},{q_col(past_q)}{d['ddtl_draw']},0)" for past_q in range(1, q1)]
        return f"=IF({ddtl_am_q}=0,0,MIN({cl}{d['ddtl_beg']},({'+'.join(terms)})/{ddtl_am_q}))"

    write_ts_row(
        ws,
        d["ddtl_repay"],
        "Less: Sculpted DDTL Principal Amortization",
        "$M",
        "First payment in the quarter after the draw",
        ddtl_rep_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="ddtl_repay",
    )
    write_ts_row(
        ws,
        d["ddtl_end"],
        "Ending GPU DDTL SPV Debt",
        "$M",
        "Flows to Balance Sheet SPV Debt",
        lambda q, cl, pl: f"={cl}{d['ddtl_beg']}+{cl}{d['ddtl_draw']}-{cl}{d['ddtl_repay']}",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="debt",
        key="ddtl_end",
    )
    write_ts_row(
        ws,
        d["ddtl_cash_int"],
        "GPU DDTL Cash Interest Expense",
        "$M",
        "SOFR + DDTL Spread on beginning SPV balance",
        lambda q, cl, pl: f"={cl}{d['ddtl_beg']}*{ddtl_q_rate}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="ddtl_cash_int",
    )

    add_section_row(ws, r, "3. PropCo Perpetual Preferred Equity & Capitalized Debt Issuance Costs", reg=reg)
    r += 1
    pref_q_rate = f"({a['pref_pik_div_rate']}/4)"
    for pkey in (
        "pref_beg",
        "pref_draw",
        "pref_pik",
        "pref_cash_div",
        "pref_end",
        "fees_paid",
        "fee_amort",
        "unamort_fees_end",
    ):
        d[pkey] = r
        if reg is not None:
            reg.register_ts_row("debt", pkey, SH_DEBT, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    write_ts_row(
        ws,
        d["pref_beg"],
        "Beginning Perpetual Preferred Balance",
        "$M",
        "Prior quarter accreted balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{d['pref_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="debt",
        key="pref_beg",
    )
    write_ts_row(
        ws,
        d["pref_draw"],
        "Plus: Preferred Equity Funding Draws",
        "$M",
        "Preferred % of Facility Build",
        lambda q, cl, pl: f"=({q_capex}!{cl}{x['raw_fac_spend']}+{cl}{d['cap_idc']})*{eff_pref_expr}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="pref_draw",
    )
    write_ts_row(
        ws,
        d["pref_pik"],
        "Plus: Preferred PIK Accrual (Construction Phase)",
        "$M",
        "Accrues in kind through the last active phase ready-for-service quarter",
        lambda q, cl, pl: f"=IF({cl}{qi}<={last_active_rfs},{cl}{d['pref_beg']}*{pref_q_rate},0)",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="pref_pik",
    )
    write_ts_row(
        ws,
        d["pref_cash_div"],
        "Preferred Cash Dividend Paid (Post-Stabilization)",
        "$M",
        "Cash dividends start after the last active phase is ready for service",
        lambda q, cl, pl: f"=IF({cl}{qi}>{last_active_rfs},{cl}{d['pref_beg']}*{pref_q_rate},0)",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="pref_cash_div",
    )
    write_ts_row(
        ws,
        d["pref_end"],
        "Ending Accreted Preferred Equity Balance",
        "$M",
        "Flows to Balance Sheet Preferred Equity",
        lambda q, cl, pl: f"={cl}{d['pref_beg']}+{cl}{d['pref_draw']}+{cl}{d['pref_pik']}",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="debt",
        key="pref_end",
    )

    write_ts_row(
        ws,
        d["fees_paid"],
        "Debt Arrangement Fees Paid (Cash CFF)",
        "$M",
        "Upfront % on PropCo + DDTL draws",
        lambda q, cl, pl: f"=({cl}{d['prop_draw']}+{cl}{d['ddtl_draw']})*{a['debt_upfront_fee_pct']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="fees_paid",
    )

    # Full 40-quarter lookback for fee amortization (EC-03)
    def fee_am_f(q1: int, cl: str, pl: str | None) -> str:
        fa_q = f"MAX(1,{a['fee_amort_qtrs']})"
        terms = [f"IF({q1 - pq}<{fa_q},{q_col(pq)}{d['fees_paid']},0)" for pq in range(1, q1 + 1)]
        avail = f"{cl}{d['fees_paid']}" if q1 == 1 else f"({pl}{d['unamort_fees_end']}+{cl}{d['fees_paid']})"
        return f"=MIN({avail},({'+'.join(terms)})/{fa_q})"

    write_ts_row(
        ws,
        d["fee_amort"],
        "Non-Cash Debt Issuance Cost Amortization",
        "$M",
        "40-qtr cohort amortization over Fee Period",
        fee_am_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="fee_amort",
    )
    write_ts_row(
        ws,
        d["unamort_fees_end"],
        "Ending Unamortized Debt Issuance Costs Asset",
        "$M",
        "Flows to Balance Sheet Assets",
        lambda q, cl, pl: (
            f"={cl}{d['fees_paid']}-{cl}{d['fee_amort']}"
            if q == 1
            else f"={pl}{d['unamort_fees_end']}+{cl}{d['fees_paid']}-{cl}{d['fee_amort']}"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="debt",
        key="unamort_fees_end",
    )

    add_section_row(ws, r, "4. Consolidated Debt Summary & External Lender Credit / Covenant Ratios", reg=reg)
    r += 1
    d["tot_debt_end"] = write_ts_row(
        ws,
        r,
        "Total Ending Senior + SPV Debt",
        "$M",
        "PropCo Debt + GPU DDTL Debt",
        lambda q, cl, pl: f"={cl}{d['prop_end']}+{cl}{d['ddtl_end']}",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="debt",
        key="tot_debt_end",
    )
    r += 1
    d["tot_cash_int"] = write_ts_row(
        ws,
        r,
        "Total Cash Interest Expense",
        "$M",
        "PropCo Cash Interest + DDTL Cash Interest",
        lambda q, cl, pl: f"={cl}{d['prop_cash_int']}+{cl}{d['ddtl_cash_int']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="debt",
        key="tot_cash_int",
    )
    r += 1
    d["tot_debt_svc"] = write_ts_row(
        ws,
        r,
        "Total Cash Debt Service (P + I)",
        "$M",
        "Cash Interest + Scheduled Principal Repayments",
        lambda q, cl, pl: f"={cl}{d['tot_cash_int']}+{cl}{d['prop_repay']}+{cl}{d['ddtl_repay']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="debt",
        key="tot_debt_svc",
    )
    r += 1

    for pkey in ("cfads", "dscr", "debt_yield", "ltv_ppe", "rpo_ddtl_cov"):
        d[pkey] = r
        if reg is not None:
            reg.register_ts_row("debt", pkey, SH_DEBT, r)
        r += 1


def build_three_statements_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_FIN)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Integrated Three Financial Statements, Working Capital & REIT FFO/AFFO",
        "GAAP & Burdened Compute P&L, Zero-Circularity Cash Flow Statement, Fully Reconciled Balance Sheet (A = L + E) & AFFO",
        reg=reg,
    )
    f: dict[str, Any] = {}
    ref["fin"] = f
    a = ref["assump"]
    x = ref["capex"]
    rv = ref["rev"]
    o = ref["opex"]
    d = ref["debt"]
    qi = f"${reg.q_header_row(SH_FIN)}" if reg is not None else "$5"
    q_capex = qsheet(SH_CAPEX)
    q_rev = qsheet(SH_REV)
    q_opex = qsheet(SH_OPEX)
    q_debt = qsheet(SH_DEBT)
    landlord_only = a["is_pure_propco"]
    q_fin = qsheet(SH_FIN)

    r = 6
    add_section_row(ws, r, "1. Consolidated Income Statement (GAAP & Economic Margin Reconciliation)", reg=reg)
    r += 1
    f["rev"] = write_ts_row(
        ws,
        r,
        "Total Revenue",
        "$M",
        "From Revenue & RPO",
        lambda q, cl, pl: f"={q_rev}!{cl}{rv['tot_rev']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="rev",
    )
    r += 1
    f["cash_cogs"] = write_ts_row(
        ws,
        r,
        "Direct Data Center Cost of Revenue (excl. D&A)",
        "$M",
        "Power, water, ASC 842 colo lease, site staff, RMA, prop tax",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['direct_cash_cogs']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="cash_cogs",
    )
    r += 1
    f["fac_da"] = write_ts_row(
        ws,
        r,
        "Facility & Power Installation D&A (in GAAP COGS)",
        "$M",
        "GAAP Cost of Revenue convention",
        lambda q, cl, pl: f"={q_capex}!{cl}{x['fac_book_da']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="fac_da",
    )
    r += 1
    f["gaap_gp"] = write_ts_row(
        ws,
        r,
        "GAAP Gross Profit (Excl. Server/GPU D&A)",
        "$M",
        "Revenue - Direct COGS - Facility D&A",
        lambda q, cl, pl: f"={cl}{f['rev']}-{cl}{f['cash_cogs']}-{cl}{f['fac_da']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="gaap_gp",
    )
    r += 1
    # Ratio-of-sums annual & 10-Yr GAAP GM% (EC-01)
    f["gaap_gm_pct"] = write_ts_row(
        ws,
        r,
        "  GAAP Gross Margin %",
        "%",
        "Period GAAP Gross Profit / Period Revenue",
        lambda q, cl, pl: f"=IF({cl}{f['rev']}>0.001,{cl}{f['gaap_gp']}/{cl}{f['rev']},0)",
        FMT_PCT,
        "ratio",
        num_row=f["gaap_gp"],
        den_row=f["rev"],
        min_den=0.001,
        reg=reg,
        ns="fin",
        key="gaap_gm_pct",
    )
    r += 1
    f["it_da"] = write_ts_row(
        ws,
        r,
        "Server, GPU, Switch & Storage Book D&A",
        "$M",
        "4/5/6-yr straight-line hardware D&A",
        lambda q, cl, pl: f"={q_capex}!{cl}{x['it_book_da']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="it_da",
    )
    r += 1
    f["burd_gp"] = write_ts_row(
        ws,
        r,
        f'=IF({landlord_only}=1,"Property Gross Profit (Memo)","True Burdened Compute Gross Profit (Memo)")',
        "$M",
        "GAAP Gross Profit - Server/GPU/Networking D&A",
        lambda q, cl, pl: f"={cl}{f['gaap_gp']}-{cl}{f['it_da']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="burd_gp",
    )
    r += 1
    f["burd_gm_pct"] = write_ts_row(
        ws,
        r,
        f'=IF({landlord_only}=1,"  Property Gross Margin %","  True Burdened Compute Gross Margin %")',
        "%",
        "Period Burdened Gross Profit / Period Revenue",
        lambda q, cl, pl: f"=IF({cl}{f['rev']}>0.001,{cl}{f['burd_gp']}/{cl}{f['rev']},0)",
        FMT_PCT,
        "ratio",
        num_row=f["burd_gp"],
        den_row=f["rev"],
        min_den=0.001,
        reg=reg,
        ns="fin",
        key="burd_gm_pct",
    )
    r += 1
    f["sre_exp"] = write_ts_row(
        ws,
        r,
        "Platform SRE & Cloud Engineering (Tech & Infra)",
        "$M",
        "Non-D&A Tech & Infrastructure opex",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['sre_staff']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="sre_exp",
    )
    r += 1
    f["rd_exp"] = write_ts_row(
        ws,
        r,
        "Research & Development (R&D)",
        "$M",
        "From OpEx & Leases",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['rd_exp']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="rd_exp",
    )
    r += 1
    p = ref.get("prentp")
    has_pr = isinstance(p, dict) and SH_PRENTP in wb.sheetnames
    q_pr = qsheet(SH_PRENTP)
    f["sga_exp"] = r
    r += 1
    f["prentp_lc_exp"] = write_ts_row(
        ws,
        r,
        "Pre-NTP Site Pursuit & Standby L/C Fees",
        "$M",
        "From OpEx & Leases (Pre-NTP & Queue Security)",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['prentp_lc_exp']}" if "prentp_lc_exp" in o else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="prentp_lc_exp",
    )
    r += 1
    f["site_noi"] = write_ts_row(
        ws,
        r,
        "Site Net Operating Income (NOI — Memo)",
        "$M",
        "Revenue - Direct Data Center COGS",
        lambda q, cl, pl: f"={cl}{f['rev']}-{cl}{f['cash_cogs']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="site_noi",
    )
    r += 1
    f["adj_ebitda"] = write_ts_row(
        ws,
        r,
        "Adjusted EBITDA",
        "$M",
        "Site NOI - SRE - R&D - SG&A - Pre-NTP/L/C",
        lambda q, cl, pl: f"={cl}{f['site_noi']}-SUM({cl}{f['sre_exp']}:{cl}{f['prentp_lc_exp']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="adj_ebitda",
    )
    r += 1
    f["ebitda_pct"] = write_ts_row(
        ws,
        r,
        "  Adjusted EBITDA Margin %",
        "%",
        "Period Adjusted EBITDA / Period Revenue",
        lambda q, cl, pl: f"=IF({cl}{f['rev']}>0.001,{cl}{f['adj_ebitda']}/{cl}{f['rev']},0)",
        FMT_PCT,
        "ratio",
        num_row=f["adj_ebitda"],
        den_row=f["rev"],
        min_den=0.001,
        reg=reg,
        ns="fin",
        key="ebitda_pct",
    )
    r += 1
    f["esa_aro_noncash"] = write_ts_row(
        ws,
        r,
        "ESA Connection Rights Amortization & ARO Accretion",
        "$M",
        "Non-cash Pre-NTP intangible amort + ASC 410 accretion",
        lambda q, cl, pl: f"={q_pr}!{cl}{p['esa_amort']}+{q_pr}!{cl}{p['aro_acc']}" if has_pr else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="esa_aro_noncash",
    )
    r += 1
    f["ebit"] = write_ts_row(
        ws,
        r,
        "Operating Income (GAAP EBIT)",
        "$M",
        "Burdened Gross Profit - Cash OpEx - ESA Amort/ARO",
        lambda q, cl, pl: (
            f"={cl}{f['burd_gp']}-SUM({cl}{f['sre_exp']}:{cl}{f['prentp_lc_exp']})-{cl}{f['esa_aro_noncash']}"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="ebit",
    )
    r += 1
    f["cash_int"] = write_ts_row(
        ws,
        r,
        "Cash Interest Expense",
        "$M",
        "PropCo + GPU DDTL cash interest",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['tot_cash_int']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="cash_int",
    )
    r += 1
    f["fee_amort"] = write_ts_row(
        ws,
        r,
        "Amortization of Debt Issuance Costs",
        "$M",
        "From Debt & Preferred",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['fee_amort']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="fee_amort",
    )
    r += 1
    f["ebt"] = write_ts_row(
        ws,
        r,
        "Pre-Tax Income (GAAP EBT)",
        "$M",
        "EBIT - Cash Interest - Fee Amortization",
        lambda q, cl, pl: f"={cl}{f['ebit']}-{cl}{f['cash_int']}-{cl}{f['fee_amort']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="ebt",
    )
    r += 1

    for pkey in ("book_nol_end", "tax_ebt", "tax_nol_end", "cash_tax", "def_tax", "book_tax", "dtl_end"):
        f[pkey] = r
        if reg is not None:
            reg.register_ts_row("fin", pkey, SH_FIN, r)
        r += 1

    write_ts_row(
        ws,
        f["book_nol_end"],
        "  Memo: Ending Book NOL Carryforward",
        "$M",
        "Shields book tax provision until exhausted",
        lambda q, cl, pl: f"=MAX(0,-{cl}{f['ebt']})" if q == 1 else f"=MAX(0,{pl}{f['book_nol_end']}-{cl}{f['ebt']})",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="book_nol_end",
    )
    write_ts_row(
        ws,
        f["tax_ebt"],
        "  Memo: Taxable Income Before NOL Deduction",
        "$M",
        "Adj. EBITDA - Tax D&A - Interest - Fee Amort",
        lambda q, cl, pl: (
            f"={cl}{f['adj_ebitda']}-{q_capex}!{cl}{x['tax_da']}-{cl}{f['cash_int']}-{cl}{f['fee_amort']}"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="tax_ebt",
    )

    def cash_tax_year(quarter: int, column: str) -> tuple[str, str, str]:
        """Return opening loss carryforward, YTD taxable income and its allowed deduction."""
        first_q = quarter - (quarter - 1) % 4
        opening = "0" if first_q == 1 else f"{q_col(first_q - 1)}{f['tax_nol_end']}"
        ytd = f"SUM({q_col(first_q)}{f['tax_ebt']}:{column}{f['tax_ebt']})"
        used = f"MIN({opening},{ACCOUNTING.irc172_nol_offset_cap}*MAX(0,{ytd}))"
        return opening, ytd, used

    def tax_nol_close(quarter: int, column: str, _previous: str | None) -> str:
        """Close the current year's losses and deductions only in its final quarter."""
        opening, ytd, used = cash_tax_year(quarter, column)
        return f"={opening}+MAX(0,-{ytd})-{used}" if quarter % 4 == 0 else f"={opening}"

    def cash_tax_payment(quarter: int, column: str, previous: str | None) -> str:
        """Keep interim installments nonnegative and settle annual overpayments in Q4."""
        _, ytd, used = cash_tax_year(quarter, column)
        installments = "0"
        if (elapsed := (quarter - 1) % 4) and previous is not None:
            installments = f"SUM({q_col(quarter - elapsed)}{f['cash_tax']}:{previous}{f['cash_tax']})"
        balance = f"(MAX(0,{ytd})-{used})*{a['corp_tax_rate']}-{installments}"
        return f"={balance}" if quarter % 4 == 0 else f"=MAX(0,{balance})"

    write_ts_row(
        ws,
        f["tax_nol_end"],
        "  Memo: Ending Cash-Tax NOL Carryforward",
        "$M",
        "Fiscal-year losses and 80% limitation settle at Q4",
        tax_nol_close,
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="tax_nol_end",
    )
    write_ts_row(
        ws,
        f["cash_tax"],
        "  Current Cash Income Taxes Paid",
        "$M",
        "YTD estimates through Q3, signed annual true-up in Q4",
        cash_tax_payment,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="cash_tax",
    )
    write_ts_row(
        ws,
        f["def_tax"],
        "  Deferred Income Tax Expense / (Benefit)",
        "$M",
        "Book-vs-Tax timing difference (floored at -Beg DTL)",
        lambda q, cl, pl: (
            f"=MAX(0,MAX(0,{cl}{f['ebt']})*{a['corp_tax_rate']}-{cl}{f['cash_tax']})"
            if q == 1
            else f"=MAX(-{pl}{f['dtl_end']},MAX(0,{cl}{f['ebt']}-{pl}{f['book_nol_end']})*{a['corp_tax_rate']}-{cl}{f['cash_tax']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="def_tax",
    )
    write_ts_row(
        ws,
        f["book_tax"],
        "Total GAAP Income Tax Provision",
        "$M",
        "Current Cash Tax + Deferred Tax Expense",
        lambda q, cl, pl: f"={cl}{f['cash_tax']}+{cl}{f['def_tax']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="book_tax",
    )
    write_ts_row(
        ws,
        f["dtl_end"],
        "  Memo: Ending Deferred Tax Liability (DTL)",
        "$M",
        "Flows to Balance Sheet Liabilities",
        lambda q, cl, pl: f"={cl}{f['def_tax']}" if q == 1 else f"={pl}{f['dtl_end']}+{cl}{f['def_tax']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="dtl_end",
    )

    f["net_inc"] = write_ts_row(
        ws,
        r,
        "Consolidated GAAP Net Income",
        "$M",
        "Pre-Tax Income - GAAP Tax Provision",
        lambda q, cl, pl: f"={cl}{f['ebt']}-{cl}{f['book_tax']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="fin",
        key="net_inc",
    )
    r += 1
    f["pref_div_tot"] = write_ts_row(
        ws,
        r,
        "Less: Preferred Dividends (PIK + Cash)",
        "$M",
        "From Debt & Preferred",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['pref_pik']}+{q_debt}!{cl}{d['pref_cash_div']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="pref_div_tot",
    )
    r += 1
    f["net_inc_common"] = write_ts_row(
        ws,
        r,
        "Net Income Attributable to Common Equity",
        "$M",
        "Flows to Retained Earnings",
        lambda q, cl, pl: f"={cl}{f['net_inc']}-{cl}{f['pref_div_tot']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="net_inc_common",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "2. Working Capital & Statement of Cash Flows", reg=reg)
    r += 1
    f["ar_end"] = write_ts_row(
        ws,
        r,
        "Ending Accounts Receivable (Net of Prepays)",
        "$M",
        "Cash-Billed Revenue x AR_Days / 91.25",
        lambda q, cl, pl: f"={q_rev}!{cl}{rv['cash_billed_rev']}*{a['ar_days']}/91.25",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="ar_end",
    )
    r += 1
    f["ap_end"] = write_ts_row(
        ws,
        r,
        "Ending Operating Accounts Payable",
        "$M",
        "Total Operating Costs x AP_Days / 91.25",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['tot_cash_costs']}*{a['ap_days']}/91.25",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="ap_end",
    )
    r += 1

    f["cfo_wc"] = write_ts_row(
        ws,
        r,
        "Working Capital & Deferred Revenue Cash Impact",
        "$M",
        "-dAR + dAP + dDeferred_Revenue (Customer Prepays)",
        lambda q, cl, pl: (
            f"=-{cl}{f['ar_end']}+{cl}{f['ap_end']}+{q_rev}!{cl}{rv['def_end']}"
            if q == 1
            else f"=-({cl}{f['ar_end']}-{pl}{f['ar_end']})+({cl}{f['ap_end']}-{pl}{f['ap_end']})+({q_rev}!{cl}{rv['def_end']}-{q_rev}!{pl}{rv['def_end']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="cfo_wc",
    )
    r += 1
    # Includes ASC 842 cfo_lease_adj + ESA/ARO non-cash items so CFO reflects cash rent & BS reconciles identically
    f["cfo"] = write_ts_row(
        ws,
        r,
        "Cash Flow from Operating Activities (CFO)",
        "$M",
        "Net Income + Book D&A + ESA/ARO + Fee Amort + Def Tax + Lease Adj + WC",
        lambda q, cl, pl: (
            f"={cl}{f['net_inc']}+{cl}{f['fac_da']}+{cl}{f['it_da']}+{cl}{f['esa_aro_noncash']}"
            f"+{cl}{f['fee_amort']}+{cl}{f['def_tax']}+{q_opex}!{cl}{o['cfo_lease_adj']}+{cl}{f['cfo_wc']}"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="cfo",
    )
    r += 1
    cfac_key = "cash_fac_capex" if "cash_fac_capex" in x else "tot_fac_capex"
    f["cfi"] = write_ts_row(
        ws,
        r,
        "Cash Flow from Investing Activities (CFI)",
        "$M",
        "-(Cash Facility CapEx + Cash IT CapEx + ESA Rights) + Escrow Release",
        lambda q, cl, pl: (
            f"=-({q_capex}!{cl}{x[cfac_key]}+{q_capex}!{cl}{x['cash_it_capex']}+{q_pr}!{cl}{p['esa_add']})+{q_pr}!{cl}{p['cfi_restr_cash']}"
            if has_pr
            else f"=-({q_capex}!{cl}{x[cfac_key]}+{q_capex}!{cl}{x['cash_it_capex']})"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="cfi",
    )
    r += 1
    f["fcf"] = write_ts_row(
        ws,
        r,
        "Memo: Levered Free Cash Flow (CFO + CFI)",
        "$M",
        "Operating CF less total cash CapEx",
        lambda q, cl, pl: f"={cl}{f['cfo']}+{cl}{f['cfi']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="fcf",
    )
    r += 1

    f["debt_pref_cff"] = write_ts_row(
        ws,
        r,
        "Net Debt & Preferred Financing Cash Flows",
        "$M",
        "PropCo + DDTL net draws - Fees + Pref draws - Pref cash div",
        lambda q, cl, pl: (
            f"={q_debt}!{cl}{d['prop_draw']}-{q_debt}!{cl}{d['prop_repay']}"
            f"+{q_debt}!{cl}{d['ddtl_draw']}-{q_debt}!{cl}{d['ddtl_repay']}"
            f"-{q_debt}!{cl}{d['fees_paid']}+{q_debt}!{cl}{d['pref_draw']}-{q_debt}!{cl}{d['pref_cash_div']}"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="debt_pref_cff",
    )
    r += 1

    for pkey in ("cash_beg", "pre_eq_cash", "eq_issued", "eq_dist", "cff", "net_ch_cash", "cash_end_cfs"):
        f[pkey] = r
        if reg is not None:
            reg.register_ts_row("fin", pkey, SH_FIN, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    write_ts_row(
        ws,
        f["cash_beg"],
        "Beginning Cash & Cash Equivalents",
        "$M",
        "Opening cash balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{f['cash_end_cfs']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="cash_beg",
    )
    write_ts_row(
        ws,
        f["pre_eq_cash"],
        "  Pre-Common-Equity Cash Balance",
        "$M",
        "Beg Cash + CFO + CFI + Net Debt/Pref CFF",
        lambda q, cl, pl: f"={cl}{f['cash_beg']}+{cl}{f['cfo']}+{cl}{f['cfi']}+{cl}{f['debt_pref_cff']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="pre_eq_cash",
    )
    write_ts_row(
        ws,
        f["eq_issued"],
        "Plus: Sponsor Common Equity Contributions",
        "$M",
        "Auto-funds equity share & maintains Min Cash Floor",
        lambda q, cl, pl: f"=MAX(0,{a['min_cash_buffer_m']}-{cl}{f['pre_eq_cash']})",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="eq_issued",
    )
    last_rfs_fin = a["last_active_rfs_q"]
    write_ts_row(
        ws,
        f["eq_dist"],
        "Less: Excess Cash Distributions to Common Equity",
        "$M",
        "Sweeps surplus cash above threshold post-campus RFS ramp",
        lambda q, cl, pl: (
            f"=IF(AND({cl}{qi}>{last_rfs_fin}+2,{cl}{f['pre_eq_cash']}>{a['cash_sweep_threshold_m']}),({cl}{f['pre_eq_cash']}-{a['cash_sweep_threshold_m']})*{a['common_dist_sweep_pct']},0)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="eq_dist",
    )
    write_ts_row(
        ws,
        f["cff"],
        "Cash Flow from Financing Activities (CFF)",
        "$M",
        "Net Debt/Pref CFF + Common Issued - Common Distributions",
        lambda q, cl, pl: f"={cl}{f['debt_pref_cff']}+{cl}{f['eq_issued']}-{cl}{f['eq_dist']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="cff",
    )
    write_ts_row(
        ws,
        f["net_ch_cash"],
        "Net Change in Cash",
        "$M",
        "CFO + CFI + CFF",
        lambda q, cl, pl: f"={cl}{f['cfo']}+{cl}{f['cfi']}+{cl}{f['cff']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="net_ch_cash",
    )
    write_ts_row(
        ws,
        f["cash_end_cfs"],
        "Ending Cash & Equivalents (CFS)",
        "$M",
        "Beg Cash + Net Change in Cash",
        lambda q, cl, pl: f"={cl}{f['cash_beg']}+{cl}{f['net_ch_cash']}",
        FMT_CURR_M,
        "end",
        is_total=True,
        reg=reg,
        ns="fin",
        key="cash_end_cfs",
    )

    # Section 3: Balance Sheet
    add_section_row(ws, r, "3. Consolidated Balance Sheet (Assets = Liabilities + Equity)", reg=reg)
    r += 1
    f["bs_cash"] = write_ts_row(
        ws,
        r,
        "Cash & Cash Equivalents",
        "$M",
        "From Cash Flow Statement",
        lambda q, cl, pl: f"={cl}{f['cash_end_cfs']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_cash",
    )
    r += 1
    f["bs_restr_cash"] = write_ts_row(
        ws,
        r,
        "Restricted Cash — Utility & Queue Escrows",
        "$M",
        "From Pre-NTP & Queue Security",
        lambda q, cl, pl: f"={q_pr}!{cl}{p['restr_cash_end']}" if has_pr else "=0",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_restr_cash",
    )
    r += 1
    f["bs_ar"] = write_ts_row(
        ws,
        r,
        "Accounts Receivable",
        "$M",
        "Billed AR",
        lambda q, cl, pl: f"={cl}{f['ar_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_ar",
    )
    r += 1
    f["bs_vdep"] = write_ts_row(
        ws,
        r,
        "Equipment Vendor Prepayments & Deposits",
        "$M",
        "From CapEx & D&A",
        lambda q, cl, pl: f"={q_capex}!{cl}{x['vend_dep_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_vdep",
    )
    r += 1
    f["bs_mpt_dep"] = write_ts_row(
        ws,
        r,
        "HV Transformer & Switchgear Slot Deposits",
        "$M",
        "From Pre-NTP & Queue Security",
        lambda q, cl, pl: f"={q_pr}!{cl}{p['mpt_end']}" if has_pr else "=0",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_mpt_dep",
    )
    r += 1
    f["bs_fac_ppe"] = write_ts_row(
        ws,
        r,
        "Net Facility PP&E (incl. CIP, IDC & ARO)",
        "$M",
        "From CapEx & D&A",
        lambda q, cl, pl: f"={q_capex}!{cl}{x['fac_ppe_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_fac_ppe",
    )
    r += 1
    f["bs_it_ppe"] = write_ts_row(
        ws,
        r,
        "Net IT / GPU Hardware PP&E",
        "$M",
        "From CapEx & D&A",
        lambda q, cl, pl: f"={q_capex}!{cl}{x['it_ppe_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_it_ppe",
    )
    r += 1
    f["bs_esa_intang"] = write_ts_row(
        ws,
        r,
        "Net ESA & Connection Development Rights Intangible",
        "$M",
        "From Pre-NTP & Queue Security (ASC 805-50)",
        lambda q, cl, pl: f"={q_pr}!{cl}{p['esa_end']}" if has_pr else "=0",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_esa_intang",
    )
    r += 1
    f["bs_rou"] = write_ts_row(
        ws,
        r,
        "Operating Lease Right-of-Use (ROU) Asset",
        "$M",
        "From OpEx & Leases (ASC 842)",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['rou_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_rou",
    )
    r += 1
    f["bs_fees"] = write_ts_row(
        ws,
        r,
        "Unamortized Debt Issuance Costs",
        "$M",
        "From Debt & Preferred",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['unamort_fees_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_fees",
    )
    r += 1
    f["tot_assets"] = write_ts_row(
        ws,
        r,
        "Total Assets",
        "$M",
        "Sum of Assets",
        lambda q, cl, pl: f"=SUM({cl}{f['bs_cash']}:{cl}{f['bs_fees']})",
        FMT_CURR_M,
        "end",
        is_total=True,
        reg=reg,
        ns="fin",
        key="tot_assets",
    )
    r += 1

    f["bs_ap"] = write_ts_row(
        ws,
        r,
        "Operating Accounts Payable",
        "$M",
        "OpEx/COGS AP",
        lambda q, cl, pl: f"={cl}{f['ap_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_ap",
    )
    r += 1
    f["bs_capex_ap"] = write_ts_row(
        ws,
        r,
        "Unpaid CapEx Accounts Payable",
        "$M",
        "From CapEx & D&A",
        lambda q, cl, pl: f"={q_capex}!{cl}{x['capex_ap_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_capex_ap",
    )
    r += 1
    f["bs_def_rev"] = write_ts_row(
        ws,
        r,
        "Deferred Revenue (Customer Prepayments)",
        "$M",
        "From Revenue & RPO",
        lambda q, cl, pl: f"={q_rev}!{cl}{rv['def_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_def_rev",
    )
    r += 1
    f["bs_lease_l"] = write_ts_row(
        ws,
        r,
        "Operating Lease Liability (ASC 842)",
        "$M",
        "From OpEx & Leases",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['lease_liab_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_lease_l",
    )
    r += 1
    f["bs_prop_d"] = write_ts_row(
        ws,
        r,
        "PropCo Senior Facility Debt",
        "$M",
        "From Debt & Preferred",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['prop_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_prop_d",
    )
    r += 1
    f["bs_ddtl_d"] = write_ts_row(
        ws,
        r,
        "GPU DDTL SPV Debt",
        "$M",
        "From Debt & Preferred",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['ddtl_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_ddtl_d",
    )
    r += 1
    f["bs_aro_liab"] = write_ts_row(
        ws,
        r,
        "Environmental Remediation ARO Liability (ASC 410)",
        "$M",
        "From Pre-NTP & Queue Security",
        lambda q, cl, pl: f"={q_pr}!{cl}{p['aro_liab_end']}" if has_pr else "=0",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_aro_liab",
    )
    r += 1
    f["bs_dtl"] = write_ts_row(
        ws,
        r,
        "Deferred Tax Liability",
        "$M",
        "Book-vs-Tax DTL",
        lambda q, cl, pl: f"={cl}{f['dtl_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_dtl",
    )
    r += 1
    f["tot_liab"] = write_ts_row(
        ws,
        r,
        "Total Liabilities",
        "$M",
        "Sum of Liabilities",
        lambda q, cl, pl: f"=SUM({cl}{f['bs_ap']}:{cl}{f['bs_dtl']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="tot_liab",
    )
    r += 1

    f["bs_pref"] = write_ts_row(
        ws,
        r,
        "Perpetual Preferred Equity",
        "$M",
        "Accreted preferred balance",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['pref_end']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_pref",
    )
    r += 1
    f["bs_pic"] = r
    write_ts_row(
        ws,
        r,
        "Common Paid-In Capital (Sponsor Equity)",
        "$M",
        "Cumulative common contributions",
        lambda q, cl, pl: f"={cl}{f['eq_issued']}" if q == 1 else f"={pl}{f['bs_pic']}+{cl}{f['eq_issued']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_pic",
    )
    r += 1
    f["bs_re"] = r
    write_ts_row(
        ws,
        r,
        "Retained Earnings / (Accumulated Deficit)",
        "$M",
        "Beg RE + Net Income to Common - Common Dist",
        lambda q, cl, pl: (
            f"={cl}{f['net_inc_common']}-{cl}{f['eq_dist']}"
            if q == 1
            else f"={pl}{f['bs_re']}+{cl}{f['net_inc_common']}-{cl}{f['eq_dist']}"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key="bs_re",
    )
    r += 1
    f["tot_eq"] = write_ts_row(
        ws,
        r,
        "Total Stockholders' Equity",
        "$M",
        "Preferred + Common Paid-In + Retained Earnings",
        lambda q, cl, pl: f"=SUM({cl}{f['bs_pref']}:{cl}{f['bs_re']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="tot_eq",
    )
    r += 1
    f["tot_l_eq"] = write_ts_row(
        ws,
        r,
        "Total Liabilities & Equity",
        "$M",
        "Total Liabilities + Total Equity",
        lambda q, cl, pl: f"={cl}{f['tot_liab']}+{cl}{f['tot_eq']}",
        FMT_CURR_M,
        "end",
        is_total=True,
        reg=reg,
        ns="fin",
        key="tot_l_eq",
    )
    r += 1
    f["bs_check"] = write_ts_row(
        ws,
        r,
        "Balance Sheet Check (Assets - L&E)",
        "$M",
        "Must equal $0.0M in every period",
        lambda q, cl, pl: f"={cl}{f['tot_assets']}-{cl}{f['tot_l_eq']}",
        FMT_DEC_2,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="bs_check",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "4. REIT / PropCo Supplemental Cash Flow Metrics (FFO & AFFO)", reg=reg)
    r += 1
    f["ffo"] = write_ts_row(
        ws,
        r,
        "Funds From Operations (FFO)",
        "$M",
        "GAAP Net Income + Facility D&A + ESA Amort + ARO Accretion",
        lambda q, cl, pl: (
            f"={cl}{f['net_inc']}+{cl}{f['fac_da']}+{q_pr}!{cl}{p['esa_amort']}+{q_pr}!{cl}{p['aro_acc']}"
            if has_pr
            else f"={cl}{f['net_inc']}+{cl}{f['fac_da']}"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="ffo",
    )
    r += 1
    f["affo"] = write_ts_row(
        ws,
        r,
        "Adjusted Funds From Operations (AFFO)",
        "$M",
        "FFO - Recurring Maintenance CapEx",
        lambda q, cl, pl: f"={cl}{f['ffo']}-{q_capex}!{cl}{x['maint_capex']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="fin",
        key="affo",
    )

    # Standalone campuses have no management fee. Each JV pays its fee in cash this quarter.
    fee_input = r + 2
    f["jv_fee_pct"] = f"D{fee_input}"
    write_cell(ws, fee_input, 1, "JV management fee rate", border=BORDER_GRID)
    write_cell(ws, fee_input, 3, "Portfolio JVs only", border=BORDER_GRID)
    write_cell(ws, fee_input, 4, "=0", num_fmt=FMT_PCT, border=BORDER_GRID)
    if reg is not None:
        reg.register_cell("fin", "jv_fee_pct", SH_FIN, "D", fee_input, editable=False)
    f["jv_fee_m"] = write_ts_row(
        ws,
        fee_input + 1,
        "JV management fee paid",
        "$M",
        "Included in SG&A",
        lambda q, cl, pl: f"={cl}{f['rev']}*{f['jv_fee_pct']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="jv_fee_m",
    )
    write_ts_row(
        ws,
        f["sga_exp"],
        "Sales, General & Administrative (SG&A)",
        "$M",
        "OpEx plus JV fees paid",
        lambda q, cl, pl: f"={q_opex}!{cl}{o['sga_exp']}+{cl}{f['jv_fee_m']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="fin",
        key="sga_exp",
    )

    # Finalize Lender Covenant rows on Debt & Preferred (DSCR uses agg="ratio", EC-01)
    ws_d = wb[SH_DEBT]
    write_ts_row(
        ws_d,
        d["cfads"],
        "Cash Flow Available for Debt Service (CFADS)",
        "$M",
        "Adj. EBITDA - Cash Taxes - Maintenance CapEx",
        lambda q, cl, pl: (
            f"={q_fin}!{cl}{f['adj_ebitda']}-{q_fin}!{cl}{f['cash_tax']}-{q_capex}!{cl}{x['maint_capex']}"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="debt",
        key="cfads",
    )
    write_ts_row(
        ws_d,
        d["dscr"],
        "Consolidated Debt Service Coverage Ratio (DSCR)",
        "x",
        "Period CFADS / Period Cash Debt Service",
        lambda q, cl, pl: f"=IF({cl}{d['tot_debt_svc']}>0.05,{cl}{d['cfads']}/{cl}{d['tot_debt_svc']},0)",
        FMT_MULT,
        "ratio",
        num_row=d["cfads"],
        den_row=d["tot_debt_svc"],
        min_den=0.05,
        reg=reg,
        ns="debt",
        key="dscr",
    )
    write_ts_row(
        ws_d,
        d["debt_yield"],
        "Annualized Debt Yield (EBITDA / Total Debt)",
        "%",
        "4 x Quarterly Adj. EBITDA / Ending Total Debt",
        lambda q, cl, pl: (
            f"=IF({cl}{d['tot_debt_end']}>0.1,({q_fin}!{cl}{f['adj_ebitda']}*4)/{cl}{d['tot_debt_end']},0)"
        ),
        FMT_PCT,
        "end",
        reg=reg,
        ns="debt",
        key="debt_yield",
    )
    write_ts_row(
        ws_d,
        d["ltv_ppe"],
        "Total Debt to Net Property & Equipment (LTC/LTV)",
        "%",
        "Ending Total Debt / Ending Net PP&E",
        lambda q, cl, pl: (
            f"=IF({q_capex}!{cl}{x['tot_ppe_end']}>0.1,{cl}{d['tot_debt_end']}/{q_capex}!{cl}{x['tot_ppe_end']},0)"
        ),
        FMT_PCT,
        "end",
        reg=reg,
        ns="debt",
        key="ltv_ppe",
    )
    write_ts_row(
        ws_d,
        d["rpo_ddtl_cov"],
        "Unsatisfied RPO to GPU DDTL Debt Coverage",
        "x",
        "Ending RPO Backlog / Ending DDTL Debt",
        lambda q, cl, pl: f"=IF({cl}{d['ddtl_end']}>0.1,{q_rev}!{cl}{rv['rpo_end']}/{cl}{d['ddtl_end']},0)",
        FMT_MULT,
        "end",
        reg=reg,
        ns="debt",
        key="rpo_ddtl_cov",
    )


def _write_irr_solver(ws: Worksheet, start: int, cash_row: int) -> tuple[str, str]:
    """Build bounded periodic IRR verification using only portable scalar formulas."""
    size = 40
    cash = [f"{q_col(i + 1)}{cash_row}" for i in range(size)]
    abs_row = start + 1
    magnitudes = [f"{q_col(i + 1)}{abs_row}" for i in range(size)]
    flows = f"{cash[0]}:{cash[-1]}"
    abs_flows = f"{magnitudes[0]}:{magnitudes[-1]}"
    meta = start + 6
    raw, at_zero, positive, negative, root_count, reverse, seed, retry, checked, fallback, bracket, resolved, status = (
        f"${col}${meta}" for col in "BCDEFGHIJKLMN"
    )

    global_tolerance = f"$P${meta}"
    ws[global_tolerance] = f"=MAX({abs_flows})*{COEFFICIENT_TOL}*(1+{COEFFICIENT_TOL})"

    fast_left, fast_try, fast_cut, fast_unique = (f"${col}${meta}" for col in "RSTU")
    ws[fast_left] = f"=IF({raw}>1,NPV(1/{MIN_PERIOD_FACTOR}-1,{flows}),0)"
    at_zero_margin = f"{COEFFICIENT_TOL}*SUM({abs_flows})"
    ws[fast_try] = (
        f"=AND(ABS({at_zero})>{at_zero_margin},OR(AND({fast_left}<0,{at_zero}>0),AND({fast_left}>0,{at_zero}<0)))"
    )

    # Locate a deterministic left anchor. This bracket is only a candidate
    # location, so it can be used before uniqueness has been certified.
    for offset in range(CERTIFICATE_STEPS):
        row = start + 7 + offset
        lower, upper = (str(MIN_PERIOD_FACTOR), "1") if offset == 0 else (f"J{row - 1}", f"K{row - 1}")
        mid, residual = f"H{row}", f"I{row}"
        ws[mid] = f"=IF({fast_try},({lower}+{upper})/2,1)"
        ws[residual] = f"=IF({fast_try},NPV(1/{mid}-1,{flows}),0)"
        same_sign = f"AND({residual}<>0,({residual}>0)=({fast_left}>0))"
        ws[f"J{row}"] = f"=IF({fast_try},IF({same_sign},{mid},{lower}),0)"
        ws[f"K{row}"] = f"=IF({fast_try},IF({same_sign},{upper},{mid}),0)"
    ws[fast_cut] = f"=J{row}"

    # Scaled synthetic division. Each nonzero quotient coefficient must have
    # the sign at x=1, and the anchor residual must have the opposite sign.
    quotient_row, scale_row, violation_row = start + 8, start + 9, start + 10
    for i in range(size - 2, -1, -1):
        here, following = q_col(i + 1), q_col(i + 2)
        quotient, scale = f"{here}{quotient_row}", f"{here}{scale_row}"
        next_q = f"{following}{quotient_row}" if i < size - 2 else "0"
        next_scale = f"{following}{scale_row}" if i < size - 2 else "0"
        ws[quotient] = f"=IF({fast_try},{cash[i + 1]}+{fast_cut}*{next_q},0)"
        ws[scale] = f"=IF({fast_try},{magnitudes[i + 1]}+{fast_cut}*{next_scale},0)"
        good = f"IF({at_zero}>0,{quotient}>{COEFFICIENT_TOL}*{scale},{quotient}<-{COEFFICIENT_TOL}*{scale})"
        ws[f"{here}{violation_row}"] = f"=IF(OR({scale}=0,{good}),0,1)"
    anchor = f"({cash[0]}+{fast_cut}*{q_col(1)}{quotient_row})"
    anchor_tolerance = f"{COEFFICIENT_TOL}*({magnitudes[0]}+{fast_cut}*{q_col(1)}{scale_row})"
    good_anchor = f"IF({at_zero}>0,{anchor}<-{anchor_tolerance},{anchor}>{anchor_tolerance})"
    ws[fast_unique] = (
        f"=AND({fast_try},{good_anchor},SUM({q_col(1)}{violation_row}:{q_col(size - 1)}{violation_row})=0)"
    )

    def advance(value: str, prior: str) -> str:
        """Encode both the prior nonzero sign and accumulated changes in one cell."""
        return (
            f"IF({value}=0,{prior},IF({value}>0,MAX(1,ABS({prior})+IF({prior}<0,1,0)),"
            f"-MAX(1,ABS({prior})+IF({prior}>0,1,0))))"
        )

    def weighted_sum(refs: list[str], weights: list[tuple[int, float]]) -> str:
        """Build a scalar weighted sum without Excel-specific array evaluation."""
        return "+".join(f"{refs[i]}*{weight:.17g}" for i, weight in weights)

    for i in range(size):
        column = 15 + i
        previous = q_col(i) if i else ""
        ws.cell(start, column, "=" + advance(cash[i], f"{previous}{start}" if i else "0"))
        ws.cell(abs_row, column, f"=ABS({cash[i]})")
        for side, coef_row, state_row, boundary in (
            ("positive", start + 2, start + 4, size - 1),
            ("negative", start + 3, start + 5, 0),
        ):
            weights = coefficient_weights(size, i, side)
            coefficient = f"{q_col(i + 1)}{coef_row}"
            value = weighted_sum(cash, weights)
            scale = weighted_sum(magnitudes, weights)
            skip = f"OR({raw}<2,{fast_unique},{at_zero}=0)" if i == boundary else f"OR({raw}<2,{fast_unique})"
            ws.cell(coef_row, column, f"=IF({skip},0,{value})")
            prior = f"{previous}{state_row}" if i else "0"
            # The normalized positive weights sum to one. Use their maximum-flow bound
            # before evaluating the exact local tolerance, with a pad for weight rounding.
            magnitude = f"ABS({coefficient})"
            uncertain = f"IF({magnitude}<{global_tolerance},{magnitude}<({scale})*{COEFFICIENT_TOL},FALSE)"
            ws.cell(
                state_row,
                column,
                f"=IF({skip},{prior},IF({prior}=99,99,IF({uncertain},99,{advance(coefficient, prior)})))",
            )

    last_sign = f"{q_col(size)}{start}"
    ws[raw] = f"=MAX(0,ABS({last_sign})-1)"
    ws[at_zero] = f"=SUM({flows})"
    for cell, count_row in ((positive, start + 4), (negative, start + 5)):
        final = f"{q_col(size)}{count_row}"
        ws[cell] = f"=IF({final}=99,99,MAX(0,ABS({final})-1))"

    degree = [(i, float(i)) for i in range(1, size)]
    derivative = weighted_sum(cash, degree)
    slope_scale = weighted_sum(magnitudes, degree)
    ws[root_count] = (
        f"=IF({raw}<2,{raw},IF({fast_unique},1,IF(OR({positive}>1,{negative}>1),99,"
        f"IF({at_zero}<>0,{positive}+{negative},"
        f"IF(ABS({derivative})>({slope_scale})*{COEFFICIENT_TOL},{positive}+{negative}+1,99)))))"
    )
    ws[reverse] = f"=IF({raw}=1,OR(AND({at_zero}<0,{last_sign}>0),AND({at_zero}>0,{last_sign}<0)),{negative}=1)"

    limit_residual, bounded = (f"${col}${meta}" for col in ("A", "O"))

    oriented_row = start + 7
    oriented = [f"{q_col(i + 1)}{oriented_row}" for i in range(size)]
    for i, target in enumerate(oriented):
        ws[target] = f"=IF({fallback},IF({reverse},{cash[size - 1 - i]},{cash[i]}),0)"

    def polynomial_at(factor: str) -> str:
        """Use the same bounded-power expression in either orientation."""
        return "+".join(f"{cell}*{factor}^{j}" for j, cell in enumerate(oriented))

    def valid(rate: str) -> str:
        """Check that a numeric engine claim actually zeros the 40 cash flows."""
        return (
            f"IFERROR(IF(ISNUMBER({rate}),IF(AND(1+{rate}>={MIN_PERIOD_FACTOR},1+{rate}<={MAX_PERIOD_FACTOR}),"
            f"ABS(NPV({rate},{flows}))<=NPV({rate},{abs_flows})*{RESIDUAL_TOL},FALSE),FALSE),FALSE)"
        )

    attempt = f"AND({root_count}=1,{at_zero}<>0)"
    accepted_seed = f"$Q${meta}"
    ws[seed] = f'=IF({attempt},IFERROR(IRR({flows}),""),"")'
    ws[accepted_seed] = f'=IF({valid(seed)},{seed},"")'
    ws[retry] = f'=IF(AND({attempt},NOT(ISNUMBER({accepted_seed}))),IFERROR(IRR({flows},-0.05),""),"")'
    ws[checked] = f'=IF(ISNUMBER({accepted_seed}),{accepted_seed},IF({valid(retry)},{retry},""))'
    ws[fallback] = f"=AND({attempt},NOT(ISNUMBER({checked})))"
    ws[limit_residual] = f"=IF({fallback},{polynomial_at(str(MIN_PERIOD_FACTOR))},0)"
    ws[bounded] = f"=AND({fallback},OR({limit_residual}=0,({limit_residual}>0)<>({at_zero}>0)))"

    for i in range(BISECTION_STEPS):
        row = start + 7 + i
        lower, upper = (str(MIN_PERIOD_FACTOR), "1") if i == 0 else (f"F{row - 1}", f"G{row - 1}")
        midpoint = f"D{row}"
        residual = f"E{row}"
        ws[midpoint] = f"=IF({bounded},({lower}+{upper})/2,0)"
        ws[residual] = f"=IF({bounded},{polynomial_at(midpoint)},0)"
        upper_side = f"OR({residual}=0,({residual}>0)=({at_zero}>0))"
        ws[f"F{row}"] = f"=IF({bounded},IF({upper_side},{lower},{midpoint}),0)"
        ws[f"G{row}"] = f"=IF({bounded},IF({upper_side},{midpoint},{upper}),0)"
    mid = f"((F{row}+G{row})/2)"
    ws[bracket] = f'=IF({bounded},IF({reverse},{mid}-1,1/{mid}-1),"")'
    ws[resolved] = (
        f'=IF({root_count}<>1,"",IF({at_zero}=0,0,IF(ISNUMBER({checked}),{checked},IF({valid(bracket)},{bracket},""))))'
    )
    ws[status] = (
        f'=IF({root_count}=0,IF(SUM({abs_flows})=0,"No cash flows","No IRR root"),IF({root_count}=99,"IRR roots unresolved",'
        f'IF({root_count}>1,"Multiple IRR roots",IF(ISNUMBER({resolved}),"Verified",'
        f'IF(NOT({bounded}),"IRR outside supported range","IRR solver unresolved")))))'
    )
    for row in range(start, start + 7 + BISECTION_STEPS):
        ws.row_dimensions[row].hidden = True
    return f'=IF(ISNUMBER({resolved}),(1+{resolved})^4-1,"N/A")', status


def _write_lease_exit_memo(ws: Worksheet, row: int, ref: dict[str, Any]) -> str:
    """Show which leased operations support going-concern value at the Q40 exit."""
    reg: WorkbookRegistry | None = ref.get("reg")
    a, s, c, o, f = (ref[key] for key in ("assump", "specs", "cap", "opex", "fin"))
    q_cap, q_opex, q_fin = (qsheet(name) for name in (SH_CAP, SH_OPEX, SH_FIN))
    q40 = q_col(40)
    y10_ebitda = f"{q_fin}!{fy_col(10)}{f['adj_ebitda']}"
    q37 = q_col(37)
    expired_in_y10 = ",".join(
        f"{q_cap}!{q40}{c[f'p{i}_mw']}<MAX({q_cap}!{q37}{c[f'p{i}_mw']}:{q40}{c[f'p{i}_mw']})" for i in range(1, 4)
    )
    term = f"MAX(1,{a['colo_lease_term_qtrs']})"
    expiring_mw = (
        "SUM("
        + ",".join(f"IF({a[f'eff_p{i}_rfs_q']}+{term}=41,{q_cap}!{q40}{c[f'p{i}_mw']},0)" for i in range(1, 4))
        + ")"
    )
    expiring_mw_f = expiring_mw
    expiring_mw = f"D{row + 1}"
    active_mw = f"{q_cap}!{q40}{c['active_it_mw']}"
    last_ebitda = f"{q_fin}!{q40}{f['adj_ebitda']}"
    # A uniform lease term gives all Q40-ending halls the same operating age and revenue bucket.
    age = f"({term}-1)"
    contract = a["contract_term_qtrs"]
    gen2 = f"AND({a['enable_yr6_refresh']}=1,{age}>={contract})"
    in_contract = f"{age}<IF({gen2},2,1)*{contract}"
    g1_in = f"IF(AND(NOT({gen2}),{in_contract}),{expiring_mw},0)"
    g1_post = f"IF(AND(NOT({gen2}),NOT({in_contract})),{expiring_mw},0)"
    g2_in = f"IF(AND({gen2},{in_contract}),{expiring_mw},0)"
    g2_post = f"IF(AND({gen2},NOT({in_contract})),{expiring_mw},0)"
    committed, spot = _rental_revenue_terms(a, s, g1_in, g1_post, g2_in, g2_post, f"{q_cap}!{q40}{c['spot_util']}")
    remaining_g1 = f"({q_cap}!{q40}{c['g1_tot_mw']}-IF({gen2},0,{expiring_mw}))*{s['eff_pue']}"
    remaining_g2 = f"({q_cap}!{q40}{c['g2_tot_mw']}-IF({gen2},{expiring_mw},0))*{s['eff_pue_g2']}"
    running = (
        f"(({remaining_g1})*(0.65*{s['train_lf']}+0.35*{s['infer_lf']})+"
        f"({remaining_g2})*(0.65*{s['train_lf_g2']}+0.35*{s['infer_lf_g2']}))*{q_cap}!{q40}{c['blended_util']}"
    )
    idle = f"({remaining_g1}+{remaining_g2})*{PHYSICS.powered_idle_it_load_ratio:g}"
    remaining_mwh = f"MAX({running},{idle})*{PHYSICS.hours_per_quarter:g}"
    lost_power_water = (
        f"({q_cap}!{q40}{c['metered_mwh']}-{remaining_mwh})"
        f"*({q_opex}!{q40}{o['power_rate']}+{a['water_chem_mwh']})/1000000"
    )
    lost_rma = f"{expiring_mw}*IF({gen2},{s['it_capex_per_mw_g2']},{s['it_capex_per_mw']})*{a['rma_maint_pct_it']}/4"
    lost_rent_staff = f"{expiring_mw}/{active_mw}*({q_opex}!{q40}{o['colo_rent']}+{q_opex}!{q40}{o['dc_staff']})"
    lost_revenue = f"{committed}+{spot}"
    lost_cost = (
        f"D{row + 2}*({a['sre_infra_pct_rev']}+{a['rd_pct_rev']}+{a['sga_pct_rev']}+{q_fin}!{f['jv_fee_pct']})"
        f"+{lost_power_water}+{lost_rma}+{lost_rent_staff}"
    )
    leased_exit_earnings = (
        f"IF(AND({expiring_mw}>0,{a['exit_renew_expiring_host_lease']}=1),4*{last_ebitda},"
        f"IF({active_mw}<={expiring_mw},0,"
        f"IF({expiring_mw}>0,4*({last_ebitda}-D{row + 2}+D{row + 3}),"
        f"IF(OR({expired_in_y10}),4*{last_ebitda},{y10_ebitda}))))"
    )

    add_section_row(ws, row, "3. Exit Coverage and Incremental Costs", 9, reg=reg)
    memo = (
        (
            "exit_expiring_mw",
            "Capacity with lease ending at Q40 exit",
            "MW",
            "Operating in Q40; uncovered in Q41",
            expiring_mw_f,
            FMT_DEC_1,
        ),
        (
            "exit_lost_revenue",
            "Q40 revenue of those halls",
            "$M",
            "Committed and spot revenue by generation",
            lost_revenue,
            FMT_CURR_M,
        ),
        (
            "exit_lost_cost",
            "Q40 variable costs of those halls",
            "$M",
            "Rent, staffing, RMA, utilities and revenue-linked costs",
            f"IF({expiring_mw}>0,{lost_cost},0)",
            FMT_CURR_M,
        ),
        (
            "exit_covered_earnings",
            "Continuing earnings used at exit",
            "$M",
            "Retains fixed overhead and halls covered or explicitly renewed for Q41.",
            leased_exit_earnings,
            FMT_CURR_M,
        ),
    )
    for offset, (key, label, units, note, expression, fmt) in enumerate(memo, start=1):
        target = row + offset
        set_row_height(ws, target, HT_DATA_ROW)
        write_cell(ws, target, 1, label, bold=True, border=BORDER_GRID)
        write_cell(ws, target, 2, units, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, target, 3, note, border=BORDER_GRID).font = FONT_NOTE
        write_cell(ws, target, 4, f"=IF({a['is_leased_colo']}=1,{expression},0)", num_fmt=fmt, border=BORDER_GRID)
        if reg is not None:
            reg.register_cell("val", key, SH_VAL, "D", target, editable=False)
    return f"$D${row + len(memo)}"


def build_valuation_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_VAL)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Project & Sponsor Valuation, IRR, NPV, MOIC & Yield on Cost",
        "Unlevered Project & Levered Common Equity cash flow waterfalls, terminal value toggle & institutional return summary",
        reg=reg,
    )
    v: dict[str, Any] = {}
    ref["val"] = v
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    rv = ref["rev"]
    o = ref["opex"]
    d = ref["debt"]
    f = ref["fin"]

    q_cap = qsheet(SH_CAP)
    q_capex = qsheet(SH_CAPEX)
    q_rev = qsheet(SH_REV)
    q_opex = qsheet(SH_OPEX)
    q_debt = qsheet(SH_DEBT)
    q_fin = qsheet(SH_FIN)
    q_val = qsheet(SH_VAL)

    r = 6
    add_section_row(ws, r, "1. Unlevered Project & Levered Sponsor Equity Cash Flow Waterfalls", reg=reg)
    r += 1

    esa_aro_add = f"+{q_fin}!{'{cl}'}{f['esa_aro_noncash']}" if "esa_aro_noncash" in f else ""
    _ = esa_aro_add
    v["unlev_op_cf"] = write_ts_row(
        ws,
        r,
        "Unlevered Operating Cash Flow (NOPAT + D&A + Lease Adj + WC)",
        "$M",
        "Operating cash after tax on EBIT excluding IDC depreciation",
        lambda q, cl, pl: (
            f"={q_fin}!{cl}{f['ebit']}-MAX(0,{q_fin}!{cl}{f['ebit']}+{q_capex}!{cl}{x['idc_da']})*{a['corp_tax_rate']}"
            f"+{q_capex}!{cl}{x['tot_book_da']}"
            + (f"+{q_fin}!{cl}{f['esa_aro_noncash']}" if "esa_aro_noncash" in f else "")
            + f"+{q_opex}!{cl}{o['cfo_lease_adj']}+{q_fin}!{cl}{f['cfo_wc']}"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="val",
        key="unlev_op_cf",
    )
    r += 1
    v["unlev_capex"] = write_ts_row(
        ws,
        r,
        "Less: Total Cash Capital Expenditures",
        "$M",
        "Investing cash flow excluding capitalized interest",
        lambda q, cl, pl: f"={q_fin}!{cl}{f['cfi']}+{q_capex}!{cl}{x['cap_idc']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="val",
        key="unlev_capex",
    )
    r += 1

    y10_noi = f"{q_fin}!{fy_col(10)}{f['site_noi']}"
    q40 = q_col(40)
    salvage_expr = (
        f"(({q_capex}!{q40}{x['fac_ppe_end']}-{q_capex}!D{x['cap_idc']}+{q_capex}!D{x['idc_da']})*0.80"
        f"+({q_cap}!{q40}{c['g1_tot_mw']}*{s['it_capex_per_mw']}+{q_cap}!{q40}{c['g2_tot_mw']}*{s['it_capex_per_mw_g2']})*{a['hw_salvage_pct']})"
    )
    exit_restr_aro = (
        f"+{q_fin}!{q40}{f['bs_restr_cash']}-{q_fin}!{q40}{f['bs_aro_liab']}"
        if ("bs_restr_cash" in f and "bs_aro_liab" in f)
        else ""
    )

    def_rev_exit = f"{q_rev}!{q40}{rv['def_end']}"
    v["term_ev_row"] = r
    # Rows 31–34 share the exit memo with the lease bridge. Keep the main waterfall in place.
    exit_cost = "$I$34"
    r += 1
    v["unlev_tot_cf"] = write_ts_row(
        ws,
        r,
        "Total Unlevered Project Cash Flow",
        "$M",
        "Unlevered FCF + Terminal EV + Exit Escrow/ARO Settlement - Exit Costs - Deferred Revenue",
        lambda q, cl, pl: (
            f"={cl}{v['unlev_op_cf']}+{cl}{v['unlev_capex']}+{cl}{v['term_ev_row']}"
            + (f"{exit_restr_aro}-{exit_cost}-{def_rev_exit}" if q == 40 else "")
        ),
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="val",
        key="unlev_tot_cf",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    v["lev_contrib"] = write_ts_row(
        ws,
        r,
        "Sponsor Common Equity Contributions",
        "$M",
        "Negative cash outflow when funding build/cures",
        lambda q, cl, pl: f"=-{q_fin}!{cl}{f['eq_issued']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="val",
        key="lev_contrib",
    )
    r += 1
    v["lev_dist"] = write_ts_row(
        ws,
        r,
        "Interim Common Cash Distributions",
        "$M",
        "Quarterly cash sweep distributions",
        lambda q, cl, pl: f"={q_fin}!{cl}{f['eq_dist']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="val",
        key="lev_dist",
    )
    r += 1

    # Deduct unearned Q40 Deferred Revenue liability and Preferred MOIC floor (EC-10)
    pref_payoff = (
        f"IF({q_debt}!D{d['pref_draw']}>0,"
        f"MAX({q_debt}!{q40}{d['pref_end']},{q_debt}!D{d['pref_draw']}*{a['pref_moic_floor']}),0)"
    )
    net_eq_exit = (
        f"MAX(0,{q40}{v['term_ev_row']}+{q_fin}!{q40}{f['bs_cash']}{exit_restr_aro}"
        f"-{q_debt}!{q40}{d['tot_debt_end']}-{def_rev_exit}-{pref_payoff}-{exit_cost})"
    )

    v["lev_exit_eq"] = write_ts_row(
        ws,
        r,
        "Net Exit Equity Proceeds (After Debt, DefRev & Pref Floor)",
        "$M",
        "Terminal EV + Cash - Debt - DefRev - Preferred Payoff - Exit Costs",
        lambda q, cl, pl: f"={net_eq_exit}" if q == 40 else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="val",
        key="lev_exit_eq",
    )
    r += 1
    v["lev_tot_cf"] = write_ts_row(
        ws,
        r,
        "Total Levered Sponsor Common Cash Flow",
        "$M",
        "Contributions + Interim Sweeps + Net Exit Proceeds",
        lambda q, cl, pl: f"={cl}{v['lev_contrib']}+{cl}{v['lev_dist']}+{cl}{v['lev_exit_eq']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="val",
        key="lev_tot_cf",
    )
    r += 1
    v["cum_lev_cf"] = r
    write_ts_row(
        ws,
        r,
        "Cumulative Net Sponsor Common Cash Flow",
        "$M",
        "Tracks J-curve & cash payback crossover",
        lambda q, cl, pl: f"={cl}{v['lev_tot_cf']}" if q == 1 else f"={pl}{v['cum_lev_cf']}+{cl}{v['lev_tot_cf']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="val",
        key="cum_lev_cf",
    )
    last_deficit = r + 1
    write_ts_row(
        ws,
        last_deficit,
        "Quarters with a cumulative sponsor cash deficit",
        "Quarter",
        "The latest deficit sets the start of sustained payback.",
        lambda quarter, column, _previous: f"=IF({column}{v['cum_lev_cf']}<0,{quarter},0)",
        FMT_INT,
        "max",
        reg=reg,
        ns="val",
        key="last_payback_deficit_q",
    )
    r += 2

    add_section_row(ws, r, "2. Project & Sponsor Return Summary (Unlevered vs. Levered)", 8, reg=reg)
    r += 1
    q_rng_u = f"{q_col(1)}{v['unlev_tot_cf']}:{q_col(40)}{v['unlev_tot_cf']}"
    q_rng_l = f"{q_col(1)}{v['lev_tot_cf']}:{q_col(40)}{v['lev_tot_cf']}"
    q_wacc = f"((1+MAX(-0.99,{a['wacc']}))^0.25-1)"
    q_ke = f"((1+MAX(-0.99,{a['cost_of_equity']}))^0.25-1)"

    init_capex_3yr = (
        f"(SUM({q_capex}!{fy_col(1)}{x['tot_fac_capex']}:{fy_col(3)}{x['tot_fac_capex']})"
        f"+SUM({q_capex}!{fy_col(1)}{x['it_g1_add']}:{fy_col(3)}{x['it_g1_add']}))"
    )
    y3_noi = f"{q_fin}!{fy_col(3)}{f['site_noi']}"

    unsupported = f"{q_rev}!{rv['advance_excess_m']}>{EXCESS_TOLERANCE_M:.8f}"
    irr_notes = r + 16
    solver_start = irr_notes + 3
    project_irr, project_irr_status = _write_irr_solver(ws, solver_start, v["unlev_tot_cf"])
    sponsor_irr, sponsor_irr_status = _write_irr_solver(ws, solver_start + 7 + BISECTION_STEPS, v["lev_tot_cf"])
    add_section_row(ws, irr_notes, "4. Return Solver Status", 8, reg=reg)
    for offset, key, label, status in (
        (1, "unlev_irr_status", "Project IRR", project_irr_status),
        (2, "lev_irr_status", "Sponsor equity IRR", sponsor_irr_status),
    ):
        target = irr_notes + offset
        write_cell(ws, target, 1, label, bold=True, border=BORDER_GRID)
        write_cell(
            ws, target, 3, f'=IF({unsupported},"{ADVANCE_WARNING}","See IRR status")', border=BORDER_GRID
        ).font = FONT_NOTE
        write_cell(ws, target, 4, f'=IF({unsupported},"Invalid terms",{status})', border=BORDER_GRID)
        if reg is not None:
            reg.register_cell("val", key, SH_VAL, "D", target, editable=False)

    # Note: setup_timeseries_headers / write_ts_row places the 40-quarter 10-Yr Total (=SUM(O:BB)) in Column D; Q1..Q40 are Columns O..BB.
    kpis = [
        ("unlev_irr", "Unlevered Project IRR (Annualized)", "%", project_irr, FMT_PCT),
        ("unlev_npv", "Unlevered Project NPV (@ WACC)", "$M", f"=NPV({q_wacc},{q_rng_u})", FMT_CURR_M),
        (
            "unlev_moic",
            "Unlevered Project MOIC",
            "x",
            f"=IFERROR((D{v['unlev_op_cf']}+D{v['term_ev_row']}{exit_restr_aro}-{exit_cost}-{def_rev_exit})/(-D{v['unlev_capex']}),0)",
            FMT_MULT,
        ),
        ("lev_irr", "Levered Sponsor Equity IRR (Annualized)", "%", sponsor_irr, FMT_PCT),
        ("lev_npv", "Levered Sponsor Equity NPV (@ Ke)", "$M", f"=NPV({q_ke},{q_rng_l})", FMT_CURR_M),
        (
            "lev_moic",
            "Levered Sponsor Common MOIC",
            "x",
            f"=IFERROR((D{v['lev_dist']}+D{v['lev_exit_eq']})/(-D{v['lev_contrib']}),0)",
            FMT_MULT,
        ),
        ("peak_sponsor_eq", "Total Sponsor Common Equity Invested", "$M", f"=-D{v['lev_contrib']}", FMT_CURR_M),
        (
            "yield_on_cost",
            "Stabilized Year-3 Site NOI Yield on Cost",
            "%",
            f"=IFERROR({y3_noi}/{init_capex_3yr},0)",
            FMT_PCT_2,
        ),
        (
            "dev_spread_bps",
            "PropCo Development Spread vs. Exit Cap Rate",
            "bps",
            f"=({y3_noi}/MAX(1,{init_capex_3yr})-{a['exit_cap_rate']})*10000",
            FMT_DEC_1,
        ),
        (
            "lev_payback_yrs",
            "Sustained Sponsor Equity Payback",
            "Years",
            f"=IF({q40}{v['cum_lev_cf']}<0,99.9,IF(D{last_deficit}=0,0,(D{last_deficit}+1)/4))",
            FMT_PAYBACK,
        ),
    ]
    for k_id, k_lbl, k_u, k_f, k_fmt in kpis:
        set_row_height(ws, r, HT_DATA_ROW)
        write_cell(ws, r, 1, k_lbl, bold=True, border=BORDER_GRID)
        write_cell(ws, r, 2, k_u, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 3, "40-Quarter DCF / Waterfall", border=BORDER_GRID).font = FONT_NOTE
        if k_id.startswith(("lev_", "unlev_")):
            k_f = f'=IF({unsupported},"N/A",{k_f[1:]})'
        write_cell(ws, r, 4, k_f, num_fmt=k_fmt, bold=True, fill=FILL_SUBTOTAL, border=BORDER_GRID)
        v[k_id] = f"{q_val}!$D${r}"
        if reg is not None:
            reg.register_cell("val", k_id, SH_VAL, "D", r, editable=False)
        r += 1

    exit_memo_row = r + 1
    leased_exit_earnings = _write_lease_exit_memo(ws, exit_memo_row, ref)
    going_concern = f"AND({a['terminal_method']}=1,{q40}{v['term_ev_row']}>0)"
    exit_cost_rows = (
        (
            "exit_host_renewal_m",
            "Host Lease Renewal ($M)",
            f"IF(AND({going_concern},{a['is_leased_colo']}=1,{a['exit_renew_expiring_host_lease']}=1,D{exit_memo_row + 1}>0),{a['exit_host_renewal_cost_m']},0)",
        ),
        (
            "exit_gpu_replacement_m",
            "GPU Replacement ($M)",
            f"IF(AND({going_concern},{a['has_opco']}=1),{a['exit_gpu_replacement_cost_m']},0)",
        ),
        ("exit_closure_m", "Other Closure Costs ($M)", a["exit_closure_cost_m"]),
        ("exit_cost_m", "Total Incremental Exit Costs ($M)", f"SUM(I{exit_memo_row + 1}:I{exit_memo_row + 3})"),
    )
    for target, (key, label, expression) in enumerate(exit_cost_rows, start=exit_memo_row + 1):
        ws.merge_cells(start_row=target, start_column=6, end_row=target, end_column=8)
        write_cell(ws, target, 6, label, border=BORDER_GRID)
        write_cell(ws, target, 9, f"={expression}", num_fmt=FMT_CURR_M, border=BORDER_GRID)
        if reg is not None:
            reg.register_cell("val", key, SH_VAL, "I", target, editable=False)
    y10_ebitda = f"{q_fin}!{fy_col(10)}{f['adj_ebitda']}"
    term_ev_expr = (
        f"IF({a['terminal_method']}=2,{salvage_expr},"
        f"IF({a['is_pure_propco']}=1,{y10_noi}/MAX(0.001,{a['exit_cap_rate']}),"
        f"IF({a['is_leased_colo']}=1,{leased_exit_earnings},{y10_ebitda})*{a['exit_ebitda_mult']}))"
    )
    write_ts_row(
        ws,
        v["term_ev_row"],
        "Terminal Enterprise Value at Q40 Exit",
        "$M",
        "Exit Cap Rate (PropCo), EV/EBITDA (OpCo), or Salvage",
        lambda q, cl, pl: f"=MAX(0,{term_ev_expr})" if q == 40 else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="val",
        key="term_ev_row",
    )
