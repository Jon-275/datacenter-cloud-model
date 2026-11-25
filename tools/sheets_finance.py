"""Builders for Revenue/RPO, OpEx/ASC 842 Leases, Debt/Preferred, 3-Statements, and Valuation/Returns."""

from __future__ import annotations

from typing import Any
from openpyxl import Workbook

from xl_styles import (
    ALIGN_CENTER,
    BORDER_GRID,
    FILL_SUBTOTAL,
    FMT_CURR_2,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    add_section_row,
    fy_col,
    q_col,
    setup_timeseries_headers,
    write_cell,
    write_ts_row,
)


def build_opex_leases_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    """Build 08_OpEx_Leases (created with sheet structure so power_cost row is known for PropCo pass-through)."""
    ws = wb.create_sheet("08_OpEx_Leases")
    setup_timeseries_headers(
        ws,
        "08. Operating Expenses & ASC 842 Data Center Lease Schedule",
        "Direct data center cash COGS, Technology & Infrastructure, R&D, SG&A, and uncommenced-to-active ROU lease accounting",
    )
    o_map: dict[str, int] = {}
    ref["opex"] = o_map
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]

    r = 6
    add_section_row(ws, r, "1. Direct Data Center Operating Costs (Cash Cost of Revenue)")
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
    )
    r += 1
    o_map["power_cost"] = write_ts_row(
        ws,
        r,
        "Metered Electricity Expense",
        "$M",
        "Metered MWh x Blended Power Rate / 1e6",
        lambda q, cl, pl: f"='04_Capacity_Space_Power'!{cl}{c['metered_mwh']}*{cl}{o_map['power_rate']}/1000000",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["water_cost"] = write_ts_row(
        ws,
        r,
        "Cooling Water, Glycol & Loop Treatment",
        "$M",
        "Metered MWh x Water/Loop $/MWh",
        lambda q, cl, pl: f"='04_Capacity_Space_Power'!{cl}{c['metered_mwh']}*{a['water_chem_mwh']}/1000000",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["colo_rent"] = write_ts_row(
        ws,
        r,
        "Third-Party Turnkey Colocation Rent (Mode 2)",
        "$M",
        "Active IT MW x $/kW-mo x 3 mos (escalated)",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,'04_Capacity_Space_Power'!{cl}{c['active_it_mw']}*1000*{a['colo_rent_kw_mo']}*(1+{a['propco_annual_escalator']})^{int((q - 1) // 4)}*3/1000000)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["dc_staff"] = write_ts_row(
        ws,
        r,
        "Data Center Technicians, Ops & Physical Security",
        "$M",
        "Active IT MW x $/MW-yr / 4",
        lambda q, cl, pl: f"='04_Capacity_Space_Power'!{cl}{c['active_it_mw']}*{a['dc_ops_staff_mw_yr']}/4",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["rma_maint"] = write_ts_row(
        ws,
        r,
        "Hardware RMA, Optics & Spare Maintenance",
        "$M",
        "Active Gross IT BOM x Annual RMA % / 4",
        lambda q, cl, pl: (
            f"=IF({a['has_opco']}=0,0,('04_Capacity_Space_Power'!{cl}{c['g1_tot_mw']}*{s['it_capex_per_mw']}+'04_Capacity_Space_Power'!{cl}{c['g2_tot_mw']}*{s['it_capex_per_mw_g2']})*{a['rma_maint_pct_it']}/4)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["prop_tax_ins"] = write_ts_row(
        ws,
        r,
        "Property Taxes & Facility Insurance",
        "$M",
        "Incurred when owning facility (has_propco=1)",
        lambda q, cl, pl: (
            f"=IF({a['has_propco']}=0,0,'04_Capacity_Space_Power'!{cl}{c['active_it_mw']}*{a['prop_tax_ins_mw_yr']}/4)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["direct_cash_cogs"] = write_ts_row(
        ws,
        r,
        "Total Direct Cash Cost of Revenue",
        "$M",
        "Sum of direct site cash costs (excl. D&A)",
        lambda q, cl, pl: f"=SUM({cl}{o_map['power_cost']}:{cl}{o_map['prop_tax_ins']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 2

    add_section_row(ws, r, "2. Operating Expenses Below Gross Profit (SRE, R&D, SG&A)")
    r += 1
    # Placeholders linked once 07_Revenue_RPO tot_rev row is registered
    o_map["sre_staff"] = r
    r += 1
    o_map["rd_exp"] = r
    r += 1
    o_map["sga_exp"] = r
    r += 1
    o_map["tot_cash_opex"] = r
    r += 1
    o_map["tot_cash_costs"] = r
    r += 2

    add_section_row(ws, r, "3. ASC 842 Operating Lease Schedule (Uncommenced Commitments -> ROU Asset & Liability)")
    r += 1
    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    p1m, p2m, p3m = a["phase1_mw"], a["phase2_mw"], a["phase3_mw"]
    lt_q = a["colo_lease_term_qtrs"]
    qd = f"({a['asc842_discount_rate']}/4)"
    pv_fac = f"((1-(1+{qd})^(-{lt_q}))/{qd})"

    o_map["uncomm_leases"] = write_ts_row(
        ws,
        r,
        "Off-B/S Undiscounted Leases Not Yet Commenced",
        "$M",
        "Signed colo leases prior to tranche RFS (ASC 842 footnote)",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,("
            f"IF({cl}$5<{p1q},{p1m},0)+IF({cl}$5<{p2q},{p2m},0)+IF({cl}$5<{p3q},{p3m},0))"
            f"*1000*{a['colo_rent_kw_mo']}*3*{lt_q}/1000000)"
        ),
        FMT_CURR_M,
        "end",
    )
    r += 1
    o_map["rou_add"] = write_ts_row(
        ws,
        r,
        "New ROU Asset / Lease Liability Additions at RFS",
        "$M",
        "PV of lease payments recognized upon hall RFS",
        lambda q, cl, pl: (
            f"=IF({a['is_leased_colo']}=0,0,("
            f"IF({cl}$5={p1q},{p1m},0)+IF({cl}$5={p2q},{p2m},0)+IF({cl}$5={p3q},{p3m},0))"
            f"*1000*{a['colo_rent_kw_mo']}*3/1000000*{pv_fac})"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    o_map["lease_liab_beg"] = r
    r += 1
    o_map["lease_imp_int"] = r
    r += 1
    o_map["lease_liab_repay"] = r
    r += 1
    o_map["lease_liab_end"] = r
    r += 1
    o_map["rou_end"] = r

    write_ts_row(
        ws,
        o_map["lease_liab_beg"],
        "Beginning Operating Lease Liability",
        "$M",
        "Prior quarter ending liability",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{o_map['lease_liab_end']}",
        FMT_CURR_M,
        "end",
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
    )
    write_ts_row(
        ws,
        o_map["lease_liab_repay"],
        "Operating Lease Principal Reduction",
        "$M",
        "Cash Colo Rent - Imputed Lease Interest",
        lambda q, cl, pl: (
            f"=MIN({cl}{o_map['lease_liab_beg']}+{cl}{o_map['rou_add']},MAX(0,{cl}{o_map['colo_rent']}-{cl}{o_map['lease_imp_int']}))"
        ),
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        o_map["lease_liab_end"],
        "Ending Operating Lease Liability",
        "$M",
        "Flows to Balance Sheet Liabilities",
        lambda q, cl, pl: f"={cl}{o_map['lease_liab_beg']}+{cl}{o_map['rou_add']}-{cl}{o_map['lease_liab_repay']}",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
    )
    write_ts_row(
        ws,
        o_map["rou_end"],
        "Ending Operating Lease Right-of-Use (ROU) Asset",
        "$M",
        "Flows to Balance Sheet Assets",
        lambda q, cl, pl: f"={cl}{o_map['lease_liab_end']}",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
    )


def build_revenue_rpo_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("07_Revenue_RPO")
    setup_timeseries_headers(
        ws,
        "07. Multi-Layer Commercial Revenue, RPO Backlog & Customer Prepayment Waterfall",
        "Models PropCo NNN leases, Neocloud committed take-or-pay vs. spot GPU-hrs, Token API revenue, RPO & Deferred Revenue",
    )
    rv: dict[str, int] = {}
    ref["rev"] = rv
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    o = ref["opex"]

    r = 6
    add_section_row(ws, r, "1. Layer 1 — Data Center Landlord (PropCo) Lease & Pass-Through Revenue (Active in Mode 4)")
    r += 1
    rv["propco_rent"] = write_ts_row(
        ws,
        r,
        "Base Triple-Net (NNN) Facility Lease Revenue",
        "$M",
        "Active IT MW x $/kW-mo x Annual Escalator x 3 mos",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=0,0,'04_Capacity_Space_Power'!{cl}{c['active_it_mw']}*1000*{a['propco_lease_kw_mo']}*{a['scen_price_mult']}*(1+{a['propco_annual_escalator']})^{int((q - 1) // 4)}*3/1000000)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    rv["propco_pwr_pass"] = write_ts_row(
        ws,
        r,
        "Tenant Metered Power Pass-Through Revenue",
        "$M",
        "Metered Electricity Expense x Pass-Through %",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=0,0,'08_OpEx_Leases'!{cl}{o['power_cost']}*{a['propco_nnn_passthrough']})"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    rv["propco_xconn"] = write_ts_row(
        ws,
        r,
        "Interconnection & Cross-Connect Revenue",
        "$M",
        "Compute Racks x $/rack-mo x 3 mos",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=0,0,'04_Capacity_Space_Power'!{cl}{c['compute_racks']}*{a['cross_connect_rack_mo']}*3/1000000)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 2

    add_section_row(ws, r, "2. Layer 2 & Layer 3 — Neocloud Compute Rental & Managed Token API Revenue (Modes 1-3)")
    r += 1
    g1_chips_per_mw = f"({s['racks_per_mw']}*{s['chips_per_rack']}*(1-{a['rma_spare_buffer']}))"
    g2_chips_per_mw = f"({s['racks_per_mw_g2']}*{s['chips_per_rack_g2']}*(1-{a['rma_spare_buffer']}))"
    sec_ret = f"MIN(0.95,MAX(0.20,{a['secondary_rate_retain']}+{a['scen_retain_delta']}))"

    rv["comm_rev"] = write_ts_row(
        ws,
        r,
        "Committed Take-or-Pay Compute Revenue",
        "$M",
        "Contracted Gen-1 & Gen-2 chips x 2,190h x Committed Rate",
        lambda q, cl, pl: (
            f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,("
            f"'04_Capacity_Space_Power'!{cl}{c['g1_in_mw']}*{g1_chips_per_mw}*{s['commit_rate_hr']}"
            f"+'04_Capacity_Space_Power'!{cl}{c['g2_in_mw']}*{g2_chips_per_mw}*{s['commit_rate_hr_g2']})"
            f"*{a['committed_share']}*2190*{a['scen_price_mult']}/1000000)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    rv["spot_rev"] = write_ts_row(
        ws,
        r,
        "On-Demand / Spot & Secondary-Life Compute Revenue",
        "$M",
        "Spot pool + post-contract secondary fleet revenue",
        lambda q, cl, pl: (
            f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,("
            f"('04_Capacity_Space_Power'!{cl}{c['g1_in_mw']}*{g1_chips_per_mw}*{s['spot_rate_hr']}+'04_Capacity_Space_Power'!{cl}{c['g2_in_mw']}*{g2_chips_per_mw}*{s['spot_rate_hr_g2']})*(1-{a['committed_share']})"
            f"+('04_Capacity_Space_Power'!{cl}{c['g1_post_mw']}*{g1_chips_per_mw}*{s['commit_rate_hr']}+'04_Capacity_Space_Power'!{cl}{c['g2_post_mw']}*{g2_chips_per_mw}*{s['commit_rate_hr_g2']})*{sec_ret})"
            f"*'04_Capacity_Space_Power'!{cl}{c['spot_util']}*2190*{a['scen_price_mult']}/1000000)"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    rv["token_rev"] = write_ts_row(
        ws,
        r,
        "Managed Token Factory API Revenue (Mode 3)",
        "$M",
        "Bn Tokens Produced x 1,000 x Blended $/1M Tokens",
        lambda q, cl, pl: (
            f"=IF({a['is_token_mode']}=0,0,'04_Capacity_Space_Power'!{cl}{c['tokens_bn']}*1000*{a['blended_tok_price']}/1000000)"
        ),
        FMT_CURR_M,
        "sum",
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
    )
    r += 2

    add_section_row(ws, r, "3. Remaining Performance Obligations (RPO Backlog) & Customer Prepayment Waterfall")
    r += 1
    ct_q = a["contract_term_qtrs"]

    # Bookings & upfront prepayments occur 1 quarter ahead of RFS (or Q1 if RFS=1)
    def bookings_f(q1: int, _cl: str, _pl: str | None) -> str:
        nxt_col = q_col(q1 + 1) if q1 < 40 else None
        if nxt_col is None:
            return "=0"
        # Tranche 1/2/3 Gen-1 or Gen-2 IT additions happen at RFS in 05_CapEx_Depreciation; when next qtr has new IT additions, book TCV!
        g1_next = f"'05_CapEx_Depreciation'!{nxt_col}{x['it_g1_add']}"
        g2_next = f"'05_CapEx_Depreciation'!{nxt_col}{x['it_g2_add']}"
        mw_g1_next = f"({g1_next}/MAX(0.001,{s['it_capex_per_mw']}))"
        mw_g2_next = f"({g2_next}/MAX(0.001,{s['it_capex_per_mw_g2']}))"
        q_rev1 = f"({mw_g1_next}*{g1_chips_per_mw}*{a['committed_share']}*2190*{s['commit_rate_hr']}*{a['scen_price_mult']}/1000000)"
        q_rev2 = f"({mw_g2_next}*{g2_chips_per_mw}*{a['committed_share']}*2190*{s['commit_rate_hr_g2']}*{a['scen_price_mult']}/1000000)"
        return f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,({q_rev1}+{q_rev2})*{ct_q})"

    rv["rpo_beg"] = r
    r += 1
    rv["rpo_book"] = r
    r += 1
    rv["rpo_rec"] = r
    r += 1
    rv["rpo_end"] = r
    r += 1
    rv["rpo_curr_24m"] = r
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
    )
    write_ts_row(
        ws,
        rv["rpo_book"],
        "New Committed Contract Bookings (TCV)",
        "$M",
        "Signed 1 qtr ahead of cluster RFS",
        bookings_f,
        FMT_CURR_M,
        "sum",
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
    )
    write_ts_row(
        ws,
        rv["rpo_end"],
        "Ending Unsatisfied RPO Backlog",
        "$M",
        "CoreWeave 10-K key backlog visibility KPI",
        lambda q, cl, pl: f"=MAX(0,{cl}{rv['rpo_beg']}+{cl}{rv['rpo_book']}+{cl}{rv['rpo_rec']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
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
    )
    r += 1

    def prepay_in_f(q1: int, _cl: str, _pl: str | None) -> str:
        if q1 >= 40:
            return "=0"
        nxt_it = f"'05_CapEx_Depreciation'!{q_col(q1 + 1)}{x['tot_it_add']}"
        return f"=IF(OR({a['has_opco']}=0,{a['is_token_mode']}=1),0,{nxt_it}*{a['committed_share']}*{a['customer_prepay_pct']})"

    def prepay_amort_f(q1: int, _cl: str, _pl: str | None) -> str:
        # Each tranche's prepay_in at (rfs - 1) amortizes over rfs .. rfs + contract_term_qtrs - 1 (i.e. 1..contract_term_qtrs qtrs after cash receipt)
        terms = []
        for past_q in range(max(1, q1 - 24), q1):
            lag = q1 - past_q
            terms.append(f"IF({lag}<={ct_q},{q_col(past_q)}{rv['prepay_in']},0)")
        if not terms:
            return "=0"
        return f"=({'+'.join(terms)})/{ct_q}"

    rv["def_beg"] = r
    r += 1
    rv["prepay_in"] = r
    r += 1
    rv["prepay_amort"] = r
    r += 1
    rv["def_end"] = r
    r += 1
    rv["cash_billed_rev"] = r

    write_ts_row(
        ws,
        rv["def_beg"],
        "Beginning Deferred Revenue (Customer Prepayments)",
        "$M",
        "Prior quarter ending deferred revenue",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{rv['def_end']}",
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        rv["prepay_in"],
        "Plus: Upfront Customer Prepayment Cash Inflows",
        "$M",
        "% of committed IT CapEx collected pre-RFS",
        prepay_in_f,
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        rv["prepay_amort"],
        "Less: Deferred Revenue Amortized to GAAP Revenue",
        "$M",
        "Ratable amortization over contract window",
        prepay_amort_f,
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        rv["def_end"],
        "Ending Deferred Revenue Liability (Curr + Non-Curr)",
        "$M",
        "Flows to Balance Sheet Liabilities",
        lambda q, cl, pl: f"=MAX(0,{cl}{rv['def_beg']}+{cl}{rv['prepay_in']}-{cl}{rv['prepay_amort']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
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
    )

    # Now finalize OpEx rows in 08_OpEx_Leases that reference tot_rev
    ws_op = wb["08_OpEx_Leases"]
    write_ts_row(
        ws_op,
        o["sre_staff"],
        "Cloud Platform SRE & Infrastructure Staff",
        "$M",
        "% of Revenue (in Technology & Infrastructure)",
        lambda q, cl, pl: f"=IF({a['has_opco']}=0,0,'07_Revenue_RPO'!{cl}{rv['tot_rev']}*{a['sre_infra_pct_rev']})",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws_op,
        o["rd_exp"],
        "Research & Software Development (R&D)",
        "$M",
        "Fixed base + % of Revenue ($0 in Pure PropCo)",
        lambda q, cl, pl: (
            f"=IF({a['has_opco']}=0,0,{a['rd_base_qtr_m']}+'07_Revenue_RPO'!{cl}{rv['tot_rev']}*{a['rd_pct_rev']})"
        ),
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws_op,
        o["sga_exp"],
        "Sales, Deal-Desk & General Administrative (SG&A)",
        "$M",
        "Base ($1.5M in PropCo) + % of Revenue",
        lambda q, cl, pl: (
            f"=IF({a['is_pure_propco']}=1,1.5,{a['sga_base_qtr_m']})+'07_Revenue_RPO'!{cl}{rv['tot_rev']}*{a['sga_pct_rev']}"
        ),
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws_op,
        o["tot_cash_opex"],
        "Total Cash Operating Expenses (Below Gross Profit)",
        "$M",
        "SRE + R&D + SG&A",
        lambda q, cl, pl: f"=SUM({cl}{o['sre_staff']}:{cl}{o['sga_exp']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    write_ts_row(
        ws_op,
        o["tot_cash_costs"],
        "Total Consolidated Cash Operating Costs",
        "$M",
        "Direct Cash COGS + Cash OpEx (Drives AP)",
        lambda q, cl, pl: f"={cl}{o['direct_cash_cogs']}+{cl}{o['tot_cash_opex']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
    )


def build_debt_preferred_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("09_Debt_Preferred")
    setup_timeseries_headers(
        ws,
        "09. External Lender & Capital Markets Schedule: Project Debt, GPU DDTL & Preferred",
        "Zero-circularity PropCo construction-to-term debt, RPO-backed GPU DDTL SPV facility, PIK/Cash Preferred & Lender Covenants",
    )
    d: dict[str, int] = {}
    ref["debt"] = d
    a = ref["assump"]
    x = ref["capex"]

    r = 6
    add_section_row(ws, r, "1. PropCo Construction-to-Permanent Facility Loan (Senior Real-Asset Tranche)")
    r += 1

    eff_pref_expr = f"IF(AND({a['has_propco']}=1,{a['enable_pref_equity']}=1),{a['pref_share_of_fac']},0)"
    eff_ltc_expr = f"IF({a['has_propco']}=0,0,MIN({a['propco_max_ltc']},1-{eff_pref_expr}-0.05))"
    prop_q_rate = f"(({a['base_sofr']}+({a['propco_spread_bps']}+{a['scen_spread_bps']})/10000)/4)"
    p1q, p3q = a["eff_p1_rfs_q"], a["eff_p3_rfs_q"]

    d["prop_beg"] = r
    r += 1
    d["cap_idc"] = r
    r += 1
    d["prop_draw"] = r
    r += 1
    d["prop_repay"] = r
    r += 1
    d["prop_end"] = r
    r += 1
    d["prop_cash_int"] = r
    r += 2

    write_ts_row(
        ws,
        d["prop_beg"],
        "Beginning PropCo Facility Debt",
        "$M",
        "Prior quarter ending balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{d['prop_end']}",
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        d["cap_idc"],
        "Capitalized Interest During Construction (IDC)",
        "$M",
        "Accrued pre-campus-stabilization on Beg Debt",
        lambda q, cl, pl: f"={cl}{d['prop_beg']}*{prop_q_rate}*IF({cl}$5<{p1q},1,IF({cl}$5<{p3q},0.5,0))",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        d["prop_draw"],
        "Plus: PropCo Facility Debt Draws",
        "$M",
        "Effective LTC % x (Base Facility Spend + IDC)",
        lambda q, cl, pl: f"=('05_CapEx_Depreciation'!{cl}{x['raw_fac_spend']}+{cl}{d['cap_idc']})*{eff_ltc_expr}",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        d["prop_repay"],
        "Less: Scheduled Term Loan Principal Amortization",
        "$M",
        "Amortizes post-Phase-3 RFS over PropCo Tenor",
        lambda q, cl, pl: (
            f"=IF(AND({cl}$5>{p3q},{cl}{d['prop_beg']}>0),MIN({cl}{d['prop_beg']},{cl}{d['prop_beg']}/MAX(1,{a['propco_amort_qtrs']}-({cl}$5-{p3q}-1))),0)"
        ),
        FMT_CURR_M,
        "sum",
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
    )
    write_ts_row(
        ws,
        d["prop_cash_int"],
        "PropCo Cash Interest Expense",
        "$M",
        "Post-RFS interest expensed on Income Statement",
        lambda q, cl, pl: f"={cl}{d['prop_beg']}*{prop_q_rate}*(1-IF({cl}$5<{p1q},1,IF({cl}$5<{p3q},0.5,0)))",
        FMT_CURR_M,
        "sum",
    )

    add_section_row(ws, r, "2. GPU-Backed Delayed Draw Term Loan (DDTL / SPV Compute Tranche)")
    r += 1
    ddtl_q_rate = f"(({a['base_sofr']}+({a['ddtl_spread_bps']}+{a['scen_spread_bps']})/10000)/4)"
    ddtl_am_q = a["ddtl_amort_qtrs"]

    d["ddtl_beg"] = r
    r += 1
    d["ddtl_draw"] = r
    r += 1
    d["ddtl_repay"] = r
    r += 1
    d["ddtl_end"] = r
    r += 1
    d["ddtl_cash_int"] = r
    r += 2

    write_ts_row(
        ws,
        d["ddtl_beg"],
        "Beginning GPU DDTL SPV Debt",
        "$M",
        "Prior quarter ending balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{d['ddtl_end']}",
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        d["ddtl_draw"],
        "Plus: DDTL Draws Against Net Unprepaid IT CapEx",
        "$M",
        "Advance Rate % x Unprepaid Hardware Additions",
        lambda q, cl, pl: (
            f"=IF({a['has_opco']}=0,0,'05_CapEx_Depreciation'!{cl}{x['tot_it_add']}*(1-IF({a['is_token_mode']}=1,0,{a['committed_share']}*{a['customer_prepay_pct']}))*{a['ddtl_advance_rate']})"
        ),
        FMT_CURR_M,
        "sum",
    )

    def ddtl_rep_f(q1: int, cl: str, _pl: str | None) -> str:
        if q1 == 1:
            return "=0"
        terms = []
        for past_q in range(max(1, q1 - 24), q1):
            lag = q1 - past_q
            terms.append(f"IF({lag}<={ddtl_am_q},{q_col(past_q)}{d['ddtl_draw']},0)")
        return f"=MIN({cl}{d['ddtl_beg']}+{cl}{d['ddtl_draw']},({'+'.join(terms)})/{ddtl_am_q})"

    write_ts_row(
        ws,
        d["ddtl_repay"],
        "Less: Sculpted DDTL Principal Amortization",
        "$M",
        "Fully amortizes inside 5-yr contract window",
        ddtl_rep_f,
        FMT_CURR_M,
        "sum",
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
    )

    add_section_row(ws, r, "3. PropCo Perpetual Preferred Equity & Capitalized Debt Issuance Costs")
    r += 1
    pref_q_rate = f"({a['pref_pik_div_rate']}/4)"
    d["pref_beg"] = r
    r += 1
    d["pref_draw"] = r
    r += 1
    d["pref_pik"] = r
    r += 1
    d["pref_cash_div"] = r
    r += 1
    d["pref_end"] = r
    r += 1
    d["fees_paid"] = r
    r += 1
    d["fee_amort"] = r
    r += 1
    d["unamort_fees_end"] = r
    r += 2

    write_ts_row(
        ws,
        d["pref_beg"],
        "Beginning Perpetual Preferred Balance",
        "$M",
        "Prior quarter accreted balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{d['pref_end']}",
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        d["pref_draw"],
        "Plus: Preferred Equity Funding Draws",
        "$M",
        "Preferred % of Facility Build",
        lambda q, cl, pl: f"=('05_CapEx_Depreciation'!{cl}{x['raw_fac_spend']}+{cl}{d['cap_idc']})*{eff_pref_expr}",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        d["pref_pik"],
        "Plus: Preferred PIK Accrual (Construction Phase)",
        "$M",
        "Accretes non-cash through Phase-3 RFS",
        lambda q, cl, pl: f"=IF({cl}$5<={p3q},{cl}{d['pref_beg']}*{pref_q_rate},0)",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        d["pref_cash_div"],
        "Preferred Cash Dividend Paid (Post-Stabilization)",
        "$M",
        "Paid in cash post-Phase-3 RFS",
        lambda q, cl, pl: f"=IF({cl}$5>{p3q},{cl}{d['pref_beg']}*{pref_q_rate},0)",
        FMT_CURR_M,
        "sum",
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
    )

    def fee_am_f(q1: int, cl: str, pl: str | None) -> str:
        fa_q = a["fee_amort_qtrs"]
        terms = [f"IF({q1 - pq}<{fa_q},{q_col(pq)}{d['fees_paid']},0)" for pq in range(max(1, q1 - 24), q1 + 1)]
        avail = f"{cl}{d['fees_paid']}" if q1 == 1 else f"({pl}{d['unamort_fees_end']}+{cl}{d['fees_paid']})"
        return f"=MIN({avail},({'+'.join(terms)})/{fa_q})"

    write_ts_row(
        ws,
        d["fee_amort"],
        "Non-Cash Debt Issuance Cost Amortization",
        "$M",
        "Amortized over 20 quarters",
        fee_am_f,
        FMT_CURR_M,
        "sum",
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
    )

    add_section_row(ws, r, "4. Consolidated Debt Summary & External Lender Credit / Covenant Ratios")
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
    )
    r += 1

    # Placeholders populated after 10_Three_Statements is built
    d["cfads"] = r
    r += 1
    d["dscr"] = r
    r += 1
    d["debt_yield"] = r
    r += 1
    d["ltv_ppe"] = r
    r += 1
    d["rpo_ddtl_cov"] = r


def build_three_statements_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("10_Three_Statements")
    setup_timeseries_headers(
        ws,
        "10. Integrated Three Financial Statements, Working Capital & REIT FFO/AFFO",
        "GAAP & Burdened Compute P&L, Zero-Circularity Cash Flow Statement, Fully Reconciled Balance Sheet (A = L + E) & AFFO",
    )
    f: dict[str, int] = {}
    ref["fin"] = f
    a = ref["assump"]
    x = ref["capex"]
    rv = ref["rev"]
    o = ref["opex"]
    d = ref["debt"]

    r = 6
    add_section_row(ws, r, "1. Consolidated Income Statement (GAAP & Economic Margin Reconciliation)")
    r += 1
    f["rev"] = write_ts_row(
        ws,
        r,
        "Total Revenue",
        "$M",
        "From 07_Revenue_RPO",
        lambda q, cl, pl: f"='07_Revenue_RPO'!{cl}{rv['tot_rev']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1
    f["cash_cogs"] = write_ts_row(
        ws,
        r,
        "Direct Data Center Cash Cost of Revenue",
        "$M",
        "Power, water, colo rent, site staff, RMA, prop tax",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['direct_cash_cogs']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["fac_da"] = write_ts_row(
        ws,
        r,
        "Facility & Power Installation D&A (in GAAP COGS)",
        "$M",
        "CoreWeave / APLD GAAP COGS convention",
        lambda q, cl, pl: f"='05_CapEx_Depreciation'!{cl}{x['fac_book_da']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["gaap_gp"] = write_ts_row(
        ws,
        r,
        "GAAP Gross Profit (Excl. Server/GPU D&A)",
        "$M",
        "Revenue - Direct Cash COGS - Facility D&A",
        lambda q, cl, pl: f"={cl}{f['rev']}-{cl}{f['cash_cogs']}-{cl}{f['fac_da']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1
    f["gaap_gm_pct"] = write_ts_row(
        ws,
        r,
        "  GAAP Gross Margin %",
        "%",
        "Peer-reported unburdened gross margin",
        lambda q, cl, pl: f"=IFERROR({cl}{f['gaap_gp']}/{cl}{f['rev']},0)",
        FMT_PCT,
        "avg",
    )
    r += 1
    f["it_da"] = write_ts_row(
        ws,
        r,
        "Server, GPU, Switch & Storage Book D&A",
        "$M",
        "4/5/6-yr straight-line hardware D&A",
        lambda q, cl, pl: f"='05_CapEx_Depreciation'!{cl}{x['it_book_da']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["burd_gp"] = write_ts_row(
        ws,
        r,
        "True Burdened Compute Gross Profit (Memo)",
        "$M",
        "GAAP Gross Profit - Server/GPU/Networking D&A",
        lambda q, cl, pl: f"={cl}{f['gaap_gp']}-{cl}{f['it_da']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1
    f["burd_gm_pct"] = write_ts_row(
        ws,
        r,
        "  True Burdened Compute Gross Margin %",
        "%",
        "True unit infrastructure gross margin",
        lambda q, cl, pl: f"=IFERROR({cl}{f['burd_gp']}/{cl}{f['rev']},0)",
        FMT_PCT,
        "avg",
    )
    r += 1
    f["sre_exp"] = write_ts_row(
        ws,
        r,
        "Platform SRE & Cloud Engineering (Tech & Infra)",
        "$M",
        "Non-D&A Tech & Infrastructure opex",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['sre_staff']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["rd_exp"] = write_ts_row(
        ws,
        r,
        "Research & Development (R&D)",
        "$M",
        "From 08_OpEx_Leases",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['rd_exp']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["sga_exp"] = write_ts_row(
        ws,
        r,
        "Sales, General & Administrative (SG&A)",
        "$M",
        "From 08_OpEx_Leases",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['sga_exp']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["site_noi"] = write_ts_row(
        ws,
        r,
        "Site Net Operating Income (NOI — Memo)",
        "$M",
        "Revenue - Direct Data Center Cash COGS",
        lambda q, cl, pl: f"={cl}{f['rev']}-{cl}{f['cash_cogs']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["adj_ebitda"] = write_ts_row(
        ws,
        r,
        "Adjusted EBITDA",
        "$M",
        "Site NOI - SRE - R&D - SG&A",
        lambda q, cl, pl: f"={cl}{f['site_noi']}-SUM({cl}{f['sre_exp']}:{cl}{f['sga_exp']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1
    f["ebitda_pct"] = write_ts_row(
        ws,
        r,
        "  Adjusted EBITDA Margin %",
        "%",
        "Adjusted EBITDA / Revenue",
        lambda q, cl, pl: f"=IFERROR({cl}{f['adj_ebitda']}/{cl}{f['rev']},0)",
        FMT_PCT,
        "avg",
    )
    r += 1
    f["ebit"] = write_ts_row(
        ws,
        r,
        "Operating Income (GAAP EBIT)",
        "$M",
        "Burdened Gross Profit - SRE - R&D - SG&A",
        lambda q, cl, pl: f"={cl}{f['burd_gp']}-SUM({cl}{f['sre_exp']}:{cl}{f['sga_exp']})",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1
    f["cash_int"] = write_ts_row(
        ws,
        r,
        "Cash Interest Expense",
        "$M",
        "PropCo + GPU DDTL cash interest",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['tot_cash_int']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["fee_amort"] = write_ts_row(
        ws,
        r,
        "Amortization of Debt Issuance Costs",
        "$M",
        "From 09_Debt_Preferred",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['fee_amort']}",
        FMT_CURR_M,
        "sum",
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
    )
    r += 1

    # Book NOL, Tax NOL, Cash Tax, Deferred Tax, Book Tax Provision
    f["book_nol_end"] = r
    r += 1
    f["tax_ebt"] = r
    r += 1
    f["tax_nol_end"] = r
    r += 1
    f["cash_tax"] = r
    r += 1
    f["def_tax"] = r
    r += 1
    f["book_tax"] = r
    r += 1
    f["dtl_end"] = r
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
    )
    write_ts_row(
        ws,
        f["tax_ebt"],
        "  Memo: Taxable Income Pre-NOL (MACRS/Bonus Basis)",
        "$M",
        "Adj. EBITDA - Tax D&A - Interest - Fee Amort",
        lambda q, cl, pl: (
            f"={cl}{f['adj_ebitda']}-'05_CapEx_Depreciation'!{cl}{x['tax_da']}-{cl}{f['cash_int']}-{cl}{f['fee_amort']}"
        ),
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        f["tax_nol_end"],
        "  Memo: Ending Cash-Tax NOL Carryforward",
        "$M",
        "Generated by Year-1 Bonus & MACRS depreciation",
        lambda q, cl, pl: (
            f"=MAX(0,-{cl}{f['tax_ebt']})" if q == 1 else f"=MAX(0,{pl}{f['tax_nol_end']}-{cl}{f['tax_ebt']})"
        ),
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        f["cash_tax"],
        "  Current Cash Income Taxes Paid",
        "$M",
        "Tax Rate x Taxable Income after Cash-Tax NOL",
        lambda q, cl, pl: (
            f"=MAX(0,{cl}{f['tax_ebt']})*{a['corp_tax_rate']}"
            if q == 1
            else f"=MAX(0,{cl}{f['tax_ebt']}-{pl}{f['tax_nol_end']})*{a['corp_tax_rate']}"
        ),
        FMT_CURR_M,
        "sum",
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
    )
    r += 1
    f["pref_div_tot"] = write_ts_row(
        ws,
        r,
        "Less: Preferred Dividends (PIK + Cash)",
        "$M",
        "From 09_Debt_Preferred",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['pref_pik']}+'09_Debt_Preferred'!{cl}{d['pref_cash_div']}",
        FMT_CURR_M,
        "sum",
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
    )
    r += 2

    # Working Capital (AR & OpEx AP)
    add_section_row(ws, r, "2. Working Capital & Statement of Cash Flows")
    r += 1
    f["ar_end"] = write_ts_row(
        ws,
        r,
        "Ending Accounts Receivable (Net of Prepays)",
        "$M",
        "Cash-Billed Revenue x AR_Days / 91.25",
        lambda q, cl, pl: f"='07_Revenue_RPO'!{cl}{rv['cash_billed_rev']}*{a['ar_days']}/91.25",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["ap_end"] = write_ts_row(
        ws,
        r,
        "Ending Operating Accounts Payable",
        "$M",
        "Total Cash Costs x AP_Days / 91.25",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['tot_cash_costs']}*{a['ap_days']}/91.25",
        FMT_CURR_M,
        "end",
    )
    r += 1

    f["cfo_wc"] = write_ts_row(
        ws,
        r,
        "Working Capital & Deferred Revenue Cash Impact",
        "$M",
        "-dAR + dAP + dDeferred_Revenue (Customer Prepays)",
        lambda q, cl, pl: (
            f"=-{cl}{f['ar_end']}+{cl}{f['ap_end']}+'07_Revenue_RPO'!{cl}{rv['def_end']}"
            if q == 1
            else f"=-({cl}{f['ar_end']}-{pl}{f['ar_end']})+({cl}{f['ap_end']}-{pl}{f['ap_end']})+('07_Revenue_RPO'!{cl}{rv['def_end']}-'07_Revenue_RPO'!{pl}{rv['def_end']})"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["cfo"] = write_ts_row(
        ws,
        r,
        "Cash Flow from Operating Activities (CFO)",
        "$M",
        "Net Income + Book D&A + Fee Amort + Def Tax + WC/Prepays",
        lambda q, cl, pl: (
            f"={cl}{f['net_inc']}+{cl}{f['fac_da']}+{cl}{f['it_da']}+{cl}{f['fee_amort']}+{cl}{f['def_tax']}+{cl}{f['cfo_wc']}"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1
    f["cfi"] = write_ts_row(
        ws,
        r,
        "Cash Flow from Investing Activities (CFI)",
        "$M",
        "-(Cash Facility CapEx + Cash IT CapEx)",
        lambda q, cl, pl: (
            f"=-('05_CapEx_Depreciation'!{cl}{x['tot_fac_capex']}+'05_CapEx_Depreciation'!{cl}{x['cash_it_capex']})"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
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
    )
    r += 1

    f["debt_pref_cff"] = write_ts_row(
        ws,
        r,
        "Net Debt & Preferred Financing Cash Flows",
        "$M",
        "PropCo + DDTL net draws - Fees + Pref draws - Pref cash div",
        lambda q, cl, pl: (
            f"='09_Debt_Preferred'!{cl}{d['prop_draw']}-'09_Debt_Preferred'!{cl}{d['prop_repay']}"
            f"+'09_Debt_Preferred'!{cl}{d['ddtl_draw']}-'09_Debt_Preferred'!{cl}{d['ddtl_repay']}"
            f"-'09_Debt_Preferred'!{cl}{d['fees_paid']}+'09_Debt_Preferred'!{cl}{d['pref_draw']}-'09_Debt_Preferred'!{cl}{d['pref_cash_div']}"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1

    f["cash_beg"] = r
    r += 1
    f["pre_eq_cash"] = r
    r += 1
    f["eq_issued"] = r
    r += 1
    f["eq_dist"] = r
    r += 1
    f["cff"] = r
    r += 1
    f["net_ch_cash"] = r
    r += 1
    f["cash_end_cfs"] = r
    r += 2

    write_ts_row(
        ws,
        f["cash_beg"],
        "Beginning Cash & Cash Equivalents",
        "$M",
        "Opening cash balance",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{f['cash_end_cfs']}",
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        f["pre_eq_cash"],
        "  Pre-Common-Equity Cash Balance (Non-Circular)",
        "$M",
        "Beg Cash + CFO + CFI + Net Debt/Pref CFF",
        lambda q, cl, pl: f"={cl}{f['cash_beg']}+{cl}{f['cfo']}+{cl}{f['cfi']}+{cl}{f['debt_pref_cff']}",
        FMT_CURR_M,
        "end",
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
    )
    write_ts_row(
        ws,
        f["eq_dist"],
        "Less: Excess Cash Distributions to Common Equity",
        "$M",
        "Sweeps surplus cash above threshold post-Phase-3 ramp",
        lambda q, cl, pl: (
            f"=IF(AND({cl}$5>{a['eff_p3_rfs_q']}+2,{cl}{f['pre_eq_cash']}>{a['cash_sweep_threshold_m']}),({cl}{f['pre_eq_cash']}-{a['cash_sweep_threshold_m']})*{a['common_dist_sweep_pct']},0)"
        ),
        FMT_CURR_M,
        "sum",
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
    )

    # Section 3: Balance Sheet
    add_section_row(ws, r, "3. Consolidated Balance Sheet (Assets = Liabilities + Equity)")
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
    )
    r += 1
    f["bs_ar"] = write_ts_row(
        ws, r, "Accounts Receivable", "$M", "Billed AR", lambda q, cl, pl: f"={cl}{f['ar_end']}", FMT_CURR_M, "end"
    )
    r += 1
    f["bs_vdep"] = write_ts_row(
        ws,
        r,
        "Equipment Vendor Prepayments & Deposits",
        "$M",
        "From 05_CapEx_Depreciation",
        lambda q, cl, pl: f"='05_CapEx_Depreciation'!{cl}{x['vend_dep_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_fac_ppe"] = write_ts_row(
        ws,
        r,
        "Net Facility PP&E (incl. CIP & Capitalized IDC)",
        "$M",
        "From 05_CapEx_Depreciation",
        lambda q, cl, pl: f"='05_CapEx_Depreciation'!{cl}{x['fac_ppe_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_it_ppe"] = write_ts_row(
        ws,
        r,
        "Net IT / GPU Hardware PP&E",
        "$M",
        "From 05_CapEx_Depreciation",
        lambda q, cl, pl: f"='05_CapEx_Depreciation'!{cl}{x['it_ppe_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_rou"] = write_ts_row(
        ws,
        r,
        "Operating Lease Right-of-Use (ROU) Asset",
        "$M",
        "From 08_OpEx_Leases (ASC 842)",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['rou_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_fees"] = write_ts_row(
        ws,
        r,
        "Unamortized Debt Issuance Costs",
        "$M",
        "From 09_Debt_Preferred",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['unamort_fees_end']}",
        FMT_CURR_M,
        "end",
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
    )
    r += 1
    f["bs_capex_ap"] = write_ts_row(
        ws,
        r,
        "Unpaid CapEx Accounts Payable",
        "$M",
        "From 05_CapEx_Depreciation",
        lambda q, cl, pl: f"='05_CapEx_Depreciation'!{cl}{x['capex_ap_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_def_rev"] = write_ts_row(
        ws,
        r,
        "Deferred Revenue (Customer Prepayments)",
        "$M",
        "From 07_Revenue_RPO",
        lambda q, cl, pl: f"='07_Revenue_RPO'!{cl}{rv['def_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_lease_l"] = write_ts_row(
        ws,
        r,
        "Operating Lease Liability (ASC 842)",
        "$M",
        "From 08_OpEx_Leases",
        lambda q, cl, pl: f"='08_OpEx_Leases'!{cl}{o['lease_liab_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_prop_d"] = write_ts_row(
        ws,
        r,
        "PropCo Senior Facility Debt",
        "$M",
        "From 09_Debt_Preferred",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['prop_end']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    f["bs_ddtl_d"] = write_ts_row(
        ws,
        r,
        "GPU DDTL SPV Debt",
        "$M",
        "From 09_Debt_Preferred",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['ddtl_end']}",
        FMT_CURR_M,
        "end",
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
    )
    r += 1

    f["bs_pref"] = write_ts_row(
        ws,
        r,
        "Perpetual Preferred Equity",
        "$M",
        "Accreted preferred balance",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['pref_end']}",
        FMT_CURR_M,
        "end",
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
        "max",
        is_subtotal=True,
    )
    r += 2

    # Section 4: REIT / PropCo FFO & AFFO
    add_section_row(ws, r, "4. REIT / PropCo Supplemental Cash Flow Metrics (FFO & AFFO)")
    r += 1
    f["ffo"] = write_ts_row(
        ws,
        r,
        "Funds From Operations (FFO)",
        "$M",
        "GAAP Net Income + Real Estate / Facility D&A",
        lambda q, cl, pl: f"={cl}{f['net_inc']}+{cl}{f['fac_da']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    f["affo"] = write_ts_row(
        ws,
        r,
        "Adjusted Funds From Operations (AFFO)",
        "$M",
        "FFO - Recurring Maintenance CapEx",
        lambda q, cl, pl: f"={cl}{f['ffo']}-'05_CapEx_Depreciation'!{cl}{x['maint_capex']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )

    # Finalize Lender Covenant rows on 09_Debt_Preferred
    ws_d = wb["09_Debt_Preferred"]
    write_ts_row(
        ws_d,
        d["cfads"],
        "Cash Flow Available for Debt Service (CFADS)",
        "$M",
        "Adj. EBITDA - Cash Taxes - Maintenance CapEx",
        lambda q, cl, pl: (
            f"='10_Three_Statements'!{cl}{f['adj_ebitda']}-'10_Three_Statements'!{cl}{f['cash_tax']}-'05_CapEx_Depreciation'!{cl}{x['maint_capex']}"
        ),
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    write_ts_row(
        ws_d,
        d["dscr"],
        "Consolidated Debt Service Coverage Ratio (DSCR)",
        "x",
        "CFADS / Total Cash Debt Service",
        lambda q, cl, pl: f"=IF({cl}{d['tot_debt_svc']}>0.05,{cl}{d['cfads']}/{cl}{d['tot_debt_svc']},0)",
        FMT_MULT,
        "avg",
    )
    write_ts_row(
        ws_d,
        d["debt_yield"],
        "Annualized Debt Yield (EBITDA / Total Debt)",
        "%",
        "4 x Quarterly Adj. EBITDA / Ending Total Debt",
        lambda q, cl, pl: (
            f"=IF({cl}{d['tot_debt_end']}>0.1,('10_Three_Statements'!{cl}{f['adj_ebitda']}*4)/{cl}{d['tot_debt_end']},0)"
        ),
        FMT_PCT,
        "end",
    )
    write_ts_row(
        ws_d,
        d["ltv_ppe"],
        "Total Debt to Net Property & Equipment (LTC/LTV)",
        "%",
        "Ending Total Debt / Ending Net PP&E",
        lambda q, cl, pl: (
            f"=IF('05_CapEx_Depreciation'!{cl}{x['tot_ppe_end']}>0.1,{cl}{d['tot_debt_end']}/'05_CapEx_Depreciation'!{cl}{x['tot_ppe_end']},0)"
        ),
        FMT_PCT,
        "end",
    )
    write_ts_row(
        ws_d,
        d["rpo_ddtl_cov"],
        "Unsatisfied RPO to GPU DDTL Debt Coverage",
        "x",
        "Ending RPO Backlog / Ending DDTL Debt",
        lambda q, cl, pl: f"=IF({cl}{d['ddtl_end']}>0.1,'07_Revenue_RPO'!{cl}{rv['rpo_end']}/{cl}{d['ddtl_end']},0)",
        FMT_MULT,
        "end",
    )


def build_valuation_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("11_Valuation_Returns")
    setup_timeseries_headers(
        ws,
        "11. Project & Sponsor Valuation, IRR, NPV, MOIC & Yield on Cost",
        "Unlevered Project & Levered Common Equity cash flow waterfalls, terminal value toggle & institutional return summary",
    )
    v: dict[str, Any] = {}
    ref["val"] = v
    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    d = ref["debt"]
    f = ref["fin"]

    r = 6
    add_section_row(ws, r, "1. Unlevered Project & Levered Sponsor Equity Cash Flow Waterfalls")
    r += 1

    v["unlev_op_cf"] = write_ts_row(
        ws,
        r,
        "Unlevered Operating Cash Flow (NOPAT + D&A + WC)",
        "$M",
        "EBIT*(1-Tax) + Book D&A + Working Cap / Prepay Delta",
        lambda q, cl, pl: (
            f"='10_Three_Statements'!{cl}{f['ebit']}-MAX(0,'10_Three_Statements'!{cl}{f['ebit']})*{a['corp_tax_rate']}+'05_CapEx_Depreciation'!{cl}{x['tot_book_da']}+'10_Three_Statements'!{cl}{f['cfo_wc']}"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    v["unlev_capex"] = write_ts_row(
        ws,
        r,
        "Less: Total Cash Capital Expenditures",
        "$M",
        "From Cash Flow from Investing (CFI)",
        lambda q, cl, pl: f"='10_Three_Statements'!{cl}{f['cfi']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1

    # Terminal Enterprise Value in Q40 (col BB)
    y10_noi = f"'10_Three_Statements'!{fy_col(10)}{f['site_noi']}"
    y10_ebitda = f"'10_Three_Statements'!{fy_col(10)}{f['adj_ebitda']}"
    q40 = q_col(40)
    salvage_expr = f"('05_CapEx_Depreciation'!{q40}{x['fac_ppe_end']}*0.80+('04_Capacity_Space_Power'!{q40}{c['g1_tot_mw']}*{s['it_capex_per_mw']}+'04_Capacity_Space_Power'!{q40}{c['g2_tot_mw']}*{s['it_capex_per_mw_g2']})*{a['hw_salvage_pct']})"
    term_ev_expr = f"IF({a['terminal_method']}=2,{salvage_expr},IF({a['is_pure_propco']}=1,{y10_noi}/{a['exit_cap_rate']},{y10_ebitda}*{a['exit_ebitda_mult']}))"

    v["term_ev_row"] = write_ts_row(
        ws,
        r,
        "Terminal Enterprise Value at Q40 Exit",
        "$M",
        "Exit Cap Rate (PropCo), EV/EBITDA (OpCo), or Salvage",
        lambda q, cl, pl: f"={term_ev_expr}" if q == 40 else "=0",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    v["unlev_tot_cf"] = write_ts_row(
        ws,
        r,
        "Total Unlevered Project Cash Flow",
        "$M",
        "Unlevered FCF + Terminal Enterprise Value",
        lambda q, cl, pl: f"={cl}{v['unlev_op_cf']}+{cl}{v['unlev_capex']}+{cl}{v['term_ev_row']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
    )
    r += 2

    v["lev_contrib"] = write_ts_row(
        ws,
        r,
        "Sponsor Common Equity Contributions",
        "$M",
        "Negative cash outflow when funding build/cures",
        lambda q, cl, pl: f"=-'10_Three_Statements'!{cl}{f['eq_issued']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    v["lev_dist"] = write_ts_row(
        ws,
        r,
        "Interim Common Cash Distributions",
        "$M",
        "Quarterly cash sweep distributions",
        lambda q, cl, pl: f"='10_Three_Statements'!{cl}{f['eq_dist']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1

    pref_payoff = f"IF('09_Debt_Preferred'!D{d['pref_draw']}>0,MAX('09_Debt_Preferred'!{q40}{d['pref_end']},'09_Debt_Preferred'!D{d['pref_draw']}*{a['pref_moic_floor']}),0)"
    net_eq_exit = f"MAX(0,{q40}{v['term_ev_row']}+'10_Three_Statements'!{q40}{f['bs_cash']}-'09_Debt_Preferred'!{q40}{d['tot_debt_end']}-{pref_payoff})"

    v["lev_exit_eq"] = write_ts_row(
        ws,
        r,
        "Net Exit Equity Proceeds (After Debt & Preferred Floor)",
        "$M",
        "Terminal EV + Cash - Debt - MAX(Pref Accreted, MOIC Floor)",
        lambda q, cl, pl: f"={net_eq_exit}" if q == 40 else "=0",
        FMT_CURR_M,
        "sum",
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
    )
    r += 2

    # Section 2: Return & Underwriting KPI Block (Cols A..D, rows r+)
    add_section_row(ws, r, "2. Institutional Return & Underwriting Summary (Unlevered vs. Levered)", 8)
    r += 1
    q_rng_u = f"{q_col(1)}{v['unlev_tot_cf']}:{q_col(40)}{v['unlev_tot_cf']}"
    q_rng_l = f"{q_col(1)}{v['lev_tot_cf']}:{q_col(40)}{v['lev_tot_cf']}"
    q_wacc = f"((1+{a['wacc']})^0.25-1)"
    q_ke = f"((1+{a['cost_of_equity']})^0.25-1)"

    init_capex_3yr = f"(SUM('05_CapEx_Depreciation'!{fy_col(1)}{x['tot_fac_capex']}:{fy_col(3)}{x['tot_fac_capex']})+SUM('05_CapEx_Depreciation'!{fy_col(1)}{x['it_g1_add']}:{fy_col(3)}{x['it_g1_add']}))"
    y3_noi = f"'10_Three_Statements'!{fy_col(3)}{f['site_noi']}"

    kpis = [
        ("unlev_irr", "Unlevered Project IRR (Annualized)", "%", f"=IFERROR((1+IRR({q_rng_u}))^4-1,0)", FMT_PCT),
        ("unlev_npv", "Unlevered Project NPV (@ WACC)", "$M", f"=NPV({q_wacc},{q_rng_u})", FMT_CURR_M),
        (
            "unlev_moic",
            "Unlevered Project MOIC",
            "x",
            f"=IFERROR((D{v['unlev_op_cf']}+D{v['term_ev_row']})/(-D{v['unlev_capex']}),0)",
            FMT_MULT,
        ),
        ("lev_irr", "Levered Sponsor Equity IRR (Annualized)", "%", f"=IFERROR((1+IRR({q_rng_l}))^4-1,0)", FMT_PCT),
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
            "Levered Equity Payback Period (Post-RFS)",
            "Years",
            f'=COUNTIF({q_col(1)}{v["cum_lev_cf"]}:{q_col(40)}{v["cum_lev_cf"]},"<0")/4',
            FMT_DEC_2,
        ),
    ]
    for k_id, k_lbl, k_u, k_f, k_fmt in kpis:
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, k_lbl, bold=True, border=BORDER_GRID)
        write_cell(ws, r, 2, k_u, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 3, "40-Quarter DCF / Waterfall", border=BORDER_GRID).font = FONT_NOTE
        write_cell(ws, r, 4, k_f, num_fmt=k_fmt, bold=True, fill=FILL_SUBTOTAL, border=BORDER_GRID)
        v[k_id] = f"'11_Valuation_Returns'!$D${r}"
        r += 1
