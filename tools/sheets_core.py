"""Builders for Inputs, Chip & Cooling Specs, Capacity & Power, CapEx & D&A, and Unit Economics tabs."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook

from contracts import DEAL_PRESETS, ValidationRule, WorkbookRegistry, qsheet
from model_data import CHIP_CATALOG, DEFAULT_INPUTS, SCENARIOS
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    FILL_COL_HDR,
    FILL_INPUT,
    FILL_SELECTED,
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
    FONT_INPUT_SELECTED,
    FONT_NOTE,
    FONT_TBL_HDR,
    HT_INPUT_ROW,
    HT_TBL_HDR,
    add_section_row,
    set_row_height,
    style_banner,
    write_cell,
)


SH_INPUTS = "Inputs"
SH_SPECS = "Chip & Cooling Specs"
SH_CAP = "Capacity & Power"
SH_CAPEX = "CapEx & D&A"
SH_UNIT = "Unit Economics"
SH_REV = "Revenue & RPO"
SH_DEBT = "Debt & Preferred"

SPEC_CHIP_START_ROW = 6
SPEC_CHIP_END_ROW = SPEC_CHIP_START_ROW + len(CHIP_CATALOG) - 1  # 14

# Top-10 (80/20) load-bearing assumptions visually highlighted on Inputs Col D
TOP_10_DRIVER_KEYS: frozenset[str] = frozenset(
    {
        "operating_mode",
        "primary_chip_id",
        "cooling_tier_id",
        "gpu_useful_life_yrs",
        "phase1_mw",
        "commit_rate_override_hr",
        "committed_share",
        "propco_lease_kw_mo",
        "grid_power_mwh",
        "propco_max_ltc",
    }
)


# Validation rules for Inputs & Catalogs
RULE_DEAL_ID = ValidationRule("whole", "between", "1", "5", "Choose reference deal 1, 2, 3, 4, or 5.")
RULE_SCEN_ID = ValidationRule(
    "whole", "between", "1", "4", "Choose Scenario 1 (Base), 2 (Upside), 3 (Downside), or 4 (6-Mo Delay)."
)
RULE_MODE = ValidationRule(
    "whole",
    "between",
    "1",
    "4",
    "Enter Operating Mode 1 (Self-Build), 2 (Leased Colo), 3 (Token Factory), or 4 (PropCo Landlord).",
)
RULE_SKU = ValidationRule("whole", "between", "1", "9", "Choose an Accelerator SKU from 1 to 9.")
RULE_COOL = ValidationRule("whole", "between", "1", "4", "Choose Cooling Tier 1, 2, 3, or 4.")
RULE_GPU_LIFE = ValidationRule("whole", "between", "4", "6", "Enter a whole GPU useful life of 4, 5, or 6 years.")
RULE_WORKLOAD = ValidationRule("whole", "between", "1", "4", "Choose Workload Profile 1, 2, 3, or 4.")
RULE_BIN = ValidationRule("whole", "between", "0", "1", "Enter 1 to enable this option or 0 to turn it off.")
RULE_TERM_METH = ValidationRule("whole", "between", "1", "2", "Choose Terminal Method 1 (Multiple/Cap) or 2 (Salvage).")
RULE_DC_COUNT = ValidationRule(
    "whole", "between", "1", "200", "Enter 1 to 200 modular data centers scaled across this campus or cluster."
)
RULE_RFS_Q = ValidationRule(
    "whole", "between", "1", "32", "Enter a base energization quarter from 1 to 32 (within the 40-quarter horizon)."
)
RULE_QTRS = ValidationRule("whole", "between", "1", "120", "Enter a whole number of quarters from 1 to 120.")
RULE_LIFE_YRS = ValidationRule("whole", "between", "1", "60", "Enter a whole asset useful life from 1 to 60 years.")
RULE_PCT_0_1 = ValidationRule("decimal", "between", "0", "1", "Enter a percentage between 0% and 100%.")
RULE_RATE_HURDLE = ValidationRule("decimal", "between", "0.01", "0.50", "Enter an annual rate between 1.0% and 50.0%.")
RULE_NONNEG = ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive amount.")
RULE_POS = ValidationRule("decimal", "greaterThan", "0", None, "Enter a strictly positive amount.")
RULE_DELAY_Q = ValidationRule("whole", "between", "0", "8", "Enter a whole schedule slip from 0 to 8 quarters.")
RULE_DELTA_PCT = ValidationRule(
    "decimal", "between", "-0.50", "0.50", "Enter an additive percentage delta in [-50%, +50%]."
)
RULE_DELTA_BPS = ValidationRule(
    "decimal", "between", "-500", "1000", "Enter a spread delta between -500 and +1000 bps."
)


def build_assumptions_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_INPUTS)
    reg: WorkbookRegistry | None = ref.get("reg")

    style_banner(
        ws,
        "Global Model Assumptions, 5-Deal Comparison & Stress Controls",
        "Select Active Deal (C4) and Global Stress Overlay (C5); edit deal columns (E:I) or stress drivers (E:H) in blue.",
        10,
    )
    ws.freeze_panes = "E7"
    widths = {
        "A": 42,
        "B": 13,
        "C": 15,
        "D": 12,
        "E": 16,
        "F": 16,
        "G": 16,
        "H": 16,
        "I": 16,
        "J": 44,
    }
    for col_l, w in widths.items():
        ws.column_dimensions[col_l].width = w

    a_map: dict[str, Any] = {}
    ref["assump"] = a_map
    q_in = qsheet(SH_INPUTS)

    # Row 4: Active Reference Deal (1-5)
    set_row_height(ws, 4, HT_INPUT_ROW)
    write_cell(ws, 4, 1, "Active Reference Deal (1-5)", bold=True, border=BORDER_GRID)
    write_cell(ws, 4, 2, "Deal 1-5", align=ALIGN_CENTER, border=BORDER_GRID)
    write_cell(ws, 4, 3, 1, num_fmt=FMT_INT, is_input=True, bold=True, fill=FILL_INPUT, border=BORDER_GRID)
    write_cell(ws, 4, 4, "SELECTOR", align=ALIGN_CENTER, border=BORDER_GRID).font = FONT_NOTE
    ws.merge_cells("E4:I4")
    write_cell(
        ws,
        4,
        5,
        '="Active Deal: "&IFERROR(INDEX(E6:I6,1,IF($C$4>=1,$C$4,99)),"INVALID")',
        bold=True,
        align=ALIGN_LEFT,
        fill=FILL_SELECTED,
        border=BORDER_GRID,
    )
    for cc in range(6, 10):
        ws.cell(4, cc).fill = FILL_SELECTED
        ws.cell(4, cc).border = BORDER_GRID
    c_n4 = ws.cell(4, 10, "Switches Col C across the 5 side-by-side reference deals in Cols E:I")
    c_n4.font = FONT_NOTE
    c_n4.border = BORDER_GRID

    a_map["active_deal_id"] = f"{q_in}!$C$4"
    a_map["active_deal_id_row"] = 4
    if reg is not None:
        reg.register_cell("inputs", "active_deal_id", SH_INPUTS, "C", 4, editable=True, rule=RULE_DEAL_ID)

    # Row 5: Global Stress Overlay (1-4)
    set_row_height(ws, 5, HT_INPUT_ROW)
    write_cell(ws, 5, 1, "Global Stress Overlay (1-4)", bold=True, border=BORDER_GRID)
    write_cell(ws, 5, 2, "Scen 1-4", align=ALIGN_CENTER, border=BORDER_GRID)
    write_cell(ws, 5, 3, 1, num_fmt=FMT_INT, is_input=True, bold=True, fill=FILL_INPUT, border=BORDER_GRID)
    write_cell(ws, 5, 4, "STRESS", align=ALIGN_CENTER, border=BORDER_GRID).font = FONT_NOTE
    ws.merge_cells("E5:I5")
    write_cell(
        ws,
        5,
        5,
        '="Active Stress: "&IFERROR(CHOOSE($C$5,"1: Base Case","2: Upside Case","3: Downside Case","4: 6-Mo Energization Delay"),"INVALID")',
        bold=True,
        align=ALIGN_LEFT,
        fill=FILL_SELECTED,
        border=BORDER_GRID,
    )
    for cc in range(6, 10):
        ws.cell(5, cc).fill = FILL_SELECTED
        ws.cell(5, cc).border = BORDER_GRID
    c_n5 = ws.cell(5, 10, "Orthogonal stress overlay preserved when switching deals 1-5")
    c_n5.font = FONT_NOTE
    c_n5.border = BORDER_GRID

    a_map["scenario_id"] = f"{q_in}!$C$5"
    a_map["scenario_id_row"] = 5
    if reg is not None:
        reg.register_cell("inputs", "scenario_id", SH_INPUTS, "C", 5, editable=True, rule=RULE_SCEN_ID)

    # Row 6: Table Column Headers
    set_row_height(ws, 6, HT_TBL_HDR)
    a_map["deal_header_row"] = 6
    col_headers = [
        (1, "Parameter / Assumption"),
        (2, "Units"),
        (3, "Active Value"),
        (4, "Comparison"),
        (5, DEAL_PRESETS[0].short_label),
        (6, DEAL_PRESETS[1].short_label),
        (7, DEAL_PRESETS[2].short_label),
        (8, DEAL_PRESETS[3].short_label),
        (9, DEAL_PRESETS[4].short_label),
        (10, "Benchmark & Mode Scope"),
    ]
    for c_i, h_txt in col_headers:
        hc = ws.cell(6, c_i, h_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.border = BORDER_HDR
        hc.alignment = ALIGN_LEFT if c_i in (1, 10) else ALIGN_CENTER

    # Pre-merge deal input dictionaries for Deals 1..5
    deal_dicts: list[dict[str, Any]] = []
    for dp in DEAL_PRESETS:
        merged = dict(DEFAULT_INPUTS)
        merged.update(dp.overrides)
        deal_dicts.append(merged)

    r = 7

    def sec(title: str) -> None:
        nonlocal r
        add_section_row(ws, r, title, 10, reg=reg)
        r += 1

    def add_inp(
        key: str,
        label: str,
        unit: str,
        fmt: str,
        note: str,
        rule: ValidationRule = RULE_NONNEG,
    ) -> str:
        nonlocal r
        is_top10 = key in TOP_10_DRIVER_KEYS
        row_hl = FILL_SELECTED if is_top10 else None
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, label, bold=is_top10, fill=row_hl, border=BORDER_GRID)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER, fill=row_hl, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            3,
            f"=IFERROR(INDEX(E{r}:I{r},1,IF($C$4>=1,$C$4,99)),0)",
            num_fmt=fmt,
            bold=True,
            fill=FILL_SELECTED,
            border=BORDER_GRID,
            font=FONT_INPUT_SELECTED,
        )
        comp_f = f'=IF(COUNTA(E{r}:I{r})=0,"",IF(MIN(E{r}:I{r})=MAX(E{r}:I{r}),"SHARED","VARIES"))'
        c_comp = write_cell(
            ws,
            r,
            4,
            comp_f,
            bold=is_top10,
            align=ALIGN_CENTER,
            fill=row_hl,
            border=BORDER_GRID,
        )
        if not is_top10:
            c_comp.font = FONT_NOTE
        for d_idx, dd in enumerate(deal_dicts):
            write_cell(ws, r, 5 + d_idx, dd[key], num_fmt=fmt, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)
        c_n = ws.cell(r, 10, note)
        c_n.font = FONT_NOTE
        c_n.border = BORDER_GRID

        coord = f"{q_in}!$C${r}"
        a_map[key] = coord
        a_map[f"{key}_row"] = r
        if reg is not None:
            reg.register_cell("inputs", key, SH_INPUTS, "C", r, editable=False)
            reg.add_editable_range(SH_INPUTS, f"E{r}:I{r}", rule)
        r += 1
        return coord

    def add_calc(key: str, label: str, unit: str, formula: str, fmt: str, note: str, bold: bool = False) -> str:
        nonlocal r
        set_row_height(ws, r, HT_INPUT_ROW)
        row_fill = FILL_SUBTOTAL if bold else FILL_ZEBRA
        write_cell(ws, r, 1, label, bold=bold, fill=row_fill, border=BORDER_GRID)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER, fill=row_fill, border=BORDER_GRID)
        write_cell(ws, r, 3, formula, num_fmt=fmt, bold=bold, fill=row_fill, border=BORDER_GRID)
        write_cell(ws, r, 4, "CALC", align=ALIGN_CENTER, fill=row_fill, border=BORDER_GRID).font = FONT_NOTE
        for cc in range(5, 10):
            ws.cell(r, cc).fill = row_fill
            ws.cell(r, cc).border = BORDER_GRID
        c_n = ws.cell(r, 10, note)
        c_n.font = FONT_NOTE
        c_n.fill = row_fill
        c_n.border = BORDER_GRID

        coord = f"{q_in}!$C${r}"
        a_map[key] = coord
        a_map[f"{key}_row"] = r
        if reg is not None:
            reg.register_cell("inputs", key, SH_INPUTS, "C", r, editable=False)
        r += 1
        return coord

    sec("1. Architecture, Operating Mode & Accounting Selectors")
    add_inp(
        "operating_mode",
        "Operating Mode Selector (1-4)",
        "Code 1-4",
        FMT_INT,
        "1=Self-Build Neocloud, 2=Leased-Colo Neocloud, 3=Full-Stack Token Factory, 4=Pure PropCo Landlord",
        RULE_MODE,
    )
    add_inp(
        "primary_chip_id",
        "Gen-1 Primary Chip Architecture (1-9)",
        "SKU 1-9",
        FMT_INT,
        "1=H200, 2=B200, 3=GB200 NVL72, 4=GB300 NVL72, 5=Vera Rubin, 6=MI355X, 7=Helios, 8=TPUv7, 9=Trainium3",
        RULE_SKU,
    )
    add_inp(
        "refresh_chip_id",
        "Gen-2 Fleet Refresh Chip Architecture (1-9)",
        "SKU 1-9",
        FMT_INT,
        "Deployed at Year-6 fleet refresh when Enable Refresh = 1",
        RULE_SKU,
    )
    add_inp(
        "cooling_tier_id",
        "Facility Cooling Architecture Tier (1-4)",
        "Tier 1-4",
        FMT_INT,
        "1=Standard Air, 2=Air+L2A Sidecar, 3=Chiller DLC, 4=Warm-Water Chillerless DLC (ASHRAE W45)",
        RULE_COOL,
    )
    add_inp(
        "gpu_useful_life_yrs",
        "GPU & Networking GAAP Useful Life",
        "Years",
        FMT_INT,
        "Peer benchmark: Nebius = 4 yrs, Lambda = 5 yrs, CoreWeave = 6 yrs",
        RULE_GPU_LIFE,
    )
    add_inp(
        "workload_profile_id",
        "Target Inference Workload / SLA Profile (1-4)",
        "Prof 1-4",
        FMT_INT,
        "1=Chat 1K/1K @60tps, 2=Reasoning 1K/8K @75tps, 3=Agentic 8K/1K @100tps, 4=Batch @20tps",
        RULE_WORKLOAD,
    )
    add_inp(
        "use_fp4_precision",
        "Enable Native FP4 / MXFP4 Serving (0/1)",
        "Binary",
        FMT_INT,
        "1=Enable FP4 throughput boost on hardware with native FP4 Tensor/Matrix cores",
        RULE_BIN,
    )
    add_inp(
        "enable_yr6_refresh",
        "Enable Mid-Life Fleet Refresh After Contract 1 (0/1)",
        "Binary",
        FMT_INT,
        "1=Refresh Gen-1 clusters into Gen-2 SKU after initial contract; 0=Secondary run-off",
        RULE_BIN,
    )

    m_row = a_map["operating_mode_row"]
    add_calc(
        "has_propco",
        "Active Flag: Owns / Builds Facility (PropCo)",
        "Flag",
        f"=IF(OR(C{m_row}=1,C{m_row}=3,C{m_row}=4),1,0)",
        FMT_INT,
        "Active in Modes 1, 3, 4",
    )
    add_calc(
        "has_opco",
        "Active Flag: Owns / Operates GPU Fleet (OpCo)",
        "Flag",
        f"=IF(OR(C{m_row}=1,C{m_row}=2,C{m_row}=3),1,0)",
        FMT_INT,
        "Active in Modes 1, 2, 3",
    )
    add_calc(
        "is_leased_colo",
        "Active Flag: Leases Turnkey Colocation (ASC 842)",
        "Flag",
        f"=IF(C{m_row}=2,1,0)",
        FMT_INT,
        "Active in Mode 2",
    )
    add_calc(
        "is_token_mode",
        "Active Flag: Monetizes via Token API (Layer 3)",
        "Flag",
        f"=IF(C{m_row}=3,1,0)",
        FMT_INT,
        "Active in Mode 3",
    )
    add_calc(
        "is_pure_propco",
        "Active Flag: Pure Turnkey Landlord (Layer 1)",
        "Flag",
        f"=IF(C{m_row}=4,1,0)",
        FMT_INT,
        "Active in Mode 4",
    )

    sec("2. Modular Data Center Count, Variable IT Capacity & Energization (RFS) Schedule")
    add_inp(
        "campus_dc_count",
        "Data Centers in Campus (1..N)",
        "Count",
        FMT_INT,
        "Modular data centers scaled across this campus (1 to N)",
        RULE_DC_COUNT,
    )
    add_inp(
        "phase1_mw",
        "Phase 1 Critical IT Load (per Data Center)",
        "MW",
        FMT_DEC_1,
        "Variable anchor hall MW per data center",
        RULE_NONNEG,
    )
    add_inp(
        "phase1_rfs_q",
        "Phase 1 Base RFS Quarter (1-32)",
        "Qtr #",
        FMT_INT,
        "Base energization quarter before delay stress",
        RULE_RFS_Q,
    )
    add_inp(
        "phase2_mw",
        "Phase 2 Critical IT Load (per Data Center)",
        "MW",
        FMT_DEC_1,
        "Expansion hall 2 MW per data center (0 for single-hall)",
        RULE_NONNEG,
    )
    add_inp(
        "phase2_rfs_q",
        "Phase 2 Base RFS Quarter (1-32)",
        "Qtr #",
        FMT_INT,
        "Base energization quarter before delay stress",
        RULE_RFS_Q,
    )
    add_inp(
        "phase3_mw",
        "Phase 3 Critical IT Load (per Data Center)",
        "MW",
        FMT_DEC_1,
        "Expansion hall 3 MW per data center (0 for 1- or 2-phase)",
        RULE_NONNEG,
    )
    add_inp(
        "phase3_rfs_q",
        "Phase 3 Base RFS Quarter (1-32)",
        "Qtr #",
        FMT_INT,
        "Base energization quarter before delay stress",
        RULE_RFS_Q,
    )
    add_calc(
        "total_campus_mw",
        "Total Planned Critical IT Capacity",
        "MW",
        f"=C{a_map['campus_dc_count_row']}*(C{a_map['phase1_mw_row']}+C{a_map['phase2_mw_row']}+C{a_map['phase3_mw_row']})",
        FMT_DEC_1,
        "Data Centers (1..N) x Sum of Phases 1-3",
        bold=True,
    )
    # Placeholders backfilled once bottom Stress Matrix rows exist
    add_calc("eff_p1_rfs_q", "Effective Phase 1 RFS Quarter (incl. Delay)", "Qtr #", "=0", FMT_INT, "Base RFS + Delay")
    add_calc("eff_p2_rfs_q", "Effective Phase 2 RFS Quarter (incl. Delay)", "Qtr #", "=0", FMT_INT, "Base RFS + Delay")
    add_calc("eff_p3_rfs_q", "Effective Phase 3 RFS Quarter (incl. Delay)", "Qtr #", "=0", FMT_INT, "Base RFS + Delay")

    sec("3. Facility Development (PropCo), Tax Exemption & NNN Lease Terms")
    add_inp(
        "land_interconnect_m_mw",
        "Powered Land & Substation Interconnect Cost",
        "$M / MW",
        FMT_CURR_2,
        "Powered land + substation basis (Modes 1, 3, 4)",
        RULE_NONNEG,
    )
    add_inp(
        "core_shell_m_mw",
        "Core & Shell Civil / Structural Cost",
        "$M / MW",
        FMT_CURR_2,
        "~12-14% of turnkey build (Modes 1, 3, 4)",
        RULE_NONNEG,
    )
    add_inp(
        "base_mep_m_mw",
        "Base Electrical & Mechanical (Air Baseline)",
        "$M / MW",
        FMT_CURR_2,
        "Scaled by Cooling Tier MEP multiplier & CDU loop (Modes 1, 3, 4)",
        RULE_NONNEG,
    )
    add_inp(
        "build_quarters",
        "Construction S-Curve Duration per Phase",
        "Quarters",
        FMT_INT,
        "Quarters of construction draw leading up to RFS (Modes 1, 3, 4)",
        RULE_QTRS,
    )
    grp1_start = r
    add_inp(
        "sales_tax_rate",
        "State & Local Statutory Sales Tax Rate",
        "%",
        FMT_PCT_2,
        "Applied to non-exempt MEP & IT equipment",
        RULE_PCT_0_1,
    )
    add_inp(
        "dc_tax_exemption_pct",
        "Data Center Tax Incentive Exemption Share",
        "%",
        FMT_PCT,
        "% of qualified MEP/IT gear exempt from sales tax",
        RULE_PCT_0_1,
    )
    add_calc(
        "eff_sales_tax_mult",
        "Effective After-Exemption Equipment Tax Multiplier",
        "x",
        f"=1+C{a_map['sales_tax_rate_row']}*(1-C{a_map['dc_tax_exemption_pct_row']})",
        FMT_DEC_2,
        "1 + SalesTax * (1 - Exemption%)",
    )
    add_inp(
        "shell_life_yrs",
        "Core & Shell GAAP Useful Life",
        "Years",
        FMT_INT,
        "25-40 yr REIT/PropCo standard",
        RULE_LIFE_YRS,
    )
    add_inp(
        "mep_life_yrs",
        "Electrical, Mechanical & Cooling Useful Life",
        "Years",
        FMT_INT,
        "15 yr MEP useful life",
        RULE_LIFE_YRS,
    )
    add_inp(
        "maint_capex_pct_rev",
        "Recurring Facility Maintenance CapEx (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Deducted in REIT AFFO & Lender CFADS",
        RULE_PCT_0_1,
    )
    add_inp(
        "propco_lease_kw_mo",
        "PropCo Base Triple-Net Lease Rate",
        "$/kW-mo",
        FMT_CURR_2,
        "Base NNN rent (Active in Mode 4)",
        RULE_NONNEG,
    )
    add_inp(
        "propco_annual_escalator",
        "Annual Lease Escalator",
        "%",
        FMT_PCT_2,
        "2-3% annual escalator (Active in Modes 2 & 4)",
        RULE_PCT_0_1,
    )
    add_inp(
        "propco_nnn_passthrough",
        "Electricity & Water Pass-Through Recovery (NNN)",
        "%",
        FMT_PCT,
        "100% utility pass-through on NNN leases (Mode 4)",
        RULE_PCT_0_1,
    )
    add_inp(
        "cross_connect_rack_mo",
        "Interconnection / Cross-Connect Fee",
        "$/rack-mo",
        FMT_CURR_2,
        "Recurring fiber cross-connects (Mode 4)",
        RULE_NONNEG,
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp1_start, r - 1)

    sec("4. Compute Fleet, Contract Pricing Override, RPO & ASC 842 Colocation")
    add_inp(
        "compute_it_share",
        "Compute Racks Share of Critical IT Power",
        "%",
        FMT_PCT,
        "Remainder supports spine switches, storage & management",
        RULE_PCT_0_1,
    )
    add_inp(
        "rma_spare_buffer",
        "Hot-Spare / RMA Non-Billable GPU Buffer",
        "%",
        FMT_PCT_2,
        "2-5% fleet held for RMA swap & burn-in (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "commit_rate_override_hr",
        "Committed Rate Override (0 = Use Chip Catalog)",
        "$/Chip-hr",
        FMT_CURR_2,
        "Set >0 to override SKU catalog committed rate (Modes 1-2)",
        RULE_NONNEG,
    )
    add_calc(
        "eff_g1_commit_rate_hr",
        "Effective Gen-1 Committed Rate (incl. Stress)",
        "$/Chip-hr",
        "=0",
        FMT_CURR_2,
        "Resolved from override or Chip & Cooling Specs x Stress",
        bold=True,
    )
    add_calc(
        "eff_g2_commit_rate_hr",
        "Effective Gen-2 Committed Rate (incl. Stress)",
        "$/Chip-hr",
        "=0",
        FMT_CURR_2,
        "Resolved from override or Chip & Cooling Specs x Stress",
    )
    add_inp(
        "committed_share",
        "Committed Take-or-Pay Capacity Share",
        "%",
        FMT_PCT,
        "Take-or-pay RPO share vs spot pool (Modes 1-2)",
        RULE_PCT_0_1,
    )
    add_inp(
        "contract_term_qtrs",
        "Committed Compute Contract Duration",
        "Quarters",
        FMT_INT,
        "20 quarters = 5-year committed term (Modes 1-3)",
        RULE_QTRS,
    )
    add_inp(
        "customer_prepay_pct",
        "Upfront Customer Prepayment (% Committed CapEx)",
        "%",
        FMT_PCT,
        "20%-100% CapEx prepay amortized over contract (Modes 1-2)",
        RULE_PCT_0_1,
    )
    add_inp(
        "spot_base_util",
        "On-Demand / Spot Pool Base Utilization",
        "%",
        FMT_PCT,
        "Utilization on uncontracted capacity (Modes 1-2)",
        RULE_PCT_0_1,
    )
    add_inp(
        "secondary_rate_retain",
        "Post-Contract Secondary Rental Rate Retention",
        "%",
        FMT_PCT,
        "Post-contract rate retention if unrefreshed (Modes 1-2)",
        RULE_PCT_0_1,
    )
    grp2_start = r
    add_inp(
        "hw_vendor_deposit_pct",
        "OEM / GPU Vendor Prepayment Deposit",
        "%",
        FMT_PCT,
        "Paid 2 quarters prior to tranche RFS (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "unpaid_capex_ap_pct",
        "CapEx Incurred-but-Unpaid Quarter-End AP",
        "%",
        FMT_PCT,
        "Settled in cash 1 quarter after delivery (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "colo_rent_kw_mo",
        "Leased Turnkey Colocation Rate (Mode 2)",
        "$/kW-mo",
        FMT_CURR_2,
        "Paid to third-party landlord when Mode = 2",
        RULE_NONNEG,
    )
    add_inp(
        "colo_lease_term_qtrs",
        "Colocation Lease Term (ASC 842)",
        "Quarters",
        FMT_INT,
        "40 quarters = 10-year colocation lease (Mode 2)",
        RULE_QTRS,
    )
    add_inp(
        "asc842_discount_rate",
        "ASC 842 Incremental Borrowing Rate",
        "%",
        FMT_PCT_2,
        "Discounts escalated ROU Lease Asset & Liability at RFS (Mode 2)",
        RULE_RATE_HURDLE,
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp2_start, r - 1)

    sec("5. Token Factory / Managed Inference API Pricing & Serving Multipliers")
    add_inp(
        "input_price_m_tok",
        "API Uncached Input Token Price",
        "$ / 1M Tok",
        FMT_CURR_2,
        "Enterprise/API blended input rate (Modes 1-3)",
        RULE_NONNEG,
    )
    add_inp(
        "cached_input_disc",
        "Prompt-Cached Input Price Ratio",
        "% of Input",
        FMT_PCT,
        "Cached tokens billed as % of uncached rate",
        RULE_PCT_0_1,
    )
    add_inp(
        "output_price_m_tok",
        "API Output Decode Token Price",
        "$ / 1M Tok",
        FMT_CURR_2,
        "Decode bandwidth-bound premium pricing (Modes 1-3)",
        RULE_NONNEG,
    )
    add_inp(
        "output_token_share",
        "Output Tokens Share of Total Token Volume",
        "%",
        FMT_PCT_2,
        "Decode share of total served tokens",
        RULE_PCT_0_1,
    )
    add_inp(
        "prompt_cache_hit_rate",
        "Prompt Prefix Cache Hit Rate",
        "%",
        FMT_PCT,
        "KV prefix cache hit rate on input prefill",
        RULE_PCT_0_1,
    )
    add_inp(
        "fp4_throughput_mult",
        "Native FP4 / MXFP4 Serving Throughput Uplift",
        "x",
        FMT_DEC_2,
        "Applied only if chip supports native FP4 & toggle=1",
        RULE_POS,
    )
    add_inp(
        "pd_disagg_mult",
        "Prefill/Decode Disagg + Speculative Decoding Mult",
        "x",
        FMT_DEC_2,
        "Disaggregated serving & MTP software uplift",
        RULE_POS,
    )
    add_inp(
        "inference_fleet_util",
        "24/7 Latency-Bounded Serving Utilization",
        "%",
        FMT_PCT,
        "Practical diurnal ceiling before TTFT SLA breach",
        RULE_PCT_0_1,
    )
    add_calc(
        "blended_tok_price",
        "Effective Realized Revenue per 1M Total Tokens",
        "$ / 1M Tok",
        "=0",
        FMT_CURR_2,
        "Blended across input/output mix, cache hits & stress",
        bold=True,
    )

    sec("6. Power Procurement, Site COGS, Corporate OpEx & Working Capital")
    add_inp(
        "grid_power_mwh",
        "Utility Grid Firm Electricity Tariff",
        "$ / MWh",
        FMT_CURR_2,
        "$62/MWh = $0.062/kWh industrial tariff",
        RULE_NONNEG,
    )
    add_inp(
        "btm_gas_share",
        "Behind-the-Meter (BTM) Gas Generation Share",
        "%",
        FMT_PCT,
        "On-site turbine/fuel-cell bridge share",
        RULE_PCT_0_1,
    )
    add_inp(
        "btm_power_mwh",
        "Behind-the-Meter All-In Generation Cost",
        "$ / MWh",
        FMT_CURR_2,
        "Fuel + O&M per MWh",
        RULE_NONNEG,
    )
    add_inp(
        "power_annual_esc",
        "Annual Electricity Tariff Escalation",
        "%",
        FMT_PCT_2,
        "Annual power inflation",
        RULE_PCT_0_1,
    )
    add_calc(
        "blended_base_mwh",
        "Year-1 Blended Electricity Cost",
        "$ / MWh",
        "=0",
        FMT_CURR_2,
        "Grid + BTM weighted power rate x Stress",
        bold=True,
    )
    grp3_start = r
    add_inp(
        "water_chem_mwh",
        "Cooling Water, Glycol & Loop Treatment",
        "$ / MWh",
        FMT_CURR_2,
        "WUE & closed-loop dielectric/PG-25 maintenance",
        RULE_NONNEG,
    )
    add_inp(
        "dc_ops_staff_mw_yr",
        "Site Technicians, Critical Ops & Security",
        "$M/MW-yr",
        FMT_CURR_2,
        "24x7 facility & rack hands-on staffing",
        RULE_NONNEG,
    )
    add_inp(
        "rma_maint_pct_it",
        "Hardware Maintenance, Optics & Spare Parts",
        "% IT BOM/yr",
        FMT_PCT_2,
        "Annualized % of active gross IT BOM (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "prop_tax_ins_mw_yr",
        "Property Tax & Facility Insurance",
        "$M/MW-yr",
        FMT_CURR_2,
        "Incurred when owning facility (Modes 1, 3, 4)",
        RULE_NONNEG,
    )
    add_inp(
        "sre_infra_pct_rev",
        "Cloud Orchestration & SRE Personnel (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Reported in Technology & Infrastructure (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "rd_base_qtr_m",
        "Platform R&D Fixed Base",
        "$M / Qtr",
        FMT_CURR_2,
        "Fixed quarterly R&D base (Modes 1-3)",
        RULE_NONNEG,
    )
    add_inp(
        "rd_pct_rev",
        "Platform R&D Variable (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Software, kernel & cluster orchestration R&D (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "sga_base_qtr_m",
        "Corporate SG&A Fixed Base",
        "$M / Qtr",
        FMT_CURR_2,
        "Fixed quarterly G&A base ($1.5M in PropCo Deal 4)",
        RULE_NONNEG,
    )
    add_inp(
        "sga_pct_rev",
        "Sales & G&A Variable (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Applied to revenue excl. utility pass-through",
        RULE_PCT_0_1,
    )
    add_inp(
        "ar_days",
        "Accounts Receivable Days (DSO on Cash Billed)",
        "Days",
        FMT_DEC_1,
        "Applied to non-prepaid billed revenue",
        RULE_NONNEG,
    )
    add_inp(
        "ap_days",
        "Operating Accounts Payable Days (DPO)",
        "Days",
        FMT_DEC_1,
        "Applied to cash COGS + cash OpEx",
        RULE_NONNEG,
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp3_start, r - 1)

    sec("7. Capital Markets, 4-Way Lender Covenants, Tax & Valuation Parameters")
    add_inp(
        "base_sofr",
        "Benchmark Reference Rate (SOFR)",
        "%",
        FMT_PCT_2,
        "Base floating rate for project & DDTL debt",
        RULE_PCT_0_1,
    )
    add_inp(
        "propco_max_ltc",
        "PropCo Construction / Term Loan Max LTC",
        "%",
        FMT_PCT,
        "Capped alongside Min Debt Yield & Min DSCR (Modes 1, 3, 4)",
        RULE_PCT_0_1,
    )
    add_inp(
        "propco_spread_bps",
        "PropCo Debt Credit Spread over SOFR",
        "bps",
        FMT_DEC_1,
        "200-300 bps w/ anchor lease (Modes 1, 3, 4)",
        RULE_NONNEG,
    )
    add_inp(
        "propco_amort_qtrs",
        "PropCo Term Loan Amortization Schedule",
        "Quarters",
        FMT_INT,
        "80 quarters = 20-yr amortization post-campus RFS",
        RULE_QTRS,
    )
    add_inp(
        "propco_min_dscr_cov",
        "Lender Minimum DSCR Covenant & Sizing Target",
        "x",
        FMT_MULT,
        "1.25x minimum coverage threshold",
        RULE_POS,
    )
    add_inp(
        "propco_min_debt_yield",
        "Lender Minimum Debt Yield Sizing & Covenant Target",
        "%",
        FMT_PCT_2,
        "Stabilized Annualized EBITDA / Total Debt floor",
        RULE_RATE_HURDLE,
    )
    grp4_start = r
    add_inp(
        "enable_pref_equity",
        "Enable PropCo Perpetual Preferred Tranche (0/1)",
        "Binary",
        FMT_INT,
        "Structured perpetual preferred layer (Modes 1, 3, 4)",
        RULE_BIN,
    )
    add_inp(
        "pref_share_of_fac",
        "Preferred Equity Share of Facility Build",
        "%",
        FMT_PCT,
        "10-20% structured preferred layer",
        RULE_PCT_0_1,
    )
    add_inp(
        "pref_pik_div_rate",
        "Preferred Dividend Rate (PIK in Build, Cash Post)",
        "%",
        FMT_PCT_2,
        "12.75% annual benchmark",
        RULE_PCT_0_1,
    )
    add_inp(
        "pref_moic_floor",
        "Preferred Equity Liquidation MOIC Floor",
        "x",
        FMT_MULT,
        "1.80x minimum multiple at exit",
        RULE_POS,
    )
    add_inp(
        "ddtl_advance_rate",
        "GPU DDTL Advance Rate (% Unprepaid IT CapEx)",
        "%",
        FMT_PCT,
        "Gated on net unprepaid IT additions (Modes 1-3)",
        RULE_PCT_0_1,
    )
    add_inp(
        "ddtl_spread_bps",
        "GPU DDTL Credit Spread over SOFR",
        "bps",
        FMT_DEC_1,
        "SOFR + 250-350 bps SPV compute tranche (Modes 1-3)",
        RULE_NONNEG,
    )
    add_inp(
        "ddtl_amort_qtrs",
        "GPU DDTL Amortization Tenor",
        "Quarters",
        FMT_INT,
        "Amortizes inside committed contract window (Modes 1-3)",
        RULE_QTRS,
    )
    add_inp(
        "debt_upfront_fee_pct",
        "Upfront Debt Arrangement / Structuring Fee",
        "%",
        FMT_PCT_2,
        "Capitalized & amortized over fee tenor",
        RULE_PCT_0_1,
    )
    add_inp(
        "fee_amort_qtrs",
        "Debt Issuance Cost Amortization Period",
        "Quarters",
        FMT_INT,
        "20 quarters straight-line amortization",
        RULE_QTRS,
    )
    add_inp(
        "corp_tax_rate",
        "Effective Corporate Income Tax Rate",
        "%",
        FMT_PCT,
        "Federal + blended state corporate rate",
        RULE_PCT_0_1,
    )
    add_inp(
        "year1_bonus_depr_pct",
        "Year-1 Accelerated Tax Bonus Depreciation",
        "%",
        FMT_PCT,
        "Applied to IT gear; remainder over 20-qtr 5-yr MACRS",
        RULE_PCT_0_1,
    )
    add_inp(
        "min_cash_buffer_m",
        "Minimum Operating Cash Balance Floor",
        "$M",
        FMT_CURR_M,
        "Sponsor equity auto-funds shortfalls below floor",
        RULE_NONNEG,
    )
    add_inp(
        "cash_sweep_threshold_m",
        "Excess Cash Distribution Threshold",
        "$M",
        FMT_CURR_M,
        "Surplus cash above threshold swept post-ramp",
        RULE_NONNEG,
    )
    add_inp(
        "common_dist_sweep_pct",
        "Quarterly Distributable Surplus Sweep Share",
        "%",
        FMT_PCT,
        "% of excess cash distributed to Sponsor Equity",
        RULE_PCT_0_1,
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp4_start, r - 1)

    add_inp(
        "wacc",
        "Weighted Average Cost of Capital (WACC)",
        "%",
        FMT_PCT_2,
        "Hurdle rate for Unlevered Project NPV",
        RULE_RATE_HURDLE,
    )
    add_inp(
        "cost_of_equity",
        "Levered Cost of Equity (Ke)",
        "%",
        FMT_PCT_2,
        "Hurdle rate for Levered Sponsor NPV",
        RULE_RATE_HURDLE,
    )
    add_inp(
        "exit_cap_rate",
        "PropCo Exit Capitalization Rate",
        "%",
        FMT_PCT_2,
        "Applied to Year-10 NOI in Mode 4",
        RULE_RATE_HURDLE,
    )
    add_inp(
        "exit_ebitda_mult",
        "Neocloud / Token Terminal EV/EBITDA Multiple",
        "x",
        FMT_MULT,
        "Applied to Year-10 Adjusted EBITDA in Modes 1-3",
        RULE_POS,
    )
    add_inp(
        "terminal_method",
        "Terminal Valuation Method (1=Mult/Cap, 2=Salvage)",
        "Code 1-2",
        FMT_INT,
        "1=Exit Multiple/Cap Rate; 2=Asset Salvage Run-Off",
        RULE_TERM_METH,
    )
    add_inp(
        "hw_salvage_pct",
        "End-of-Horizon Hardware Salvage (% Active BOM)",
        "%",
        FMT_PCT,
        "Used when Terminal Method = 2",
        RULE_PCT_0_1,
    )

    # Bottom Section 8: Global Stress Matrix (Cols E..H indexed by $C$5)
    sec("8. Global Stress Overlay Matrix (Indexed via $C$5 Across Cols E:H)")
    grp5_start = r
    set_row_height(ws, r, HT_TBL_HDR)
    for c_i, h_txt in [
        (1, "Global Stress Driver"),
        (2, "Units"),
        (3, "Active Stress"),
        (4, "Basis"),
    ]:
        hc = ws.cell(r, c_i, h_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.border = BORDER_HDR
        hc.alignment = ALIGN_LEFT if c_i == 1 else ALIGN_CENTER
    for idx_s, sc in enumerate(SCENARIOS):
        hc = ws.cell(r, 5 + idx_s, f"{sc.scen_id}: {sc.name}")
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER
        hc.border = BORDER_HDR
    for cc in (9, 10):
        hc = ws.cell(r, cc, "" if cc == 9 else "Applied orthogonally across Deals 1-5")
        hc.font = FONT_NOTE
        hc.fill = FILL_COL_HDR
        hc.border = BORDER_HDR
    r += 1

    scen_rows = [
        (
            "scen_price_mult",
            "Commercial Pricing Multiplier",
            "x",
            FMT_DEC_2,
            [s.price_mult for s in SCENARIOS],
            RULE_POS,
        ),
        (
            "scen_util_delta",
            "Spot / Inference Utilization Delta",
            "%",
            FMT_PCT,
            [s.spot_util_delta for s in SCENARIOS],
            RULE_DELTA_PCT,
        ),
        (
            "scen_capex_mult",
            "Facility & Hardware CapEx Multiplier",
            "x",
            FMT_DEC_2,
            [s.capex_mult for s in SCENARIOS],
            RULE_POS,
        ),
        (
            "scen_delay_qtrs",
            "Energization / RFS Schedule Slip",
            "Quarters",
            FMT_INT,
            [s.delay_quarters for s in SCENARIOS],
            RULE_DELAY_Q,
        ),
        (
            "scen_power_mult",
            "Electricity Tariff Multiplier",
            "x",
            FMT_DEC_2,
            [s.power_price_mult for s in SCENARIOS],
            RULE_POS,
        ),
        (
            "scen_spread_bps",
            "Debt Credit Spread Delta",
            "bps",
            FMT_DEC_1,
            [s.debt_spread_delta_bps for s in SCENARIOS],
            RULE_DELTA_BPS,
        ),
        (
            "scen_retain_delta",
            "Post-Contract Secondary Rate Delta",
            "%",
            FMT_PCT,
            [s.post_contract_retain_delta for s in SCENARIOS],
            RULE_DELTA_PCT,
        ),
    ]
    for skey, slbl, sunit, sfmt, svals, srule in scen_rows:
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, slbl, border=BORDER_GRID)
        write_cell(ws, r, 2, sunit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            3,
            f"=IFERROR(INDEX(E{r}:H{r},1,IF($C$5>=1,$C$5,99)),0)",
            num_fmt=sfmt,
            bold=True,
            fill=FILL_SELECTED,
            border=BORDER_GRID,
            font=FONT_INPUT_SELECTED,
        )
        write_cell(ws, r, 4, "STRESS", align=ALIGN_CENTER, border=BORDER_GRID).font = FONT_NOTE
        for idx_s, sv in enumerate(svals):
            write_cell(ws, r, 5 + idx_s, sv, num_fmt=sfmt, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)
        ws.cell(r, 9).fill = FILL_ZEBRA
        ws.cell(r, 9).border = BORDER_GRID
        cn = ws.cell(r, 10, "Indexed via Global Stress Overlay $C$5")
        cn.font = FONT_NOTE
        cn.border = BORDER_GRID

        a_map[skey] = f"{q_in}!$C${r}"
        a_map[f"{skey}_row"] = r
        if reg is not None:
            reg.register_cell("inputs", skey, SH_INPUTS, "C", r, editable=False)
            reg.add_editable_range(SH_INPUTS, f"E{r}:H{r}", srule)
        r += 1

    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp5_start, r - 1)

    # Backfill stress-dependent calculated cells on Inputs
    delay_local = f"$C${a_map['scen_delay_qtrs_row']}"
    price_local = f"$C${a_map['scen_price_mult_row']}"
    power_local = f"$C${a_map['scen_power_mult_row']}"
    q_sp = qsheet(SH_SPECS)
    cs, ce = SPEC_CHIP_START_ROW, SPEC_CHIP_END_ROW

    ws.cell(a_map["eff_p1_rfs_q_row"], 3).value = f"=C{a_map['phase1_rfs_q_row']}+{delay_local}"
    ws.cell(a_map["eff_p2_rfs_q_row"], 3).value = f"=C{a_map['phase2_rfs_q_row']}+{delay_local}"
    ws.cell(a_map["eff_p3_rfs_q_row"], 3).value = f"=C{a_map['phase3_rfs_q_row']}+{delay_local}"

    ov_r = a_map["commit_rate_override_hr_row"]
    g1_r = a_map["primary_chip_id_row"]
    g2_r = a_map["refresh_chip_id_row"]
    write_cell(
        ws,
        a_map["eff_g1_commit_rate_hr_row"],
        3,
        f"=IF(C{ov_r}>0,C{ov_r},IFERROR(INDEX({q_sp}!W{cs}:W{ce},IF(C{g1_r}>=1,C{g1_r},99)),0))*{price_local}",
        num_fmt=FMT_CURR_2,
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_GRID,
    )
    write_cell(
        ws,
        a_map["eff_g2_commit_rate_hr_row"],
        3,
        f"=IF(C{ov_r}>0,C{ov_r},IFERROR(INDEX({q_sp}!W{cs}:W{ce},IF(C{g2_r}>=1,C{g2_r},99)),0))*{price_local}",
        num_fmt=FMT_CURR_2,
        bold=False,
        fill=FILL_ZEBRA,
        border=BORDER_GRID,
    )
    ws.cell(a_map["blended_tok_price_row"], 3).value = (
        f"=((1-C{a_map['output_token_share_row']})*C{a_map['input_price_m_tok_row']}"
        f"*((1-C{a_map['prompt_cache_hit_rate_row']})+C{a_map['prompt_cache_hit_rate_row']}*C{a_map['cached_input_disc_row']})"
        f"+C{a_map['output_token_share_row']}*C{a_map['output_price_m_tok_row']})*{price_local}"
    )
    ws.cell(a_map["blended_base_mwh_row"], 3).value = (
        f"=((1-C{a_map['btm_gas_share_row']})*C{a_map['grid_power_mwh_row']}"
        f"+C{a_map['btm_gas_share_row']}*C{a_map['btm_power_mwh_row']})*{power_local}"
    )


from sheets_specs import build_chip_cooling_specs_sheet  # noqa: E402, F401
from sheets_capex_ue import (  # noqa: E402, F401
    build_capacity_sheet,
    build_capex_sheet,
    build_unit_economics_sheet,
    finalize_capex_links,
)
