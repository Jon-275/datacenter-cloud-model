"""Builders for Inputs, Chip & Cooling Specs, Capacity & Power, CapEx & D&A, and Unit Economics tabs."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Border, PatternFill
from openpyxl.utils import get_column_letter

from contracts import DEAL_PRESETS, DealField, ValidationRule, WorkbookRegistry, qsheet
from model_input_rules import PHASE_CAPACITY_KEYS, RULE_POS
from model_data import CHIP_CATALOG, DEAL_KEYS, SCENARIOS, deal_field
from start_here import _set_internal_link
from input_validation import _cell_guard_term
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_CENTER,
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    FILL_ACTIVE_DEAL,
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
    FONT_REPORT_SECTION,
    FONT_TBL_HDR,
    HT_INPUT_ROW,
    THIN_GRAY,
    conditional_status_fill,
    set_row_height,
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


# Workbook-only validation rules for editable scenario overlays.
RULE_DELAY_Q = ValidationRule("whole", "between", "0", "8", "Enter a whole schedule slip from 0 to 8 quarters.")
RULE_DELTA_PCT = ValidationRule(
    "decimal", "between", "-0.50", "0.50", "Enter an additive percentage delta in [-50%, +50%]."
)
RULE_DELTA_BPS = ValidationRule(
    "decimal", "between", "-500", "1000", "Enter a spread delta between -500 and +1000 bps."
)


def _valid_selection(selector: str, last_id: int) -> str:
    """Guard display and formatting against invalid pasted selector IDs."""
    return f"IF(ISNUMBER({selector}),AND({selector}=INT({selector}),{selector}>=1,{selector}<={last_id}),FALSE)"


DEAL_CHOICES = ("Self-build", "Leased colo", "Token sales", "Landlord", "Retrofit")
STRESS_CHOICES = ("Base", "Upside", "Downside", "Delay")


def selector_rule(options: tuple[str, ...]) -> ValidationRule:
    """Offer plain labels first and preserve numeric imports and keyboard entry."""
    choices = (*options, *(str(i) for i in range(1, len(options) + 1)))
    return ValidationRule(
        "list",
        None,
        ",".join(choices),
        None,
        "Choose an item from the list.",
        "Select by name",
        "Choose a name or enter its number.",
    )


def selector_number(coord: str, options: tuple[str, ...]) -> str:
    """Translate the selected name once for all schedules, preserving invalid-ID checks."""
    switch = "0"
    for i, label in reversed(list(enumerate(options, 1))):
        switch = f'IF({coord}="{label}",{i},{switch})'
    return f"=IF(ISNUMBER({coord}),{coord},{switch})"


def build_assumptions_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build the editable deal and scenario source tables and their first-use controls."""
    ws = wb.create_sheet(SH_INPUTS)
    reg: WorkbookRegistry | None = ref.get("reg")

    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "D7"
    _set_internal_link(ws, "A1", "Deal Setup", "'Inputs'!A150", "Return to the active deal and pricing terms")
    ws.merge_cells("B1:C1")
    ws.merge_cells("D1:E1")
    ws.merge_cells("F1:G1")
    _set_internal_link(ws, "B1", "Review Summary", "'Summary'!B1", "Read the updated report")
    _set_internal_link(ws, "D1", "Compare cases", "'Sensitivities'!A90", "Compare stresses on this deal")
    _set_internal_link(ws, "F1", "Back to Start Here", "'Start Here'!B3", "Open the workbook task list")
    ws.merge_cells("D2:F2")
    write_cell(
        ws,
        2,
        4,
        "Choose a name in C4 and C5.\nSelect Deal Setup for key terms.",
        align=ALIGN_WRAP_LEFT,
    )
    _set_internal_link(ws, "A3", "Check results", "'Checks'!A20", "Review checks and open actions")
    for row, height in ((1, 29), (2, 42), (3, 23), (4, 22), (5, 22), (6, 32)):
        set_row_height(ws, row, height)

    widths = {
        "A": 42,
        "B": 11,
        "C": 15,
        "D": 12,
        "E": 14,
        "F": 14,
        "G": 14,
        "H": 14,
        "I": 14,
        "J": 44,
    }
    for col_l, w in widths.items():
        ws.column_dimensions[col_l].width = w

    a_map: dict[str, Any] = {}
    ref["assump"] = a_map
    q_in = qsheet(SH_INPUTS)
    ws["K6"] = selector_number("$C$4", DEAL_CHOICES)
    ws["K7"] = selector_number("$C$5", STRESS_CHOICES)
    ws.column_dimensions["K"].hidden = True
    ws.column_dimensions["L"].hidden = True
    deal_valid = _valid_selection("$K$6", len(DEAL_PRESETS))
    scenario_valid = _valid_selection("$K$7", len(SCENARIOS))
    deal_columns = ",".join(f'"{get_column_letter(col)}"' for col in range(5, 5 + len(DEAL_PRESETS)))
    scenario_columns = ",".join(f'"{get_column_letter(col)}"' for col in range(5, 5 + len(SCENARIOS)))
    deal_column = f"CHOOSE($K$6,{deal_columns})"
    scenario_column = f"CHOOSE($K$7,{scenario_columns})"
    no_fill = PatternFill()
    table_rule = Border(bottom=THIN_GRAY)
    deal_edit_ranges = ["E6:I6"]
    section_links: dict[str, str] = {}

    write_cell(ws, 4, 1, "Choose a deal", bold=True)
    write_cell(ws, 4, 2, f'=IF({deal_valid},"Edit "&{deal_column},"Invalid ID")', bold=True, align=ALIGN_CENTER)
    write_cell(ws, 4, 3, 1, num_fmt=FMT_INT, is_input=True, bold=True, fill=FILL_INPUT)
    ws.merge_cells("D4:F4")
    write_cell(
        ws,
        4,
        4,
        f'=IF({deal_valid},INDEX($E$6:$I$6,1,$K$6)&" · Deal inputs "&{deal_column},"Invalid deal ID")',
        font=FONT_INPUT_SELECTED,
        align=ALIGN_WRAP_LEFT,
    )

    a_map["active_deal_id"] = f"{q_in}!$K$6"
    a_map["active_deal_id_row"] = 4
    if reg is not None:
        reg.register_cell(
            "inputs", "active_deal_id", SH_INPUTS, "C", 4, editable=True, rule=selector_rule(DEAL_CHOICES)
        )

    write_cell(ws, 5, 1, "Choose a scenario", bold=True)
    write_cell(ws, 5, 2, f'=IF({scenario_valid},"Edit "&{scenario_column},"Invalid ID")', bold=True, align=ALIGN_CENTER)
    write_cell(ws, 5, 3, 1, num_fmt=FMT_INT, is_input=True, bold=True, fill=FILL_INPUT)
    ws.merge_cells("D5:F5")

    a_map["scenario_id"] = f"{q_in}!$K$7"
    a_map["scenario_id_row"] = 5
    if reg is not None:
        reg.register_cell("inputs", "scenario_id", SH_INPUTS, "C", 5, editable=True, rule=selector_rule(STRESS_CHOICES))

    # Row 6: Table Column Headers
    a_map["deal_header_row"] = 6
    col_headers = [
        (1, "Parameter / Assumption"),
        (2, "Units"),
        (3, "Assumption\nRead-only"),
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
        hc.border = table_rule
        hc.alignment = ALIGN_LEFT if c_i in (1, 10) else ALIGN_WRAP_CENTER

    r = 7

    def sec(title: str, jump_label: str | None = None) -> None:
        """Create a section and retain its generated anchor for an optional jump."""
        nonlocal r
        set_row_height(ws, r, 24)
        write_cell(ws, r, 1, title, font=FONT_REPORT_SECTION)
        if reg is not None:
            reg.register_section(ws.title, title, r)
        if jump_label is not None:
            section_links[jump_label] = f"{q_in}!A{r}"
        r += 1

    def add_inp(
        key: str,
        label: str,
        unit: str,
        fmt: str,
        note: str,
    ) -> str:
        """Build an editable deal row using its shared model rule."""
        nonlocal r
        fields: dict[str, DealField] = ref.setdefault("fields", {})
        if key in fields or any(f.row == r for f in fields.values()):
            raise ValueError(f"Duplicate field or source row for {key}")
        field = fields[key] = deal_field(key, label, unit, r)
        # Check original cells before INDEX can turn a missing value into zero.
        guards = [_cell_guard_term(field.source(deal), field.rule) for deal in range(1, 6)]
        if None in guards:
            raise ValueError(f"Missing validation for {key}")
        terms = ",".join(str(g) for g in guards)
        ws[f"L{r}"] = f"=IFERROR(CHOOSE($K$6,{terms}),1)"
        is_top10 = key in TOP_10_DRIVER_KEYS
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, label, bold=is_top10)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER)
        write_cell(
            ws,
            r,
            3,
            f"=IFERROR(INDEX(E{r}:I{r},1,IF($K$6>=1,$K$6,99))*1,0)",
            num_fmt=fmt,
            bold=True,
            fill=FILL_SELECTED,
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
        )
        if not is_top10:
            c_comp.font = FONT_NOTE
        for d_idx, default in enumerate(field.defaults):
            write_cell(ws, r, 5 + d_idx, default, num_fmt=fmt, is_input=True, fill=no_fill)
        c_n = ws.cell(r, 10, note)
        c_n.font = FONT_NOTE

        coord = f"{q_in}!$C${r}"
        a_map[key] = coord
        a_map[f"{key}_row"] = r
        deal_range = f"E{r}:I{r}"
        deal_edit_ranges.append(deal_range)
        if reg is not None:
            reg.register_cell("inputs", key, SH_INPUTS, "C", r, editable=False)
            reg.add_editable_range(SH_INPUTS, deal_range, field.rule)
        r += 1
        return coord

    def add_calc(key: str, label: str, unit: str, formula: str, fmt: str, note: str, bold: bool = False) -> str:
        nonlocal r
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, label, bold=bold)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER)
        write_cell(ws, r, 3, formula, num_fmt=fmt, bold=bold, fill=FILL_SELECTED)
        write_cell(ws, r, 4, "CALC", align=ALIGN_CENTER).font = FONT_NOTE
        c_n = ws.cell(r, 10, note)
        c_n.font = FONT_NOTE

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
    )
    add_inp(
        "primary_chip_id",
        "Gen-1 Primary Chip Architecture (1-9)",
        "SKU 1-9",
        FMT_INT,
        "1=H200, 2=B200, 3=GB200 NVL72, 4=GB300 NVL72, 5=Vera Rubin, 6=MI355X, 7=Helios, 8=TPUv7, 9=Trainium3",
    )
    add_inp(
        "refresh_chip_id",
        "Gen-2 Fleet Refresh Chip Architecture (1-9)",
        "SKU 1-9",
        FMT_INT,
        "Deployed at Year-6 fleet refresh when Enable Refresh = 1",
    )
    add_inp(
        "cooling_tier_id",
        "Facility Cooling Architecture Tier (1-4)",
        "Tier 1-4",
        FMT_INT,
        "1=Standard Air, 2=Air+L2A Sidecar, 3=Chiller DLC, 4=Warm-Water Chillerless DLC (ASHRAE W45)",
    )
    add_inp(
        "gpu_useful_life_yrs",
        "GPU & Networking GAAP Useful Life",
        "Years",
        FMT_INT,
        "Peer benchmark: Nebius = 4 yrs, Lambda = 5 yrs, CoreWeave = 6 yrs",
    )
    add_inp(
        "workload_profile_id",
        "Target Inference Workload / SLA Profile (1-4)",
        "Prof 1-4",
        FMT_INT,
        "1=Chat 1K/1K @60tps, 2=Reasoning 1K/8K @75tps, 3=Agentic 8K/1K @100tps, 4=Batch @20tps",
    )
    add_inp(
        "use_fp4_precision",
        "Enable Native FP4 / MXFP4 Serving (0/1)",
        "Binary",
        FMT_INT,
        "1=Enable FP4 throughput boost on hardware with native FP4 Tensor/Matrix cores",
    )
    add_inp(
        "enable_yr6_refresh",
        "Enable Mid-Life Fleet Refresh After Contract 1 (0/1)",
        "Binary",
        FMT_INT,
        "1=Refresh Gen-1 clusters into Gen-2 SKU after initial contract; 0=Secondary run-off",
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

    sec("2. Modular Data Center Count, Variable IT Capacity & Energization (RFS) Schedule", "Sizing")
    add_inp(
        "campus_dc_count",
        "Data Centers in Campus (1..N)",
        "Count",
        FMT_INT,
        "Modular data centers scaled across this campus (1 to N)",
    )
    add_inp(
        "phase1_mw",
        "Phase 1 Critical IT Load (per Data Center)",
        "MW",
        FMT_DEC_1,
        "Variable anchor hall MW per data center",
    )
    add_inp(
        "phase1_rfs_q",
        "Phase 1 Base RFS Quarter (1-32)",
        "Qtr #",
        FMT_INT,
        "Base energization quarter before delay stress",
    )
    add_inp(
        "phase2_mw",
        "Phase 2 Critical IT Load (per Data Center)",
        "MW",
        FMT_DEC_1,
        "Expansion hall 2 MW per data center (0 for single-hall)",
    )
    add_inp(
        "phase2_rfs_q",
        "Phase 2 Base RFS Quarter (1-32)",
        "Qtr #",
        FMT_INT,
        "Base energization quarter before delay stress",
    )
    add_inp(
        "phase3_mw",
        "Phase 3 Critical IT Load (per Data Center)",
        "MW",
        FMT_DEC_1,
        "Expansion hall 3 MW per data center (0 for 1- or 2-phase)",
    )
    add_inp(
        "phase3_rfs_q",
        "Phase 3 Base RFS Quarter (1-32)",
        "Qtr #",
        FMT_INT,
        "Base energization quarter before delay stress",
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
    )
    add_inp(
        "core_shell_m_mw",
        "Core & Shell Civil / Structural Cost",
        "$M / MW",
        FMT_CURR_2,
        "~12-14% of turnkey build (Modes 1, 3, 4)",
    )
    add_inp(
        "base_mep_m_mw",
        "Base Electrical & Mechanical (Air Baseline)",
        "$M / MW",
        FMT_CURR_2,
        "Scaled by Cooling Tier MEP multiplier & CDU loop (Modes 1, 3, 4)",
    )
    add_inp(
        "build_quarters",
        "Construction quarters per phase",
        "Quarters",
        FMT_INT,
        "Spread costs evenly through the service quarter (Modes 1, 3, 4)",
    )
    grp1_start = r
    add_inp(
        "sales_tax_rate",
        "State & Local Statutory Sales Tax Rate",
        "%",
        FMT_PCT_2,
        "Applied to non-exempt MEP & IT equipment",
    )
    add_inp(
        "dc_tax_exemption_pct",
        "Data Center Tax Incentive Exemption Share",
        "%",
        FMT_PCT,
        "% of qualified MEP/IT gear exempt from sales tax",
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
    )
    add_inp(
        "mep_life_yrs",
        "Electrical, Mechanical & Cooling Useful Life",
        "Years",
        FMT_INT,
        "15 yr MEP useful life",
    )
    add_inp(
        "maint_capex_pct_rev",
        "Recurring Facility Maintenance CapEx (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Deducted in REIT AFFO & Lender CFADS",
    )
    add_inp(
        "propco_lease_kw_mo",
        "PropCo Base Triple-Net Lease Rate",
        "$/kW-mo",
        FMT_CURR_2,
        "Base NNN rent (Active in Mode 4)",
    )
    add_inp(
        "propco_annual_escalator",
        "Annual Lease Escalator",
        "%",
        FMT_PCT_2,
        "2-3% annual escalator (Active in Modes 2 & 4)",
    )
    add_inp(
        "propco_nnn_passthrough",
        "Electricity & Water Pass-Through Recovery (NNN)",
        "%",
        FMT_PCT,
        "100% utility pass-through on NNN leases (Mode 4)",
    )
    add_inp(
        "cross_connect_rack_mo",
        "Interconnection / Cross-Connect Fee",
        "$/rack-mo",
        FMT_CURR_2,
        "Recurring fiber cross-connects (Mode 4)",
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp1_start, r - 1)

    sec("4. Compute Fleet, Contract Pricing Override, RPO & ASC 842 Colocation", "Deal pricing")
    add_inp(
        "compute_it_share",
        "Compute Racks Share of Critical IT Power",
        "%",
        FMT_PCT,
        "Remainder supports spine switches, storage & management",
    )
    add_inp(
        "rma_spare_buffer",
        "Hot-Spare / RMA Non-Billable GPU Buffer",
        "%",
        FMT_PCT_2,
        "2-5% fleet held for RMA swap & burn-in (Modes 1-3)",
    )
    add_inp(
        "commit_rate_override_hr",
        "Committed Rate Override (0 = Use Chip Catalog)",
        "$/Chip-hr",
        FMT_CURR_2,
        "Set >0 to override SKU catalog committed rate (Modes 1-2)",
    )
    effective_rate_format = "$#,##0.000"
    add_calc(
        "eff_g1_commit_rate_hr",
        "Effective Gen-1 Committed Rate (incl. Stress)",
        "$/Chip-hr",
        "=0",
        effective_rate_format,
        "Resolved from override or Chip & Cooling Specs x Stress",
        bold=True,
    )
    add_calc(
        "eff_g2_commit_rate_hr",
        "Effective Gen-2 Committed Rate (incl. Stress)",
        "$/Chip-hr",
        "=0",
        effective_rate_format,
        "Resolved from override or Chip & Cooling Specs x Stress",
    )
    add_inp(
        "committed_share",
        "Committed Take-or-Pay Capacity Share",
        "%",
        FMT_PCT,
        "Take-or-pay RPO share vs spot pool (Modes 1-2)",
    )
    add_inp(
        "contract_term_qtrs",
        "Committed Compute Contract Duration",
        "Quarters",
        FMT_INT,
        "20 quarters = 5-year committed term (Modes 1-3)",
    )
    add_inp(
        "customer_prepay_pct",
        "Upfront Customer Prepayment (% Committed CapEx)",
        "%",
        FMT_PCT,
        "20%-100% CapEx prepay amortized over contract (Modes 1-2)",
    )
    add_inp(
        "spot_base_util",
        "On-Demand / Spot Pool Base Utilization",
        "%",
        FMT_PCT,
        "Utilization on uncontracted capacity (Modes 1-2)",
    )
    add_inp(
        "secondary_rate_retain",
        "Post-Contract Secondary Rental Rate Retention",
        "%",
        FMT_PCT,
        "Post-contract rate retention if unrefreshed (Modes 1-2)",
    )
    grp2_start = r
    add_inp(
        "hw_vendor_deposit_pct",
        "OEM / GPU Vendor Prepayment Deposit",
        "%",
        FMT_PCT,
        "Paid 2 quarters prior to tranche RFS (Modes 1-3)",
    )
    add_inp(
        "unpaid_capex_ap_pct",
        "CapEx Incurred-but-Unpaid Quarter-End AP",
        "%",
        FMT_PCT,
        "Settled in cash 1 quarter after delivery (Modes 1-3)",
    )
    add_inp(
        "colo_rent_kw_mo",
        "Leased Turnkey Colocation Rate (Mode 2)",
        "$/kW-mo",
        FMT_CURR_2,
        "Paid to third-party landlord when Mode = 2",
    )
    add_inp(
        "colo_lease_term_qtrs",
        "Colocation Lease Term (ASC 842)",
        "Quarters",
        FMT_INT,
        "Contiguous host coverage from each hall's RFS. Extend only for contracted coverage.",
    )
    add_inp(
        "asc842_discount_rate",
        "ASC 842 Incremental Borrowing Rate",
        "%",
        FMT_PCT_2,
        "Discounts escalated ROU Lease Asset & Liability at RFS (Mode 2)",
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
    )
    add_inp(
        "cached_input_disc",
        "Prompt-Cached Input Price Ratio",
        "% of Input",
        FMT_PCT,
        "Cached tokens billed as % of uncached rate",
    )
    add_inp(
        "output_price_m_tok",
        "API Output Decode Token Price",
        "$ / 1M Tok",
        FMT_CURR_2,
        "Decode bandwidth-bound premium pricing (Modes 1-3)",
    )
    add_inp(
        "output_token_share",
        "Output Tokens Share of Total Token Volume",
        "%",
        FMT_PCT_2,
        "Decode share of total served tokens",
    )
    add_inp(
        "prompt_cache_hit_rate",
        "Prompt Prefix Cache Hit Rate",
        "%",
        FMT_PCT,
        "KV prefix cache hit rate on input prefill",
    )
    add_inp(
        "fp4_throughput_mult",
        "Native FP4 / MXFP4 Serving Throughput Uplift",
        "x",
        FMT_DEC_2,
        "Applied only if chip supports native FP4 & toggle=1",
    )
    add_inp(
        "pd_disagg_mult",
        "Prefill/Decode Disagg + Speculative Decoding Mult",
        "x",
        FMT_DEC_2,
        "Disaggregated serving & MTP software uplift",
    )
    add_inp(
        "inference_fleet_util",
        "24/7 Latency-Bounded Serving Utilization",
        "%",
        FMT_PCT,
        "Practical diurnal ceiling before TTFT SLA breach",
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
    )
    add_inp(
        "btm_gas_share",
        "Behind-the-Meter (BTM) Gas Generation Share",
        "%",
        FMT_PCT,
        "On-site turbine/fuel-cell bridge share",
    )
    add_inp(
        "btm_power_mwh",
        "Behind-the-Meter All-In Generation Cost",
        "$ / MWh",
        FMT_CURR_2,
        "Fuel + O&M per MWh",
    )
    add_inp(
        "power_annual_esc",
        "Annual Electricity Tariff Escalation",
        "%",
        FMT_PCT_2,
        "Annual power inflation",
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
    )
    add_inp(
        "dc_ops_staff_mw_yr",
        "Site Technicians, Critical Ops & Security",
        "$M/MW-yr",
        FMT_CURR_2,
        "24x7 facility & rack hands-on staffing",
    )
    add_inp(
        "rma_maint_pct_it",
        "Hardware Maintenance, Optics & Spare Parts",
        "% IT BOM/yr",
        FMT_PCT_2,
        "Annualized % of active gross IT BOM (Modes 1-3)",
    )
    add_inp(
        "prop_tax_ins_mw_yr",
        "Property Tax & Facility Insurance",
        "$M/MW-yr",
        FMT_CURR_2,
        "Incurred when owning facility (Modes 1, 3, 4)",
    )
    add_inp(
        "sre_infra_pct_rev",
        "Cloud Orchestration & SRE Personnel (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Reported in Technology & Infrastructure (Modes 1-3)",
    )
    add_inp(
        "rd_base_qtr_m",
        "Platform R&D Fixed Base",
        "$M / Qtr",
        FMT_CURR_2,
        "Fixed quarterly R&D base (Modes 1-3)",
    )
    add_inp(
        "rd_pct_rev",
        "Platform R&D Variable (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Software, kernel & cluster orchestration R&D (Modes 1-3)",
    )
    add_inp(
        "sga_base_qtr_m",
        "Corporate SG&A Fixed Base",
        "$M / Qtr",
        FMT_CURR_2,
        "Fixed quarterly G&A base ($1.5M in PropCo Deal 4)",
    )
    add_inp(
        "sga_pct_rev",
        "Sales & G&A Variable (% Ex-Pwr Rev)",
        "%",
        FMT_PCT_2,
        "Applied to revenue excl. utility pass-through",
    )
    add_inp(
        "ar_days",
        "Accounts Receivable Days (DSO on Cash Billed)",
        "Days",
        FMT_DEC_1,
        "Applied to non-prepaid billed revenue",
    )
    add_inp(
        "ap_days",
        "Operating Accounts Payable Days (DPO)",
        "Days",
        FMT_DEC_1,
        "Applied to cash COGS + cash OpEx",
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp3_start, r - 1)

    sec("7. Capital Markets, Loan Sizing, Tax & Valuation Parameters", "Lender targets")
    add_inp(
        "base_sofr",
        "Benchmark Reference Rate (SOFR)",
        "%",
        FMT_PCT_2,
        "Base floating rate for project & DDTL debt",
    )
    add_inp(
        "propco_max_ltc",
        "PropCo Construction / Term Loan Max LTC",
        "%",
        FMT_PCT,
        "Uses debt yield and DSCR targets (Modes 1, 3, 4)",
    )
    add_inp(
        "propco_spread_bps",
        "PropCo Debt Credit Spread over SOFR",
        "bps",
        FMT_DEC_1,
        "200-300 bps w/ anchor lease (Modes 1, 3, 4)",
    )
    add_inp(
        "propco_amort_qtrs",
        "PropCo Term Loan Amortization Schedule",
        "Quarters",
        FMT_INT,
        "80 quarters = 20-yr amortization post-campus RFS",
    )
    add_inp(
        "propco_min_dscr_cov",
        "Lender Minimum DSCR Covenant & Sizing Target",
        "x",
        FMT_MULT,
        "Loan sizing and DSCR floor. The test defaults to Years 3–6.",
    )
    add_inp(
        "propco_min_debt_yield",
        "Debt Yield Sizing and Advisory Target",
        "%",
        FMT_PCT_2,
        "Loan sizing and the Year 3 Q4 advisory target.",
    )
    grp4_start = r
    add_inp(
        "enable_pref_equity",
        "Enable PropCo Perpetual Preferred Tranche (0/1)",
        "Binary",
        FMT_INT,
        "Structured perpetual preferred layer (Modes 1, 3, 4)",
    )
    add_inp(
        "pref_share_of_fac",
        "Preferred Equity Share of Facility Build",
        "%",
        FMT_PCT,
        "10-20% structured preferred layer",
    )
    add_inp(
        "pref_pik_div_rate",
        "Preferred Dividend Rate (PIK in Build, Cash Post)",
        "%",
        FMT_PCT_2,
        "12.75% annual benchmark",
    )
    add_inp(
        "pref_moic_floor",
        "Preferred Equity Liquidation MOIC Floor",
        "x",
        FMT_MULT,
        "1.80x minimum multiple at exit",
    )
    add_inp(
        "ddtl_advance_rate",
        "GPU DDTL Advance Rate (% Unprepaid IT CapEx)",
        "%",
        FMT_PCT,
        "Gated on net unprepaid IT additions (Modes 1-3)",
    )
    add_inp(
        "ddtl_spread_bps",
        "GPU DDTL Credit Spread over SOFR",
        "bps",
        FMT_DEC_1,
        "SOFR + 250-350 bps SPV compute tranche (Modes 1-3)",
    )
    add_inp(
        "ddtl_amort_qtrs",
        "GPU DDTL Amortization Tenor",
        "Quarters",
        FMT_INT,
        "Requested installments after draw. Contracted cases end by the last contract quarter.",
    )
    add_inp(
        "debt_upfront_fee_pct",
        "Upfront Debt Arrangement / Structuring Fee",
        "%",
        FMT_PCT_2,
        "Capitalized & amortized over fee tenor",
    )
    add_inp(
        "fee_amort_qtrs",
        "Debt Issuance Cost Amortization Period",
        "Quarters",
        FMT_INT,
        "20 quarters straight-line amortization",
    )
    add_inp(
        "corp_tax_rate",
        "Effective Corporate Income Tax Rate",
        "%",
        FMT_PCT,
        "Federal + blended state corporate rate",
    )
    add_inp(
        "year1_bonus_depr_pct",
        "Original Equipment Tax Bonus Rate",
        "%",
        FMT_PCT,
        "Applied to eligible original equipment at service. Remaining basis is spread over 20 quarters.",
    )
    add_inp(
        "min_cash_buffer_m",
        "Minimum Operating Cash Balance Floor",
        "$M",
        FMT_CURR_M,
        "Sponsor equity auto-funds shortfalls below floor",
    )
    add_inp(
        "cash_sweep_threshold_m",
        "Excess Cash Distribution Threshold",
        "$M",
        FMT_CURR_M,
        "Surplus cash above threshold swept post-ramp",
    )
    add_inp(
        "common_dist_sweep_pct",
        "Quarterly Distributable Surplus Sweep Share",
        "%",
        FMT_PCT,
        "% of excess cash distributed to Sponsor Equity",
    )
    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp4_start, r - 1)

    add_inp(
        "wacc",
        "Weighted Average Cost of Capital (WACC)",
        "%",
        FMT_PCT_2,
        "Hurdle rate for Unlevered Project NPV",
    )
    add_inp(
        "cost_of_equity",
        "Levered Cost of Equity (Ke)",
        "%",
        FMT_PCT_2,
        "Hurdle rate for Levered Sponsor NPV",
    )
    add_inp(
        "exit_cap_rate",
        "PropCo Exit Capitalization Rate",
        "%",
        FMT_PCT_2,
        "Applied to Year-10 NOI in Mode 4",
    )
    add_inp(
        "exit_ebitda_mult",
        "Neocloud / Token Terminal EV/EBITDA Multiple",
        "x",
        FMT_MULT,
        "Applied to Year-10 Adjusted EBITDA in Modes 1-3",
    )
    add_inp(
        "terminal_method",
        "Terminal Valuation Method (1=Mult/Cap, 2=Salvage)",
        "Code 1-2",
        FMT_INT,
        "1=Exit Multiple/Cap Rate; 2=Asset Salvage Run-Off",
    )
    add_inp(
        "hw_salvage_pct",
        "End-of-Horizon Hardware Salvage (% Active BOM)",
        "%",
        FMT_PCT,
        "Used when Terminal Method = 2",
    )

    # Bottom Section 8: Global Stress Matrix (Cols E..H indexed by $K$7)
    sec("8. Scenario drivers shared across all deals", "Scenario drivers")
    grp5_start = r
    set_row_height(ws, r, 32)
    for c_i, h_txt in [
        (1, "Global Stress Driver"),
        (2, "Units"),
        (3, "Active value\nRead-only"),
        (4, "Basis"),
    ]:
        hc = ws.cell(r, c_i, h_txt)
        hc.font = FONT_TBL_HDR
        hc.border = table_rule
        hc.alignment = ALIGN_LEFT if c_i == 1 else ALIGN_WRAP_CENTER
    for idx_s, sc in enumerate(SCENARIOS):
        hc = ws.cell(r, 5 + idx_s, f"{sc.scen_id}: {sc.name}")
        hc.font = FONT_TBL_HDR
        hc.alignment = ALIGN_WRAP_CENTER
        hc.border = table_rule
    for cc in (9, 10):
        hc = ws.cell(r, cc, "" if cc == 9 else "Applied orthogonally across Deals 1-5")
        hc.font = FONT_NOTE
        hc.border = table_rule
    write_cell(
        ws,
        5,
        4,
        f'=IF({scenario_valid},INDEX($E${r}:$H${r},1,$K$7)&" · Stress drivers "&{scenario_column},"Invalid scenario ID")',
        font=FONT_INPUT_SELECTED,
        align=ALIGN_WRAP_LEFT,
    )
    scenario_header_row = r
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
    for guard_row, (skey, slbl, sunit, sfmt, svals, srule) in enumerate(scen_rows, 155):
        violations = ",".join(str(_cell_guard_term(f"{col}{r}", srule)) for col in "EFGH")
        ws[f"K{guard_row}"] = f"=IFERROR(CHOOSE(K7,{violations}),1)"
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, slbl)
        write_cell(ws, r, 2, sunit, align=ALIGN_CENTER)
        write_cell(
            ws,
            r,
            3,
            f"=IF(K{guard_row}=0,INDEX(E{r}:H{r},1,$K$7),0)",
            num_fmt=sfmt,
            bold=True,
            fill=FILL_SELECTED,
            font=FONT_INPUT_SELECTED,
        )
        write_cell(ws, r, 4, "STRESS", align=ALIGN_CENTER).font = FONT_NOTE
        for idx_s, sv in enumerate(svals):
            write_cell(ws, r, 5 + idx_s, sv, num_fmt=sfmt, is_input=True, fill=no_fill)

        a_map[skey] = f"{q_in}!$C${r}"
        a_map[f"{skey}_row"] = r
        if reg is not None:
            reg.register_cell("inputs", skey, SH_INPUTS, "C", r, editable=False)
            reg.add_editable_range(SH_INPUTS, f"E{r}:H{r}", srule)
        r += 1

    if reg is not None:
        reg.register_row_group(SH_INPUTS, grp5_start, r - 1)

    for address, label, key in (
        ("A2", "Committed chip-hour pricing", "commit_rate_override_hr"),
        ("B2", "Token pricing", "input_price_m_tok"),
        ("C2", "Landlord rent", "propco_lease_kw_mo"),
    ):
        source_row = a_map[f"{key}_row"]
        _set_internal_link(ws, address, label, f"{q_in}!A{source_row}", f"Move to {label.lower()}")
        ws[address].alignment = ALIGN_WRAP_LEFT
        edit_cue = ws[f"D{source_row}"]
        edit_cue.value = f'=IF({deal_valid},"Edit "&{deal_column}&"{source_row}","Check C4")'
        edit_cue.font = FONT_INPUT_SELECTED

    ws.merge_cells("B3:C3")
    for address, label in (
        ("B3", "Scenario drivers"),
        ("D3", "Sizing"),
        ("E3", "Deal pricing"),
        ("F3", "Lender targets"),
    ):
        _set_internal_link(ws, address, label, section_links[label], f"Move to {label.lower()}")

    last_scenario_row = r - 1

    # Backfill stress-dependent calculated cells on Inputs
    delay_local = f"$C${a_map['scen_delay_qtrs_row']}"
    price_local = f"$C${a_map['scen_price_mult_row']}"
    power_local = f"$C${a_map['scen_power_mult_row']}"
    q_sp = qsheet(SH_SPECS)
    cs, ce = SPEC_CHIP_START_ROW, SPEC_CHIP_END_ROW

    ws.cell(a_map["eff_p1_rfs_q_row"], 3).value = f"=C{a_map['phase1_rfs_q_row']}+{delay_local}"
    ws.cell(a_map["eff_p2_rfs_q_row"], 3).value = f"=C{a_map['phase2_rfs_q_row']}+{delay_local}"
    ws.cell(a_map["eff_p3_rfs_q_row"], 3).value = f"=C{a_map['phase3_rfs_q_row']}+{delay_local}"

    # Append the shared financing boundary without moving any existing editable rows.
    active_dates = [
        f"IF(C{a_map[f'{key}_row']}>0,C{a_map[f'eff_p{i}_rfs_q_row']},0)"
        for i, key in enumerate(PHASE_CAPACITY_KEYS, start=1)
    ]
    r += 1
    sec("9. Active Construction Timeline")
    add_calc(
        "last_active_rfs_q",
        "Last Active Phase Ready-for-Service Quarter",
        "Qtr #",
        f"=MAX({','.join(active_dates)})",
        FMT_INT,
        "Latest delayed date among positive-capacity phases. Zero means no active phase.",
    )

    sec("10. Exit Assumptions")
    add_inp(
        "exit_renew_expiring_host_lease",
        "Renew Host Leases Ending at Exit (0/1)",
        "Flag",
        FMT_INT,
        "Mode 2 going concern only. Covers halls operating in Q40 with no term left in Q41.",
    )
    add_inp(
        "exit_host_renewal_cost_m",
        "Host Lease Renewal Cost at Exit",
        "$M",
        FMT_CURR_M,
        "Enter the Q40 cash equivalent for the selected renewal. Exclude rent already in exit earnings.",
    )
    add_inp(
        "exit_gpu_replacement_cost_m",
        "Incremental GPU Replacement Cost at Exit",
        "$M",
        FMT_CURR_M,
        "Compute going concern only. Enter commitments excluded from the forecast and multiple.",
    )
    add_inp(
        "exit_closure_cost_m",
        "Other Closure Cost at Exit",
        "$M",
        FMT_CURR_M,
        "Enter separately identified Q40 obligations. Exclude ARO and lease charges already modeled.",
    )

    sec("11. Property Loan Sizing")
    add_inp(
        "propco_underwriting_basis",
        "Property Loan Cash-Flow Basis",
        "Code 1-2",
        FMT_INT,
        "1=Integrated operating cash flow. 2=Standalone property NOI; excludes GPU debt claims.",
    )
    add_inp(
        "propco_underwriting_rent_kw_mo",
        "Standalone Base Rent for Loan Sizing",
        "$/kW-mo",
        FMT_CURR_M,
        "Use lender-supported annualized rent for the property at stabilization. Zero implies no rental NOI.",
    )
    add_inp(
        "propco_underwriting_owner_cost_m_mw_yr",
        "Annual Standalone Owner Operating Cost",
        "$M/MW-yr",
        FMT_CURR_M,
        "Annual property costs paid by the owner after tenant reimbursements, per critical IT MW.",
    )
    add_inp(
        "propco_underwriting_reserve_m_mw_yr",
        "Annual Standalone Cash Tax and CapEx Reserve",
        "$M/MW-yr",
        FMT_CURR_M,
        "Annual cash taxes and recurring capital reserves per critical IT MW, for the DSCR sizing test.",
    )

    sec("12. IT Tax Depreciation Eligibility")
    add_inp(
        "original_gpu_bonus_eligible_share",
        "Original Equipment Eligible for Bonus",
        "%",
        FMT_PCT,
        "Eligible share of original equipment placed in service. Verify the acquisition and service dates.",
    )
    add_inp(
        "refresh_bonus_depr_pct",
        "Replacement Equipment Tax Bonus Rate",
        "%",
        FMT_PCT,
        "Separate rate for eligible replacements. Verify the law and elections for the placed-in-service date.",
    )
    add_inp(
        "refresh_gpu_bonus_eligible_share",
        "Replacement Equipment Eligible for Bonus",
        "%",
        FMT_PCT,
        "Eligible share of replacement equipment placed in service. The rest uses the planning life.",
    )

    if DEAL_KEYS != ref["fields"].keys():
        raise ValueError(f"Missing deal fields {sorted(DEAL_KEYS - ref['fields'].keys())}")

    # Catalog rates matter only for rental deals without a committed override.
    def catalog_rate_ok(key: str) -> str:
        """Test the source before applying a scenario or converting a blank to zero."""
        rate = f"INDEX({q_sp}!W{cs}:W{ce},C{a_map[key + '_row']})"
        return f"AND(ISNUMBER({rate}),{rate}>0)"

    ws["K163"] = (
        f"=IFERROR(IF(AND(C{a_map['operating_mode_row']}<=2,C{a_map['commit_rate_override_hr_row']}=0),"
        f"AND({catalog_rate_ok('primary_chip_id')},IF(C{a_map['enable_yr6_refresh_row']}=1,"
        f"{catalog_rate_ok('refresh_chip_id')},TRUE)),TRUE),FALSE)"
    )
    ws["K162"] = f"=AND(K163,SUM(L8:L{r - 1})=0,C{a_map['total_campus_mw_row']}>0)"
    ws["K164"] = f"=SUM(K155:K{154 + len(scen_rows)})"
    if reg is not None:
        reg.register_cell("review", "deal_valid", ws.title, "K", 162)
        reg.register_cell("review", "stress_errors", ws.title, "K", 164)
    source_fill = conditional_status_fill(FILL_ACTIVE_DEAL)
    for ranges, valid, selector in (
        (" ".join(deal_edit_ranges), deal_valid, "$K$6"),
        (f"E{scenario_header_row}:H{last_scenario_row}", scenario_valid, "$K$7"),
    ):
        formula = f"IF({valid},COLUMN()-COLUMN($D$6)={selector},FALSE)"
        ws.conditional_formatting.add(ranges, FormulaRule(formula=[formula], fill=source_fill))

    ov_r = a_map["commit_rate_override_hr_row"]
    g1_r = a_map["primary_chip_id_row"]
    g2_r = a_map["refresh_chip_id_row"]
    write_cell(
        ws,
        a_map["eff_g1_commit_rate_hr_row"],
        3,
        f"=IF(C{ov_r}>0,C{ov_r},IFERROR(INDEX({q_sp}!W{cs}:W{ce},IF(C{g1_r}>=1,C{g1_r},99))*1,0))*{price_local}",
        num_fmt=effective_rate_format,
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_GRID,
    )
    write_cell(
        ws,
        a_map["eff_g2_commit_rate_hr_row"],
        3,
        f"=IF(C{ov_r}>0,C{ov_r},IFERROR(INDEX({q_sp}!W{cs}:W{ce},IF(C{g2_r}>=1,C{g2_r},99))*1,0))*{price_local}",
        num_fmt=effective_rate_format,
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
