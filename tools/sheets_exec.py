"""Builders for 'Checks' (Tab 15) and 'Sensitivities' (Tab 6)."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from contracts import (
    CONTRACT_SCHEMA,
    PHYSICS,
    TAB_COLORS,
    ValidationRule,
    WorkbookRegistry,
    demand_utilization_formula,
    qsheet,
)
from workbook_financing_views import build_debt_evidence
from input_validation import build_checks_guard_chunks
from model_data import CHIP_CATALOG, COOLING_TIERS
from reference_comparison import build_reference_comparison
from sheets_summary import (
    ALIGN_L_WRAP,
    BDR_RPT_SUB,
    FILL_RPT_BAND,
    FILL_RPT_HEAD,
    FONT_DTL_SUB,
    FONT_DTL_TITLE,
    FONT_NAV_NOTE,
    FONT_NOTE_ARIAL,
    FONT_P4_VAL,
    FONT_RPT_SEC,
    FONT_RPT_THEAD,
    SUMMARY_PAGE_BREAKS,
    SUMMARY_PRINT_AREA,
    _active_deal_expressions,
    _get_or_create_sheet,
    _lender_result_text,
    _merge_write,
    _qsh,
    _reset_sheet_registry,
    _set_link,
    _sref,
    build_dashboard_sheet,
)
from workbook_navigation import active_case_caption
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_CENTER,
    BORDER_GRID,
    BORDER_HDR,
    BORDER_TOTAL,
    FILL_ALERT,
    FILL_OK,
    FILL_SUBTOTAL,
    FILL_WARN,
    FILL_ZEBRA,
    FMT_CURR_2,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    conditional_status_fill,
    q_col,
    write_cell,
)

__all__ = [
    "SUMMARY_PAGE_BREAKS",
    "SUMMARY_PRINT_AREA",
    "build_cover_checks_sheet",
    "build_dashboard_sheet",
    "build_sensitivities_sheet",
]


def _format_check_results(ws: Worksheet, first: int, last: int) -> None:
    """Color the result cells from their current status, leaving adjustments neutral."""
    cell = f"D{first}"
    area = f"{cell}:D{last}"
    for formula, fill in (
        (f'OR({cell}="FAIL",{cell}="AUDIT FAIL")', FILL_ALERT),
        (f'LEFT({cell},6)="REVIEW"', FILL_WARN),
        (f'OR({cell}="PASS",{cell}="ALL CHECKS PASS")', FILL_OK),
    ):
        rule = FormulaRule(formula=[formula], fill=conditional_status_fill(fill), stopIfTrue=True)
        ws.conditional_formatting.add(area, rule)


def _refresh_checks_paste_guard(wb: Workbook, ref: dict[str, Any]) -> None:
    """Write or refresh Section 3 paste-guard sub-checks on 'Checks' mirroring 100% of editable_ranges."""
    if "Checks" not in wb.sheetnames:
        return
    reg: WorkbookRegistry | None = ref.get("reg")
    checks_meta = ref.get("checks") or ref.get("cover")
    if reg is None or not checks_meta:
        return

    ws = wb["Checks"]
    if not isinstance(ws, Worksheet):
        return
    bounds_chk_row = int(checks_meta.get("bounds_chk_row", 16))
    pg_sec_row = int(checks_meta.get("pg_sec_row", 41))
    prev_last = int(checks_meta.get("pg_last_row", 0))

    # Clear any prior Section 3 rows before rewriting
    if prev_last >= pg_sec_row:
        for rng in list(ws.merged_cells.ranges):
            if rng.min_row >= pg_sec_row:
                ws.unmerge_cells(str(rng))
        for rr in range(pg_sec_row, prev_last + 1):
            for cc in range(1, 6):
                ws.cell(rr, cc, None)
    for k_del in [k for k in list(reg.cells.keys()) if k[0] == "checks" and k[1].startswith("pg_")]:
        del reg.cells[k_del]
    if "Checks" in reg.sections:
        reg.sections["Checks"] = [sec for sec in reg.sections["Checks"] if sec[1] < pg_sec_row]

    present_sheets = tuple(
        sh
        for sh in (
            "Inputs",
            "Pre-NTP & Queue Security",
            "Corporate Roll-Up",
            "Chip & Cooling Specs",
            "Sensitivities",
            "Debt & Preferred",
        )
        if sh in wb.sheetnames
    )
    chunks = build_checks_guard_chunks(
        reg,
        sheet_names=present_sheets,
        include_inputs_active_col=True,
        max_len=1600,
    )
    has_inputs_reg = any(sh == "Inputs" and rule is not None for sh, _sq, rule in reg.editable_ranges)
    fallback_inp_f = checks_meta.get("fallback_paste_guard_formula")
    capacity_check = "Active phase capacity"
    if has_inputs_reg:
        last_active_rfs = _sref(wb, ref["assump"], "last_active_rfs_q", "Inputs")
        chunks.insert(0, (capacity_check, f"=IF({last_active_rfs}>0,0,1)"))
    elif "Inputs" in present_sheets and isinstance(fallback_inp_f, str):
        chunks.insert(0, ("Inputs Active Bounds Guard", fallback_inp_f))
    if "debt_evidence_row" in ref:
        chunks.insert(0, ("Covenant years out of order", f"=1-{reg.cell('debt', 'dscr_valid').abs_ref}"))
    if not chunks:
        return

    r = pg_sec_row
    _merge_write(
        ws,
        r,
        1,
        r,
        5,
        "4. Details for pasted input checks",
        font=FONT_RPT_SEC,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_SUB,
    )
    ws.row_dimensions[r].height = 22
    reg.register_section("Checks", "Paste-Guard Sub-Checks", r)
    _set_link(ws, f"B{bounds_chk_row}", "Check pasted inputs", f"'Checks'!A{r}", "Find the affected input range")
    ws.cell(bounds_chk_row, 2).border = BORDER_GRID
    r += 1

    ws.row_dimensions[r].height = 20
    for ci, txt in (
        (1, "Sub-Check"),
        (2, "Editable Sheet & Range Partition"),
        (3, "Violations"),
        (4, "Status"),
        (5, "Rule Enforcement Scope"),
    ):
        hc = ws.cell(r, ci, txt)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_CENTER if ci in (1, 3, 4) else ALIGN_LEFT
        hc.border = BORDER_HDR
    r += 1

    pg_start_row = r
    for idx_pg, (pg_lbl, pg_formula) in enumerate(chunks, start=1):
        ws.row_dimensions[r].height = 19
        pg_code = f"PG-{idx_pg:02d}"
        write_cell(ws, r, 1, pg_code, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, pg_lbl, border=BORDER_GRID)
        write_cell(ws, r, 3, pg_formula, num_fmt=FMT_INT, border=BORDER_GRID)
        write_cell(ws, r, 4, f'=IF(C{r}=0,"PASS","FAIL")', bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
        note = (
            "Set positive capacity on at least one phase"
            if pg_lbl == capacity_check
            else "Counts out-of-range, non-numeric, or non-integer pasted values"
        )
        cn = ws.cell(r, 5, note)
        cn.font = FONT_NOTE_ARIAL
        cn.border = BORDER_GRID
        reg.register_cell("checks", f"pg_{idx_pg:02d}_val", "Checks", "C", r, editable=False)
        r += 1
    pg_end_row = r - 1

    write_cell(
        ws,
        bounds_chk_row,
        3,
        f"=SUM(C{pg_start_row}:C{pg_end_row})",
        num_fmt=FMT_INT,
        border=BORDER_GRID,
    )
    ws.cell(
        bounds_chk_row,
        5,
        "0 = At least one active phase and all editable inputs within valid bounds",
    )
    checks_meta["pg_start_row"] = pg_start_row
    checks_meta["pg_end_row"] = pg_end_row
    checks_meta["pg_last_row"] = pg_end_row


def build_cover_checks_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build the model checks, lender advisory, and scenario context."""
    ws = _get_or_create_sheet(wb, "Checks")
    reg: WorkbookRegistry | None = ref.get("reg")
    _reset_sheet_registry(reg, "Checks")
    ws.sheet_properties.tabColor = TAB_COLORS["Checks"]
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "C6"

    widths = {"A": 11.0, "B": 40.0, "C": 18.0, "D": 24.0, "E": 54.0, "F": 64.0, "G": 30.0}
    for col_l, w_val in widths.items():
        ws.column_dimensions[col_l].width = w_val

    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 34
    ws.row_dimensions[3].height = 20
    ws.cell(1, 1, "Checks").font = FONT_DTL_TITLE

    _set_link(ws, "A3", "← Back to Summary", "Summary!B1", "Return to Summary and its navigation links")
    _set_link(ws, "C3", "← Back to Appendix", "Appendix!B3", "Return to Appendix schedule index")

    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    rv = ref["rev"]
    d = ref["debt"]
    f = ref["fin"]

    deal_sel, _ = _active_deal_expressions(wb, a)
    ws.merge_cells("D3:E3")
    ws.cell(3, 4, active_case_caption(a)).font = FONT_NOTE_ARIAL

    sh_ts = _qsh(wb, "Three Statements")
    sh_rv = _qsh(wb, "Revenue & RPO")
    sh_cx = _qsh(wb, "CapEx & D&A")
    sh_cp = _qsh(wb, "Capacity & Power")
    sh_db = _qsh(wb, "Debt & Preferred")
    sh_sp = _qsh(wb, "Chip & Cooling Specs")

    _merge_write(
        ws,
        4,
        1,
        4,
        5,
        "1. Model integrity, engineering, and lending",
        font=FONT_RPT_SEC,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_SUB,
    )
    ws.row_dimensions[4].height = 22

    ws.row_dimensions[5].height = 22
    for ci, txt in (
        (1, "Check #"),
        (2, "Check or diagnostic link"),
        (3, "Actual"),
        (4, "Status"),
        (5, "Rule or target"),
    ):
        hc = ws.cell(5, ci, txt)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_CENTER if ci in (1, 3, 4) else ALIGN_LEFT
        hc.border = BORDER_HDR

    q1_l, q12_l, q40_l = q_col(1), q_col(12), q_col(40)
    q9_l, q24_l = q_col(9), q_col(24)

    min_cash = _sref(wb, a, "min_cash_buffer_m", "Inputs")
    last_rfs_q_chk = _sref(wb, a, "last_active_rfs_q", "Inputs")
    yr6_ref = _sref(wb, a, "enable_yr6_refresh", "Inputs")
    ct_q = _sref(wb, a, "contract_term_qtrs", "Inputs")
    min_dscr = _sref(wb, a, "propco_min_dscr_cov", "Inputs")
    min_dy = _sref(wb, a, "propco_min_debt_yield", "Inputs", "0.095")

    eff_pue = _sref(wb, s, "eff_pue", "Chip & Cooling Specs")
    tenant_design = _sref(wb, a, "is_pure_propco", "Inputs")
    # The tenant design uses the same capacity row as its milestone schedule.
    gen1_active = (
        f"IF({tenant_design}=1,MAX({sh_cp}!{q1_l}{c['active_it_mw']}:{q40_l}{c['active_it_mw']}),"
        f"MAX({sh_cp}!{q1_l}{c['g1_tot_mw']}:{q40_l}{c['g1_tot_mw']}))>0"
    )
    gen2_active = f"MAX({sh_cp}!{q1_l}{c['g2_tot_mw']}:{q40_l}{c['g2_tot_mw']})>0"
    first_dates = [
        f"IF({_sref(wb, a, f'phase{i}_mw', 'Inputs')}>0,{_sref(wb, a, f'eff_p{i}_rfs_q', 'Inputs')},41)"
        for i in range(1, 4)
    ]
    first_rfs = f"MIN({','.join(first_dates)})"
    rack_kw_g1 = _sref(wb, s, "rack_it_kw", "Chip & Cooling Specs")
    rack_kw_g2 = _sref(wb, s, "rack_it_kw_g2", "Chip & Cooling Specs")
    native_kw = _sref(wb, s, "max_native_kw", "Chip & Cooling Specs")
    slab_g1 = _sref(wb, s, "g1_slab_upg_m_mw", "Chip & Cooling Specs")
    slab_g2 = _sref(wb, s, "slab_upg_m_mw_g2", "Chip & Cooling Specs")
    slab_fit_g1 = _sref(wb, s, "slab_fit_breach", "Chip & Cooling Specs")
    slab_fit_g2 = _sref(wb, s, "slab_fit_breach_g2", "Chip & Cooling Specs")
    cool_g1 = f"AND({gen1_active},{rack_kw_g1}>{native_kw})"
    cool_g2 = f"AND({gen2_active},{rack_kw_g2}>{native_kw})"
    slab_breach_g1 = f"AND({gen1_active},{slab_fit_g1}=1)"
    slab_breach_g2 = f"AND({gen2_active},{slab_fit_g2}=1)"
    tier = _sref(wb, a, "cooling_tier_id", "Inputs")
    rack_limit = PHYSICS.retrofit_cdu_rating_kw

    def exceeds_fallback_rating(cohort: str, suffix: str) -> str:
        """Identify deployed fallback racks that exceed a single cooling unit."""
        rack_power = _sref(wb, s, f"rack_it_kw{suffix}", "Chip & Cooling Specs")
        catalog_count = _sref(wb, s, f"racks_per_cdu{suffix}", "Chip & Cooling Specs")
        return f"AND({cohort},{tier}=1,{catalog_count}<=0,{rack_power}>{rack_limit})"

    oversize_g1 = exceeds_fallback_rating(cool_g1, "")
    oversize_g2 = exceeds_fallback_rating(cool_g2, "_g2")

    def engineering_detail(g1: str, g2: str, clear: str) -> str:
        """Name the affected equipment and its first modeled service quarter."""
        return (
            f'IF(OR({g1},{g2}),IF({g1},IF({tenant_design}=1,"Tenant design","Gen-1")'
            f'&" from Q"&{first_rfs},"")&IF(AND({g1},{g2})," / ","")'
            f'&IF({g2},"Gen-2 from Q"&({first_rfs}+{ct_q}),""),"{clear}")'
        )

    cooling_detail = engineering_detail(cool_g1, cool_g2, "No cooling retrofit in the forecast")
    slab_detail = engineering_detail(slab_breach_g1, slab_breach_g2, "No slab upgrade in the forecast")

    # Independent 40-quarter Sources-minus-Uses cash conservation expression (non-tautological)
    indep_cash_end = (
        f"({sh_ts}!{q1_l}{f['cash_beg']}"
        f"+SUM({sh_ts}!{q1_l}{f['cfo']}:{q40_l}{f['cfo']})"
        f"+SUM({sh_ts}!{q1_l}{f['cfi']}:{q40_l}{f['cfi']})"
        f"+{sh_db}!D{d['prop_draw']}-{sh_db}!D{d['prop_repay']}"
        f"+{sh_db}!D{d['ddtl_draw']}-{sh_db}!D{d['ddtl_repay']}"
        f"-{sh_db}!D{d['fees_paid']}+{sh_db}!D{d['pref_draw']}-{sh_db}!D{d['pref_cash_div']}"
        f"+{sh_ts}!D{f['eq_issued']}-{sh_ts}!D{f['eq_dist']})"
    )

    # Post-expiry horizon threshold: final active contract quarter across Gen-1 / Gen-2
    final_contract_q = f"IF({last_rfs_q_chk}>0,{last_rfs_q_chk}+IF({yr6_ref}=1,2,1)*{ct_q}-1,0)"

    # Input paste-guard violation counter (0 when all active inputs are within valid domain bounds)
    op_mode = _sref(wb, a, "operating_mode", "Inputs")
    g1_id = _sref(wb, a, "primary_chip_id", "Inputs")
    g2_id = _sref(wb, a, "refresh_chip_id", "Inputs")
    cool_id = _sref(wb, a, "cooling_tier_id", "Inputs")
    scen_id = _sref(wb, a, "scenario_id", "Inputs")
    gpu_life = _sref(wb, a, "gpu_useful_life_yrs", "Inputs")
    wl_id = _sref(wb, a, "workload_profile_id", "Inputs")
    fp4_on = _sref(wb, a, "use_fp4_precision", "Inputs")
    pref_on = _sref(wb, a, "enable_pref_equity", "Inputs")
    term_m = _sref(wb, a, "terminal_method", "Inputs")
    tot_mw = _sref(wb, a, "total_campus_mw", "Inputs")
    p1_q = _sref(wb, a, "phase1_rfs_q", "Inputs")
    p2_q = _sref(wb, a, "phase2_rfs_q", "Inputs")
    p3_q = _sref(wb, a, "phase3_rfs_q", "Inputs")
    comp_sh = _sref(wb, a, "compute_it_share", "Inputs")
    comm_sh = _sref(wb, a, "committed_share", "Inputs")
    prepay_sh = _sref(wb, a, "customer_prepay_pct", "Inputs")
    wacc_ref = _sref(wb, a, "wacc", "Inputs")
    ke_ref = _sref(wb, a, "cost_of_equity", "Inputs")
    cap_ref = _sref(wb, a, "exit_cap_rate", "Inputs")

    guard_terms = [
        f"IF(AND({deal_sel}>=1,{deal_sel}<=5,INT({deal_sel})={deal_sel}),0,1)",
        f"IF(AND({op_mode}>=1,{op_mode}<=4,INT({op_mode})={op_mode}),0,1)",
        f"IF(AND({g1_id}>=1,{g1_id}<=9,INT({g1_id})={g1_id}),0,1)",
        f"IF(AND({g2_id}>=1,{g2_id}<=9,INT({g2_id})={g2_id}),0,1)",
        f"IF(AND({cool_id}>=1,{cool_id}<=4,INT({cool_id})={cool_id}),0,1)",
        f"IF(AND({scen_id}>=1,{scen_id}<=4,INT({scen_id})={scen_id}),0,1)",
        f"IF(AND({gpu_life}>=4,{gpu_life}<=6,INT({gpu_life})={gpu_life}),0,1)",
        f"IF(AND({wl_id}>=1,{wl_id}<=4,INT({wl_id})={wl_id}),0,1)",
        f"IF(OR({fp4_on}=0,{fp4_on}=1),0,1)",
        f"IF(OR({yr6_ref}=0,{yr6_ref}=1),0,1)",
        f"IF(OR({pref_on}=0,{pref_on}=1),0,1)",
        f"IF(OR({term_m}=1,{term_m}=2),0,1)",
        f"IF({tot_mw}>0,0,1)",
        f"IF(AND({p1_q}>=1,{p1_q}<=32,{p2_q}>=1,{p2_q}<=32,{p3_q}>=1,{p3_q}<=32),0,1)",
        f"IF(AND({comp_sh}>0,{comp_sh}<=1,{comm_sh}>=0,{comm_sh}<=1,{prepay_sh}>=0,{prepay_sh}<=1),0,1)",
        f"IF(AND({wacc_ref}>=0.01,{wacc_ref}<=0.5,{ke_ref}>=0.01,{ke_ref}<=0.5,{cap_ref}>=0.01,{cap_ref}<=0.5),0,1)",
        f"IF(AND({ct_q}>=1,{ct_q}<=120),0,1)",
    ]
    paste_guard_formula = "=" + "+".join(guard_terms)

    stab_cfads_sum = f"SUM({sh_db}!{q9_l}{d['cfads']}:{q24_l}{d['cfads']})"
    stab_ds_sum = f"SUM({sh_db}!{q9_l}{d['tot_debt_svc']}:{q24_l}{d['tot_debt_svc']})"
    valid_years = "1"
    dscr_period = '"Years 3 to 6"'
    if reg is not None and "slot_rows" in ref.get("corp", {}):
        build_debt_evidence(wb, ref, reg)
        stab_cfads_sum = reg.cell("debt", "required_cfads").abs_ref
        stab_ds_sum = reg.cell("debt", "required_tot_debt_svc").abs_ref
        valid_years = reg.cell("debt", "dscr_valid").abs_ref
        dscr_period = reg.cell("debt", "dscr_period").abs_ref
    dscr_exempt = f"{stab_ds_sum}<=0.05"
    debt_yield_exempt = f"{sh_db}!{q12_l}{d['tot_debt_end']}<=0.1"
    pue_q12_expr = f"{sh_cp}!{q12_l}{c['eff_pue']}" if "eff_pue" in c else eff_pue
    pue_q40_expr = f"{sh_cp}!{q40_l}{c['eff_pue']}" if "eff_pue" in c else eff_pue

    p = ref.get("prentp")
    cr = ref.get("corp")
    has_pr = isinstance(p, dict) and "Pre-NTP & Queue Security" in wb.sheetnames
    has_cr = isinstance(cr, dict) and "Corporate Roll-Up" in wb.sheetnames
    sh_pr = qsheet("Pre-NTP & Queue Security")
    sh_cr = qsheet("Corporate Roll-Up")
    aro_ppe_term = f"+{sh_pr}!D{p['aro_init']}" if has_pr else ""

    checks = [
        (
            "CHK-01",
            "Balance Sheet Identity (40 Quarters)",
            f"=MAX(MAX({sh_ts}!{q1_l}{f['bs_check']}:{q40_l}{f['bs_check']}),-MIN({sh_ts}!{q1_l}{f['bs_check']}:{q40_l}{f['bs_check']}))",
            lambda rr: f'=IF(C{rr}<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Max |Total Assets - (Total Liabilities + Equity)| < $0.01M across Q1..Q40",
        ),
        (
            "CHK-02",
            "Independent 40-Qtr Cash Sources vs. Uses Conservation",
            f"=ABS({indep_cash_end}-{sh_ts}!{q40_l}{f['bs_cash']})",
            lambda rr: f'=IF(C{rr}<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Independent 40-qtr CFO + CFI + Debt/Pref/Equity cash flows = Q40 BS Cash",
        ),
        (
            "CHK-03",
            "Minimum Operating Cash Floor Maintained",
            f"=MIN({sh_ts}!{q1_l}{f['bs_cash']}:{q40_l}{f['bs_cash']})",
            lambda rr: f'=IF(C{rr}>={min_cash}-0.01,"PASS","FAIL")',
            FMT_CURR_M,
            "Sponsor equity auto-cures cash shortfalls below floor without circularity",
        ),
        (
            "CHK-04",
            "RPO Backlog Roll-Forward & Post-Expiry Zero Check",
            (
                f"=ABS({sh_rv}!D{rv['rpo_book']}+{sh_rv}!D{rv['rpo_rec']}-{sh_rv}!{q40_l}{rv['rpo_end']})"
                f"+IF(40>={final_contract_q},ABS({sh_rv}!{q40_l}{rv['rpo_end']}),0)"
            ),
            lambda rr: f'=IF(C{rr}<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "TCV Bookings - Recognized Rev = Ending RPO, and 0 after contract expiry",
        ),
        (
            "CHK-05",
            "Deferred Revenue Roll-Forward & Post-Expiry Zero Check",
            (
                f"=ABS({sh_rv}!D{rv['prepay_in']}-{sh_rv}!D{rv['prepay_amort']}-{sh_rv}!{q40_l}{rv['def_end']})"
                f"+IF(40>={final_contract_q},ABS({sh_rv}!{q40_l}{rv['def_end']}),0)"
            ),
            lambda rr: f'=IF(C{rr}<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Prepay Inflows - Amortization = Ending DefRev, and 0 after contract expiry",
        ),
        (
            "CHK-06",
            "Net Property & Equipment Roll-Forward",
            f"=ABS(({sh_cx}!D{x['tot_fac_capex']}{aro_ppe_term}+{sh_cx}!D{x['tot_it_add']}-{sh_cx}!D{x['tot_book_da']})-{sh_cx}!{q40_l}{x['tot_ppe_end']})",
            lambda rr: f'=IF(C{rr}<0.01,"PASS","FAIL")',
            FMT_DEC_2,
            "Total Facility + ARO & IT Additions - Cumulative Book D&A = Ending Net PP&E",
        ),
        (
            "CHK-07",
            "Physical Power & PUE Conservation",
            (
                f"=MAX(ABS({sh_cp}!{q12_l}{c['active_it_mw']}*{pue_q12_expr}-{sh_cp}!{q12_l}{c['utility_mw']}),"
                f"ABS({sh_cp}!{q40_l}{c['active_it_mw']}*{pue_q40_expr}-{sh_cp}!{q40_l}{c['utility_mw']}))"
            ),
            lambda rr: f'=IF(C{rr}<0.001,"PASS","FAIL")',
            FMT_DEC_2,
            "Active Critical IT MW x Effective PUE = Provisioned Utility MW",
        ),
        (
            "CHK-08",
            "Cooling Tier & Rack Density Compatibility",
            # Codes 2–4 identify an unsupported Gen-1, Gen-2, or both.
            f"=IF({oversize_g1},IF({oversize_g2},4,2),IF({oversize_g2},3,IF(OR({cool_g1},{cool_g2}),1,0)))",
            lambda rr: (
                f'=IF(C{rr}>=2,"FAIL",IF(C{rr}=0,"PASS",IF({tenant_design}=1,"REVIEW TENANT COOLING","AUTO-RETROFIT")))'
            ),
            FMT_INT,
            f"={cooling_detail}",
        ),
        (
            "CHK-09",
            "Structural Slab Floor-Loading Adequacy",
            f"=MAX(IF({gen1_active},{slab_g1},0),IF({gen2_active},{slab_g2},0))",
            lambda rr: (
                f'=IF(OR({slab_breach_g1},{slab_breach_g2}),IF(C{rr}>0,"SLAB-UPGRADED","REVIEW HOST SLAB"),"PASS")'
            ),
            FMT_CURR_2,
            f"={slab_detail}",
        ),
        (
            "CHK-10",
            "Post-Stabilization Lender DSCR Covenant",
            f"=IF({stab_ds_sum}>0.05,{stab_cfads_sum}/{stab_ds_sum},0)",
            lambda rr: f'=IF({valid_years}=0,"N/A",IF(OR({dscr_exempt},C{rr}>={min_dscr}),"PASS","REVIEW"))',
            FMT_MULT,
            "Stabilized Years 3-6 CFADS / Debt Service vs. Lender Minimum DSCR Covenant",
        ),
        (
            "CHK-11",
            "Input Validation & Domain Paste Guard",
            paste_guard_formula,
            lambda rr: f'=IF(C{rr}=0,"PASS","FAIL")',
            FMT_INT,
            "0 = All active Inputs within valid integer/rate/quarter bounds (paste-safe)",
        ),
    ]

    r = 6
    chk_start_row = r
    chk_rows_by_code: dict[str, int] = {}
    for code, name, f_val, f_stat_fn, fmt, desc in checks:
        long_name = code in {"CHK-02", "CHK-04", "CHK-05"}
        ws.row_dimensions[r].height = 30 if long_name else 20
        write_cell(ws, r, 1, code, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, name, bold=True, align=ALIGN_L_WRAP if long_name else ALIGN_LEFT, border=BORDER_GRID)
        write_cell(ws, r, 3, f_val, num_fmt=fmt, border=BORDER_GRID)
        write_cell(ws, r, 4, f_stat_fn(r), bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
        cn = ws.cell(r, 5, desc)
        cn.font = FONT_NOTE_ARIAL
        cn.border = BORDER_GRID
        chk_rows_by_code[code] = r
        if reg is not None:
            slug = code.lower().replace("-", "_")
            reg.register_cell("checks", f"{slug}_val", "Checks", "C", r, editable=False)
            reg.register_cell("checks", f"{slug}_status", "Checks", "D", r, editable=False)
        r += 1
    chk_end_row = r - 1  # Row 16
    bs_chk_row = chk_rows_by_code["CHK-01"]
    retro_chk_row = chk_rows_by_code["CHK-08"]
    retro_cell = f"C{retro_chk_row}"
    oversized_detail = engineering_detail(f"OR({retro_cell}=2,{retro_cell}=4)", f"{retro_cell}>=3", "")
    ws.row_dimensions[retro_chk_row].height = 30
    ws.cell(retro_chk_row, 4).alignment = ALIGN_WRAP_CENTER
    retro_note = ws.cell(retro_chk_row, 5)
    retro_note.value = f'=IF({retro_cell}>=2,"Rack exceeds modeled CDU rating. "&{oversized_detail},{cooling_detail})'
    retro_note.alignment = ALIGN_L_WRAP
    slab_chk_row = chk_rows_by_code["CHK-09"]
    if reg is not None and "rack_weight_kg" in s:
        ws.cell(5, 6, "Engineering evidence").font = FONT_RPT_THEAD
        ws.cell(5, 6).fill = FILL_RPT_HEAD
        for check_row, target, label in (
            (retro_chk_row, "rack_it_kw", "Rack cooling demand and hall limit"),
            (slab_chk_row, "slab_rating_kg", "Rack and floor load limits"),
        ):
            address = reg.cell("specs", target).coord
            _set_link(ws, f"B{check_row}", label, f"{sh_sp}!{address}", "Open measured values and design limits")
            ws.row_dimensions[check_row].height = 38
        gen2_service_row = c["g2_tot_mw"]
        gen2_dates = [f"IF({sh_cp}!{q_col(q)}{gen2_service_row}>0,{q},41)" for q in range(1, 41)]
        gen2_period = f"H{retro_chk_row}"
        ws.column_dimensions["H"].hidden = True
        ws["H5"] = "Gen-2 first modeled service quarter"
        ws[gen2_period] = f"=MIN({','.join(gen2_dates)})"
        cooling_parts = []
        slab_parts = []
        for gen, suffix, present, service in zip(
            (1, 2), ("", "_g2"), (gen1_active, gen2_active), (first_rfs, gen2_period), strict=True
        ):
            prefix = f'"Gen-{gen} Q"&{service}&" · "'
            kw = _sref(wb, s, f"rack_it_kw{suffix}", "Chip & Cooling Specs")
            weight = _sref(wb, s, f"rack_weight_kg{suffix}", "Chip & Cooling Specs")
            load = _sref(wb, s, f"floor_load_knm2{suffix}", "Chip & Cooling Specs")
            weight_limit = _sref(wb, s, "slab_rating_kg", "Chip & Cooling Specs")
            load_limit = _sref(wb, s, "slab_rating_knm2", "Chip & Cooling Specs")
            cooling_parts.append(f'IF({present},{prefix}&{kw}&" vs "&{native_kw}&" kW/rack","")')
            slab_parts.append(
                f'IF({present},{prefix}&{weight}&" vs "&{weight_limit}&" kg/rack; "'
                f'&{load}&" vs "&{load_limit}&" kN/m²","")'
            )
        separator = f'&IF(AND({gen1_active},{gen2_active}),"   |   ","")&'
        for check_row, parts in ((retro_chk_row, cooling_parts), (slab_chk_row, slab_parts)):
            evidence = ws.cell(check_row, 6, "=" + separator.join(parts))
            evidence.font = FONT_NOTE_ARIAL
            evidence.alignment = ALIGN_L_WRAP
    dscr_chk_row = chk_rows_by_code["CHK-10"]
    bounds_chk_row = chk_rows_by_code["CHK-11"]
    _set_link(
        ws,
        f"B{dscr_chk_row}",
        "Required debt coverage (DSCR)",
        f"{sh_db}!A{d['tot_debt_svc']}",
        "Trace cash available and debt service",
    )
    ws.cell(dscr_chk_row, 2).border = BORDER_GRID
    ws.cell(
        dscr_chk_row, 5
    ).value = f'=IF({valid_years}=0,"Check covenant years",IF({dscr_exempt},"No material debt service","Minimum "&TEXT({min_dscr},"0.00x"))&" | "&{dscr_period}&" combined")'

    # Row 17: Covenant Advisory Memo — Stabilized Year-3 Debt Yield
    dy_row = r
    ws.row_dimensions[dy_row].height = 20
    write_cell(ws, dy_row, 1, "ADV-01", align=ALIGN_CENTER, border=BORDER_GRID)
    _set_link(
        ws,
        f"B{dy_row}",
        "Debt yield advisory",
        f"{sh_db}!A{d['debt_yield']}",
        "Trace annualized EBITDA and ending debt",
    )
    ws.cell(dy_row, 2).border = BORDER_GRID
    write_cell(ws, dy_row, 3, f"={sh_db}!{q12_l}{d['debt_yield']}", num_fmt=FMT_PCT, border=BORDER_GRID)
    write_cell(
        ws,
        dy_row,
        4,
        f'=IF(OR({debt_yield_exempt},C{dy_row}>={min_dy}),"PASS","REVIEW")',
        bold=True,
        align=ALIGN_CENTER,
        border=BORDER_GRID,
    )
    cn_dy = ws.cell(
        dy_row,
        5,
        f'=IF({debt_yield_exempt},"No material debt balance","Target "&TEXT({min_dy},"0.00%"))&" | Year 3 Q4"',
    )
    cn_dy.font = FONT_NOTE_ARIAL
    cn_dy.border = BORDER_GRID
    r += 1

    # Row 18: MASTER Verdict Row (fail_count in C18, master_status in D18)
    master_row = r
    ws.row_dimensions[master_row].height = 30
    write_cell(ws, master_row, 1, "MASTER", bold=True, align=ALIGN_CENTER, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(
        ws,
        master_row,
        2,
        "Model integrity and required debt coverage",
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    write_cell(
        ws,
        master_row,
        3,
        f'=COUNTIF(D{chk_start_row}:D{chk_end_row},"FAIL")',
        num_fmt=FMT_INT,
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    write_cell(
        ws,
        master_row,
        4,
        f'=IF(C{master_row}>0,"AUDIT FAIL",IF(D{dscr_chk_row}="REVIEW","REVIEW — COVENANT WARNING","PASS"))',
        bold=True,
        align=ALIGN_WRAP_CENTER,
        border=BORDER_TOTAL,
    )
    cn_m = ws.cell(
        master_row,
        5,
        "Covers audit failures and required DSCR. Debt yield is a separate advisory (ADV-01).",
    )
    _format_check_results(ws, chk_start_row, master_row)
    cn_m.font = FONT_NOTE_ARIAL
    cn_m.fill = FILL_SUBTOTAL
    cn_m.border = BORDER_TOTAL
    r += 1

    dscr_text = _lender_result_text(
        f"D{dscr_chk_row}", f"C{dscr_chk_row}", min_dscr, "0.00x", dscr_exempt, "no material debt service"
    )
    dscr_text = f'IF({valid_years}=0,"N/A (check years)",{dscr_text})'
    dy_text = _lender_result_text(
        f"D{dy_row}", f"C{dy_row}", min_dy, "0.00%", debt_yield_exempt, "no material debt balance"
    )
    _merge_write(
        ws,
        2,
        1,
        2,
        5,
        f'="Model integrity: "&IF(C{master_row}=0,"PASS","AUDIT FAIL")'
        f'&"   |   Required DSCR: "&{dscr_text}&"   |   Debt yield advisory: "&{dy_text}',
        font=FONT_DTL_SUB,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
    )

    # Row 19: Canonical Active Context Signature
    sig_row = r
    cs, ce = int(s["chip_start_r"]), int(s["chip_end_r"])
    ts, te = int(s["cool_start_r"]), int(s["cool_end_r"])
    has_op = _sref(wb, a, "has_opco", "Inputs")
    ctx_sig_formula = (
        f'="{CONTRACT_SCHEMA}|Deal="&{deal_sel}'
        f'&"|Mode="&{op_mode}'
        f'&"|Scen="&{scen_id}'
        f'&"|G1="&IFERROR(INDEX({sh_sp}!$B${cs}:$B${ce},IF({g1_id}>=1,{g1_id},99)),"INVALID")'
        f'&"|G2="&IF(AND({has_op}=1,{yr6_ref}=1),IFERROR(INDEX({sh_sp}!$B${cs}:$B${ce},IF({g2_id}>=1,{g2_id},99)),"INVALID"),"NONE")'
        f'&"|Cool="&IFERROR(INDEX({sh_sp}!$B${ts}:$B${te},IF({cool_id}>=1,{cool_id},99)),"INVALID")'
        f'&"|Life="&{gpu_life}&"y|MW="&TEXT({tot_mw},"0.0")'
    )
    ws.row_dimensions[sig_row].height = 20
    write_cell(ws, sig_row, 1, "CTX-SIG", bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
    write_cell(ws, sig_row, 2, "Scenario Context", bold=True, border=BORDER_GRID)
    _merge_write(
        ws,
        sig_row,
        3,
        sig_row,
        5,
        ctx_sig_formula,
        font=FONT_P4_VAL,
        align=ALIGN_LEFT,
        fill=FILL_ZEBRA,
        border=BORDER_GRID,
    )
    r += 2

    # The scenario signature keeps its fixed cell. Put analyst actions immediately below it.
    action_row = sig_row + 1
    _merge_write(
        ws,
        action_row,
        1,
        action_row,
        5,
        "2. Open reviews and modeled adjustments",
        font=FONT_RPT_SEC,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_SUB,
    )
    ws.row_dimensions[action_row].height = 22
    if has_pr:
        air_action = (
            f'=IF({p["nox_screen_result"]}="Host review","Host review required. Get emissions data from the site host.",'
            '"Site air review required. Confirm site-specific thresholds and source inventory.")'
        )
        actions = ((21, "Air or host review", p["nox_screen_result"], air_action),)
    else:
        actions = ()
    actions += (
        (
            22,
            "Cooling evidence",
            sh_sp + "!C27",
            f'=IF(D{retro_chk_row}="PASS","No cooling adjustment in the forecast.",'
            f'IF(D{retro_chk_row}="FAIL","Resolve unsupported rack cooling before using this case. ",'
            f'IF(D{retro_chk_row}="REVIEW TENANT COOLING","Confirm the cooling design with the tenant. ",'
            f'"Confirm the modeled retrofit with engineering. "))&E{retro_chk_row})',
        ),
        (
            23,
            "Rack and slab evidence",
            sh_sp + "!C47",
            f'=IF(D{slab_chk_row}="PASS","No slab adjustment in the forecast.",'
            f'IF(D{slab_chk_row}="REVIEW HOST SLAB","Obtain rack and floor ratings from the host. "&E{slab_chk_row},'
            f'"Confirm modeled reinforcement with engineering. "&E{slab_chk_row}))',
        ),
    )
    for action_r, label, target, detail in actions:
        ws.row_dimensions[action_r].height = 26
        _set_link(ws, f"B{action_r}", label, target, label)
        _merge_write(ws, action_r, 3, action_r, 5, detail, font=FONT_NOTE_ARIAL, align=ALIGN_L_WRAP)
    _merge_write(ws, 25, 1, 25, 5, "3. Supporting checks", font=FONT_RPT_SEC, fill=FILL_RPT_BAND)
    r = 26

    # CHK-12 & CHK-13: Pre-NTP Prerequisite & Corporate Multi-Campus Conservation Gates (wired into MASTER C18)
    extra_chk_rows: list[int] = []
    if has_pr:
        ws.row_dimensions[r].height = 20
        chk12_f = (
            f"=ABS(({sh_pr}!D{p['mpt_paid']}-{sh_pr}!D{p['mpt_app']})-{sh_pr}!{q40_l}{p['mpt_end']})"
            f"+ABS({sh_pr}!D{p['cfi_restr_cash']}+{sh_pr}!{q40_l}{p['restr_cash_end']})"
            f"+ABS({sh_pr}!{q40_l}{p['gross_sec']}-{sh_pr}!{q40_l}{p['lc_posted']}-{sh_pr}!{q40_l}{p['restr_cash_end']})"
            f"+ABS(({sh_pr}!D{p['esa_add']}-{sh_pr}!D{p['esa_amort']})-{sh_pr}!{q40_l}{p['esa_end']})"
        )
        write_cell(ws, r, 1, "CHK-12", align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, "Pre-NTP Collateral and Accounting", bold=True, border=BORDER_GRID)
        write_cell(ws, r, 3, chk12_f, num_fmt=FMT_DEC_2, border=BORDER_GRID)
        write_cell(ws, r, 4, f'=IF(C{r}<0.01,"PASS","FAIL")', bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
        cn12 = ws.cell(r, 5, "Reconciles utility escrow, transformer deposits and connection rights")
        cn12.font = FONT_NOTE_ARIAL
        cn12.border = BORDER_GRID
        extra_chk_rows.append(r)
        if reg is not None:
            reg.register_cell("checks", "chk_12_val", "Checks", "C", r, editable=False)
            reg.register_cell("checks", "chk_12_status", "Checks", "D", r, editable=False)
        r += 1

    if has_cr:
        ws.row_dimensions[r].height = 30
        pt_r = cr["port_tot_row"]
        run_col = cr.get("runway_col", "K")
        chk13_f = (
            f"=ABS({sh_cr}!N{cr['tot_funnel_mw']}-{sh_cr}!{run_col}{pt_r})"
            f"+MAX(0,MAX({sh_cr}!E{cr['lc_sub_escrow']}:N{cr['lc_sub_escrow']})-{sh_cr}!{cr['lc_limit']})"
            f"+MAX(0,-MIN({sh_cr}!E{cr['nol_end']}:N{cr['nol_end']}))"
        )
        if "profile_errors" in cr:
            chk13_f += f"+{sh_cr}!{cr['profile_errors']}"
        if "corp_cash_residual" in cr:
            chk13_f += f"+IF(ABS({sh_cr}!D{cr['corp_cash_residual']})>0.000001,1,0)"
        write_cell(ws, r, 1, "CHK-13", align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            2,
            "Campus inputs, capacity, cash, L/C and losses",
            bold=True,
            align=ALIGN_L_WRAP,
            border=BORDER_GRID,
        )
        write_cell(ws, r, 3, chk13_f, num_fmt=FMT_DEC_2, border=BORDER_GRID)
        write_cell(ws, r, 4, f'=IF(C{r}<0.01,"PASS","FAIL")', bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
        cn13 = ws.cell(r, 5, "Review enabled campuses in Corporate Roll-Up, column C.")
        cn13.font = FONT_NOTE_ARIAL
        cn13.border = BORDER_GRID
        extra_chk_rows.append(r)
        if reg is not None:
            reg.register_cell("checks", "chk_13_val", "Checks", "C", r, editable=False)
            reg.register_cell("checks", "chk_13_status", "Checks", "D", r, editable=False)
        r += 1

    host_lease_row = r
    ws.row_dimensions[r].height = 20
    write_cell(ws, r, 1, "CHK-14", align=ALIGN_CENTER, border=BORDER_GRID)
    _set_link(ws, f"B{r}", "Host lease coverage", f"{sh_cp}!C{c['host_lease_gap']}", "Trace uncovered compute terms")
    ws.cell(r, 2).border = BORDER_GRID
    write_cell(ws, r, 3, f"={sh_cp}!C{c['host_lease_gap']}", num_fmt=FMT_INT, border=BORDER_GRID)
    write_cell(ws, r, 4, f'=IF(C{r}=0,"PASS","FAIL")', bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
    cn14 = ws.cell(r, 5, "Quarters of modeled compute commitments beyond the host lease")
    cn14.font = FONT_NOTE_ARIAL
    cn14.border = BORDER_GRID
    extra_chk_rows.append(r)
    if reg is not None:
        reg.register_cell("checks", "chk_14_val", "Checks", "C", r, editable=False)
        reg.register_cell("checks", "chk_14_status", "Checks", "D", r, editable=False)
    r += 1

    if "advance_excess_m" in rv:
        write_cell(ws, r, 1, "CHK-15", border=BORDER_GRID)
        _set_link(
            ws, f"B{r}", "Customer advance vs. contract", f"{sh_rv}!{rv['advance_excess_m']}", "Review excess advances"
        )
        write_cell(ws, r, 3, f"={sh_rv}!{rv['advance_excess_m']}", num_fmt=FMT_DEC_2, border=BORDER_GRID)
        write_cell(ws, r, 4, f'=IF(C{r}>0.00000001,"FAIL","PASS")', bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            5,
            f'=IF(D{r}="FAIL","Advance exceeds bookings. Reduce prepayment.","Advance covered by committed revenue.")',
            border=BORDER_GRID,
        )
        extra_chk_rows.append(r)
        if reg is not None:
            reg.register_cell("checks", "advance_status", "Checks", "D", r)
        r += 1
    e_start, e_end = extra_chk_rows[0], extra_chk_rows[-1]
    _format_check_results(ws, e_start, e_end)
    write_cell(
        ws,
        master_row,
        3,
        f'=COUNTIF(D{chk_start_row}:D{chk_end_row},"FAIL")+COUNTIF(D{e_start}:D{e_end},"FAIL")',
        num_fmt=FMT_INT,
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )

    if reg is not None:
        reg.register_section("Checks", "Master Audit Gates", 4)
        reg.register_section("Checks", "Open reviews and modeled adjustments", action_row)
        reg.register_cell("checks", "debt_yield_val", "Checks", "C", dy_row, editable=False)
        reg.register_cell("checks", "debt_yield_status", "Checks", "D", dy_row, editable=False)
        reg.register_cell("checks", "fail_count", "Checks", "C", master_row, editable=False)
        reg.register_cell("checks", "master_status", "Checks", "D", master_row, editable=False)
        reg.register_cell("checks", "context_sig", "Checks", "C", sig_row, editable=False)

    air_review_row = r if has_pr else None
    if has_pr:
        ws.row_dimensions[r].height = 24
        write_cell(ws, r, 1, "ADV-02", align=ALIGN_CENTER, border=BORDER_GRID)
        _set_link(ws, f"B{r}", "Air planning screen", p["nox_screen_result"], "See the synthetic emissions comparison")
        ws.cell(r, 2).border = BORDER_GRID
        write_cell(
            ws,
            r,
            3,
            f'=IF({p["nox_screen_result"]}="Host review","Pending host data",{p["nox_tpy"]})',
            num_fmt=FMT_DEC_2,
            align=ALIGN_L_WRAP,
            border=BORDER_GRID,
        )
        cd = write_cell(ws, r, 4, "SITE REVIEW REQUIRED", bold=True, border=BORDER_GRID)
        cd.alignment = ALIGN_L_WRAP
        ce = ws.cell(
            r,
            5,
            f'=IF({p["nox_screen_result"]}="Host review","Get emissions data from the site host",'
            f'TEXT({p["nox_tpy"]},"0.00")&" tpy vs "&TEXT({p["nox_screen"]},"0.00")&" synthetic. "&{p["nox_screen_result"]})',
        )
        ce.font = FONT_NOTE_ARIAL
        ce.alignment = ALIGN_L_WRAP
        ce.border = BORDER_GRID
        if reg is not None:
            reg.register_cell("checks", "air_site_review_status", "Checks", "D", r, editable=False)
        r += 1

    ws.row_dimensions[r].height = 8
    pg_sec_row = r + 1

    checks_meta: dict[str, Any] = {
        "master_status": f"D{master_row}",
        "action_row": action_row,
        "dscr_check_row": dscr_chk_row,
        "fail_count": f"C{master_row}",
        "chk_start_row": chk_start_row,
        "chk_end_row": chk_end_row,
        "bs_val_cell": f"C{bs_chk_row}",
        "bs_status_cell": f"D{bs_chk_row}",
        "dscr_val_cell": f"C{dscr_chk_row}",
        "dscr_status_cell": f"D{dscr_chk_row}",
        "dscr_exempt": dscr_exempt,
        "retrofit_status_cell": f"D{retro_chk_row}",
        "slab_status_cell": f"D{slab_chk_row}",
        "retrofit_detail_cell": f"E{retro_chk_row}",
        "slab_detail_cell": f"E{slab_chk_row}",
        "host_lease_status_cell": f"D{host_lease_row}",
        "bounds_chk_row": bounds_chk_row,
        "input_bounds_val_cell": f"C{bounds_chk_row}",
        "input_bounds_status_cell": f"D{bounds_chk_row}",
        "debt_yield_status_cell": f"D{dy_row}",
        "debt_yield_val_cell": f"C{dy_row}",
        "debt_yield_exempt": debt_yield_exempt,
        "context_sig_cell": f"C{sig_row}",
        "pg_sec_row": pg_sec_row,
        "fallback_paste_guard_formula": paste_guard_formula,
    }
    if air_review_row is not None:
        checks_meta["air_review_row"] = air_review_row
    ref["cover"] = checks_meta
    ref["checks"] = checks_meta
    _refresh_checks_paste_guard(wb, ref)


def build_sensitivities_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build five live sensitivity matrices and a protected reference comparison."""
    ws = _get_or_create_sheet(wb, "Sensitivities")
    reg: WorkbookRegistry | None = ref.get("reg")
    _reset_sheet_registry(reg, "Sensitivities")
    ws.sheet_properties.tabColor = TAB_COLORS["Sensitivities"]
    ws.views.sheetView[0].showGridLines = False
    ws.freeze_panes = "A4"

    ws.column_dimensions["A"].width = 34.0
    ws.column_dimensions["B"].width = 15.5
    for ci in range(3, 8):
        ws.column_dimensions[get_column_letter(ci)].width = 15.5

    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 22
    ws.cell(1, 1, "Sensitivity tests").font = FONT_DTL_TITLE
    a = ref["assump"]
    _merge_write(ws, 2, 1, 2, 7, active_case_caption(a), font=FONT_DTL_SUB)
    s = ref["specs"]
    u = ref["unit"]

    sh_sp = _qsh(wb, "Chip & Cooling Specs")
    sh_ue = _qsh(wb, "Unit Economics")

    cs = int(s["chip_start_r"])
    us = int(u["tbl_start_r"])
    ts = int(s["cool_start_r"])

    inf_util = _sref(wb, a, "inference_fleet_util", "Inputs")
    sc_util = _sref(wb, a, "scen_util_delta", "Inputs")
    comm_sh = _sref(wb, a, "committed_share", "Inputs")
    spot_u = _sref(wb, a, "spot_base_util", "Inputs")
    fp4_on = _sref(wb, a, "use_fp4_precision", "Inputs")
    fp4_m = _sref(wb, a, "fp4_throughput_mult", "Inputs")
    pd_m = _sref(wb, a, "pd_disagg_mult", "Inputs")
    rma_buf = _sref(wb, a, "rma_spare_buffer", "Inputs")
    gpu_life = _sref(wb, a, "gpu_useful_life_yrs", "Inputs")
    sofr = _sref(wb, a, "base_sofr", "Inputs")
    sc_spread = _sref(wb, a, "scen_spread_bps", "Inputs", "0")
    prop_spread = _sref(wb, a, "propco_spread_bps", "Inputs", "0")
    sre_pct = _sref(wb, a, "sre_infra_pct_rev", "Inputs")
    rd_pct = _sref(wb, a, "rd_pct_rev", "Inputs")
    sga_pct = _sref(wb, a, "sga_pct_rev", "Inputs")
    rd_fixed = _sref(wb, a, "rd_base_qtr_m", "Inputs", "0")
    sga_fixed = _sref(wb, a, "sga_base_qtr_m", "Inputs", "0")
    dc_staff = _sref(wb, a, "dc_ops_staff_mw_yr", "Inputs")
    ptax = _sref(wb, a, "prop_tax_ins_mw_yr", "Inputs")
    bl_mwh = _sref(wb, a, "blended_base_mwh", "Inputs")
    water_mwh = _sref(wb, a, "water_chem_mwh", "Inputs", "0")
    has_prop = _sref(wb, a, "has_propco", "Inputs")
    has_op = _sref(wb, a, "has_opco", "Inputs", "1")
    is_tok = _sref(wb, a, "is_token_mode", "Inputs", "0")
    base_mep = _sref(wb, a, "base_mep_m_mw", "Inputs")
    sc_capex = _sref(wb, a, "scen_capex_mult", "Inputs")
    tax_mult = _sref(wb, a, "eff_sales_tax_mult", "Inputs")
    mep_life = _sref(wb, a, "mep_life_yrs", "Inputs")
    shell_life = _sref(wb, a, "shell_life_yrs", "Inputs")

    racks_mw = _sref(wb, s, "racks_per_mw", "Chip & Cooling Specs")
    chips_rk = _sref(wb, s, "chips_per_rack", "Chip & Cooling Specs")
    rack_kw = _sref(wb, s, "rack_it_kw", "Chip & Cooling Specs")
    infer_lf = _sref(wb, s, "infer_lf", "Chip & Cooling Specs")
    train_lf = _sref(wb, s, "train_lf", "Chip & Cooling Specs", infer_lf)
    eff_tps = _sref(wb, s, "eff_tps", "Chip & Cooling Specs", "1000")
    liq_pct = _sref(wb, s, "liquid_heat_pct", "Chip & Cooling Specs", "1")
    max_inlet = _sref(wb, s, "max_inlet_c", "Chip & Cooling Specs", "45")
    eff_pue = _sref(wb, s, "eff_pue", "Chip & Cooling Specs")
    mep_mw_active = _sref(wb, s, "mep_m_mw", "Chip & Cooling Specs", "0")
    slab_mw_active = _sref(wb, s, "g1_slab_upg_m_mw", "Chip & Cooling Specs", "0")
    rack_weight = _sref(wb, s, "rack_weight_kg", "Chip & Cooling Specs", "0")
    floor_load = _sref(wb, s, "floor_load_knm2", "Chip & Cooling Specs", "0")

    u_tco_hr = _sref(wb, u, "active_tco_hr", "Unit Economics")
    u_hw_da = _sref(wb, u, "active_hw_da_hr", "Unit Economics")
    u_fac_pwr = _sref(wb, u, "active_fac_pwr_hr", "Unit Economics")
    u_int_hr = _sref(wb, u, "active_int_hr", "Unit Economics")
    u_propco_int_hr = _sref(wb, u, "active_propco_int_hr", "Unit Economics", u_int_hr)
    u_ddtl_balance_hr = _sref(wb, u, "active_ddtl_balance_hr", "Unit Economics", "0")
    u_propco_ltc = _sref(wb, u, "active_propco_ltc", "Unit Economics", "0")
    u_propco_balance = _sref(wb, u, "property_balance_factor", "Unit Economics", "0")
    u_hours_yr = _sref(wb, u, "active_billable_hours_yr", "Unit Economics", "0")
    u_price_hr = _sref(wb, u, "active_price_hr", "Unit Economics")
    spot_u_eff = demand_utilization_formula(spot_u, sc_util, 0.98)
    inf_u = demand_utilization_formula(inf_util, sc_util, 0.9)
    u_mode_s = f"IF({is_tok}=1,{inf_u},MIN(0.98,{comm_sh}+(1-{comm_sh})*{spot_u_eff}))"
    lf_mode_s = f"IF({is_tok}=1,{infer_lf},0.65*{train_lf}+0.35*{infer_lf})"
    u_fslot = _sref(wb, u, "active_fixed_slot_hr", "Unit Economics", f"(({u_hw_da}+{u_fac_pwr}+{u_int_hr})*{u_mode_s})")
    u_pwr_inf = _sref(wb, u, "active_pwr_active_hr", "Unit Economics", "0")
    u_rev_mtok = _sref(wb, u, "active_rev_mtok", "Unit Economics", "0.50")

    def _sec_band(row_i: int, title: str, max_c: int = 7) -> None:
        ws.row_dimensions[row_i].height = 22
        _merge_write(ws, row_i, 1, row_i, max_c, title, font=FONT_RPT_SEC, fill=FILL_RPT_BAND, border=BDR_RPT_SUB)
        if reg is not None:
            reg.register_section("Sensitivities", title, row_i)

    # ------------------------------------------------------------------
    # Matrix 1: Chip Architecture (9 SKUs) x Interactivity SLA (4 Profiles)
    # ------------------------------------------------------------------
    r = 4
    m1_sec_r = r
    _sec_band(r, "1. Accelerator x Interactivity -> Serving Cost ($ / 1M Blended Tokens)", 6)
    r += 1
    ws.row_dimensions[r].height = 21
    m1_hdrs = (
        "Accelerator Platform",
        "Site & Hardware $/hr",
        "1: Chat (60 tok/s/u)",
        "2: Reason (75 tok/s/u)",
        "3: Agentic (100 tok/s/u)",
        "4: Batch (20 tok/s/u)",
    )
    for ci, ht in enumerate(m1_hdrs, start=1):
        hc = ws.cell(r, ci, ht)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_LEFT if ci == 1 else ALIGN_CENTER
        hc.border = BORDER_HDR
    r += 1

    m1_start_r = r
    has_pareto = "pareto_start_r" in u
    pareto_s = int(u.get("pareto_start_r", 37))
    for idx in range(len(CHIP_CATALOG)):
        cr = cs + idx
        ur = us + idx
        pr = pareto_s + idx
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, f"={sh_sp}!C{cr}", bold=True, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            2,
            f'=IF({has_op}=0,"N/A",{sh_ue}!M{ur})',
            num_fmt=FMT_CURR_2,
            fill=FILL_ZEBRA,
            border=BORDER_GRID,
        )
        for wl_i, tps_col in enumerate(("AC", "AD", "AE", "AF"), start=1):
            if has_pareto:
                pareto_col = get_column_letter(6 + wl_i)
                cost_tok_f = f'=IF({has_op}=0,"N/A",{sh_ue}!{pareto_col}{pr})'
            else:
                dom_f = f"{sh_sp}!AB{cr}" if wl_i in (2, 3) else f"(0.85+0.15*{sh_sp}!AB{cr})"
                tps_f = f"({sh_sp}!{tps_col}{cr}*IF(AND({fp4_on}=1,{sh_sp}!L{cr}=1),{fp4_m},1)*{pd_m}*{dom_f})"
                cost_tok_f = f'=IF(OR({has_op}=0,{u_hours_yr}<=0,{inf_u}<=0),"N/A",({sh_ue}!M{ur}*{u_mode_s})/MAX(0.001,{tps_f}*{inf_u}*3600/1000000))'
            write_cell(ws, r, 2 + wl_i, cost_tok_f, num_fmt=FMT_CURR_2, border=BORDER_GRID)
        r += 1
    m1_end_r = r - 1
    ws.row_dimensions[r].height = 8
    r += 1

    # ------------------------------------------------------------------
    # Matrix 2: Rental Pricing ($/Chip-hr) x Fleet Utilization (%)
    # ------------------------------------------------------------------
    m2_sec_r = r
    _sec_band(r, "2. Price x Fleet Utilization -> Unit Margin Before Corporate Overhead (%)", 7)
    r += 1
    ws.row_dimensions[r].height = 21
    rates = (3.50, 4.50, 5.45, 6.50, 7.50)
    utils = (0.65, 0.75, 0.85, 0.90, 0.95)
    for ci, htxt in ((1, "Committed Rate \\ Fleet Util ->"), (2, "Revenue $M/MW-yr")):
        hc = ws.cell(r, ci, htxt)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_LEFT if ci == 1 else ALIGN_CENTER
        hc.border = BORDER_HDR
    u_hdr_r = r
    for ui, uv in enumerate(utils, start=3):
        write_cell(ws, r, ui, uv, num_fmt=FMT_PCT, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"C{u_hdr_r}:G{u_hdr_r}",
            ValidationRule("decimal", "between", "0.10", "1.00", "Enter fleet utilization between 10% and 100%."),
        )
    r += 1

    m2_start_r = r
    m2_mid_r = m2_start_r + 2
    chips_per_mw_g1 = f"({racks_mw}*{chips_rk}*(1-{rma_buf}))"
    pwr_mode_s = f"({u_pwr_inf}*({lf_mode_s}/MAX(0.01,{infer_lf})))"
    for rv_p in rates:
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, rv_p, num_fmt=FMT_CURR_2, is_input=True, bold=True, border=BORDER_GRID)
        tok_rev_r = f"({u_rev_mtok}*($A{r}/MAX(0.01,$A${m2_mid_r})))"
        mw_rev_f = (
            f'=IF({has_op}=0,"N/A",'
            f"IF({is_tok}=1,{tok_rev_r}*{chips_per_mw_g1}*{eff_tps}*{inf_u}*8760*3600/1000000000000,"
            f"$A{r}*{chips_per_mw_g1}*8760*0.90/1000000))"
        )
        write_cell(
            ws,
            r,
            2,
            mw_rev_f,
            num_fmt=FMT_CURR_M,
            fill=FILL_ZEBRA,
            border=BORDER_GRID,
        )
        for ui in range(3, 3 + len(utils)):
            ul = get_column_letter(ui)
            cost_hr_ul = f"({u_fslot}/MAX(0.01,{ul}${u_hdr_r})+{pwr_mode_s})"
            marg_m12 = f"(($A{r}-{cost_hr_ul})/MAX(0.01,$A{r}))"
            tok_cost_ul = f"(({u_fslot}/MAX(0.01,{ul}${u_hdr_r})+{u_pwr_inf})/MAX(0.0001,{eff_tps}*3600/1000000))"
            marg_m3 = f"(({tok_rev_r}-{tok_cost_ul})/MAX(0.0001,{tok_rev_r}))"
            write_cell(
                ws,
                r,
                ui,
                f'=IF({has_op}=0,"N/A",IF({is_tok}=1,{marg_m3},{marg_m12}))',
                num_fmt=FMT_PCT,
                border=BORDER_GRID,
            )
        r += 1
    m2_end_r = r - 1
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"A{m2_start_r}:A{m2_end_r}",
            ValidationRule("decimal", "greaterThan", "0", None, "Enter a positive $/Chip-hr rental rate."),
        )
    ws.row_dimensions[r].height = 8
    r += 1

    # ------------------------------------------------------------------
    # Matrix 3: GPU Useful Life (4/5/6 Yrs) x Debt Credit Spread (bps)
    # ------------------------------------------------------------------
    m3_sec_r = r
    _sec_band(r, "3. GPU Useful Life x GPU Debt Spread (bps) -> Burdened Pre-Tax Margin (%)", 7)
    r += 1
    ws.row_dimensions[r].height = 21
    spreads_bps = (175.0, 225.0, 275.0, 375.0, 475.0)
    for ci, htxt in ((1, "GPU GAAP Useful Life (Yrs)"), (2, "HW D&A ($/hr)")):
        hc = ws.cell(r, ci, htxt)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_LEFT if ci == 1 else ALIGN_CENTER
        hc.border = BORDER_HDR
    sp_hdr_r = r
    for si, spv in enumerate(spreads_bps, start=3):
        write_cell(ws, r, si, spv, num_fmt=FMT_DEC_1, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"C{sp_hdr_r}:G{sp_hdr_r}",
            ValidationRule("decimal", "between", "0", "2000", "Enter a GPU debt credit spread from 0 to 2,000 bps."),
        )
    r += 1

    m3_start_r = r
    eff_rev_hr = f"IF({is_tok}=1,{u_rev_mtok}*({eff_tps}*3600/1000000),{u_price_hr})"
    fixed_overhead_hr = f"(4000000*({rd_fixed}+{sga_fixed})/{u_hours_yr})"
    for life_y in (4, 5, 6):
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, life_y, num_fmt=FMT_INT, is_input=True, bold=True, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            2,
            f'=IF(OR({has_op}=0,{u_hours_yr}<=0),"N/A",{u_hw_da}*({gpu_life}/MAX(1,$A{r})))',
            num_fmt=FMT_CURR_2,
            fill=FILL_ZEBRA,
            border=BORDER_GRID,
        )
        for si in range(3, 3 + len(spreads_bps)):
            sl = get_column_letter(si)
            int_adj = f"({u_propco_int_hr}+{u_ddtl_balance_hr}*({sofr}+({sl}${sp_hdr_r}+{sc_spread})/10000))"
            tot_c = f"($B{r}+{u_fac_pwr}+{int_adj}+{eff_rev_hr}*({sre_pct}+{rd_pct}+{sga_pct})+{fixed_overhead_hr})"
            write_cell(
                ws,
                r,
                si,
                f'=IF(OR({has_op}=0,{u_hours_yr}<=0,{eff_rev_hr}<=0),"N/A",({eff_rev_hr}-{tot_c})/{eff_rev_hr})',
                num_fmt=FMT_PCT,
                border=BORDER_GRID,
            )
        r += 1
    m3_end_r = r - 1
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"A{m3_start_r}:A{m3_end_r}",
            ValidationRule("whole", "between", "2", "10", "Enter a whole GPU useful life between 2 and 10 years."),
        )
    ws.row_dimensions[r].height = 8
    r += 1

    # ------------------------------------------------------------------
    # Matrix 4: PropCo Build Cost ($M/MW) x Base NNN Lease Rate ($/kW-mo)
    # ------------------------------------------------------------------
    m4_sec_r = r
    _sec_band(r, "4. PropCo Build Cost ($M/MW) x Base NNN Lease Rate ($/kW-mo) -> Stabilized NOI Yield on Cost (%)", 7)
    r += 1
    ws.row_dimensions[r].height = 21
    lease_rates = (125.0, 140.0, 152.0, 170.0, 190.0)
    build_costs = (9.5, 10.5, 11.8, 12.8, 14.0)
    for ci, htxt in ((1, "Turnkey Cost ($M/MW) \\ Rent ->"), (2, "Campus CapEx ($M)")):
        hc = ws.cell(r, ci, htxt)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_LEFT if ci == 1 else ALIGN_CENTER
        hc.border = BORDER_HDR
    lr_hdr_r = r
    for li, lrv in enumerate(lease_rates, start=3):
        write_cell(ws, r, li, lrv, num_fmt=FMT_CURR_2, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"C{lr_hdr_r}:G{lr_hdr_r}",
            ValidationRule("decimal", "greaterThan", "0", None, "Enter a positive $/kW-mo lease rate."),
        )
    r += 1

    sens_tot_mw = _sref(wb, a, "total_campus_mw", "Inputs", "100")
    m4_start_r = r
    for bc in build_costs:
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, bc, num_fmt=FMT_CURR_2, is_input=True, bold=True, border=BORDER_GRID)
        write_cell(ws, r, 2, f"=A{r}*{sens_tot_mw}", num_fmt=FMT_CURR_M, fill=FILL_ZEBRA, border=BORDER_GRID)
        for li in range(3, 3 + len(lease_rates)):
            ll = get_column_letter(li)
            ann_rent_mw = f"({ll}${lr_hdr_r}*1000*12/1000000)"
            ann_noi_mw = f"({ann_rent_mw}-{dc_staff}-{ptax})"
            write_cell(ws, r, li, f"={ann_noi_mw}/MAX(0.01,$A{r})", num_fmt=FMT_PCT_2, border=BORDER_GRID)
        r += 1
    m4_end_r = r - 1
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"A{m4_start_r}:A{m4_end_r}",
            ValidationRule("decimal", "greaterThan", "0", None, "Enter a positive $M/MW build cost."),
        )
    ws.row_dimensions[r].height = 8
    r += 1

    # ------------------------------------------------------------------
    # Matrix 5: Facility Cooling Tier (1-4) x Power Price ($/MWh) -> All-In $/Chip-hr TCO
    # Hold the lending policy fixed and charge for the cooling-tier change in funded CapEx.
    # ------------------------------------------------------------------
    m5_sec_r = r
    _sec_band(r, "5. Cooling Tier x Power Price ($/MWh) -> Active Chip Site & Hardware Cost ($/hr)", 7)
    r += 1
    ws.row_dimensions[r].height = 21
    pwr_prices = (45.0, 62.0, 75.0, 90.0, 110.0)
    for ci, htxt in ((1, "Facility Cooling Architecture"), (2, "Eff. Tier PUE")):
        hc = ws.cell(r, ci, htxt)
        hc.font = FONT_RPT_THEAD
        hc.fill = FILL_RPT_HEAD
        hc.alignment = ALIGN_LEFT if ci == 1 else ALIGN_CENTER
        hc.border = BORDER_HDR
    pp_hdr_r = r
    for pi, ppv in enumerate(pwr_prices, start=3):
        write_cell(ws, r, pi, ppv, num_fmt=FMT_CURR_2, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_HDR)
    if reg is not None:
        reg.add_editable_range(
            "Sensitivities",
            f"C{pp_hdr_r}:G{pp_hdr_r}",
            ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive $/MWh power price."),
        )
    r += 1

    m5_start_r = r
    ann_bill_hrs_mw = f"MAX(1,{chips_per_mw_g1}*8760*{u_mode_s})"
    prop_ann_rate = f"({sofr}+({prop_spread}+{sc_spread})/10000)"
    for idx_t in range(len(COOLING_TIERS)):
        tr = ts + idx_t
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, f"={sh_sp}!C{tr}", bold=True, border=BORDER_GRID)
        ret_t = f"({rack_kw}>{sh_sp}!H{tr})"
        tier_eff_pue_f = (
            f"=IF({liq_pct}=0,"
            f"IF({sh_sp}!A{tr}<=2,1.38-IF(AND({ret_t},{sh_sp}!A{tr}=1),0.08,0),1.34),"
            f"{sh_sp}!D{tr}-IF(AND({ret_t},{sh_sp}!A{tr}=1),0.08,0)+IF(AND({sh_sp}!A{tr}=4,{max_inlet}<43),0.06,0))"
        )
        write_cell(ws, r, 2, tier_eff_pue_f, num_fmt=FMT_DEC_2, fill=FILL_ZEBRA, border=BORDER_GRID)

        tier_retro_m = f"IF({ret_t},IF({sh_sp}!A{tr}=1,0.75,0.35),0)"
        tier_mep_mw = f"(({base_mep}*{sh_sp}!E{tr}+{sh_sp}!F{tr}+{tier_retro_m})*{sc_capex}*{tax_mult})"
        tier_slab_mw = f"IF(OR({rack_weight}>{sh_sp}!I{tr},{floor_load}>{sh_sp}!L{tr}),0.18,0)"
        mep_delta = f"({tier_mep_mw}-{mep_mw_active})"
        slab_delta = f"({tier_slab_mw}-{slab_mw_active})"
        cooling_da = f"{mep_delta}/MAX(1,{mep_life})+{slab_delta}/MAX(1,{shell_life})"
        cooling_interest = f"({mep_delta}+{slab_delta})*{u_propco_ltc}*{u_propco_balance}*{prop_ann_rate}"
        cooling_cost_delta = f"IF({has_prop}=1,({cooling_da}+{cooling_interest})*1000000/{ann_bill_hrs_mw},0)"

        for pi in range(3, 3 + len(pwr_prices)):
            pl = get_column_letter(pi)
            pwr_delta_hr = f"({lf_mode_s}*($B{r}*({pl}${pp_hdr_r}+{water_mwh})-{eff_pue}*({bl_mwh}+{water_mwh}))/MAX(1,{chips_per_mw_g1}))"
            write_cell(
                ws,
                r,
                pi,
                f'=IF(OR({has_op}=0,{u_hours_yr}<=0),"N/A",{u_tco_hr}+{pwr_delta_hr}+{cooling_cost_delta})',
                num_fmt=FMT_CURR_2,
                border=BORDER_GRID,
            )
        r += 1
    m5_end_r = r - 1
    chart_start_row = m5_end_r + 2

    if reg is not None:
        reg.register_cell("sensitivities", "m1_top_left", "Sensitivities", "C", m1_start_r, editable=False)
        reg.register_cell("sensitivities", "m2_mid_rate", "Sensitivities", "A", m2_mid_r, editable=False)
        reg.register_cell("sensitivities", "m2_top_left", "Sensitivities", "C", m2_start_r, editable=False)
        reg.register_cell("sensitivities", "m3_top_left", "Sensitivities", "C", m3_start_r, editable=False)
        reg.register_cell("sensitivities", "m4_top_left", "Sensitivities", "C", m4_start_r, editable=False)
        reg.register_cell("sensitivities", "m5_top_left", "Sensitivities", "C", m5_start_r, editable=False)

    ref.setdefault("builder_navigation", set()).add(ws.title)
    _set_link(ws, "A3", "Summary", "Summary!B3", "Return to Summary")
    for col, label, target in (
        ("B", "Chip & work", m1_sec_r + 1),
        ("C", "Rate & use", m2_sec_r),
        ("D", "Life & debt", m3_sec_r),
        ("E", "Build & rent", m4_sec_r),
        ("F", "Cooling & power", m5_sec_r),
        ("G", "Margin chart", chart_start_row),
    ):
        _set_link(ws, f"{col}3", label, f"Sensitivities!A{target}", f"Open {label.lower()}")
    for row, note in (
        (m1_end_r + 1, "Site, hardware and interest costs. Holds cooling, campus and utilization fixed."),
        (
            m2_end_r + 1,
            "Rental revenue assumes 90% use. Token rates index the active token price at active inference use.",
        ),
        (
            m3_end_r + 1,
            "Includes fixed and variable corporate overhead. Holds price, site costs and property loan interest fixed.",
        ),
        (m4_end_r + 1, "Compares a standalone landlord case at the active staff and property costs."),
        (
            m5_end_r + 1,
            "Includes cooling and slab depreciation and interest. Holds property leverage and GPU terms fixed.",
        ),
    ):
        ws.row_dimensions[row].height = 18
        _merge_write(ws, row, 1, row, 7, note, font=FONT_NAV_NOTE)

    ref["sensitivities"] = {
        "m1_sec_r": m1_sec_r,
        "m1_start_r": m1_start_r,
        "m1_end_r": m1_end_r,
        "m2_sec_r": m2_sec_r,
        "m2_hdr_r": u_hdr_r,
        "m2_start_r": m2_start_r,
        "m2_end_r": m2_end_r,
        "m3_sec_r": m3_sec_r,
        "m3_hdr_r": sp_hdr_r,
        "m3_start_r": m3_start_r,
        "m3_end_r": m3_end_r,
        "m4_sec_r": m4_sec_r,
        "m4_hdr_r": lr_hdr_r,
        "m4_start_r": m4_start_r,
        "m4_end_r": m4_end_r,
        "m5_sec_r": m5_sec_r,
        "m5_hdr_r": pp_hdr_r,
        "m5_start_r": m5_start_r,
        "m5_end_r": m5_end_r,
        "chart_start_row": chart_start_row,
    }
    if reg is not None and "Summary" in wb.sheetnames:
        build_reference_comparison(ws, reg)
    _refresh_checks_paste_guard(wb, ref)
