"""Builders for Capacity & Power, CapEx & D&A, and Unit Economics tabs."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from benchmark_finance import gpu_balance_formula, property_balance_formula
from contracts import ACCOUNTING, PHYSICS, ValidationRule, WorkbookRegistry, demand_utilization_formula, qsheet
from model_data import CHIP_CATALOG
from start_here import _set_internal_link
from workbook_navigation import active_case_caption
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    FILL_COL_HDR,
    FILL_SUBTOTAL,
    FILL_ZEBRA,
    FMT_CURR_2,
    FMT_CURR_3,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_PCT,
    FONT_SUBTITLE,
    FONT_TBL_HDR,
    HT_DATA_ROW,
    HT_TBL_HDR,
    add_section_row,
    q_col,
    set_row_height,
    setup_timeseries_headers,
    style_banner,
    write_cell,
    write_ts_row,
)

SH_SPECS = "Chip & Cooling Specs"
SH_PRENTP = "Pre-NTP & Queue Security"
SH_CAP = "Capacity & Power"
SH_CAPEX = "CapEx & D&A"
SH_UNIT = "Unit Economics"
SH_REV = "Revenue & RPO"
SH_DEBT = "Debt & Preferred"
SPEC_CHIP_START_ROW = 6
SPEC_CHIP_END_ROW = SPEC_CHIP_START_ROW + len(CHIP_CATALOG) - 1
RULE_NONNEG = ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive amount.")


def retrofit_cdu_count_formula(racks: str, rack_kw: str) -> str:
    """Allocate whole racks to each fallback cooling unit at its nameplate rating."""
    rating = PHYSICS.retrofit_cdu_rating_kw
    return f"IF(OR({rack_kw}<=0,{rack_kw}>{rating}),0,ROUNDUP({racks}/INT({rating}/{rack_kw}),0))"


def build_capacity_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_CAP)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Physical Capacity, Space, Cooling & Metered Power Schedule",
        "When can capacity go live? Open outline level 2 to show quarters, then select Quarterly. Level 1 returns to annual.",
        reg=reg,
    )
    c_map: dict[str, int] = {}
    ref["cap"] = c_map
    a = ref["assump"]
    s = ref["specs"]
    qi = f"${reg.q_header_row(SH_CAP)}" if reg is not None else "$5"

    r = 6
    add_section_row(ws, r, "1. Modular Data Center Energization & Megawatt Envelope", reg=reg)
    r += 1
    dcc = a["campus_dc_count"]
    p1m_tot = f"({dcc}*{a['phase1_mw']})"
    p2m_tot = f"({dcc}*{a['phase2_mw']})"
    p3m_tot = f"({dcc}*{a['phase3_mw']})"
    lease_term = f"MAX(1,{a['colo_lease_term_qtrs']})"
    leased_mode = a["is_leased_colo"]

    def active_phase(quarter: str, rfs: str, phase_mw: str) -> str:
        """Return capacity within its service window and, when leased, its host term."""
        return f"=IF(AND({quarter}>={rfs},OR({leased_mode}=0,{quarter}<{rfs}+{lease_term})),{phase_mw},0)"

    c_map["p1_mw"] = write_ts_row(
        ws,
        r,
        "Phase 1 Active Critical IT Capacity",
        "MW",
        "Live from RFS while the host lease covers service",
        lambda q, cl, pl: active_phase(f"{cl}{qi}", a["eff_p1_rfs_q"], p1m_tot),
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="p1_mw",
    )
    r += 1
    c_map["p2_mw"] = write_ts_row(
        ws,
        r,
        "Phase 2 Active Critical IT Capacity",
        "MW",
        "Live from RFS while the host lease covers service",
        lambda q, cl, pl: active_phase(f"{cl}{qi}", a["eff_p2_rfs_q"], p2m_tot),
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="p2_mw",
    )
    r += 1
    c_map["p3_mw"] = write_ts_row(
        ws,
        r,
        "Phase 3 Active Critical IT Capacity",
        "MW",
        "Live from RFS while the host lease covers service",
        lambda q, cl, pl: active_phase(f"{cl}{qi}", a["eff_p3_rfs_q"], p3m_tot),
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="p3_mw",
    )
    r += 1
    c_map["active_it_mw"] = write_ts_row(
        ws,
        r,
        "Total Energized Critical IT Load",
        "MW",
        "Sum of Phases 1-3",
        lambda q, cl, pl: f"=SUM({cl}{c_map['p1_mw']}:{cl}{c_map['p3_mw']})",
        FMT_DEC_1,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="cap",
        key="active_it_mw",
    )
    r += 1
    c_map["eff_pue"] = r
    r += 1
    c_map["utility_mw"] = r
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "2. Fleet Generation Cohorts (Gen-1 Initial vs. Gen-2 Mid-Life Refresh)", reg=reg)
    r += 1
    ct_q = a["contract_term_qtrs"]
    ref_on = a["enable_yr6_refresh"]
    has_op = a["has_opco"]

    c_map["g1_in_mw"] = write_ts_row(
        ws,
        r,
        "Gen-1 Fleet MW — Under Initial Committed Contract",
        "MW",
        "Active within initial contract window",
        lambda q, cl, pl: (
            f"=IF({has_op}=0,0,"
            f"IF({cl}{qi}<{a['eff_p1_rfs_q']}+{ct_q},{cl}{c_map['p1_mw']},0)"
            f"+IF({cl}{qi}<{a['eff_p2_rfs_q']}+{ct_q},{cl}{c_map['p2_mw']},0)"
            f"+IF({cl}{qi}<{a['eff_p3_rfs_q']}+{ct_q},{cl}{c_map['p3_mw']},0))"
        ),
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="g1_in_mw",
    )
    r += 1
    c_map["g1_post_mw"] = write_ts_row(
        ws,
        r,
        "Gen-1 Fleet MW — Secondary / Post-Contract Run-Off",
        "MW",
        "Active only if Yr-6 Refresh = OFF",
        lambda q, cl, pl: f"=IF(OR({has_op}=0,{ref_on}=1),0,{cl}{c_map['active_it_mw']}-{cl}{c_map['g1_in_mw']})",
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="g1_post_mw",
    )
    r += 1
    c_map["g1_tot_mw"] = write_ts_row(
        ws,
        r,
        "Total Gen-1 Active IT MW",
        "MW",
        "In-contract + Secondary Gen-1",
        lambda q, cl, pl: f"={cl}{c_map['g1_in_mw']}+{cl}{c_map['g1_post_mw']}",
        FMT_DEC_1,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="cap",
        key="g1_tot_mw",
    )
    r += 1
    c_map["g2_tot_mw"] = write_ts_row(
        ws,
        r,
        "Total Gen-2 Refreshed Active IT MW",
        "MW",
        "Replaces Gen-1 after Contract 1 when Refresh=ON",
        lambda q, cl, pl: f"=IF(OR({has_op}=0,{ref_on}=0),0,{cl}{c_map['active_it_mw']}-{cl}{c_map['g1_tot_mw']})",
        FMT_DEC_1,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="cap",
        key="g2_tot_mw",
    )
    r += 1

    # Backfill MW-weighted Effective PUE & Total Provisioned Utility Power using Gen-1 & Gen-2 active IT MW
    write_ts_row(
        ws,
        c_map["eff_pue"],
        "Effective Facility PUE",
        "PUE",
        "MW-weighted Gen-1 / Gen-2 PUE from Cooling Resolver",
        lambda q, cl, pl: (
            f"=IF({cl}{c_map['active_it_mw']}=0,0,"
            f"IF({has_op}=1,({cl}{c_map['g1_tot_mw']}*{s['eff_pue']}+{cl}{c_map['g2_tot_mw']}*{s['eff_pue_g2']})/{cl}{c_map['active_it_mw']},{s['eff_pue']}))"
        ),
        FMT_DEC_2,
        "end",
        reg=reg,
        ns="cap",
        key="eff_pue",
    )
    write_ts_row(
        ws,
        c_map["utility_mw"],
        "Total Provisioned Utility Power",
        "MW",
        "Critical IT MW x Effective PUE (Gen-1 + Gen-2 weighted)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['eff_pue']}+{cl}{c_map['g2_tot_mw']}*{s['eff_pue_g2']},{cl}{c_map['active_it_mw']}*{s['eff_pue']})"
        ),
        FMT_DEC_1,
        "end",
        is_total=True,
        reg=reg,
        ns="cap",
        key="utility_mw",
    )
    c_map["g2_in_mw"] = write_ts_row(
        ws,
        r,
        "Gen-2 Fleet MW — Under Refresh Committed Contract",
        "MW",
        "Refresh contract window",
        lambda q, cl, pl: (
            f"=IF(OR({has_op}=0,{ref_on}=0),0,"
            f"IF(AND({cl}{qi}>={a['eff_p1_rfs_q']}+{ct_q},{cl}{qi}<{a['eff_p1_rfs_q']}+2*{ct_q}),{cl}{c_map['p1_mw']},0)"
            f"+IF(AND({cl}{qi}>={a['eff_p2_rfs_q']}+{ct_q},{cl}{qi}<{a['eff_p2_rfs_q']}+2*{ct_q}),{cl}{c_map['p2_mw']},0)"
            f"+IF(AND({cl}{qi}>={a['eff_p3_rfs_q']}+{ct_q},{cl}{qi}<{a['eff_p3_rfs_q']}+2*{ct_q}),{cl}{c_map['p3_mw']},0))"
        ),
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="g2_in_mw",
    )
    r += 1
    c_map["g2_post_mw"] = write_ts_row(
        ws,
        r,
        "Gen-2 Fleet MW — Post-Contract Secondary",
        "MW",
        "Active after second contract window",
        lambda q, cl, pl: f"=MAX(0,{cl}{c_map['g2_tot_mw']}-{cl}{c_map['g2_in_mw']})",
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="g2_post_mw",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "3. Space, Rack Positions, CDUs & Structural Footprint", reg=reg)
    r += 1
    # Mode 4 uses selected design SKU racks_per_mw (EC-10)
    c_map["compute_racks"] = write_ts_row(
        ws,
        r,
        "Deployed Compute Racks",
        "Racks",
        "Gen-1 + Gen-2 compute racks (or design racks in Mode 4)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}+{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']},"
            f"{cl}{c_map['active_it_mw']}*{s['racks_per_mw']})"
        ),
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="compute_racks",
    )
    r += 1

    # Non-zero CDUs on Tier-1 auto-retrofit + Mode-4 design CDU sizing + 0 CDUs on native air racks (EC-09 & EC-10)
    def cdu_f(_q1: int, cl: str, _pl: str | None) -> str:
        ct = a["cooling_tier_id"]
        g1_rk = f"(IF({has_op}=1,{cl}{c_map['g1_tot_mw']},{cl}{c_map['active_it_mw']})*{s['racks_per_mw']})"
        g2_rk = f"({cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']})"
        g1_ret = f"({s['rack_it_kw']}>{s['max_native_kw']})"
        g2_ret = f"({s['rack_it_kw_g2']}>{s['max_native_kw']})"
        cdu1 = (
            f"IF(OR({ct}>=3,AND({ct}=1,{g1_ret})),"
            f"IF({s['racks_per_cdu']}>0,ROUNDUP({g1_rk}/{s['racks_per_cdu']},0),"
            f"IF(AND({ct}=1,{g1_ret}),{retrofit_cdu_count_formula(g1_rk, s['rack_it_kw'])},0)),"
            f"IF(AND({ct}=2,{s['racks_per_cdu']}>0),ROUNDUP({g1_rk}*0.5,0),0))"
        )
        cdu2 = (
            f"IF({has_op}=0,0,IF(OR({ct}>=3,AND({ct}=1,{g2_ret})),"
            f"IF({s['racks_per_cdu_g2']}>0,ROUNDUP({g2_rk}/{s['racks_per_cdu_g2']},0),"
            f"IF(AND({ct}=1,{g2_ret}),{retrofit_cdu_count_formula(g2_rk, s['rack_it_kw_g2'])},0)),"
            f"IF(AND({ct}=2,{s['racks_per_cdu_g2']}>0),ROUNDUP({g2_rk}*0.5,0),0)))"
        )
        return f"={cdu1}+{cdu2}"

    c_map["cdus"] = write_ts_row(
        ws,
        r,
        "In-Row / Sidecar Liquid Cooling CDUs",
        "CDUs",
        "1.8MW in-row CDUs (DLC / Tier-1 retrofit) or L2A sidecars",
        cdu_f,
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="cdus",
    )
    r += 1
    c_map["spine_racks"] = write_ts_row(
        ws,
        r,
        "Network Spine, Storage & Management Racks",
        "Racks",
        "14% fabric/storage overhead rack positions",
        lambda q, cl, pl: f"={cl}{c_map['compute_racks']}*0.14",
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="spine_racks",
    )
    r += 1
    c_map["whitespace_sqft"] = write_ts_row(
        ws,
        r,
        "Required Data Hall White-Space Footprint",
        "SqFt",
        "Includes 1.25x ORW width, Gen-1/Gen-2 sidecar slots, CDUs & aisles",
        lambda q, cl, pl: (
            f"=(IF({has_op}=1,"
            f"{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}*{s['width_mult']}*(1+{s['sidecar_pen']})"
            f"+{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}*{s['width_mult_g2']}*(1+{s['sidecar_pen_g2']}),"
            f"{cl}{c_map['compute_racks']}*{s['width_mult']}*(1+{s['sidecar_pen']}))"
            f"+({cl}{c_map['cdus']}+{cl}{c_map['spine_racks']}))*{s['ws_sqft_rack']}"
        ),
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="whitespace_sqft",
    )
    r += 1
    c_map["gross_sqft"] = write_ts_row(
        ws,
        r,
        "Total Gross Facility Area (incl. MEP & Support)",
        "SqFt",
        "White-space + electrical/mechanical/cooling rooms",
        lambda q, cl, pl: f"={cl}{c_map['whitespace_sqft']}*(1+{s['mep_area_ratio']})",
        FMT_INT,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="cap",
        key="gross_sqft",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "4. Installed vs. Billable Accelerators, Metered Energy & Token Production", reg=reg)
    r += 1
    c_map["installed_chips"] = write_ts_row(
        ws,
        r,
        "Total Installed Physical Accelerators",
        "Chips",
        "Includes hot-spare / RMA buffer",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}*{s['chips_per_rack']}+{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}*{s['chips_per_rack_g2']},0)"
        ),
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="installed_chips",
    )
    r += 1
    c_map["billable_g1"] = write_ts_row(
        ws,
        r,
        "Billable Gen-1 Accelerators (Net of RMA Spares)",
        "Chips",
        "Installed Gen-1 x (1 - SpareBuffer%)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}*{s['chips_per_rack']}*(1-{a['rma_spare_buffer']}),0)"
        ),
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="billable_g1",
    )
    r += 1
    c_map["billable_g2"] = write_ts_row(
        ws,
        r,
        "Billable Gen-2 Accelerators (Net of RMA Spares)",
        "Chips",
        "Installed Gen-2 x (1 - SpareBuffer%)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}*{s['chips_per_rack_g2']}*(1-{a['rma_spare_buffer']}),0)"
        ),
        FMT_INT,
        "end",
        reg=reg,
        ns="cap",
        key="billable_g2",
    )
    r += 1
    c_map["billable_chips"] = write_ts_row(
        ws,
        r,
        "Total Billable Fleet Accelerators",
        "Chips",
        "Gen-1 + Gen-2 billable chips",
        lambda q, cl, pl: f"={cl}{c_map['billable_g1']}+{cl}{c_map['billable_g2']}",
        FMT_INT,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="cap",
        key="billable_chips",
    )
    r += 1
    spot_utilization = demand_utilization_formula(a["spot_base_util"], a["scen_util_delta"], 0.98)
    inference_utilization = demand_utilization_formula(a["inference_fleet_util"], a["scen_util_delta"], 0.9)
    c_map["spot_util"] = write_ts_row(
        ws,
        r,
        "Effective On-Demand / Spot Pool Utilization",
        "%",
        "0% means no demand. Other inputs are bounded at 0% to 98% after stress.",
        lambda q, cl, pl: f"={spot_utilization}",
        FMT_PCT,
        "avg",
        reg=reg,
        ns="cap",
        key="spot_util",
    )
    r += 1
    c_map["infer_util"] = write_ts_row(
        ws,
        r,
        "Effective Managed Inference Serving Utilization",
        "%",
        "0% means no demand. Other inputs are bounded at 0% to 90% after stress.",
        lambda q, cl, pl: f"={inference_utilization}",
        FMT_PCT,
        "avg",
        reg=reg,
        ns="cap",
        key="infer_util",
    )
    r += 1

    # Pre-register blended_util and utilized_it_mw so blended_util uses MWh-weighted agg="ratio" (EC-01)
    c_map["blended_util"] = r
    r += 1
    c_map["utilized_it_mw"] = r
    r += 1

    write_ts_row(
        ws,
        c_map["blended_util"],
        "Blended Active Fleet Utilization",
        "%",
        "MWh-weighted active fleet utilization",
        lambda q, cl, pl: (
            f"=IF({cl}{c_map['active_it_mw']}=0,0,MIN(0.98,MAX(0,IF({a['is_token_mode']}=1,{cl}{c_map['infer_util']},IF({has_op}=1,{a['committed_share']}+(1-{a['committed_share']})*{cl}{c_map['spot_util']},0.95)))))"
        ),
        FMT_PCT,
        "ratio",
        num_row=c_map["utilized_it_mw"],
        den_row=c_map["active_it_mw"],
        min_den=0.001,
        reg=reg,
        ns="cap",
        key="blended_util",
    )
    write_ts_row(
        ws,
        c_map["utilized_it_mw"],
        "Utilized Critical IT Load",
        "MW",
        "Active IT MW x Blended Utilization",
        lambda q, cl, pl: f"={cl}{c_map['active_it_mw']}*{cl}{c_map['blended_util']}",
        FMT_DEC_1,
        "end",
        reg=reg,
        ns="cap",
        key="utilized_it_mw",
    )

    lf_g1_expr = f"IF({a['is_token_mode']}=1,{s['infer_lf']},0.65*{s['train_lf']}+0.35*{s['infer_lf']})"
    lf_g2_expr = f"IF({a['is_token_mode']}=1,{s['infer_lf_g2']},0.65*{s['train_lf_g2']}+0.35*{s['infer_lf_g2']})"

    def metered_power(_quarter: int, column: str, _previous: str | None) -> str:
        """Apply a nameplate floor for the powered operator fleet only."""
        g1_power = f"{column}{c_map['g1_tot_mw']}*{s['eff_pue']}"
        g2_power = f"{column}{c_map['g2_tot_mw']}*{s['eff_pue_g2']}"
        utilization = f"{column}{c_map['blended_util']}"
        running = f"({g1_power}*{lf_g1_expr}+{g2_power}*{lf_g2_expr})*{utilization}"
        idle = f"({g1_power}+{g2_power})*{PHYSICS.powered_idle_it_load_ratio:g}"
        landlord = f"{column}{c_map['active_it_mw']}*{PHYSICS.propco_default_thermal_lf:g}*{s['eff_pue']}*{utilization}"
        return f"=IF({has_op}=1,MAX({running},{idle}),{landlord})*{PHYSICS.hours_per_quarter:g}"

    c_map["metered_mwh"] = write_ts_row(
        ws,
        r,
        "Metered Facility Electricity Consumption",
        "MWh",
        "Operating fleet draws at least 25% of nameplate IT power, plus facility overhead.",
        metered_power,
        FMT_INT,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="cap",
        key="metered_mwh",
    )
    r += 1
    c_map["tokens_bn"] = write_ts_row(
        ws,
        r,
        "Fleet Token Production Capacity (at Serving Util)",
        "Bn Tok",
        "Billable Chips x Eff_TPS x InferUtil x 7.884M sec/qtr",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,({cl}{c_map['billable_g1']}*{s['eff_tps']}+{cl}{c_map['billable_g2']}*{s['eff_tps_g2']})*{cl}{c_map['infer_util']}*2190*3600/1000000000,0)"
        ),
        FMT_DEC_1,
        "sum",
        is_total=True,
        reg=reg,
        ns="cap",
        key="tokens_bn",
    )

    r += 2
    c_map["horizon"] = r
    horizon = f"H{r}"
    write_cell(ws, r, 7, "Last local quarter")
    write_cell(ws, r, 8, PHYSICS.n_quarters)
    if reg is not None:
        reg.register_cell("cap", "horizon", SH_CAP, "H", r)
    positive_phase_dates = [f"IF({a[f'phase{i}_mw']}>0,{a[f'eff_p{i}_rfs_q']},41)" for i in range(1, 4)]
    first = f"MIN({','.join(positive_phase_dates)})"
    required_term = f"({ct_q}*IF(AND({ref_on}=1,{first}+{ct_q}<={horizon}),2,1))"
    write_cell(ws, r, 1, "Host Lease Coverage Gap")
    write_cell(ws, r, 2, "Quarters")
    write_cell(
        ws,
        r,
        3,
        f"=IF(AND({leased_mode}=1,{a['committed_share']}>0,{first}<={horizon}),MAX(0,{required_term}-{lease_term}),0)",
        num_fmt=FMT_INT,
    )
    ws.cell(r, 4, "Compute commitments extend past the configured host lease")
    if reg is not None:
        reg.register_cell("cap", "host_lease_gap", SH_CAP, "C", r, editable=False)
    c_map["host_lease_gap"] = r


def build_capex_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_CAPEX)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Capital Expenditures, Vendor Timing, Book D&A & Tax MACRS Schedule",
        "Separates PO vendor deposits, construction spend, RFS placed-in-service Book D&A (4/5/6-yr GPU toggle) & IRS MACRS/Bonus",
        reg=reg,
    )
    x_map: dict[str, int] = {}
    ref["capex"] = x_map
    a = ref["assump"]
    s = ref["specs"]
    qi = f"${reg.q_header_row(SH_CAPEX)}" if reg is not None else "$5"

    r = 6
    add_section_row(ws, r, "1. Facility Construction CapEx (PropCo Core/Shell & MEP)", reg=reg)
    r += 1
    hp = a["has_propco"]
    bq = a["build_quarters"]
    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    dcc = a["campus_dc_count"]
    p1m, p2m, p3m = f"({dcc}*{a['phase1_mw']})", f"({dcc}*{a['phase2_mw']})", f"({dcc}*{a['phase3_mw']})"

    def scurve_expr(cl: str, cost_cell: str) -> str:
        return (
            f"IF({hp}=0,0,"
            f"IF(AND({cl}{qi}>=MAX(1,{p1q}-{bq}+1),{cl}{qi}<={p1q}),{p1m}*{cost_cell}/MAX(1,{p1q}-MAX(1,{p1q}-{bq}+1)+1),0)"
            f"+IF(AND({cl}{qi}>=MAX(1,{p2q}-{bq}+1),{cl}{qi}<={p2q}),{p2m}*{cost_cell}/MAX(1,{p2q}-MAX(1,{p2q}-{bq}+1)+1),0)"
            f"+IF(AND({cl}{qi}>=MAX(1,{p3q}-{bq}+1),{cl}{qi}<={p3q}),{p3m}*{cost_cell}/MAX(1,{p3q}-MAX(1,{p3q}-{bq}+1)+1),0))"
        )

    x_map["fac_land_shell"] = write_ts_row(
        ws,
        r,
        "Land, Interconnection & Core/Shell Spend",
        "$M",
        "Even spend through each phase RFS",
        lambda q, cl, pl: f"={scurve_expr(cl, s['land_shell_m_mw'])}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="fac_land_shell",
    )
    r += 1
    ct_q = a["contract_term_qtrs"]
    x_map["fac_mep"] = write_ts_row(
        ws,
        r,
        "Electrical, Mechanical, Liquid Loop & Repowering Spend",
        "$M",
        "Even MEP spend plus repowering",
        lambda q, cl, pl: (
            f"={scurve_expr(cl, s['mep_m_mw'])}"
            f"+IF(AND({hp}=1,{a['has_opco']}=1,{a['enable_yr6_refresh']}=1),"
            f"(IF({cl}{qi}={p1q}+{ct_q},{p1m},0)+IF({cl}{qi}={p2q}+{ct_q},{p2m},0)+IF({cl}{qi}={p3q}+{ct_q},{p3m},0))*{s['repower_m_mw']},0)"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="fac_mep",
    )
    r += 1

    x_map["raw_fac_spend"] = write_ts_row(
        ws,
        r,
        "Base Facility Construction CapEx (excl. IDC)",
        "$M",
        "Land/Shell + MEP spend",
        lambda q, cl, pl: f"={cl}{x_map['fac_land_shell']}+{cl}{x_map['fac_mep']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="capex",
        key="raw_fac_spend",
    )
    r += 1

    # Placeholders finalized in finalize_capex_links
    for pkey in ("cap_idc", "maint_capex", "tot_fac_capex", "cash_fac_capex"):
        x_map[pkey] = r
        if reg is not None:
            reg.register_ts_row("capex", pkey, SH_CAPEX, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    add_section_row(ws, r, "2. IT / GPU Hardware CapEx & Vendor Deposit / AP Cash Timing", reg=reg)
    r += 1
    ho = a["has_opco"]
    x_map["it_g1_add"] = write_ts_row(
        ws,
        r,
        "Gen-1 GPU, Networking & Storage GAAP Additions",
        "$M",
        "Placed in service at Phase 1-3 RFS",
        lambda q, cl, pl: (
            f"=IF({ho}=0,0,(IF({cl}{qi}={p1q},{p1m},0)+IF({cl}{qi}={p2q},{p2m},0)+IF({cl}{qi}={p3q},{p3m},0))*{s['it_capex_per_mw']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="it_g1_add",
    )
    r += 1
    x_map["it_g2_add"] = write_ts_row(
        ws,
        r,
        "Gen-2 Fleet Refresh GAAP Additions",
        "$M",
        "Placed in service at each phase refresh",
        lambda q, cl, pl: (
            f"=IF(OR({ho}=0,{a['enable_yr6_refresh']}=0),0,(IF({cl}{qi}={p1q}+{ct_q},{p1m},0)+IF({cl}{qi}={p2q}+{ct_q},{p2m},0)+IF({cl}{qi}={p3q}+{ct_q},{p3m},0))*{s['it_capex_per_mw_g2']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="it_g2_add",
    )
    r += 1
    x_map["tot_it_add"] = write_ts_row(
        ws,
        r,
        "Total IT Hardware GAAP CapEx Additions",
        "$M",
        "Gen-1 + Gen-2 placed in service",
        lambda q, cl, pl: f"={cl}{x_map['it_g1_add']}+{cl}{x_map['it_g2_add']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="capex",
        key="tot_it_add",
    )
    r += 1

    # Note: write_ts_row places 10-Yr Total (=SUM(O:BB) across Q1..Q40) in Column D; Q1..Q40 are Columns O..BB.
    # Because Q1 starts with zero vendor-deposit asset and dep_applied deducts deposits at RFS for all Q1..Q40,
    # phases with RFS in Q1 or Q2 settle their deposit in Q1 alongside Q3 (t-2) deposits (matching max(1, rq-2)).
    def dep_paid_f(q1: int, _cl: str, _pl: str | None) -> str:
        terms = []
        if q1 == 1:
            for k in (1, 2, 3):
                terms.append(f"{q_col(k)}{x_map['tot_it_add']}")
        elif q1 + 2 <= 40:
            terms.append(f"{q_col(q1 + 2)}{x_map['tot_it_add']}")
        else:
            return "=0"
        return f"=({'+'.join(terms)})*{a['hw_vendor_deposit_pct']}"

    x_map["dep_paid"] = write_ts_row(
        ws,
        r,
        "OEM Hardware Deposits Paid (Cash Outflow)",
        "$M",
        "Paid 2 quarters ahead of RFS delivery",
        dep_paid_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="dep_paid",
    )
    r += 1
    x_map["dep_applied"] = write_ts_row(
        ws,
        r,
        "OEM Deposits Applied to Delivered Hardware",
        "$M",
        "Applied upon RFS hardware delivery",
        lambda q, cl, pl: f"={cl}{x_map['tot_it_add']}*{a['hw_vendor_deposit_pct']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="dep_applied",
    )
    r += 1
    x_map["vend_dep_end"] = r
    write_ts_row(
        ws,
        r,
        "Ending Equipment Vendor Deposits Asset",
        "$M",
        "Balance Sheet prepaid equipment asset",
        lambda q, cl, pl: (
            f"={cl}{x_map['dep_paid']}-{cl}{x_map['dep_applied']}"
            if q == 1
            else f"={pl}{x_map['vend_dep_end']}+{cl}{x_map['dep_paid']}-{cl}{x_map['dep_applied']}"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="capex",
        key="vend_dep_end",
    )
    r += 1
    x_map["capex_ap_end"] = write_ts_row(
        ws,
        r,
        "Ending Unpaid CapEx Accounts Payable",
        "$M",
        "Incurred-but-unpaid IT CapEx settled next qtr",
        lambda q, cl, pl: f"={cl}{x_map['tot_it_add']}*{a['unpaid_capex_ap_pct']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="capex",
        key="capex_ap_end",
    )
    r += 1
    x_map["cash_it_capex"] = write_ts_row(
        ws,
        r,
        "Cash IT Hardware CapEx Outflow",
        "$M",
        "Deposits paid + Delivery cash net of CapEx AP change",
        lambda q, cl, pl: (
            f"={cl}{x_map['dep_paid']}+({cl}{x_map['tot_it_add']}-{cl}{x_map['dep_applied']})-{cl}{x_map['capex_ap_end']}"
            if q == 1
            else f"={cl}{x_map['dep_paid']}+({cl}{x_map['tot_it_add']}-{cl}{x_map['dep_applied']})-({cl}{x_map['capex_ap_end']}-{pl}{x_map['capex_ap_end']})"
        ),
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="capex",
        key="cash_it_capex",
    )
    set_row_height(ws, r + 1, 8.0)
    r += 2

    add_section_row(ws, r, "3. GAAP Depreciation and Planning Tax Depreciation", reg=reg)
    r += 1
    for pkey in ("fac_shell_da", "fac_mep_da", "fac_book_da", "it_book_da", "tot_book_da", "tax_da"):
        x_map[pkey] = r
        if reg is not None:
            reg.register_ts_row("capex", pkey, SH_CAPEX, r)
        r += 1
    set_row_height(ws, r, 8.0)
    r += 1

    add_section_row(ws, r, "4. Balance Sheet Net PP&E Roll-Forwards", reg=reg)
    r += 1
    for pkey in ("fac_ppe_end", "it_ppe_end", "tot_ppe_end"):
        x_map[pkey] = r
        if reg is not None:
            reg.register_ts_row("capex", pkey, SH_CAPEX, r)
        r += 1

    add_section_row(ws, r + 1, "5. Original and Replacement IT Tax Basis", reg=reg)
    r += 2
    for gen in ("g1", "g2"):
        for item in ("bonus", "residual_da", "basis_end"):
            key = f"tax_{gen}_{item}"
            x_map[key] = r
            if reg is not None:
                reg.register_ts_row("capex", key, SH_CAPEX, r)
            r += 1


def finalize_capex_links(wb: Workbook, ref: dict[str, Any]) -> None:
    """Populate cross-linked rows in CapEx & D&A once Revenue and Debt row numbers exist."""
    ws = wb[SH_CAPEX]
    reg: WorkbookRegistry | None = ref.get("reg")
    a = ref["assump"]
    s = ref["specs"]
    x = ref["capex"]
    rev = ref["rev"]
    d = ref["debt"]
    qi = f"${reg.q_header_row(SH_CAPEX)}" if reg is not None else "$5"
    q_rev = qsheet(SH_REV)
    q_debt = qsheet(SH_DEBT)
    p = ref.get("prentp")
    has_pr = isinstance(p, dict) and SH_PRENTP in wb.sheetnames
    q_pr = qsheet(SH_PRENTP)

    write_ts_row(
        ws,
        x["cap_idc"],
        "Capitalized Interest During Construction (IDC)",
        "$M",
        "From PropCo Construction Loan pre-RFS",
        lambda q, cl, pl: f"={q_debt}!{cl}{d['cap_idc']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="cap_idc",
    )
    # Maint CapEx driven by ex_pwr_rev for 100% NNN utility tariff neutrality (EC-10)
    write_ts_row(
        ws,
        x["maint_capex"],
        "Recurring Facility Maintenance CapEx",
        "$M",
        "% of Ex-Power Revenue (deducted in AFFO & CFADS)",
        lambda q, cl, pl: f"={q_rev}!{cl}{rev['ex_pwr_rev']}*{a['maint_capex_pct_rev']}",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="maint_capex",
    )
    write_ts_row(
        ws,
        x["tot_fac_capex"],
        "Total GAAP Facility CapEx (incl. IDC & Maint)",
        "$M",
        "Drives Gross Facility PP&E additions",
        lambda q, cl, pl: f"={cl}{x['raw_fac_spend']}+{cl}{x['cap_idc']}+{cl}{x['maint_capex']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="capex",
        key="tot_fac_capex",
    )
    write_ts_row(
        ws,
        x["cash_fac_capex"],
        "Cash Facility CapEx Outflow (incl. MPT Slot Timing)",
        "$M",
        "GAAP Facility CapEx + MPT Slot Paid - MPT Slot Applied -> CFI",
        lambda q, cl, pl: (
            f"={cl}{x['tot_fac_capex']}+{q_pr}!{cl}{p['mpt_paid']}-{q_pr}!{cl}{p['mpt_app']}"
            if has_pr
            else f"={cl}{x['tot_fac_capex']}"
        ),
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="capex",
        key="cash_fac_capex",
    )

    # Causal Initial-Build IDC markup ratio (EC-07). Note: Column D is 10-Yr Total (=SUM(O:BB) across all 40 quarters), NOT Q1.
    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    dcc = a["campus_dc_count"]
    m1_raw, m2_raw, m3_raw = a["phase1_mw"], a["phase2_mw"], a["phase3_mw"]
    init_mw_expr = f"({dcc}*(IF({p1q}<=40,{m1_raw},0)+IF({p2q}<=40,{m2_raw},0)+IF({p3q}<=40,{m3_raw},0)))"
    init_raw_fac = f"({init_mw_expr}*{s['total_fac_m_mw']})"
    idc_mult = f"IF(AND({a['has_propco']}=1,{init_raw_fac}>0),1+D{x['cap_idc']}/{init_raw_fac},1)"

    sh_q = f"MAX(1,{a['shell_life_yrs']}*4)"
    mp_q = f"MAX(1,{a['mep_life_yrs']}*4)"
    gp_q = f"MAX(1,{a['gpu_useful_life_yrs']}*4)"
    ct_q = a["contract_term_qtrs"]
    shell_mw_expr = f"({a['core_shell_m_mw']}*{a['scen_capex_mult']}+{s['g1_slab_upg_m_mw']})"

    def idc_depreciation(_quarter: int, col: str, _prev: str | None) -> str:
        """Isolate book depreciation on capitalized interest for the project bridge."""
        terms = []
        for life, basis in ((sh_q, shell_mw_expr), (mp_q, s["mep_m_mw"])):
            phased_mw = "+".join(
                f"IF(AND({col}{qi}>={start},{col}{qi}<{start}+{life}),{mw},0)"
                for start, mw in ((p1q, m1_raw), (p2q, m2_raw), (p3q, m3_raw))
            )
            terms.append(f"({phased_mw})*{basis}/{life}")
        return f"={dcc}*({idc_mult}-1)*({' + '.join(terms)})"

    idc_row = x["tax_g2_basis_end"] + 2
    add_section_row(ws, idc_row - 1, "6. Project Adjustment for Capitalized Interest", reg=reg)
    x["idc_da"] = write_ts_row(
        ws,
        idc_row,
        "Depreciation on capitalized interest",
        "$M",
        "Add back for project tax and salvage",
        idc_depreciation,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="idc_da",
    )

    write_ts_row(
        ws,
        x["fac_shell_da"],
        "Core & Shell Book Depreciation (incl. ARO Asset)",
        "$M",
        "Straight-line over Shell Life starting at each phase RFS",
        lambda q, cl, pl: (
            f"=IF({a['has_propco']}=0,0,{dcc}*("
            f"IF(AND({cl}{qi}>={p1q},{cl}{qi}<{p1q}+{sh_q}),{m1_raw},0)"
            f"+IF(AND({cl}{qi}>={p2q},{cl}{qi}<{p2q}+{sh_q}),{m2_raw},0)"
            f"+IF(AND({cl}{qi}>={p3q},{cl}{qi}<{p3q}+{sh_q}),{m3_raw},0))"
            f"*{shell_mw_expr}*{idc_mult}/{sh_q})" + (f"+{q_pr}!{cl}{p['aro_da']}" if has_pr else "")
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="fac_shell_da",
    )

    def mep_da_f(q1: int, cl: str, _pl: str | None) -> str:
        w_start = q_col(max(1, q1 - 19))
        maint_part = f"SUM({w_start}{x['maint_capex']}:{cl}{x['maint_capex']})/20"
        repower_part = (
            f"IF(AND({a['has_propco']}=1,{a['has_opco']}=1,{a['enable_yr6_refresh']}=1),{dcc}*("
            f"IF(AND({cl}{qi}>={p1q}+{ct_q},{cl}{qi}<{p1q}+{ct_q}+{mp_q}),{m1_raw},0)"
            f"+IF(AND({cl}{qi}>={p2q}+{ct_q},{cl}{qi}<{p2q}+{ct_q}+{mp_q}),{m2_raw},0)"
            f"+IF(AND({cl}{qi}>={p3q}+{ct_q},{cl}{qi}<{p3q}+{ct_q}+{mp_q}),{m3_raw},0))*{s['repower_m_mw']}/{mp_q},0)"
        )
        base_mep = (
            f"IF({a['has_propco']}=0,0,{dcc}*("
            f"IF(AND({cl}{qi}>={p1q},{cl}{qi}<{p1q}+{mp_q}),{m1_raw},0)"
            f"+IF(AND({cl}{qi}>={p2q},{cl}{qi}<{p2q}+{mp_q}),{m2_raw},0)"
            f"+IF(AND({cl}{qi}>={p3q},{cl}{qi}<{p3q}+{mp_q}),{m3_raw},0))*{s['mep_m_mw']}*{idc_mult}/{mp_q})"
        )
        return f"={base_mep}+{repower_part}+{maint_part}"

    write_ts_row(
        ws,
        x["fac_mep_da"],
        "Electrical, Mechanical, Cooling & Maint D&A",
        "$M",
        "MEP D&A + Repowering D&A + 5-yr Maint CapEx D&A",
        mep_da_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="fac_mep_da",
    )
    write_ts_row(
        ws,
        x["fac_book_da"],
        "Total Facility Book D&A (in GAAP Cost of Revenue)",
        "$M",
        "Shell D&A + MEP/Cooling D&A",
        lambda q, cl, pl: f"={cl}{x['fac_shell_da']}+{cl}{x['fac_mep_da']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="capex",
        key="fac_book_da",
    )

    # Full 40-quarter cohort lookback for GPU book D&A (EC-03)
    def it_da_f(q1: int, _cl: str, _pl: str | None) -> str:
        terms = []
        for past_q in range(1, q1 + 1):
            age = q1 - past_q
            if age == 0:
                terms.append(f"{q_col(past_q)}{x['tot_it_add']}")
            else:
                terms.append(f"IF({age}<{gp_q},{q_col(past_q)}{x['tot_it_add']},0)")
        return f"=({'+'.join(terms)})/{gp_q}"

    write_ts_row(
        ws,
        x["it_book_da"],
        "Server, GPU, Switch & Storage Book D&A",
        "$M",
        "Dynamic 4/5/6-yr straight-line from RFS (Tech & Infra)",
        it_da_f,
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
        reg=reg,
        ns="capex",
        key="it_book_da",
    )
    write_ts_row(
        ws,
        x["tot_book_da"],
        "Total Consolidated Book D&A",
        "$M",
        "Facility D&A + IT Fleet D&A",
        lambda q, cl, pl: f"={cl}{x['fac_book_da']}+{cl}{x['it_book_da']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
        reg=reg,
        ns="capex",
        key="tot_book_da",
    )

    def write_it_tax_cohort(gen: str, label: str, bonus_rate: str, eligible_share: str) -> None:
        """Show the bonus claim, residual depreciation and closing basis by dated additions."""
        additions = x[f"it_{gen}_add"]
        bonus = x[f"tax_{gen}_bonus"]
        residual = x[f"tax_{gen}_residual_da"]
        basis = x[f"tax_{gen}_basis_end"]
        life = ACCOUNTING.it_macrs_depr_qtrs

        def residual_expense(quarter: int, column: str, _previous: str | None) -> str:
            """Depreciate the non-bonus basis for additions still within their planning life."""
            first = q_col(max(1, quarter - life + 1))
            return f"=(SUM({first}{additions}:{column}{additions})-SUM({first}{bonus}:{column}{bonus}))/{life}"

        def closing_basis(quarter: int, column: str, previous: str | None) -> str:
            """Subtract both deductions from gross basis and roll the remaining amount forward."""
            opening = f"{previous}{basis}" if quarter > 1 else "0"
            return f"={opening}+{column}{additions}-{column}{bonus}-{column}{residual}"

        rows = (
            (
                bonus,
                "Bonus Depreciation",
                "Placed-in-service additions × eligible share × bonus rate",
                lambda q, cl, pl: f"={cl}{additions}*{eligible_share}*{bonus_rate}",
                "sum",
            ),
            (
                residual,
                "Residual Depreciation",
                "Straight-line life on the remaining tax basis",
                residual_expense,
                "sum",
            ),
            (
                basis,
                "Closing Tax Basis",
                "Opening basis + additions − bonus − residual depreciation",
                closing_basis,
                "end",
            ),
        )
        for row, measure, note, formula, aggregation in rows:
            write_ts_row(ws, row, f"{label} {measure}", "$M", note, formula, FMT_CURR_M, aggregation)

    write_it_tax_cohort("g1", "Original IT", a["year1_bonus_depr_pct"], a["original_gpu_bonus_eligible_share"])
    write_it_tax_cohort("g2", "Replacement IT", a["refresh_bonus_depr_pct"], a["refresh_gpu_bonus_eligible_share"])

    def tax_da_f(q1: int, cl: str, _pl: str | None) -> str:
        it_tax = "+".join(f"{cl}{x[f'tax_{gen}_{item}']}" for gen in ("g1", "g2") for item in ("bonus", "residual_da"))
        w20_maint = f"SUM({q_col(max(1, q1 - 19))}{x['maint_capex']}:{cl}{x['maint_capex']})/20"
        sh_tax = (
            f"(IF(AND({cl}{qi}>={p1q},{cl}{qi}<{p1q}+156),{m1_raw},0)"
            f"+IF(AND({cl}{qi}>={p2q},{cl}{qi}<{p2q}+156),{m2_raw},0)"
            f"+IF(AND({cl}{qi}>={p3q},{cl}{qi}<{p3q}+156),{m3_raw},0))*{shell_mw_expr}*{idc_mult}/156"
        )
        mep_tax = (
            f"(IF(AND({cl}{qi}>={p1q},{cl}{qi}<{p1q}+60),{m1_raw},0)"
            f"+IF(AND({cl}{qi}>={p2q},{cl}{qi}<{p2q}+60),{m2_raw},0)"
            f"+IF(AND({cl}{qi}>={p3q},{cl}{qi}<{p3q}+60),{m3_raw},0))*{s['mep_m_mw']}*{idc_mult}/60"
        )
        rep_tax = (
            f"IF(AND({a['has_opco']}=1,{a['enable_yr6_refresh']}=1),("
            f"IF(AND({cl}{qi}>={p1q}+{ct_q},{cl}{qi}<{p1q}+{ct_q}+60),{m1_raw},0)"
            f"+IF(AND({cl}{qi}>={p2q}+{ct_q},{cl}{qi}<{p2q}+{ct_q}+60),{m2_raw},0)"
            f"+IF(AND({cl}{qi}>={p3q}+{ct_q},{cl}{qi}<{p3q}+{ct_q}+60),{m3_raw},0))*{s['repower_m_mw']}/60,0)"
        )
        fac_tax = f"IF({a['has_propco']}=0,0,{dcc}*({sh_tax}+{mep_tax}+{rep_tax}))"
        esa_tax = f"+{q_pr}!{cl}{p['esa_amort']}" if has_pr else ""
        return f"={it_tax}+{fac_tax}+{w20_maint}{esa_tax}"

    write_ts_row(
        ws,
        x["tax_da"],
        "Planning Tax Depreciation (Bonus + Straight Line)",
        "$M",
        "39y Shell + 15y MEP/Repower + 5y Maint + Bonus/5y IT + ESA",
        tax_da_f,
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="capex",
        key="tax_da",
    )

    aro_add_f = lambda cl: f"+{q_pr}!{cl}{p['aro_init']}" if has_pr else ""  # noqa: E731
    write_ts_row(
        ws,
        x["fac_ppe_end"],
        "Ending Net Facility PP&E (incl. CIP, IDC & ARO)",
        "$M",
        "Beg + GAAP Facility CapEx + ARO Asset - Facility Book D&A",
        lambda q, cl, pl: (
            f"={cl}{x['tot_fac_capex']}{aro_add_f(cl)}-{cl}{x['fac_book_da']}"
            if q == 1
            else f"={pl}{x['fac_ppe_end']}+{cl}{x['tot_fac_capex']}{aro_add_f(cl)}-{cl}{x['fac_book_da']}"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="capex",
        key="fac_ppe_end",
    )
    write_ts_row(
        ws,
        x["it_ppe_end"],
        "Ending Net IT / GPU Hardware PP&E",
        "$M",
        "Beg + GAAP IT Additions - IT Book D&A",
        lambda q, cl, pl: (
            f"={cl}{x['tot_it_add']}-{cl}{x['it_book_da']}"
            if q == 1
            else f"={pl}{x['it_ppe_end']}+{cl}{x['tot_it_add']}-{cl}{x['it_book_da']}"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="capex",
        key="it_ppe_end",
    )
    write_ts_row(
        ws,
        x["tot_ppe_end"],
        "Total Ending Net Property & Equipment",
        "$M",
        "Net Facility PP&E + Net IT PP&E",
        lambda q, cl, pl: f"={cl}{x['fac_ppe_end']}+{cl}{x['it_ppe_end']}",
        FMT_CURR_M,
        "end",
        is_total=True,
        reg=reg,
        ns="capex",
        key="tot_ppe_end",
    )


def build_unit_economics_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_UNIT)
    reg: WorkbookRegistry | None = ref.get("reg")
    q_sp = qsheet(SH_SPECS)
    q_un = qsheet(SH_UNIT)

    style_banner(ws, "Unit economics", "Compare accelerator costs at active campus power.", 16)
    ws.freeze_panes = "C6"
    u_map: dict[str, Any] = {}
    ref["unit"] = u_map
    a = ref["assump"]
    s = ref["specs"]

    add_section_row(ws, 4, "1. Accelerator reference at active utility power", 16, reg=reg)
    hdrs = [
        "SKU",
        "Architecture Platform",
        "Cool Tier",
        "Eff PUE",
        "Crit IT MW",
        "Compute Racks",
        "White-Space SqFt",
        "Billable Chips",
        "IT + Fac CapEx ($M)",
        "HW D&A ($/hr)",
        "Fac+Pwr+Ops ($/hr)",
        "Debt Int ($/hr)",
        "All-In TCO ($/hr)",
        "Commit Rate ($/hr)",
        "Campus M Tok/s",
        "TCO ($/1M Tok)",
    ]
    set_row_height(ws, 5, HT_TBL_HDR)
    for c_i, h_t in enumerate(hdrs, start=1):
        hc = ws.cell(5, c_i, h_t)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if c_i == 2 else ALIGN_CENTER
        hc.border = BORDER_HDR

    finance_headers = {
        "Q": "Property loan interest per billable chip-hour",
        "R": "Average GPU loan balance per annual billable chip-hour",
        "S": "Facility CapEx per critical IT MW",
        "T": "Hardware CapEx per critical IT MW",
        "U": "Stabilized underwriting revenue per critical IT MW",
        "V": "Stabilized underwriting EBITDA per critical IT MW",
        "W": "Initial GPU loan per critical IT MW",
        "X": "Property LTC by accelerator",
        "Y": "Normalized opening loan balances",
        "Z": "Balance calculation basis",
        "AA": "Fixed infrastructure cost per provisioned chip-hour",
    }
    for col, label in finance_headers.items():
        ws[f"{col}5"] = label
        ws.column_dimensions[col].hidden = True

    cs = s["chip_start_r"]
    ts, te = s["cool_start_r"], s["cool_end_r"]
    spot_u = demand_utilization_formula(a["spot_base_util"], a["scen_util_delta"], 0.98)
    inf_u = demand_utilization_formula(a["inference_fleet_util"], a["scen_util_delta"], 0.9)
    u_mode = (
        f"IF({a['is_token_mode']}=1,{inf_u},"
        f"IF({a['has_opco']}=1,MIN(0.98,{a['committed_share']}+(1-{a['committed_share']})*{spot_u}),0.95))"
    )
    gq_l = f"((1+{a['propco_annual_escalator']})^0.25-1)"
    lt_q = f"MAX(1,{a['colo_lease_term_qtrs']})"
    sl_colo_mult = f"IF(ABS({gq_l})<0.000001,1,(((1+{gq_l})^{lt_q}-1)/{gq_l})/{lt_q})"
    prop_ann_r = f"({a['base_sofr']}+({a['propco_spread_bps']}+{a['scen_spread_bps']})/10000)"
    ddtl_ann_r = f"({a['base_sofr']}+({a['ddtl_spread_bps']}+{a['scen_spread_bps']})/10000)"
    unprep_f = f"(1-IF({a['is_token_mode']}=1,0,{a['committed_share']}*{a['customer_prepay_pct']}))"
    ddtl_amort = s["eff_ddtl_amort_q"]
    phase_timing = [(a[f"phase{i}_mw"], a[f"eff_p{i}_rfs_q"]) for i in (1, 2, 3)]
    property_balance = property_balance_formula(
        phase_timing, a["build_quarters"], a["last_active_rfs_q"], a["propco_amort_qtrs"]
    )
    ws["Y2"] = f"={property_balance}"
    ws["Z2"] = "Property principal over the forecast, excluding financed construction interest"
    ws["Y3"] = f"={gpu_balance_formula(a['contract_term_qtrs'], ddtl_amort)}"
    ws["Z3"] = "One GPU loan cohort over the configured contract period"
    property_basis = a.get("propco_underwriting_basis", "1")
    property_rent = a.get("propco_underwriting_rent_kw_mo", "0")
    property_cost = a.get("propco_underwriting_owner_cost_m_mw_yr", "0")
    property_reserve = a.get("propco_underwriting_reserve_m_mw_yr", "0")
    standalone_noi = f"({property_rent}*0.012-{property_cost})"
    pref_share = f"IF({a['enable_pref_equity']}=1,{a['pref_share_of_fac']},0)"
    overhead_mw = f"MAX(1,{a['total_campus_mw']})"

    def _ix_ue(rng_expr: str, sel_expr: str, fb: str = "0") -> str:
        return f"IFERROR(INDEX({rng_expr},IF({sel_expr}>=1,{sel_expr},99)),{fb})"

    r_start = 6
    for idx, _ch in enumerate(CHIP_CATALOG):
        r = r_start + idx
        cr = cs + idx
        set_row_height(ws, r, HT_DATA_ROW)
        write_cell(ws, r, 1, f"={q_sp}!A{cr}", FMT_INT, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, f"={q_sp}!C{cr}", None, border=BORDER_GRID)
        # Col C (3): Active cooling tier
        write_cell(ws, r, 3, f"={a['cooling_tier_id']}", FMT_INT, align=ALIGN_CENTER, border=BORDER_GRID)
        # Col D (4): Thermodynamic PUE (air loop 1.38/1.34 when liquid_heat=0; +0.06 W45 trim chiller when max_inlet_c<43)
        ret_flag = f"({q_sp}!F{cr}>{_ix_ue(f'{q_sp}!$H${ts}:$H${te}', f'C{r}', '50')})"
        pue_f = (
            f"=IF({q_sp}!N{cr}=0,"
            f"IF(C{r}<=2,1.38-IF(AND(C{r}=1,{ret_flag}),0.08,0),1.34),"
            f"{_ix_ue(f'{q_sp}!$D${ts}:$D${te}', f'C{r}', '1.38')}-IF(AND(C{r}=1,{ret_flag}),0.08,0)+IF(AND(C{r}=4,{q_sp}!O{cr}<43),0.06,0))"
        )
        write_cell(ws, r, 4, pue_f, FMT_DEC_2, border=BORDER_GRID)
        # Col E (5): Critical IT MW from Facility Utility Envelope (total_campus_mw * cooling tier base_pue)
        cool_bpue = _ix_ue(f"{q_sp}!$D${ts}:$D${te}", a["cooling_tier_id"], "1.38")
        u_env = f"MAX(0,{a['total_campus_mw']}*{cool_bpue})"
        write_cell(ws, r, 5, f"={u_env}/MAX(0.01,D{r})", FMT_DEC_1, border=BORDER_GRID)
        # Col F (6): Compute Racks
        write_cell(
            ws, r, 6, f"=(E{r}*1000*{a['compute_it_share']})/MAX(0.001,{q_sp}!F{cr})", FMT_DEC_1, border=BORDER_GRID
        )
        # Col G (7): White-Space SqFt (exact ORW 1.25x, sidecar, CDU & 14% spine geometry)
        cdu_expr = (
            f"IF(OR(C{r}>=3,AND(C{r}=1,{ret_flag})),"
            f"IF({q_sp}!T{cr}>0,ROUNDUP(F{r}/{q_sp}!T{cr},0),"
            f"IF(AND(C{r}=1,{ret_flag}),{retrofit_cdu_count_formula(f'F{r}', f'{q_sp}!F{cr}')},0)),"
            f"IF(AND(C{r}=2,{q_sp}!T{cr}>0),ROUNDUP(F{r}*0.5,0),0))"
        )
        sc_expr = f"IF({q_sp}!N{cr}>0,{_ix_ue(f'{q_sp}!$G${ts}:$G${te}', f'C{r}')},0)"
        write_cell(
            ws,
            r,
            7,
            f"=(F{r}*{q_sp}!S{cr}*(1+{sc_expr})+{cdu_expr}+F{r}*0.14)*{_ix_ue(f'{q_sp}!$J${ts}:$J${te}', f'C{r}', '36')}",
            FMT_INT,
            border=BORDER_GRID,
        )
        # Col H (8): Billable Chips
        write_cell(ws, r, 8, f"=F{r}*{q_sp}!E{cr}*(1-{a['rma_spare_buffer']})", FMT_INT, border=BORDER_GRID)

        # Col I (9): Mode-aware Facility + IT CapEx ($M)
        ret_cap_m = f"IF({ret_flag},IF(C{r}=1,0.75,0.35),0)"
        slab_cap_m = (
            f"IF(OR({q_sp}!Q{cr}>{_ix_ue(f'{q_sp}!$I${ts}:$I${te}', f'C{r}', '1500')},"
            f"{q_sp}!R{cr}>{_ix_ue(f'{q_sp}!$L${ts}:$L${te}', f'C{r}', '12')}),0.18,0)"
        )
        shell_m_f = f"({a['core_shell_m_mw']}*{a['scen_capex_mult']}+{slab_cap_m})"
        mep_m_f = (
            f"(({a['base_mep_m_mw']}*{_ix_ue(f'{q_sp}!$E${ts}:$E${te}', f'C{r}', '1')}"
            f"+{_ix_ue(f'{q_sp}!$F${ts}:$F${te}', f'C{r}')}+{ret_cap_m})*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']})"
        )
        racks_mw = f"(1000*{a['compute_it_share']}/MAX(0.001,{q_sp}!F{cr}))"
        ws[f"S{r}"] = f"={a['land_interconnect_m_mw']}*{a['scen_capex_mult']}+{shell_m_f}+{mep_m_f}"
        ws[f"T{r}"] = f"={racks_mw}*({q_sp}!U{cr}+{q_sp}!V{cr})*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']}"
        fac_tot_f = f"IF({a['has_propco']}=1,E{r}*S{r},0)"
        it_tot_f = f"IF({a['has_opco']}=1,E{r}*T{r},0)"
        write_cell(ws, r, 9, f"={fac_tot_f}+{it_tot_f}", FMT_CURR_M, border=BORDER_GRID)

        billable_hours = f"(8760*H{r}*{u_mode})"

        # Col J (10): Hardware D&A ($/active-chip-hr = fixed slot $/hr / u_mode)
        write_cell(
            ws,
            r,
            10,
            f'=IF({billable_hours}<=0,"N/A",({it_tot_f}*1000000)/MAX(1,{a["gpu_useful_life_yrs"]}*{billable_hours}))',
            FMT_CURR_2,
            border=BORDER_GRID,
        )

        # Col K (11): Fixed Facility/Colo + Site Ops/RMA (/ u_mode) + Active Metered Power (NOT divided by u_mode! EC-09)
        fac_fixed_yr = (
            f"IF({a['is_leased_colo']}=1,(E{r}*1000*{a['colo_rent_kw_mo']}*12/1000000)*{sl_colo_mult},"
            f"E{r}*({shell_m_f}/MAX(1,{a['shell_life_yrs']})+{mep_m_f}/MAX(1,{a['mep_life_yrs']})+{a['prop_tax_ins_mw_yr']}))"
        )
        ops_fixed_yr = f"(E{r}*{a['dc_ops_staff_mw_yr']}+{it_tot_f}*{a['rma_maint_pct_it']})"
        lf_mode_r = (
            f"IF({a['has_opco']}=1,IF({a['is_token_mode']}=1,{q_sp}!Z{cr},0.65*{q_sp}!Y{cr}+0.35*{q_sp}!Z{cr}),0.80)"
        )
        pwr_active_mode_hr = f"({u_env}*{lf_mode_r}*({a['blended_base_mwh']}+{a['water_chem_mwh']})/MAX(1,H{r}))"
        write_cell(
            ws,
            r,
            11,
            f'=IF({billable_hours}<=0,"N/A",(({fac_fixed_yr}+{ops_fixed_yr})*1000000)/MAX(1,{billable_hours})+{pwr_active_mode_hr})',
            FMT_CURR_2,
            border=BORDER_GRID,
        )

        # Apply the deal's four lender caps to this row's own costs, revenue and GPU loan.
        chips_mw = f"({racks_mw}*{q_sp}!E{cr}*(1-{a['rma_spare_buffer']}))"
        rental_rate = (
            f"({a['committed_share']}*N{r}+(1-{a['committed_share']})*{spot_u}*{q_sp}!X{cr}*{a['scen_price_mult']})"
        )
        rental_revenue = f"{chips_mw}*8760*{rental_rate}/1000000"
        token_revenue = f"{chips_mw}*{q_sp}!AA{cr}*{inf_u}*8760*3600*{a['blended_tok_price']}/1000000000000"
        property_revenue = (
            f"(1000*{a['propco_lease_kw_mo']}*{a['scen_price_mult']}+{racks_mw}*{a['cross_connect_rack_mo']})"
            "*12/1000000"
        )
        ws[f"U{r}"] = (
            f"=IF({a['is_pure_propco']}=1,{property_revenue},IF({a['is_token_mode']}=1,{token_revenue},{rental_revenue}))"
        )
        running_load = f"{u_mode}*{lf_mode_r}"
        power_cost_scale = f"D{r}*8760*({a['blended_base_mwh']}+{a['water_chem_mwh']})/1000000"
        compute_power_cost = f"(MAX({running_load},{PHYSICS.powered_idle_it_load_ratio:g})*{power_cost_scale})"
        landlord_power_cost = f"({running_load}*{power_cost_scale})"
        facility_opex = f"({a['dc_ops_staff_mw_yr']}+{a['prop_tax_ins_mw_yr']})"
        variable_overhead = f"({a['sre_infra_pct_rev']}+{a['rd_pct_rev']}+{a['sga_pct_rev']})"
        fixed_overhead = f"(4*({a['rd_base_qtr_m']}+{a['sga_base_qtr_m']})/{overhead_mw})"
        compute_ebitda = f"U{r}*(1-{variable_overhead})-{compute_power_cost}-{facility_opex}-T{r}*{a['rma_maint_pct_it']}-{fixed_overhead}"
        landlord_ebitda = (
            f"U{r}*(1-{a['sga_pct_rev']})+{landlord_power_cost}*({a['propco_nnn_passthrough']}-1)"
            f"-{facility_opex}-4*{a['sga_base_qtr_m']}/{overhead_mw}"
        )
        ws[f"V{r}"] = f"=IF({a['is_pure_propco']}=1,{landlord_ebitda},{compute_ebitda})"
        ws[f"W{r}"] = f"=IF({ddtl_amort}>0,T{r}*{unprep_f}*{a['ddtl_advance_rate']},0)"
        noi = f"IF({property_basis}=2,{standalone_noi},V{r})"
        cfads = f"IF({property_basis}=2,{standalone_noi}-{property_reserve},V{r}-U{r}*{a['maint_capex_pct_rev']})"
        gpu_exposure = f"IF({property_basis}=2,0,W{r})"
        gpu_service = f"{gpu_exposure}*({ddtl_ann_r}+4/MAX(1,{ddtl_amort}))"
        property_debt_const = f"({prop_ann_r}+4/MAX(1,{a['propco_amort_qtrs']}))"
        debt_yield_cap = f"({noi}/MAX(0.001,{a['propco_min_debt_yield']})-{gpu_exposure})/MAX(0.001,S{r})"
        debt_coverage_cap = (
            f"({cfads}/MAX(0.1,{a['propco_min_dscr_cov']})-{gpu_service})/MAX(0.001,{property_debt_const}*S{r})"
        )
        ws[f"X{r}"] = (
            f"=IF({a['has_propco']}=1,MAX(0,MIN({a['propco_max_ltc']},"
            f"1-{pref_share}-{ACCOUNTING.min_common_equity_cushion},{debt_yield_cap},{debt_coverage_cap})),0)"
        )

        # Keep GPU and property exposures separate when allocating opening-balance interest.
        annual_billable_hours = f"MAX(1,{billable_hours})"
        ws[f"Q{r}"] = f"=({fac_tot_f})*X{r}*$Y$2*{prop_ann_r}*1000000/{annual_billable_hours}"
        ws[f"R{r}"] = f"=E{r}*W{r}*$Y$3*1000000/{annual_billable_hours}"
        write_cell(ws, r, 12, f'=IF({billable_hours}<=0,"N/A",Q{r}+R{r}*{ddtl_ann_r})', FMT_CURR_2, border=BORDER_GRID)
        # Preserve a fixed cost basis for hypothetical utilization screens when active demand is zero.
        ws[f"AA{r}"] = (
            f"=IF({billable_hours}>0,(SUM(J{r}:L{r})-{pwr_active_mode_hr})*{u_mode},"
            f"IF(H{r}>0,({it_tot_f}*1000000/MAX(1,{a['gpu_useful_life_yrs']})"
            f"+({fac_fixed_yr}+{ops_fixed_yr})*1000000+Q{r}+R{r}*{ddtl_ann_r})/(8760*H{r}),0))"
        )

        # Col M (13): All-In TCO ($/active-chip-hr)
        write_cell(
            ws,
            r,
            13,
            f'=IF({billable_hours}<=0,"N/A",SUM(J{r}:L{r}))',
            FMT_CURR_2,
            bold=True,
            fill=FILL_SUBTOTAL,
            border=BORDER_GRID,
        )
        # Col N (14): Market Committed Rate ($/chip-hr, honoring override if >0)
        write_cell(
            ws,
            r,
            14,
            f"=IF({a['commit_rate_override_hr']}>0,{a['commit_rate_override_hr']},IF(ISNUMBER({q_sp}!W{cr}),{q_sp}!W{cr},0))*{a['scen_price_mult']}",
            FMT_CURR_3,
            border=BORDER_GRID,
        )
        # Col O (15): Millions of Tokens/sec at Active Campus Utility Envelope (at Serving Utilization)
        write_cell(
            ws,
            r,
            15,
            f"=(H{r}*{q_sp}!AA{cr}*{inf_u})/1000000",
            FMT_DEC_2,
            bold=True,
            border=BORDER_GRID,
        )
        # Col P (16): All-In Serving Cost per 1M Blended Tokens (fixed_slot_hr / inf_u + pwr_active_inf_hr)
        pwr_active_inf_r = f"({u_env}*{q_sp}!Z{cr}*({a['blended_base_mwh']}+{a['water_chem_mwh']})/MAX(1,H{r}))"
        write_cell(
            ws,
            r,
            16,
            f'=IF(O{r}<=0,"N/A",(AA{r}/MAX(0.001,{inf_u})+{pwr_active_inf_r})/MAX(0.0001,{q_sp}!AA{cr}*3600/1000000))',
            FMT_CURR_2,
            bold=True,
            fill=FILL_SUBTOTAL,
            border=BORDER_GRID,
        )

    r_end = r_start + len(CHIP_CATALOG) - 1
    u_map["tbl_start_r"] = str(r_start)
    u_map["tbl_end_r"] = str(r_end)

    # Section 2: Active Selected Architecture Deal-Desk Summary & Thermodynamic Identity
    set_row_height(ws, 15, 8.0)
    set_row_height(ws, 16, 8.0)
    add_section_row(ws, 17, "2. Active billing economics and compute reference", 10, reg=reg)
    g1 = a["primary_chip_id"]
    for key, col in (("active_propco_int_hr", "Q"), ("active_ddtl_balance_hr", "R"), ("active_propco_ltc", "X")):
        ws[f"{col}18"] = f"={_ix_ue(f'{col}{r_start}:{col}{r_end}', g1)}"
        u_map[key] = f"{q_un}!${col}$18"
        if reg is not None:
            reg.register_cell("unit", key, SH_UNIT, col, 18, editable=False)
    ws["S18"] = f"=8760*{_ix_ue(f'H{r_start}:H{r_end}', g1)}*{u_mode}"
    u_map["active_billable_hours_yr"] = f"{q_un}!$S$18"
    u_map["property_balance_factor"] = f"{q_un}!$Y$2"
    if reg is not None:
        reg.register_cell("unit", "active_billable_hours_yr", SH_UNIT, "S", 18, editable=False)
        reg.register_cell("unit", "property_balance_factor", SH_UNIT, "Y", 2, editable=False)

    sr = 18
    u_rows: dict[str, int] = {}

    def add_u_row(ukey: str, ulbl: str, uunit: str, uf: str, ufmt: str, ubold: bool = False) -> int:
        nonlocal sr
        set_row_height(ws, sr, HT_DATA_ROW)
        write_cell(ws, sr, 1, ulbl, bold=ubold, border=BORDER_GRID)
        write_cell(ws, sr, 2, uunit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, sr, 3, uf, num_fmt=ufmt, bold=ubold, fill=FILL_SUBTOTAL if ubold else None, border=BORDER_GRID)
        u_map[ukey] = f"{q_un}!$C${sr}"
        u_rows[ukey] = sr
        if reg is not None:
            reg.register_cell("unit", ukey, SH_UNIT, "C", sr, editable=False)
        cur = sr
        sr += 1
        return cur

    r_tco = add_u_row(
        "active_tco_hr",
        "Active Primary Chip — All-In Burdened Cost",
        "$/Chip-hr",
        f"={_ix_ue(f'M{r_start}:M{r_end}', g1)}",
        FMT_CURR_2,
        True,
    )
    add_u_row(
        "active_hw_da_hr",
        "  of which: Server, GPU, Switch & Storage D&A",
        "$/Chip-hr",
        f"={_ix_ue(f'J{r_start}:J{r_end}', g1)}",
        FMT_CURR_2,
    )
    add_u_row(
        "active_fac_pwr_hr",
        "  of which: Facility/Colo, Metered Power & Site Ops",
        "$/Chip-hr",
        f"={_ix_ue(f'K{r_start}:K{r_end}', g1)}",
        FMT_CURR_2,
    )
    add_u_row(
        "active_int_hr",
        "  of which: Allocated Infrastructure Debt Interest",
        "$/Chip-hr",
        f"={_ix_ue(f'L{r_start}:L{r_end}', g1)}",
        FMT_CURR_2,
    )
    cool_bpue_act = _ix_ue(f"{q_sp}!$D${ts}:$D${te}", a["cooling_tier_id"], "1.38")
    u_env_act = f"MAX(0,{a['total_campus_mw']}*{cool_bpue_act})"
    lf_mode_act = f"IF({a['has_opco']}=1,IF({a['is_token_mode']}=1,{s['infer_lf']},0.65*{s['train_lf']}+0.35*{s['infer_lf']}),0.80)"
    act_h_chips = f"MAX(1,{_ix_ue(f'H{r_start}:H{r_end}', g1, '1')})"
    pwr_mode_act = f"({u_env_act}*{lf_mode_act}*({a['blended_base_mwh']}+{a['water_chem_mwh']})/{act_h_chips})"
    r_fslot = add_u_row(
        "active_fixed_slot_hr",
        "  Memo: Fixed 24x7 Infrastructure Slot Cost (Idle Basis)",
        "$/Slot-hr",
        f"={_ix_ue(f'AA{r_start}:AA{r_end}', g1)}",
        FMT_CURR_2,
    )
    r_pwr_inf = add_u_row(
        "active_pwr_active_hr",
        "  Memo: Active Metered Power & Water Cost (Inference LF)",
        "$/Active-hr",
        f"=({u_env_act}*{s['infer_lf']}*({a['blended_base_mwh']}+{a['water_chem_mwh']})/{act_h_chips})",
        FMT_CURR_2,
    )
    r_price = add_u_row(
        "active_price_hr",
        "Target Committed Contract Rate",
        "$/Chip-hr",
        f"={a['eff_g1_commit_rate_hr']}",
        FMT_CURR_3,
        True,
    )
    r_umarg = add_u_row(
        "active_unit_margin",
        "Unit Net Margin per Billable Chip-Hour (Pre-SG&A/R&D)",
        "$/Chip-hr",
        f'=IF(S18<=0,"N/A",C{r_price}-C{r_tco})',
        FMT_CURR_2,
        True,
    )
    add_u_row(
        "active_unit_margin_pct",
        "Unit Net Margin %",
        "%",
        f'=IF(S18<=0,"N/A",IFERROR(C{r_umarg}/C{r_price},0))',
        FMT_PCT,
        True,
    )
    add_u_row(
        "active_mtoks_100mw",
        "Campus Token Throughput (at Utility Envelope)",
        "M Tok/s",
        f"={_ix_ue(f'O{r_start}:O{r_end}', g1)}",
        FMT_DEC_2,
    )
    r_jtok = add_u_row(
        "joules_per_tok",
        "Thermodynamic Energy Intensity per Token (Inference)",
        "Joules/Tok",
        f"=IFERROR(({u_env_act}*1000000*{s['infer_lf']})/({act_h_chips}*{s['eff_tps']}),0)",
        FMT_DEC_2,
        True,
    )
    add_u_row(
        "active_pwr_mtok",
        "  of which: Metered Energy Cost per 1M Tokens",
        "$/1M Tok",
        f"=C{r_jtok}*1000000/3600000000*({a['blended_base_mwh']}+{a['water_chem_mwh']})",
        FMT_CURR_2,
    )
    r_tco_mtok = add_u_row(
        "active_tco_mtok",
        "All-In Serving Cost per 1M Blended Tokens",
        "$/1M Tok",
        f"={_ix_ue(f'P{r_start}:P{r_end}', g1)}",
        FMT_CURR_2,
        True,
    )
    r_rev_mtok = add_u_row(
        "active_rev_mtok",
        "Realized API Price per 1M Blended Tokens",
        "$/1M Tok",
        f"={a['blended_tok_price']}",
        FMT_CURR_2,
    )
    add_u_row(
        "active_tok_gm_pct",
        "Implied Token Gross Margin % (at Serving Util)",
        "%",
        f'=IF(ISNUMBER(C{r_tco_mtok}),IFERROR((C{r_rev_mtok}-C{r_tco_mtok})/C{r_rev_mtok},0),"N/A")',
        FMT_PCT,
        True,
    )
    add_u_row(
        "ondemand_be_util",
        "Own-vs-Spot Rental Breakeven Utilization %",
        "%",
        f"=IFERROR(C{r_fslot}/MAX(0.01,{s['spot_rate_hr']}*{a['scen_price_mult']}-C{r_pwr_inf}),0)",
        FMT_PCT,
    )

    serving_tps = _ix_ue(f"{q_sp}!AA{cs}:AA{s['chip_end_r']}", g1)
    serving_scale = f"MAX(0.0001,{serving_tps}*3600/1000000)"
    serving_hours = f"({u_mode}/MAX(0.001,{inf_u}))"
    u_map["billing_token_hw"] = f"({u_map['active_hw_da_hr']}*{serving_hours}/{serving_scale})"
    u_map["billing_token_site"] = (
        f"(({u_map['active_fac_pwr_hr']}-{pwr_mode_act})*{serving_hours}+C{r_pwr_inf})/{serving_scale}"
    )
    u_map["billing_token_interest"] = f"({u_map['active_int_hr']}*{serving_hours}/{serving_scale})"
    ws[f"A{r_tco}"] = (
        f"=IF(OR({a['is_token_mode']}=1,{a['has_opco']}=0),"
        '"Compute reference — primary chip cost","Primary chip — all-in burdened cost")'
    )
    ws[f"A{r_price}"] = (
        f"=IF(OR({a['is_token_mode']}=1,{a['has_opco']}=0),"
        '"Reference chip-hour rate","Effective committed chip-hour rate")'
    )
    ws[f"A{r_umarg + 1}"] = (
        f"=IF(OR({a['is_token_mode']}=1,{a['has_opco']}=0),"
        '"Reference contribution / chip-hour rate","Unit contribution / chip-hour rate")'
    )

    # Section 3: 4-Regime Throughput-vs-Interactivity Pareto SLA Table across all 9 SKUs (EC-09)
    set_row_height(ws, sr, 8.0)
    sr += 1
    add_section_row(
        ws,
        sr,
        "3. Token speed and cost by workload",
        10,
        reg=reg,
    )
    sr += 1
    set_row_height(ws, sr, HT_TBL_HDR)
    pareto_hdrs = [
        "SKU",
        "Architecture Platform",
        "Chat TPS (60)",
        "Reason TPS (75)",
        "Agentic TPS (100)",
        "Batch TPS (20)",
        "Chat $/1M Tok",
        "Reason $/1M Tok",
        "Agentic $/1M Tok",
        "Batch $/1M Tok",
    ]
    for ci, pht in enumerate(pareto_hdrs, start=1):
        hc = ws.cell(sr, ci, pht)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if ci == 2 else ALIGN_CENTER
        hc.border = BORDER_HDR
    sr += 1

    pareto_start = sr
    for idx in range(len(CHIP_CATALOG)):
        pr = pareto_start + idx
        cr = cs + idx
        ur = r_start + idx
        set_row_height(ws, pr, HT_DATA_ROW)
        write_cell(ws, pr, 1, f"={q_sp}!A{cr}", FMT_INT, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, pr, 2, f"={q_sp}!C{cr}", None, border=BORDER_GRID)

        pwr_inf_ur = f"({u_env_act}*{q_sp}!Z{cr}*({a['blended_base_mwh']}+{a['water_chem_mwh']})/MAX(1,H{ur}))"
        act_serv_hr = f"(AA{ur}/MAX(0.001,{inf_u})+{pwr_inf_ur})"

        for wl_i, tps_col in enumerate(("AC", "AD", "AE", "AF"), start=1):
            dom_f = f"{q_sp}!AB{cr}" if wl_i in (2, 3) else f"(0.85+0.15*{q_sp}!AB{cr})"
            tps_f = (
                f"={q_sp}!{tps_col}{cr}"
                f"*IF(AND({a['use_fp4_precision']}=1,{q_sp}!L{cr}=1),{a['fp4_throughput_mult']},1)"
                f"*{a['pd_disagg_mult']}*{dom_f}"
            )
            tps_col_ltr = get_column_letter(2 + wl_i)
            write_cell(ws, pr, 2 + wl_i, tps_f, FMT_INT, border=BORDER_GRID)
            write_cell(
                ws,
                pr,
                6 + wl_i,
                f'=IF(OR(O{ur}<=0,{tps_col_ltr}{pr}<=0),"N/A",'
                f"{act_serv_hr}/MAX(0.0001,{tps_col_ltr}{pr}*3600/1000000))",
                FMT_CURR_2,
                fill=FILL_ZEBRA if wl_i in (2, 4) else None,
                border=BORDER_GRID,
            )

    ws.merge_cells("C1:F1")
    ws.merge_cells("C2:F2")
    ws.merge_cells("C3:D3")
    ws["C1"] = active_case_caption(a)
    ws["C2"] = (
        f'=IF({a["has_opco"]}=0,"Tenant chip costs are a reference. See Summary for rent.",'
        f'IF({a["is_token_mode"]}=1,"Token case. Cost and price per million tokens.",'
        '"Rental case. Cost and rate per chip-hour."))'
    )
    for coord in ("C1", "C2"):
        ws[coord].font = FONT_SUBTITLE
        ws[coord].alignment = ALIGN_WRAP_LEFT

    ref.setdefault("builder_navigation", set()).add(ws.title)
    for coord, label, location, tip in (
        ("A3", "Summary", f"{qsheet('Summary')}!B3", "Return to the active-case summary"),
        ("B3", "Active costs and price", f"{q_un}!A17", "Review cost and pricing for the selected accelerator"),
        ("C3", "Compare accelerators", f"{q_un}!A6", "Compare reference accelerators at active campus power"),
        ("E3", "Token costs", f"{q_un}!A{pareto_start - 2}", "Compare throughput and cost by token workload"),
        ("F3", "Rack fit", f"{q_sp}!A24", "Review cooling and structural fit for the active hardware"),
        ("G3", "Edit inputs", f"{qsheet('Inputs')}!C4", "Change the active deal or scenario"),
    ):
        _set_internal_link(ws, coord, label, location, tip)

    u_map["pareto_start_r"] = str(pareto_start)
    u_map["pareto_end_r"] = str(pareto_start + len(CHIP_CATALOG) - 1)
    if reg is not None:
        reg.register_cell("unit", "pareto_top_left", SH_UNIT, "G", pareto_start, editable=False)

    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 36
    for ci in range(3, 17):
        ws.column_dimensions[get_column_letter(ci)].width = 15.0
