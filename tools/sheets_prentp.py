"""Builder for Appendix Tab 9: 'Pre-NTP & Queue Security' (Permitting, Queue Collateral & Slot Prerequisites)."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from contracts import DEAL_PRESETS, ValidationRule, WorkbookRegistry, qsheet
from model_data import DEFAULT_INPUTS
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    COL_FY_START,
    COL_LABEL,
    COL_NOTE,
    COL_Q_START,
    COL_TOTAL,
    COL_UNIT,
    FILL_ACTIVE_DEAL,
    FILL_COL_HDR,
    FILL_INPUT,
    FILL_OK,
    FILL_SUBTOTAL,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    FONT_TBL_HDR,
    HT_INPUT_ROW,
    HT_TBL_HDR,
    add_section_row,
    set_row_height,
    setup_timeseries_headers,
    write_cell,
    write_ts_row,
)

SH_INPUTS = "Inputs"
SH_PRENTP = "Pre-NTP & Queue Security"
SH_SPECS = "Chip & Cooling Specs"

RULE_REGIME = ValidationRule(
    "whole",
    "between",
    "1",
    "5",
    "Choose Regime 1 (FERC 2023), 2 (PJM M14H/GS-5), 3 (ERCOT Batch Zero/SB6), 4 (Industrial Brownfield), or 5 (Hydro Basin).",
)
RULE_LEAD_Q = ValidationRule("whole", "between", "0", "24", "Enter pre-NTP lead time from 0 to 24 quarters.")
RULE_AIR_PATH = ValidationRule(
    "whole",
    "between",
    "1",
    "3",
    "Choose Air Pathway 1 (Tier-4 SCR Minor <100 tpy), 2 (Tier-2 Title V/PSD <250 tpy), or 3 (HV Grid/Fuel-Cell Exempt).",
)
RULE_GEN_SHARE = ValidationRule(
    "decimal", "between", "0", "1.5", "Enter standby engine sizing between 0% and 150% of IT MW."
)
RULE_GEN_HRS = ValidationRule(
    "decimal", "between", "0", "500", "Enter annual generator runtime between 0 and 500 hours/yr."
)
RULE_NONNEG = ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive amount.")
RULE_PCT_0_1 = ValidationRule("decimal", "between", "0", "1", "Enter a percentage between 0% and 100%.")
RULE_REL_Q = ValidationRule("whole", "between", "1", "40", "Enter collateral release tenor from 1 to 40 quarters.")
RULE_ESA_LIFE = ValidationRule(
    "whole", "between", "5", "40", "Enter ESA connection rights useful life from 5 to 40 years."
)
RULE_ARO_DISC = ValidationRule(
    "decimal", "between", "0.01", "0.25", "Enter an annual ARO discount rate between 1% and 25%."
)


def _deal_val(key: str, deal_idx_1: int) -> int | float:
    val = DEFAULT_INPUTS[key]
    ov = DEAL_PRESETS[deal_idx_1 - 1].overrides
    if key in ov:
        val = ov[key]
    return val


def build_prentp_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build 'Pre-NTP & Queue Security' (Appendix Tab 9) before CapEx, OpEx, and Three Statements."""
    ws = wb.create_sheet(SH_PRENTP)
    reg: WorkbookRegistry | None = ref.get("reg")
    setup_timeseries_headers(
        ws,
        "Pre-NTP Permitting, Utility Interconnection Queue Security & Long-Lead Prerequisites",
        "Prerequisite entitlements, EPA Title V / Tier-4 SCR NOx physics, FERC/ISO & retail ESA collateral, MPT slot deposits, ESA rights & AROs",
        reg=reg,
    )

    p: dict[str, Any] = {}
    ref["prentp"] = p
    a = ref["assump"]
    s = ref["specs"]
    q_in = qsheet(SH_INPUTS)
    q_pr = qsheet(SH_PRENTP)
    qi = f"${reg.q_header_row(SH_PRENTP)}" if reg is not None else "$5"

    r = 6
    add_section_row(
        ws,
        r,
        "1. Pre-NTP Entitlement, Air Quality, Interconnection Queue & Slot Security Assumptions (Editable Deals E:I -> Active Col D)",
        reg=reg,
    )
    r += 1

    # Section 1 table column header (Cols A..N)
    set_row_height(ws, r, HT_TBL_HDR)
    sec1_headers = [
        (1, "Prerequisite Milestone / Parameter"),
        (2, "Units"),
        (3, "Statutory / Accounting Standard"),
        (4, "Active Deal"),
        (5, "1: GB300 Build"),
        (6, "2: Leased Colo"),
        (7, "3: Token Fac"),
        (8, "4: PropCo"),
        (9, "5: Brownfield"),
        (10, "Scope & Regulatory Benchmark"),
    ]
    ws.merge_cells(start_row=r, start_column=10, end_row=r, end_column=14)
    for col_i, h_txt in sec1_headers:
        hc = ws.cell(r, col_i, h_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if col_i in (1, 3, 10) else ALIGN_CENTER
        hc.border = BORDER_HDR
    for cc in range(11, 15):
        ws.cell(r, cc).fill = FILL_COL_HDR
        ws.cell(r, cc).border = BORDER_HDR
    r += 1

    p_sec1_start = r

    def add_prentp_input_row(
        key: str,
        inp_key: str,
        label: str,
        unit: str,
        standard: str,
        fmt: str,
        rule: ValidationRule,
        note: str,
    ) -> str:
        nonlocal r
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, label, border=BORDER_GRID)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER, border=BORDER_GRID)
        c_std = ws.cell(r, 3, standard)
        c_std.font = FONT_NOTE
        c_std.border = BORDER_GRID

        # Active value in Col D indexed by Inputs!$C$4 across E..I (paste-safe IFERROR wrapper)
        fallback_v = "1" if fmt == FMT_INT and rule in (RULE_REL_Q, RULE_ESA_LIFE, RULE_AIR_PATH, RULE_REGIME) else "0"
        act_formula = f"=IFERROR(INDEX(E{r}:I{r},1,IF({a['active_deal_id']}>=1,{a['active_deal_id']},99)),{fallback_v})"
        write_cell(ws, r, 4, act_formula, num_fmt=fmt, bold=True, fill=FILL_ACTIVE_DEAL, border=BORDER_GRID)

        for d_idx in range(1, 6):
            col_c = 4 + d_idx
            val = _deal_val(inp_key, d_idx)
            write_cell(ws, r, col_c, val, num_fmt=fmt, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)

        ws.merge_cells(start_row=r, start_column=10, end_row=r, end_column=14)
        c_nt = ws.cell(r, 10, note)
        c_nt.font = FONT_NOTE
        c_nt.alignment = ALIGN_LEFT
        for cc in range(10, 15):
            ws.cell(r, cc).border = BORDER_GRID

        if reg is not None:
            reg.register_cell("prentp", key, SH_PRENTP, "D", r, editable=False)
            reg.add_editable_range(SH_PRENTP, f"E{r}:I{r}", rule)
        ref_str = f"{q_pr}!$D${r}"
        p[key] = ref_str
        p[f"{key}_row"] = r
        r += 1
        return ref_str

    add_prentp_input_row(
        "regime_id",
        "prentp_regime_id",
        "Interconnection & Tariff Regime (1-5)",
        "Code 1-5",
        "FERC 2023 / ISO / PUC",
        FMT_INT,
        RULE_REGIME,
        "1=FERC 2023 Cluster, 2=PJM M14H/GS-5, 3=ERCOT Batch Zero/SB6, 4=Industrial Yard, 5=Hydro Basin",
    )
    add_prentp_input_row(
        "zoning_lead",
        "zoning_water_lead_qtrs",
        "Pre-NTP Site Control, Zoning & Closed-Loop Water Lead Time",
        "Quarters",
        "100% Site Control / SB 259",
        FMT_INT,
        RULE_LEAD_Q,
        "Binding deed/option, municipal zoning, stormwater & closed-loop waterless entitlement lead time",
    )
    add_prentp_input_row(
        "study_lead",
        "queue_study_lead_qtrs",
        "ISO/RTO Cluster, Batch & Facilities Study Lead Time",
        "Quarters",
        "FERC 2023 / PGRR145 QSA",
        FMT_INT,
        RULE_LEAD_Q,
        "Cluster/System-Impact + Facilities Study quarters ahead of NTP (0 in Mode 2 Leased Colo)",
    )
    add_prentp_input_row(
        "mpt_lead",
        "mpt_lead_qtrs",
        "HV Main Power Transformer (115-500 kV MPT) Lead Time",
        "Quarters",
        "CISA NIAC / DOE LPT",
        FMT_INT,
        RULE_LEAD_Q,
        "80-210 week custom HV substation transformer & GIS breaker fabrication queue (2Q on brownfield yard)",
    )
    add_prentp_input_row(
        "air_pathway",
        "air_permit_pathway",
        "Air Quality Permit Pathway (1-3)",
        "Code 1-3",
        "42 USC 7602 / NSPS IIII",
        FMT_INT,
        RULE_AIR_PATH,
        "1=Tier-4 SCR Minor (<100 tpy), 2=Tier-2 PSD/Title V (<250 tpy), 3=5-Line HV Grid / Fuel-Cell Exempt",
    )
    add_prentp_input_row(
        "gen_share",
        "backup_gen_share_mw",
        "Standby Diesel / BTM Engine Fleet Sizing (% IT MW)",
        "% IT MW",
        "VA DEQ / TCEQ PBR",
        FMT_PCT,
        RULE_GEN_SHARE,
        "Installed backup/bridge generator MW relative to Critical IT MW (25% on redundant 5-line brownfield)",
    )
    add_prentp_input_row(
        "gen_hrs",
        "backup_gen_test_hrs_yr",
        "Annual Generator Testing & Outage Runtime Allowance",
        "Hrs / Yr",
        "EPA RICE NESHAP (<=100h)",
        FMT_DEC_1,
        RULE_GEN_HRS,
        "Annual testing, maintenance & emergency hours permitted per engine across the campus",
    )

    # Calculated Pre-NTP Physics & Critical Path Rows (Cols D..I)
    hp = a["has_propco"]

    def add_prentp_calc_row(
        key: str,
        label: str,
        unit: str,
        standard: str,
        col_formula_fn: Any,
        fmt: str,
        note: str,
        *,
        is_sub: bool = False,
    ) -> str:
        nonlocal r
        set_row_height(ws, r, HT_INPUT_ROW)
        fill_c = FILL_SUBTOTAL if is_sub else None
        write_cell(ws, r, 1, label, bold=is_sub, fill=fill_c, border=BORDER_GRID)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER, fill=fill_c, border=BORDER_GRID)
        c_std = ws.cell(r, 3, standard)
        c_std.font = FONT_NOTE
        if fill_c:
            c_std.fill = fill_c
        c_std.border = BORDER_GRID

        # Col D evaluates on Active Col D inputs; Cols E..I evaluate per-deal preview
        for col_c in range(4, 10):
            col_ltr = get_column_letter(col_c)
            f_str = col_formula_fn(col_ltr, col_c == 4)
            write_cell(
                ws,
                r,
                col_c,
                f_str,
                num_fmt=fmt,
                bold=(col_c == 4 or is_sub),
                fill=FILL_ACTIVE_DEAL if col_c == 4 else fill_c,
                border=BORDER_GRID,
            )

        ws.merge_cells(start_row=r, start_column=10, end_row=r, end_column=14)
        c_nt = ws.cell(r, 10, note)
        c_nt.font = FONT_NOTE
        c_nt.alignment = ALIGN_LEFT
        for cc in range(10, 15):
            if fill_c:
                ws.cell(r, cc).fill = fill_c
            ws.cell(r, cc).border = BORDER_GRID

        if reg is not None:
            reg.register_cell("prentp", key, SH_PRENTP, "D", r, editable=False)
        ref_str = f"{q_pr}!$D${r}"
        p[key] = ref_str
        p[f"{key}_row"] = r
        r += 1
        return ref_str

    r_air = p["air_pathway_row"]
    r_gsh = p["gen_share_row"]
    r_ghr = p["gen_hrs_row"]
    r_zon = p["zoning_lead_row"]
    r_std = p["study_lead_row"]
    r_mpt = p["mpt_lead_row"]
    in_mode_r = a["operating_mode_row"]
    in_dcc_r = a["campus_dc_count_row"]
    in_p1m_r = a["phase1_mw_row"]
    in_p2m_r = a["phase2_mw_row"]
    in_p3m_r = a["phase3_mw_row"]

    def _mode_has_prop(cl: str, is_act: bool) -> str:
        if is_act:
            return f"({hp}=1)"
        return f"({q_in}!{cl}${in_mode_r}<>2)"

    def _deal_mw(cl: str, is_act: bool) -> str:
        if is_act:
            return str(a["total_campus_mw"])
        return f"({q_in}!{cl}${in_dcc_r}*({q_in}!{cl}${in_p1m_r}+{q_in}!{cl}${in_p2m_r}+{q_in}!{cl}${in_p3m_r}))"

    add_prentp_calc_row(
        "nox_tpy",
        "Calculated Annual Facility NOx Emissions",
        "Tons / Yr",
        "0.67 (T4) vs 6.40 (T2) g/kWh",
        lambda cl, act: (
            f"=IF({_mode_has_prop(cl, act)},{_deal_mw(cl, act)}*1000*{cl}${r_gsh}*{cl}${r_ghr}"
            f"*IF({cl}${r_air}=1,0.67,IF({cl}${r_air}=2,6.40,0.05))/907184.74,0)"
        ),
        FMT_DEC_2,
        "Tier-4 SCR cuts NOx ~90% vs Tier-2 diesel, keeping 100-300+ MW campuses under the 100 tpy Title V cap",
    )
    r_nox = p["nox_tpy_row"]
    add_prentp_calc_row(
        "nox_cap",
        "Statutory Air Permit NOx Ceiling",
        "Tons / Yr",
        "100 tpy Minor / 250 tpy PSD",
        lambda cl, _act: f"=IF({cl}${r_air}=2,250,100)",
        FMT_DEC_1,
        "Crossing 100 tpy triggers Title V major-source review; >=250 tpy triggers 12-24m PSD BACT modeling",
    )
    r_ncap = p["nox_cap_row"]
    add_prentp_calc_row(
        "air_lead",
        "Implied Air Permitting Lead Time",
        "Quarters",
        "PBR (2Q) vs Title V/PSD (6Q)",
        lambda cl, act: f"=IF({_mode_has_prop(cl, act)},IF({cl}${r_air}=1,2,IF({cl}${r_air}=2,6,1)),0)",
        FMT_INT,
        "Minor SCR / Permit-by-Rule clears in ~2Q; Title V / PSD dispersion modeling requires ~6Q; HV exempt ~1Q",
    )
    r_alead = p["air_lead_row"]
    add_prentp_calc_row(
        "crit_lead",
        "Critical-Path Pre-NTP Prerequisite Lead Time",
        "Quarters",
        "MAX(Zoning+Queue, Air, MPT)",
        lambda cl, act: f"=IF({_mode_has_prop(cl, act)},MAX({cl}${r_zon}+{cl}${r_std},{cl}${r_alead},{cl}${r_mpt}),0)",
        FMT_INT,
        "Minimum pre-NTP lead time required ahead of Q1'27 Notice to Proceed (3Q brownfield vs 8Q greenfield)",
        is_sub=True,
    )
    add_prentp_calc_row(
        "air_ok_flag",
        "Pre-NTP Air Quality & Entitlement Gate Status",
        "Flag 0/1",
        "1 = Within Statutory NOx Cap",
        lambda cl, _act: f"=IF({cl}${r_nox}<{cl}${r_ncap},1,0)",
        FMT_INT,
        "Evaluated in Checks!CHK-12 (1 = Compliant for NTP; 0 = Unpermitted NOx ceiling breach)",
        is_sub=True,
    )

    # Financial Collateral, Slot Deposit, Pre-NTP DevEx, ESA Intangible & Brownfield ARO Inputs
    add_prentp_input_row(
        "study_crd_mw",
        "queue_study_crd_m_mw",
        "ISO/RTO Study & Commercial Readiness Deposit (CRD)",
        "$M / MW",
        "FERC 2023 Sec 3.4 / PJM RD1-2",
        FMT_DEC_2,
        RULE_NONNEG,
        "Refundable study + readiness security posted while MW sits in pre-energization queue ($0.045M/MW base)",
    )
    add_prentp_input_row(
        "sub_upg_mw",
        "substation_upgrade_sec_m_mw",
        "Utility Substation & Network Upgrade Security",
        "$M / MW",
        "PJM DP3 / PPL LP-6 / ERCOT",
        FMT_DEC_2,
        RULE_NONNEG,
        "'But-for' transmission & switchyard financial security ($0.26M-$0.50M/MW greenfield; $0.04M/MW brownfield)",
    )
    add_prentp_input_row(
        "lease_sec_mw",
        "utility_lease_sec_m_mw",
        "Retail Large-Load ESA / Colocation Lease Security",
        "$M / MW",
        "AEP DCT / Dom GS-5 / Lease LC",
        FMT_DEC_2,
        RULE_NONNEG,
        "Multi-year minimum T&D demand collateral (Modes 1/3/4) or colocation lease security L/C (Mode 2)",
    )
    add_prentp_input_row(
        "lc_share",
        "lc_surety_sub_share",
        "Standby L/C & Surety Bond Substitution Share",
        "%",
        "Order 2023-A L/C & Surety",
        FMT_PCT,
        RULE_PCT_0_1,
        "Share posted via off-B/S Standby L/Cs or surety bonds vs cash Restricted Cash utility escrows",
    )
    add_prentp_input_row(
        "lc_fee_bps",
        "lc_annual_fee_bps",
        "Standby L/C & Surety Annual Commitment Fee",
        "bps / yr",
        "Revolver L/C Fronting Fee",
        FMT_DEC_1,
        RULE_NONNEG,
        "Annualized fee in basis points paid on outstanding utility/lease Standby L/Cs and surety bonds",
    )
    add_prentp_input_row(
        "release_qtrs",
        "collateral_release_qtrs",
        "Post-Stabilization Collateral Release Tenor",
        "Quarters",
        "4-Yr Utility Surety Seasoning",
        FMT_INT,
        RULE_REL_Q,
        "Quarters after the last active phase is ready for service before collateral drops to $0",
    )
    add_prentp_input_row(
        "mpt_dep_pct",
        "mpt_slot_deposit_pct",
        "HV Transformer & Switchgear Slot Reservation Deposit",
        "% MEP",
        "OEM SRA / Down Payment",
        FMT_PCT,
        RULE_PCT_0_1,
        "Paid 1 quarter ahead of phase S-curve to lock HV transformer/breaker slots; applied into MEP CapEx",
    )
    add_prentp_input_row(
        "devex_mw",
        "prentp_devex_m_mw",
        "Pre-NTP Site Pursuit, Permitting & Engineering DevEx",
        "$M / MW",
        "ASC 970-360 Real Estate",
        FMT_DEC_2,
        RULE_NONNEG,
        "Pre-NTP geotechnical, NEPA/wetlands, legal & engineering spend per IT MW ($0.08M/MW greenfield)",
    )
    add_prentp_input_row(
        "pursuit_exp_share",
        "prentp_pursuit_exp_share",
        "Early Pursuit Share Expensed at Q1 (vs. Capitalized)",
        "%",
        "ASC 970-360-25-3",
        FMT_PCT,
        RULE_PCT_0_1,
        "Speculative site-screening share expensed in Q1 OpEx; remainder capitalized & amortized from RFS",
    )
    add_prentp_input_row(
        "esa_rights_mw",
        "esa_dev_rights_m_mw",
        "Acquired Shovel-Ready ESA / Connection Rights Intangible",
        "$M / MW",
        "ASC 805-50 Asset Acq.",
        FMT_DEC_2,
        RULE_NONNEG,
        "Finite-lived electricity connection rights ($0.07M-$0.96M/MW across PSO/ERCOT/brownfield benchmarks)",
    )
    add_prentp_input_row(
        "esa_amort_yrs",
        "esa_amort_yrs",
        "ESA & Pre-NTP Development Rights Amortization Life",
        "Years",
        "ASC 350 / IRC Sec. 197",
        FMT_INT,
        RULE_ESA_LIFE,
        "Straight-line amortization horizon commencing as each campus phase reaches RFS (20 yrs default)",
    )
    add_prentp_input_row(
        "aro_mw",
        "brownfield_aro_m_mw",
        "Brownfield Environmental & Asbestos Remediation ARO",
        "$M / MW",
        "ASC 410-20 ARO",
        FMT_DEC_2,
        RULE_NONNEG,
        "Present value of industrial smelter/coal environmental remediation recognized at Q1 ($0.035M/MW Deal 5)",
    )
    add_prentp_input_row(
        "aro_disc_rate",
        "aro_discount_rate",
        "ARO Credit-Adjusted Risk-Free Accretion Rate",
        "%",
        "ASC 410-20-30-5",
        FMT_PCT_2,
        RULE_ARO_DISC,
        "Annual rate accreting brownfield environmental ARO liability across the 40-quarter horizon",
    )

    if reg is not None:
        reg.register_row_group(SH_PRENTP, p_sec1_start, r - 1)

    set_row_height(ws, r, 8.0)
    r += 1

    # ------------------------------------------------------------------
    # Section 2: 54-Column (10-Yr, FY27-FY36, Q1-Q40) Pre-NTP Roll-Forward
    # ------------------------------------------------------------------
    add_section_row(
        ws,
        r,
        "2. Quarterly Pre-NTP Utility Collateral, Restricted Cash Escrow, MPT Slot Deposit, ESA Intangible & ARO Schedule",
        reg=reg,
    )
    r += 1

    # Sub-header repeating time-series columns cleanly above Section 2
    set_row_height(ws, r, 21.0)
    for c_i, h_t in (
        (COL_LABEL, "Schedule Line Item"),
        (COL_UNIT, "Units"),
        (COL_NOTE, "Accounting & Cash Flow Routing"),
        (COL_TOTAL, "10-Yr / End"),
    ):
        cell = ws.cell(r, c_i, h_t)
        cell.font = FONT_TBL_HDR
        cell.fill = FILL_COL_HDR
        cell.alignment = ALIGN_LEFT if c_i in (1, 3) else ALIGN_CENTER
        cell.border = BORDER_HDR
    for y in range(1, 11):
        c_fy = ws.cell(r, COL_FY_START + y - 1, f"FY{2026 + y}E")
        c_fy.font = FONT_TBL_HDR
        c_fy.fill = FILL_COL_HDR
        c_fy.alignment = ALIGN_CENTER
        c_fy.border = BORDER_HDR
    for q in range(1, 41):
        yr = 2027 + (q - 1) // 4
        qn = ((q - 1) % 4) + 1
        c_q = ws.cell(r, COL_Q_START + q - 1, f"Q{qn}'{str(yr)[2:]}")
        c_q.font = FONT_TBL_HDR
        c_q.fill = FILL_COL_HDR
        c_q.alignment = ALIGN_CENTER
        c_q.border = BORDER_HDR
    r += 1

    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    dcc = a["campus_dc_count"]
    p1m, p2m, p3m = f"({dcc}*{a['phase1_mw']})", f"({dcc}*{a['phase2_mw']})", f"({dcc}*{a['phase3_mw']})"
    bq = a["build_quarters"]
    init_mw_expr = f"(IF({p1q}<=40,{p1m},0)+IF({p2q}<=40,{p2m},0)+IF({p3q}<=40,{p3m},0))"

    def ready_mw(col: str) -> str:
        """Compute RFS capacity to date for the commitments' own release schedule."""
        return f"(IF({col}{qi}>={p1q},{p1m},0)+IF({col}{qi}>={p2q},{p2m},0)+IF({col}{qi}>={p3q},{p3m},0))"

    last_rfs_expr = a["last_active_rfs_q"]
    rel_cut_expr = f"({last_rfs_expr}+MAX(1,{p['release_qtrs']}))"
    pre_sec_mw = f"(({p['study_crd_mw']}+{p['sub_upg_mw']})*{hp}+{p['lease_sec_mw']})*{a['scen_capex_mult']}"
    post_sec_mw = f"({p['lease_sec_mw']}*{a['scen_capex_mult']})"

    p["gross_sec"] = write_ts_row(
        ws,
        r,
        "Gross Utility Queue, Substation & ESA Security Required",
        "$M",
        "Pre-RFS queue/upgrade security + Post-RFS ESA collateral",
        lambda q, cl, pl: (
            f"=MAX(0,{init_mw_expr}-{ready_mw(cl)})*{pre_sec_mw}"
            f"+IF({cl}{qi}<{rel_cut_expr},{ready_mw(cl)}*{post_sec_mw},0)"
        ),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="prentp",
        key="gross_sec",
    )
    r += 1
    p["lc_posted"] = write_ts_row(
        ws,
        r,
        "Less: Standby L/Cs & Surety Bonds Posted (Off-B/S)",
        "$M",
        "Gross Security x L/C & Surety Substitution %",
        lambda q, cl, pl: f"={cl}{p['gross_sec']}*{p['lc_share']}",
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="prentp",
        key="lc_posted",
    )
    r += 1
    p["restr_cash_end"] = write_ts_row(
        ws,
        r,
        "Ending Cash Utility & Queue Escrow (Restricted Cash)",
        "$M",
        "Flows to Balance Sheet Restricted Cash Asset",
        lambda q, cl, pl: f"={cl}{p['gross_sec']}*(1-{p['lc_share']})",
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="prentp",
        key="restr_cash_end",
    )
    r += 1
    p["cfi_restr_cash"] = write_ts_row(
        ws,
        r,
        "Net Restricted Cash Release / (Posting) in CFI",
        "$M",
        "-(Ending - Beginning Restricted Cash) -> Investing CF",
        lambda q, cl, pl: (
            f"=-{cl}{p['restr_cash_end']}" if q == 1 else f"=-({cl}{p['restr_cash_end']}-{pl}{p['restr_cash_end']})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="cfi_restr_cash",
    )
    r += 1
    p["lc_fee"] = write_ts_row(
        ws,
        r,
        "Standby L/C & Utility Surety Commitment Fees",
        "$M",
        "Flows to OpEx & Leases cash operating expenses",
        lambda q, cl, pl: f"={cl}{p['lc_posted']}*({p['lc_fee_bps']}/10000)/4",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="lc_fee",
    )
    r += 1

    # MPT & Switchgear Slot Reservation Deposits
    sb1 = f"MAX(1,{p1q}-{bq}+1)"
    sb2 = f"MAX(1,{p2q}-{bq}+1)"
    sb3 = f"MAX(1,{p3q}-{bq}+1)"
    nb1 = f"MAX(1,{p1q}-{sb1}+1)"
    nb2 = f"MAX(1,{p2q}-{sb2}+1)"
    nb3 = f"MAX(1,{p3q}-{sb3}+1)"
    sq1 = f"MAX(1,{sb1}-1)"
    sq2 = f"MAX(1,{sb2}-1)"
    sq3 = f"MAX(1,{sb3}-1)"
    m_amt1 = f"({p1m}*{s['mep_m_mw']}*{p['mpt_dep_pct']})"
    m_amt2 = f"({p2m}*{s['mep_m_mw']}*{p['mpt_dep_pct']})"
    m_amt3 = f"({p3m}*{s['mep_m_mw']}*{p['mpt_dep_pct']})"

    p["mpt_paid"] = write_ts_row(
        ws,
        r,
        "HV Transformer & Switchgear Slot Deposits Paid",
        "$M",
        "Paid 1 qtr ahead of phase S-curve start",
        lambda q, cl, pl: (
            f"=IF({hp}=0,0,"
            f"IF(AND({p1q}<=40,{cl}{qi}={sq1}),{m_amt1},0)"
            f"+IF(AND({p2q}<=40,{cl}{qi}={sq2}),{m_amt2},0)"
            f"+IF(AND({p3q}<=40,{cl}{qi}={sq3}),{m_amt3},0))"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="mpt_paid",
    )
    r += 1
    p["mpt_app"] = write_ts_row(
        ws,
        r,
        "Less: MPT Slot Deposits Applied to MEP Construction",
        "$M",
        "Applied ratably across phase MEP S-curve",
        lambda q, cl, pl: (
            f"=IF({hp}=0,0,"
            f"IF(AND({p1q}<=40,{cl}{qi}>={sb1},{cl}{qi}<={p1q}),{m_amt1}/{nb1},0)"
            f"+IF(AND({p2q}<=40,{cl}{qi}>={sb2},{cl}{qi}<={p2q}),{m_amt2}/{nb2},0)"
            f"+IF(AND({p3q}<=40,{cl}{qi}>={sb3},{cl}{qi}<={p3q}),{m_amt3}/{nb3},0))"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="mpt_app",
    )
    r += 1
    p["mpt_end"] = r
    write_ts_row(
        ws,
        r,
        "Ending HV Transformer & Switchgear Slot Deposit Asset",
        "$M",
        "Flows to Balance Sheet Prepaid Slot Deposits ($0 post-RFS)",
        lambda q, cl, pl: (
            f"={cl}{p['mpt_paid']}-{cl}{p['mpt_app']}"
            if q == 1
            else f"={pl}{p['mpt_end']}+{cl}{p['mpt_paid']}-{cl}{p['mpt_app']}"
        ),
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="prentp",
        key="mpt_end",
    )
    r += 1

    # Pre-NTP DevEx (ASC 970-360) & Acquired ESA Development Rights Intangible (ASC 805-50)
    cap_esa_mw = (
        f"IF({hp}=0,0,({p['devex_mw']}*(1-{p['pursuit_exp_share']})+{p['esa_rights_mw']})*{a['scen_capex_mult']})"
    )
    esa_q = f"MAX(1,{p['esa_amort_yrs']}*4)"

    p["prentp_exp"] = write_ts_row(
        ws,
        r,
        "Expensed Early Site-Pursuit Costs (ASC 970-360)",
        "$M",
        "Expensed in Q1 OpEx & Leases",
        lambda q, cl, pl: (
            f"=IF({hp}=0,0,{init_mw_expr}*{p['devex_mw']}*{a['scen_capex_mult']}*{p['pursuit_exp_share']})"
            if q == 1
            else "=0"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="prentp_exp",
    )
    r += 1
    p["esa_add"] = write_ts_row(
        ws,
        r,
        "Capitalized Pre-NTP DevEx & Acquired ESA Rights (ASC 805-50)",
        "$M",
        "Acquired/capitalized at Q1 NTP -> Investing CF",
        lambda q, cl, pl: f"={init_mw_expr}*{cap_esa_mw}" if q == 1 else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="esa_add",
    )
    r += 1
    p["esa_amort"] = write_ts_row(
        ws,
        r,
        "ESA & Connection Rights Straight-Line Amortization",
        "$M",
        "Amortizes over ESA Life starting at each phase RFS",
        lambda q, cl, pl: (
            f"=IF({hp}=0,0,("
            f"IF(AND({p1q}<=40,{cl}{qi}>={p1q},{cl}{qi}<{p1q}+{esa_q}),{p1m},0)"
            f"+IF(AND({p2q}<=40,{cl}{qi}>={p2q},{cl}{qi}<{p2q}+{esa_q}),{p2m},0)"
            f"+IF(AND({p3q}<=40,{cl}{qi}>={p3q},{cl}{qi}<{p3q}+{esa_q}),{p3m},0))"
            f"*{cap_esa_mw}/{esa_q})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="esa_amort",
    )
    r += 1
    p["esa_end"] = r
    write_ts_row(
        ws,
        r,
        "Ending Net ESA & Connection Development Rights Intangible",
        "$M",
        "Flows to Balance Sheet Intangible Assets",
        lambda q, cl, pl: (
            f"={cl}{p['esa_add']}-{cl}{p['esa_amort']}"
            if q == 1
            else f"={pl}{p['esa_end']}+{cl}{p['esa_add']}-{cl}{p['esa_amort']}"
        ),
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="prentp",
        key="esa_end",
    )
    r += 1

    # Brownfield Environmental Remediation ARO (ASC 410-20)
    aro_mw_expr = f"IF({hp}=0,0,{p['aro_mw']}*{a['scen_capex_mult']})"
    sh_q = f"MAX(1,{a['shell_life_yrs']}*4)"

    p["aro_init"] = write_ts_row(
        ws,
        r,
        "Brownfield Environmental ARO Initial Recognition (ASC 410)",
        "$M",
        "Non-cash Q1 Asset & Liability recognition",
        lambda q, cl, pl: f"={init_mw_expr}*{aro_mw_expr}" if q == 1 else "=0",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="aro_init",
    )
    r += 1
    p["aro_da"] = write_ts_row(
        ws,
        r,
        "Brownfield ARO Capitalized Asset Depreciation",
        "$M",
        "Straight-line over Shell Life from Phase RFS",
        lambda q, cl, pl: (
            f"=IF({hp}=0,0,("
            f"IF(AND({p1q}<=40,{cl}{qi}>={p1q},{cl}{qi}<{p1q}+{sh_q}),{p1m},0)"
            f"+IF(AND({p2q}<=40,{cl}{qi}>={p2q},{cl}{qi}<{p2q}+{sh_q}),{p2m},0)"
            f"+IF(AND({p3q}<=40,{cl}{qi}>={p3q},{cl}{qi}<{p3q}+{sh_q}),{p3m},0))"
            f"*{aro_mw_expr}/{sh_q})"
        ),
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="aro_da",
    )
    r += 1

    # Pre-register aro_acc and aro_liab_end so mutual prior-quarter references resolve cleanly
    p["aro_acc"] = r
    if reg is not None:
        reg.register_ts_row("prentp", "aro_acc", SH_PRENTP, r)
    r += 1
    p["aro_liab_end"] = r
    if reg is not None:
        reg.register_ts_row("prentp", "aro_liab_end", SH_PRENTP, r)
    r += 1

    write_ts_row(
        ws,
        p["aro_acc"],
        "Brownfield ARO Liability Accretion Expense (Non-Cash)",
        "$M",
        "Prior Ending ARO x (ARO Discount Rate / 4)",
        lambda q, cl, pl: "=0" if q == 1 else f"={pl}{p['aro_liab_end']}*({p['aro_disc_rate']}/4)",
        FMT_CURR_M,
        "sum",
        reg=reg,
        ns="prentp",
        key="aro_acc",
    )
    write_ts_row(
        ws,
        p["aro_liab_end"],
        "Ending Environmental Remediation ARO Liability",
        "$M",
        "Flows to Balance Sheet Long-Term Liabilities",
        lambda q, cl, pl: (
            f"={cl}{p['aro_init']}+{cl}{p['aro_acc']}"
            if q == 1
            else f"={pl}{p['aro_liab_end']}+{cl}{p['aro_init']}+{cl}{p['aro_acc']}"
        ),
        FMT_CURR_M,
        "end",
        is_subtotal=True,
        reg=reg,
        ns="prentp",
        key="aro_liab_end",
    )

    _ = FILL_OK
