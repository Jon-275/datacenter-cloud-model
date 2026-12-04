"""Unit and adversarial tests for OOXML post-save layout, outlines, print setup, and determinism."""

from __future__ import annotations

import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from contracts import (  # noqa: E402
    DEAL_PRESETS,
    TAB_COLORS,
    TAB_ORDER,
    ValidationRule,
    WorkbookRegistry,
    qsheet,
)
from excel_eval import evaluate_and_inject_cached_values  # noqa: E402
import input_validation  # noqa: E402
from model_data import CHIP_CATALOG as CHIPS, COOLING_TIERS, DEFAULT_INPUTS, run_model  # noqa: E402
from workbook_layout import (  # noqa: E402
    CT_SHEETPR_ORDER,
    CT_SHEETVIEW_ORDER,
    CT_WORKBOOK_ORDER,
    CT_WORKSHEET_ORDER,
    EXT_PROPS_NS,
    MAIN_NS,
    REL_NS,
    SAFE_XML_PARSER,
    SUMMARY_ODD_FOOTER,
    VT_NS,
    apply_post_save_layout,
)
from xl_styles import (  # noqa: E402
    FMT_CURR_2,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    fy_col,
    q_col,
    setup_timeseries_headers,
    style_banner,
    write_cell,
)


def sheet_xml_map(zin: ZipFile) -> tuple[ET._Element, dict[str, ET._Element], list[str]]:
    wb_root = ET.fromstring(zin.read("xl/workbook.xml"), SAFE_XML_PARSER)
    rels_root = ET.fromstring(zin.read("xl/_rels/workbook.xml.rels"), SAFE_XML_PARSER)
    rel_targets = {r.get("Id"): r.get("Target", "") for r in rels_root}
    ordered_names: list[str] = []
    by_name: dict[str, ET._Element] = {}
    for s_el in wb_root.find(MAIN_NS + "sheets"):
        name = s_el.get("name", "")
        rid = s_el.get(REL_NS + "id")
        tgt = rel_targets[rid]
        part = tgt.lstrip("/") if tgt.startswith("/") else f"xl/{tgt}"
        ordered_names.append(name)
        by_name[name] = ET.fromstring(zin.read(part), SAFE_XML_PARSER)
    return wb_root, by_name, ordered_names


def integrated_release_workbook() -> Path | None:
    """Return tracked workbook path once migrated to the 15-tab Start Here architecture."""
    candidate = ROOT / "workbook" / "datacenter-neocloud-model.xlsx"
    if not candidate.is_file():
        return None
    try:
        with ZipFile(candidate, "r") as zin:
            wb_root = ET.fromstring(zin.read("xl/workbook.xml"), SAFE_XML_PARSER)
            names = [s.get("name", "") for s in wb_root.find(MAIN_NS + "sheets")]
            if names == TAB_ORDER:
                return candidate
    except Exception:
        return None
    return None


def build_synthetic_15tab_workbook(
    output_path: Path,
    *,
    apply_layout: bool = True,
    inject_cache: bool = True,
) -> tuple[dict[str, Any], dict[tuple[str, str], Any]]:
    """Build a realistic, formula-driven 15-tab synthetic benchmark .xlsx for fast guardrail & PDF tests."""
    sim = run_model()
    wb = Workbook()
    wb.remove(wb.active)

    reg = WorkbookRegistry()
    ref: dict[str, Any] = {
        "reg": reg,
        "assump": {"deal_header_row": 6},
        "summary": {"print_area": "Summary!$B$2:$I$148", "page_breaks": (36, 72, 108)},
    }

    # Deliberately create sheets in scrambled order so apply_post_save_layout proves tab reordering & localSheetId sync
    creation_order = [
        "Checks",
        "Inputs",
        "Chip & Cooling Specs",
        "Pre-NTP & Queue Security",
        "Capacity & Power",
        "CapEx & D&A",
        "Unit Economics",
        "Revenue & RPO",
        "OpEx & Leases",
        "Debt & Preferred",
        "Three Statements",
        "Valuation & Returns",
        "Corporate Roll-Up",
        "Summary",
        "Sensitivities",
        "Appendix",
        "Start Here",
    ]
    for name in creation_order:
        wb.create_sheet(name)

    # --- 1. Start Here (static orientation only, zero formulas) ---
    ws_sh = wb["Start Here"]
    ws_sh.cell(2, 2, "Synthetic 100 MW Data Center & Neocloud Financial Model")
    ws_sh.merge_cells("B2:I2")
    ws_sh.cell(4, 2, "Decision-first 15-tab architecture covering physical power, cooling, and 3-statement returns.")
    ws_sh.merge_cells("B4:I4")
    ws_sh.cell(7, 2, "Step 1: Choose a Reference Deal and Stress Overlay on Inputs")
    ws_sh.merge_cells("B7:I7")
    ws_sh.cell(9, 2, "Step 2: Review the 4-Page Investment Committee Report on Summary")
    ws_sh.merge_cells("B9:I9")
    ws_sh.cell(11, 2, "Step 3: Inspect Supporting Quarterly Schedules via Appendix")
    ws_sh.merge_cells("B11:I11")
    ref["start_here"] = {
        "links": {
            "B7": "'Inputs'!C4",
            "B9": "'Summary'!B3",
            "B11": "'Appendix'!B3",
        }
    }

    # --- 2. Inputs (5 Reference Deals x 4 Global Stress Overlays + collapsible groups + merged entry) ---
    ws_in = wb["Inputs"]
    style_banner(ws_in, "Inputs — Reference Deal Presets & Global Assumptions", "Blue cells are editable inputs", 10)
    rule_deal = ValidationRule("whole", "between", "1", "5", "Enter a whole deal number from 1 to 5.")
    rule_scen = ValidationRule("whole", "between", "1", "4", "Enter a whole stress scenario from 1 to 4.")
    reg.register_cell("inputs", "active_deal_id", "Inputs", "C", 4, editable=True, rule=rule_deal)
    reg.register_cell("inputs", "scenario_id", "Inputs", "C", 5, editable=True, rule=rule_scen)

    write_cell(ws_in, 4, 1, "Active Reference Deal (1-5)", bold=True)
    write_cell(ws_in, 4, 2, "Deal 1-5")
    write_cell(ws_in, 4, 3, 1, num_fmt=FMT_INT, is_input=True, bold=True)
    ws_in.merge_cells("E4:I4")
    write_cell(ws_in, 4, 5, '="Active Deal: "&INDEX(E6:I6,1,$C$4)', bold=True)

    write_cell(ws_in, 5, 1, "Global Stress Overlay (1-4)", bold=True)
    write_cell(ws_in, 5, 2, "Scen 1-4")
    write_cell(ws_in, 5, 3, 1, num_fmt=FMT_INT, is_input=True, bold=True)
    ws_in.merge_cells("E5:I5")
    write_cell(
        ws_in,
        5,
        5,
        '="Active Stress: "&CHOOSE($C$5,"1: Base Case","2: Upside Case","3: Downside Case","4: 6-Mo Delay")',
        bold=True,
    )

    in_headers = [
        "Parameter / Assumption",
        "Units",
        "Active Value",
        "Comparison",
        *[d.short_label for d in DEAL_PRESETS],
        "Benchmark & Mode Scope",
    ]
    for ci, htxt in enumerate(in_headers, start=1):
        write_cell(ws_in, 6, ci, htxt, bold=True)

    reg.register_section("Inputs", "1. Architecture & Capacity", 7)
    ws_in.cell(7, 1, "1. Architecture & Capacity")
    input_specs = [
        (
            "operating_mode",
            "Operating Mode (1-4)",
            "Mode",
            FMT_INT,
            ValidationRule("list", None, "1,2,3,4", None, "Select operating mode 1, 2, 3, or 4."),
        ),
        (
            "primary_chip_id",
            "Primary Accelerator SKU (1-9)",
            "SKU",
            FMT_INT,
            ValidationRule("whole", "between", "1", "9", "Select a primary chip SKU from 1 to 9."),
        ),
        (
            "cooling_tier_id",
            "Cooling Architecture Tier (1-4)",
            "Tier",
            FMT_INT,
            ValidationRule("whole", "between", "1", "4", "Select a cooling tier from 1 to 4."),
        ),
        (
            "gpu_useful_life_yrs",
            "GPU Useful Life (4-6 Yrs)",
            "Years",
            FMT_INT,
            ValidationRule("list", None, '"4,5,6"', None, "Choose 4, 5, or 6 years for GPU life."),
        ),
        (
            "phase1_mw",
            "Phase 1 Critical IT Capacity",
            "MW",
            FMT_DEC_1,
            ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or positive Critical IT MW."),
        ),
        (
            "phase2_mw",
            "Phase 2 Critical IT Capacity",
            "MW",
            FMT_DEC_1,
            ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or positive Critical IT MW."),
        ),
        (
            "phase3_mw",
            "Phase 3 Critical IT Capacity",
            "MW",
            FMT_DEC_1,
            ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or positive Critical IT MW."),
        ),
    ]
    r_in = 8
    in_row_map: dict[str, int] = {}
    for key, lbl, unit, fmt, v_rule in input_specs:
        in_row_map[key] = r_in
        write_cell(ws_in, r_in, 1, lbl)
        write_cell(ws_in, r_in, 2, unit)
        write_cell(ws_in, r_in, 3, f"=INDEX(E{r_in}:I{r_in},1,$C$4)", num_fmt=fmt, bold=True)
        write_cell(ws_in, r_in, 4, f'=IF(MIN(E{r_in}:I{r_in})=MAX(E{r_in}:I{r_in}),"SHARED","VARIES")')
        for d_idx, preset in enumerate(DEAL_PRESETS):
            val = preset.overrides.get(key, DEFAULT_INPUTS[key])
            write_cell(ws_in, r_in, 5 + d_idx, val, num_fmt=fmt, is_input=True)
        write_cell(ws_in, r_in, 10, "Synthetic 100 MW preset")
        reg.add_editable_range("Inputs", f"E{r_in}:I{r_in}", v_rule)
        r_in += 1
    reg.register_row_group("Inputs", 8, r_in - 1)

    reg.register_section("Inputs", "2. Commercial & Financing", r_in)
    ws_in.cell(r_in, 1, "2. Commercial & Financing")
    r_in += 1
    fin_specs = [
        (
            "committed_share",
            "Committed RPO Capacity Share",
            "%",
            FMT_PCT,
            ValidationRule("decimal", "between", "0", "1", "Enter a share between 0% and 100%."),
        ),
        (
            "grid_power_mwh",
            "Utility Power Tariff",
            "$/MWh",
            FMT_CURR_2,
            ValidationRule("decimal", "greaterThan", "0", None, "Enter a positive electricity tariff in $/MWh."),
        ),
        (
            "base_sofr",
            "Base SOFR Benchmark Rate",
            "%",
            FMT_PCT_2,
            ValidationRule("decimal", "between", "0", "0.25", "Enter SOFR between 0% and 25%."),
        ),
        (
            "propco_max_ltc",
            "PropCo Senior Loan Max LTC",
            "%",
            FMT_PCT,
            ValidationRule("decimal", "between", "0", "0.90", "Enter LTC between 0% and 90%."),
        ),
        (
            "propco_min_dscr_cov",
            "Lender Minimum DSCR Covenant & Sizing Target",
            "x",
            FMT_MULT,
            ValidationRule("decimal", "greaterThan", "0", None, "Enter a positive DSCR floor."),
        ),
        (
            "ddtl_advance_rate",
            "GPU DDTL Advance Rate",
            "%",
            FMT_PCT,
            ValidationRule("decimal", "between", "0", "0.90", "Enter DDTL advance rate between 0% and 90%."),
        ),
        (
            "wacc",
            "Project Hurdle Rate (WACC)",
            "%",
            FMT_PCT_2,
            ValidationRule("decimal", "between", "0.01", "0.35", "Enter WACC between 1% and 35%."),
        ),
        (
            "cost_of_equity",
            "Sponsor Cost of Equity (Ke)",
            "%",
            FMT_PCT_2,
            ValidationRule("decimal", "between", "0.01", "0.45", "Enter Cost of Equity between 1% and 45%."),
        ),
    ]
    g2_start = r_in
    for key, lbl, unit, fmt, v_rule in fin_specs:
        in_row_map[key] = r_in
        write_cell(ws_in, r_in, 1, lbl)
        write_cell(ws_in, r_in, 2, unit)
        write_cell(ws_in, r_in, 3, f"=INDEX(E{r_in}:I{r_in},1,$C$4)", num_fmt=fmt, bold=True)
        write_cell(ws_in, r_in, 4, f'=IF(MIN(E{r_in}:I{r_in})=MAX(E{r_in}:I{r_in}),"SHARED","VARIES")')
        for d_idx, preset in enumerate(DEAL_PRESETS):
            val = preset.overrides.get(key, DEFAULT_INPUTS[key])
            write_cell(ws_in, r_in, 5 + d_idx, val, num_fmt=fmt, is_input=True)
        write_cell(ws_in, r_in, 10, "Capital markets benchmark")
        reg.add_editable_range("Inputs", f"E{r_in}:I{r_in}", v_rule)
        r_in += 1
    reg.register_row_group("Inputs", g2_start, r_in - 1)

    # Merged editable write-in note box on Inputs (proving merged-cell unlock expansion!)
    r_note = r_in + 1
    write_cell(ws_in, r_note, 1, "Synthetic Scenario Label")
    ws_in.merge_cells(start_row=r_note, start_column=5, end_row=r_note, end_column=7)
    write_cell(ws_in, r_note, 5, "Synthetic 100 MW Reference Case", is_input=True)
    reg.add_editable_range("Inputs", f"E{r_note}")

    # --- 3. Chip & Cooling Specs ---
    ws_sp = wb["Chip & Cooling Specs"]
    style_banner(ws_sp, "Chip & Cooling Reference Library", "9 Accelerator SKUs & 4 Cooling Tiers", 10)
    reg.register_section("Chip & Cooling Specs", "1. Accelerator Catalog", 4)
    ws_sp.cell(4, 1, "1. Accelerator Catalog")
    for ci, h in enumerate(("SKU", "Code", "Platform", "Chips/Rack", "Rack kW", "Commit $/hr"), start=1):
        write_cell(ws_sp, 5, ci, h, bold=True)
    for idx, ch in enumerate(CHIPS, start=6):
        write_cell(ws_sp, idx, 1, ch.sku_id, FMT_INT)
        write_cell(ws_sp, idx, 2, ch.code)
        write_cell(ws_sp, idx, 3, ch.name)
        write_cell(ws_sp, idx, 4, ch.chips_per_rack, FMT_INT)
        write_cell(ws_sp, idx, 5, ch.rack_it_kw, FMT_DEC_1, is_input=True)
        write_cell(ws_sp, idx, 6, ch.committed_rate_hr, FMT_CURR_2, is_input=True)
        reg.add_editable_range(
            "Chip & Cooling Specs",
            f"E{idx}:F{idx}",
            ValidationRule("decimal", "greaterThan", "0", None, "Enter a positive hardware catalog parameter."),
        )
    reg.register_section("Chip & Cooling Specs", "2. Cooling Tiers", 16)
    ws_sp.cell(16, 1, "2. Cooling Tiers")
    for idx, ct in enumerate(COOLING_TIERS, start=17):
        write_cell(ws_sp, idx, 1, ct.tier_id, FMT_INT)
        write_cell(ws_sp, idx, 2, ct.code)
        write_cell(ws_sp, idx, 3, ct.name)
        write_cell(ws_sp, idx, 4, ct.base_pue, FMT_DEC_2)

    # --- 4. Unit Economics ---
    ws_ue = wb["Unit Economics"]
    style_banner(ws_ue, "Unit Economics & Token TCO", "Normalized to 100 MW Provisioned Utility Power", 16)
    reg.register_section("Unit Economics", "1. 9-SKU Cost Matrix", 4)
    ws_ue.cell(4, 1, "1. 9-SKU Cost Matrix")
    ue_hdrs = [
        "SKU",
        "Architecture",
        "Cool Tier",
        "Eff PUE",
        "Crit IT MW",
        "Racks",
        "SqFt",
        "Billable Chips",
        "CapEx ($M)",
        "HW D&A ($/hr)",
        "Fac+Pwr+Ops ($/hr)",
        "Debt Int ($/hr)",
        "All-In TCO ($/hr)",
        "Commit Rate ($/hr)",
        "M Tok/s",
        "TCO ($/1M Tok)",
    ]
    for ci, h in enumerate(ue_hdrs, start=1):
        write_cell(ws_ue, 5, ci, h, bold=True)
    for i, ch in enumerate(CHIPS):
        rr = 6 + i
        hw_hr = round((ch.hw_bom_m_rack + ch.integ_bom_m_rack) * 1e6 / (5 * 8760 * ch.chips_per_rack * 0.9), 2)
        fp_hr = round((ch.rack_it_kw / ch.chips_per_rack) * 0.85 * 1.18 * 65.0 / 1000.0 + 0.35, 2)
        in_hr = round(hw_hr * 0.18, 2)
        write_cell(ws_ue, rr, 1, ch.sku_id, FMT_INT)
        write_cell(ws_ue, rr, 2, ch.name)
        write_cell(ws_ue, rr, 3, ch.min_cooling_tier, FMT_INT)
        write_cell(ws_ue, rr, 4, 1.14 if ch.min_cooling_tier >= 3 else 1.38, FMT_DEC_2)
        write_cell(ws_ue, rr, 5, "=100/D" + str(rr), FMT_DEC_1)
        write_cell(ws_ue, rr, 6, 638, FMT_INT)
        write_cell(ws_ue, rr, 7, 26000, FMT_INT)
        write_cell(ws_ue, rr, 8, 44500, FMT_INT)
        write_cell(ws_ue, rr, 9, 3950.0, FMT_CURR_M)
        write_cell(ws_ue, rr, 10, hw_hr, FMT_CURR_2)
        write_cell(ws_ue, rr, 11, fp_hr, FMT_CURR_2)
        write_cell(ws_ue, rr, 12, in_hr, FMT_CURR_2)
        write_cell(ws_ue, rr, 13, f"=SUM(J{rr}:L{rr})", FMT_CURR_2, bold=True)
        write_cell(ws_ue, rr, 14, ch.committed_rate_hr, FMT_CURR_2)
        write_cell(ws_ue, rr, 15, round(ch.tps_reasoning * 20 / 1e6, 2), FMT_DEC_2)
        write_cell(ws_ue, rr, 16, f"=ROUND(M{rr}/MAX(0.1,O{rr}),2)", FMT_CURR_2, bold=True)

    # --- 5. Sensitivities ---
    ws_sens = wb["Sensitivities"]
    style_banner(ws_sens, "Dynamic Multi-Variable Sensitivities", "Formula-driven scenario tables", 8)
    reg.register_section("Sensitivities", "1. Rate vs Utilization", 4)
    ws_sens.cell(4, 1, "1. Rate vs Utilization")
    for idx_u, util_v in enumerate((0.75, 0.85, 0.95), start=3):
        write_cell(ws_sens, 5, idx_u, util_v, FMT_PCT, bold=True)
    for idx_r, rate_v in enumerate((4.50, 5.45, 6.50), start=6):
        write_cell(ws_sens, idx_r, 1, rate_v, FMT_CURR_2, bold=True)
        for idx_u in range(3, 6):
            ul = get_column_letter(idx_u)
            write_cell(ws_sens, idx_r, idx_u, f"=($A{idx_r}-'Unit Economics'!$M$9/{ul}$5)/$A{idx_r}", FMT_PCT)

    # --- 5B. Corporate Roll-Up ---
    ws_crp = wb["Corporate Roll-Up"]
    style_banner(ws_crp, "Corporate Roll-Up — Multi-Campus Portfolio", "Modular 1..N campus roll-up", 14)
    reg.register_section("Corporate Roll-Up", "1. Portfolio Slots", 4)
    ws_crp.cell(4, 1, "1. Portfolio Slots")
    write_cell(ws_crp, 6, 1, "1: Primary Active Campus", bold=True)
    write_cell(ws_crp, 6, 2, 1, FMT_INT, is_input=True)
    write_cell(ws_crp, 6, 5, 100.0, FMT_DEC_1, is_input=True)
    reg.add_editable_range("Corporate Roll-Up", "B6", ValidationRule("whole", "between", "0", "1", "Enter 0 or 1."))
    reg.add_editable_range("Corporate Roll-Up", "E6", ValidationRule("decimal", "between", "0", "10000", "Enter MW."))

    # --- 6. Appendix ---
    app_idx = TAB_ORDER.index("Appendix")
    ws_app = wb["Appendix"]
    ws_app.cell(2, 2, "Appendix — Supporting Quarterly & Annual Schedules")
    ws_app.merge_cells("B2:I2")
    app_links: dict[str, str] = {}
    for idx_s, sh_name in enumerate(TAB_ORDER[app_idx + 1 :], start=5):
        ws_app.cell(idx_s, 2, f"Open {sh_name}")
        ws_app.cell(idx_s, 5, f"40-quarter schedule for {sh_name}")
        app_links[f"B{idx_s}"] = f"{qsheet(sh_name)}!A1"
    ref["appendix"] = {"links": app_links}

    # --- 7. Post-Appendix Schedules (Tabs 9..16) ---
    def _populate_ts(ws_name: str, series_specs: list[tuple[str, str, Any, str, str]]) -> None:
        ws = wb[ws_name]
        setup_timeseries_headers(ws, f"{ws_name} — 40-Quarter Schedule", "Annual roll-ups in E:N, Quarterly in O:BB")
        reg.register_ts_sheet(ws_name, 5)
        for offset, (lbl, unit, vec, fmt, agg) in enumerate(series_specs, start=6):
            write_cell(ws, offset, 1, lbl, bold=offset == 6)
            write_cell(ws, offset, 2, unit)
            write_cell(ws, offset, 3, "Synthetic 100 MW baseline")
            for q1 in range(1, 41):
                write_cell(ws, offset, 14 + q1, float(vec[q1 - 1]), num_fmt=fmt)
            for y1 in range(1, 11):
                qrng = f"{q_col((y1 - 1) * 4 + 1)}{offset}:{q_col(y1 * 4)}{offset}"
                qend = f"{q_col(y1 * 4)}{offset}"
                f_fy = f"=SUM({qrng})" if agg == "sum" else (f"={qend}" if agg == "end" else f"=AVERAGE({qrng})")
                write_cell(ws, offset, 4 + y1, f_fy, num_fmt=fmt)
            fy_rng = f"E{offset}:N{offset}"
            f_tot = f"=SUM({fy_rng})" if agg == "sum" else (f"=N{offset}" if agg == "end" else f"=AVERAGE({fy_rng})")
            write_cell(ws, offset, 4, f_tot, num_fmt=fmt, bold=True)

    _populate_ts(
        "Pre-NTP & Queue Security",
        [
            ("Ending Cash Utility & Queue Escrow", "$M", sim["restr_cash_end"], FMT_CURR_M, "end"),
            ("Ending HV Transformer Slot Deposits", "$M", sim["mpt_dep_end"], FMT_CURR_M, "end"),
        ],
    )

    _populate_ts(
        "Capacity & Power",
        [
            ("Energized Critical IT Capacity", "MW", sim["active_it_mw"], FMT_DEC_1, "end"),
            ("Provisioned Utility Power", "MW", sim["utility_mw"], FMT_DEC_1, "end"),
        ],
    )
    _populate_ts(
        "CapEx & D&A",
        [
            ("Total Cash Facility CapEx", "$M", sim["tot_fac_cash_capex"], FMT_CURR_M, "sum"),
            ("Total IT Hardware Additions", "$M", sim["tot_it_gaap_add"], FMT_CURR_M, "sum"),
        ],
    )
    _populate_ts(
        "Revenue & RPO",
        [
            ("Total Consolidated GAAP Revenue", "$M", sim["total_rev_m"], FMT_CURR_M, "sum"),
            ("Ending Unsatisfied RPO Backlog", "$M", sim["rpo_end"], FMT_CURR_M, "end"),
        ],
    )
    _populate_ts(
        "OpEx & Leases",
        [
            ("Total Direct Cash Cost of Revenue", "$M", sim["direct_cash_cogs"], FMT_CURR_M, "sum"),
            ("Ending Operating Lease ROU Asset", "$M", sim["rou_end"], FMT_CURR_M, "end"),
        ],
    )
    _populate_ts(
        "Debt & Preferred",
        [
            ("Ending PropCo Facility Debt", "$M", sim["propco_debt_end"], FMT_CURR_M, "end"),
            ("Ending GPU DDTL SPV Debt", "$M", sim["ddtl_end"], FMT_CURR_M, "end"),
            ("Ending Accreted Preferred Equity Balance", "$M", sim["pref_end"], FMT_CURR_M, "end"),
            ("Consolidated Debt Service Coverage Ratio (DSCR)", "x", sim["dscr"], FMT_MULT, "avg"),
            ("Annualized Debt Yield", "%", sim["debt_yield"], FMT_PCT, "end"),
        ],
    )
    _populate_ts(
        "Three Statements",
        [
            ("Total Revenue", "$M", sim["total_rev_m"], FMT_CURR_M, "sum"),
            ("GAAP Gross Profit", "$M", sim["gaap_gross_profit"], FMT_CURR_M, "sum"),
            ("True Burdened Compute Gross Profit", "$M", sim["burdened_compute_gp"], FMT_CURR_M, "sum"),
            ("Adjusted EBITDA", "$M", sim["adj_ebitda"], FMT_CURR_M, "sum"),
            ("Consolidated GAAP Net Income", "$M", sim["net_income"], FMT_CURR_M, "sum"),
            ("Cash Flow from Operating Activities", "$M", sim["cfo"], FMT_CURR_M, "sum"),
            ("Balance Sheet Check", "$M", sim["bs_diff"], FMT_DEC_2, "end"),
        ],
    )
    _populate_ts(
        "Valuation & Returns",
        [
            ("Total Unlevered Project Cash Flow", "$M", sim["unlev_cf_vec"], FMT_CURR_M, "sum"),
            ("Total Levered Sponsor Common Cash Flow", "$M", sim["lev_cf_vec"], FMT_CURR_M, "sum"),
        ],
    )
    ws_val = wb["Valuation & Returns"]
    write_cell(ws_val, 10, 1, "Unlevered Project IRR", bold=True)
    write_cell(ws_val, 10, 4, float(sim["unlev_irr"]), num_fmt=FMT_PCT, bold=True)
    write_cell(ws_val, 11, 1, "Levered Sponsor Equity IRR", bold=True)
    write_cell(ws_val, 11, 4, float(sim["lev_irr"]), num_fmt=FMT_PCT, bold=True)
    write_cell(ws_val, 12, 1, "Stabilized Year-3 Yield on Cost", bold=True)
    write_cell(ws_val, 12, 4, float(sim["yield_on_cost"]), num_fmt=FMT_PCT_2, bold=True)

    # --- 8. Checks (Tab 15) ---
    ws_chk = wb["Checks"]
    style_banner(
        ws_chk,
        "Checks — Master Model Integrity & Input Guardrails",
        "Zero tolerance for variance or out-of-range pasted inputs",
        6,
    )
    write_cell(ws_chk, 5, 1, "Check #", bold=True)
    write_cell(ws_chk, 5, 2, "Control", bold=True)
    write_cell(ws_chk, 5, 3, "Variance / Count", bold=True)
    write_cell(ws_chk, 5, 4, "Status", bold=True)

    write_cell(ws_chk, 6, 1, "CHK-01")
    write_cell(ws_chk, 6, 2, "Balance Sheet Identity")
    write_cell(
        ws_chk, 6, 3, "=MAX(MAX('Three Statements'!O12:BB12),-MIN('Three Statements'!O12:BB12))", num_fmt=FMT_DEC_2
    )
    write_cell(ws_chk, 6, 4, '=IF(C6<0.01,"PASS","FAIL")', bold=True)

    guard_formula = input_validation.build_checks_guard_formula(reg, "Inputs")
    write_cell(ws_chk, 7, 1, "CHK-11")
    write_cell(ws_chk, 7, 2, "Inputs DataValidation Copy-Paste Bounds Guard")
    write_cell(ws_chk, 7, 3, guard_formula, num_fmt=FMT_INT)
    write_cell(ws_chk, 7, 4, '=IF(C7=0,"PASS","FAIL")', bold=True)

    write_cell(ws_chk, 9, 1, "MASTER", bold=True)
    write_cell(ws_chk, 9, 2, "Overall Workbook Financial Integrity Status", bold=True)
    write_cell(ws_chk, 9, 3, '=COUNTIF(D6:D7,"FAIL")', num_fmt=FMT_INT, bold=True)
    write_cell(ws_chk, 9, 4, '=IF(C9=0,"PASS","AUDIT FAIL")', bold=True)

    # --- 9. Summary (4-page Letter IC package in Cols B:I, rows 2..148, breaks 36, 72, 108) ---
    ws_sum = wb["Summary"]
    ws_sum.column_dimensions["A"].width = 3
    for col_l, wd in (("B", 24), ("C", 16), ("D", 13), ("E", 13), ("F", 13), ("G", 13), ("H", 13), ("I", 13)):
        ws_sum.column_dimensions[col_l].width = wd

    def _sum_hdr(kicker_r: int, kicker_t: str, title_r: int, title_t: str) -> None:
        ws_sum.merge_cells(f"B{kicker_r}:I{kicker_r}")
        write_cell(ws_sum, kicker_r, 2, kicker_t, bold=True)
        ws_sum.merge_cells(f"B{title_r}:I{title_r}")
        write_cell(ws_sum, title_r, 2, title_t, bold=True)

    # Page 1 (rows 2..36): Verdict, Returns & Annual Financial Summary
    _sum_hdr(2, "1 / EXECUTIVE VERDICT & RETURNS", 3, "100 MW Data Center & Neocloud IC Summary")
    ws_sum.merge_cells("B5:I5")
    write_cell(ws_sum, 5, 2, "='Inputs'!E4&\"  •  \"&'Inputs'!E5")
    ws_sum.merge_cells("B7:F7")
    write_cell(ws_sum, 7, 2, "Master Reconciliation Verdict", bold=True)
    ws_sum.merge_cells("G7:I7")
    write_cell(ws_sum, 7, 7, "='Checks'!D9", bold=True)

    p1_kpis = [
        (
            "Energized Critical IT Capacity",
            "MW",
            "='Capacity & Power'!N6",
            FMT_DEC_1,
            "Unlevered Project IRR",
            "%",
            "='Valuation & Returns'!D10",
            FMT_PCT,
        ),
        (
            "Provisioned Utility Power",
            "MW",
            "='Capacity & Power'!N7",
            FMT_DEC_1,
            "Levered Sponsor Equity IRR",
            "%",
            "='Valuation & Returns'!D11",
            FMT_PCT,
        ),
        (
            "Year-3 GAAP Gross Margin",
            "%",
            "=IFERROR('Three Statements'!G7/'Three Statements'!G6,0)",
            FMT_PCT,
            "Stabilized Year-3 Yield on Cost",
            "%",
            "='Valuation & Returns'!D12",
            FMT_PCT_2,
        ),
        (
            "Year-3 Burdened Compute GM",
            "%",
            "=IFERROR('Three Statements'!G8/'Three Statements'!G6,0)",
            FMT_PCT,
            "Average Stabilized DSCR",
            "x",
            "=AVERAGE('Debt & Preferred'!G9:J9)",
            FMT_MULT,
        ),
    ]
    for off, (l_lbl, l_u, l_f, l_fmt, r_lbl, r_u, r_f, r_fmt) in enumerate(p1_kpis, start=9):
        ws_sum.merge_cells(f"B{off}:C{off}")
        write_cell(ws_sum, off, 2, l_lbl)
        write_cell(ws_sum, off, 4, l_u)
        write_cell(ws_sum, off, 5, l_f, num_fmt=l_fmt, bold=True)
        ws_sum.merge_cells(f"F{off}:G{off}")
        write_cell(ws_sum, off, 6, r_lbl)
        write_cell(ws_sum, off, 8, r_u)
        write_cell(ws_sum, off, 9, r_f, num_fmt=r_fmt, bold=True)

    ws_sum.merge_cells("B15:I15")
    write_cell(ws_sum, 15, 2, "Selected Multi-Year Financial Trajectory ($M)", bold=True)
    for ci, htxt in zip(range(2, 10), ("Metric", "Units", "10-Yr", "FY27E", "FY29E", "FY31E", "FY33E", "FY36E")):
        write_cell(ws_sum, 16, ci, htxt, bold=True)
    p1_table = [
        ("Total GAAP Revenue", "$M", 6),
        ("GAAP Gross Profit", "$M", 7),
        ("Burdened Compute Gross Profit", "$M", 8),
        ("Adjusted EBITDA", "$M", 9),
        ("Consolidated Net Income", "$M", 10),
        ("Operating Cash Flow", "$M", 11),
    ]
    fy_pick = ("D", fy_col(1), fy_col(3), fy_col(5), fy_col(7), fy_col(10))
    for r_off, (m_lbl, m_u, fin_r) in enumerate(p1_table, start=17):
        write_cell(ws_sum, r_off, 2, m_lbl, bold=m_lbl in ("Total GAAP Revenue", "Adjusted EBITDA"))
        write_cell(ws_sum, r_off, 3, m_u)
        for c_off, src_col in enumerate(fy_pick, start=4):
            write_cell(
                ws_sum, r_off, c_off, f"='Three Statements'!{src_col}{fin_r}", num_fmt=FMT_CURR_M, bold=c_off == 4
            )

    # Page 2 (rows 37..72): Unit Economics & 9-SKU Matrix
    _sum_hdr(37, "2 / UNIT ECONOMICS & WORKLOAD TCO", 38, "Cross-Architecture $/Chip-hr & $/1M Token Benchmark")
    for ci, htxt in zip(
        range(2, 10), ("SKU", "Platform", "Rack kW", "HW D&A", "Fac+Pwr", "Debt Int", "All-In $/hr", "$/1M Tok")
    ):
        write_cell(ws_sum, 40, ci, htxt, bold=True)
    for idx_c in range(len(CHIPS)):
        rr = 41 + idx_c
        ur = 6 + idx_c
        sr = 6 + idx_c
        write_cell(ws_sum, rr, 2, f"='Unit Economics'!A{ur}", num_fmt=FMT_INT)
        write_cell(ws_sum, rr, 3, f"='Chip & Cooling Specs'!B{sr}")
        write_cell(ws_sum, rr, 4, f"='Chip & Cooling Specs'!E{sr}", num_fmt=FMT_DEC_1)
        write_cell(ws_sum, rr, 5, f"='Unit Economics'!J{ur}", num_fmt=FMT_CURR_2)
        write_cell(ws_sum, rr, 6, f"='Unit Economics'!K{ur}", num_fmt=FMT_CURR_2)
        write_cell(ws_sum, rr, 7, f"='Unit Economics'!L{ur}", num_fmt=FMT_CURR_2)
        write_cell(ws_sum, rr, 8, f"='Unit Economics'!M{ur}", num_fmt=FMT_CURR_2, bold=True)
        write_cell(ws_sum, rr, 9, f"='Unit Economics'!P{ur}", num_fmt=FMT_CURR_2, bold=True)

    # Page 3 (rows 73..108): Capital Stack, Debt Balances & Lender Covenants
    _sum_hdr(
        73, "3 / CAPITAL STACK & LENDER COVENANTS", 74, "10-Year Debt Profile, Sources & Uses, and Coverage Ratios"
    )
    for ci, htxt in zip(
        range(2, 10), ("Capital & Covenant Line", "Units", "End / Avg", "FY27E", "FY29E", "FY31E", "FY33E", "FY36E")
    ):
        write_cell(ws_sum, 76, ci, htxt, bold=True)
    p3_table = [
        ("Ending PropCo Senior Debt", "$M", 6, FMT_CURR_M),
        ("Ending GPU DDTL SPV Debt", "$M", 7, FMT_CURR_M),
        ("Ending Preferred Equity", "$M", 8, FMT_CURR_M),
        ("Consolidated DSCR Coverage", "x", 9, FMT_MULT),
        ("Annualized Debt Yield", "%", 10, FMT_PCT),
    ]
    for r_off, (d_lbl, d_u, d_r, d_fmt) in enumerate(p3_table, start=77):
        write_cell(ws_sum, r_off, 2, d_lbl, bold="DSCR" in d_lbl)
        write_cell(ws_sum, r_off, 3, d_u)
        for c_off, src_col in enumerate(fy_pick, start=4):
            write_cell(ws_sum, r_off, c_off, f"='Debt & Preferred'!{src_col}{d_r}", num_fmt=d_fmt)

    # Page 4 (rows 109..148): Input & Financing Decisions Record
    _sum_hdr(109, "4 / INPUT & FINANCING DECISIONS RECORD", 110, "Active Physical, Commercial & Capital Assumptions")
    for ci, htxt in ((2, "Assumption Parameter"), (6, "Units"), (7, "Active Setting"), (8, "Comparison")):
        write_cell(ws_sum, 112, ci, htxt, bold=True)
    ws_sum.merge_cells("B112:E112")
    ws_sum.merge_cells("H112:I112")

    p4_row = 113
    for key, lbl, unit, fmt, _ in input_specs + fin_specs:
        src_r = in_row_map[key]
        ws_sum.merge_cells(f"B{p4_row}:E{p4_row}")
        write_cell(ws_sum, p4_row, 2, lbl)
        write_cell(ws_sum, p4_row, 6, unit)
        write_cell(ws_sum, p4_row, 7, f"='Inputs'!C{src_r}", num_fmt=fmt, bold=True)
        ws_sum.merge_cells(f"H{p4_row}:I{p4_row}")
        write_cell(ws_sum, p4_row, 8, f"='Inputs'!D{src_r}")
        p4_row += 1

    ws_sum.merge_cells("B148:I148")
    write_cell(ws_sum, 148, 2, "End of Synthetic 100 MW Reference Package — All figures reconcile to Inputs.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)

    if apply_layout:
        apply_post_save_layout(output_path, ref)
    values = evaluate_and_inject_cached_values(output_path) if inject_cache else {}
    return ref, values


class WorkbookLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = TemporaryDirectory(prefix="dc-layout-test-")
        cls.xlsx_path = Path(cls._tmpdir.name) / "synthetic-model.xlsx"
        cls.ref, cls.values = build_synthetic_15tab_workbook(cls.xlsx_path)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def _target_workbooks(self) -> list[Path]:
        paths = [self.xlsx_path]
        rel = integrated_release_workbook()
        if rel is not None:
            paths.append(rel)
        return paths

    def test_fifteen_tab_order_selection_gridlines_colors_and_app_titles(self) -> None:
        for path in self._target_workbooks():
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                wb_root, sheets_by_name, ordered_names = sheet_xml_map(zin)
                self.assertEqual(ordered_names, TAB_ORDER)

                wb_view = wb_root.find(f"{MAIN_NS}bookViews/{MAIN_NS}workbookView")
                self.assertIsNotNone(wb_view)
                self.assertEqual(wb_view.get("activeTab"), "0")

                for idx, sh_name in enumerate(ordered_names):
                    sroot = sheets_by_name[sh_name]
                    view = sroot.find(f"{MAIN_NS}sheetViews/{MAIN_NS}sheetView")
                    self.assertIsNotNone(view)
                    if idx == 0:
                        self.assertEqual(sh_name, "Start Here")
                        self.assertEqual(view.get("tabSelected"), "1")
                    else:
                        self.assertIsNone(view.get("tabSelected"), f"{sh_name} must not keep tabSelected")

                    app_idx = TAB_ORDER.index("Appendix")
                    expected_grid = "0" if idx <= app_idx else "1"
                    self.assertEqual(view.get("showGridLines"), expected_grid, sh_name)

                    tc = sroot.find(f"{MAIN_NS}sheetPr/{MAIN_NS}tabColor")
                    self.assertIsNotNone(tc, f"Missing tabColor on {sh_name}")
                    self.assertEqual(tc.get("rgb"), f"FF{TAB_COLORS[sh_name].upper()}")

                app_root = ET.fromstring(zin.read("docProps/app.xml"), SAFE_XML_PARSER)
                app_children = [ET.QName(ch).localname for ch in app_root]
                self.assertEqual(app_children, ["HeadingPairs", "TitlesOfParts"])
                titles = [
                    el.text or "" for el in app_root.findall(f"{EXT_PROPS_NS}TitlesOfParts/{VT_NS}vector/{VT_NS}lpstr")
                ]
                self.assertEqual(titles, TAB_ORDER)

                core_root = ET.fromstring(zin.read("docProps/core.xml"), SAFE_XML_PARSER)
                self.assertEqual(len(core_root), 0)

    def test_strict_ecma376_element_ordering_on_workbook_and_all_worksheets(self) -> None:
        wb_rank = {name: i for i, name in enumerate(CT_WORKBOOK_ORDER)}
        ws_rank = {name: i for i, name in enumerate(CT_WORKSHEET_ORDER)}
        pr_rank = {name: i for i, name in enumerate(CT_SHEETPR_ORDER)}
        vw_rank = {name: i for i, name in enumerate(CT_SHEETVIEW_ORDER)}

        for path in self._target_workbooks():
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                wb_root, sheets_by_name, ordered_names = sheet_xml_map(zin)
                wb_tags = [ET.QName(ch).localname for ch in wb_root]
                self.assertEqual(wb_tags, sorted(wb_tags, key=lambda t: wb_rank[t]))

                for sh_name in ordered_names:
                    sroot = sheets_by_name[sh_name]
                    tags = [ET.QName(ch).localname for ch in sroot]
                    self.assertEqual(tags, sorted(tags, key=lambda t: ws_rank[t]), f"Out-of-order tags on {sh_name}")

                    sheet_pr = sroot.find(MAIN_NS + "sheetPr")
                    if sheet_pr is not None:
                        pr_tags = [ET.QName(ch).localname for ch in sheet_pr]
                        self.assertEqual(pr_tags, sorted(pr_tags, key=lambda t: pr_rank[t]), sh_name)

                    view = sroot.find(f"{MAIN_NS}sheetViews/{MAIN_NS}sheetView")
                    if view is not None:
                        vw_tags = [ET.QName(ch).localname for ch in view]
                        self.assertEqual(vw_tags, sorted(vw_tags, key=lambda t: vw_rank[t]), sh_name)

    def test_navigation_blocks_and_internal_hyperlinks_resolve_cleanly(self) -> None:
        for path in self._target_workbooks():
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                _, sheets_by_name, ordered_names = sheet_xml_map(zin)
                valid_set = set(ordered_names)

                # Inputs and Summary own their links and are tested on the real workbook.
                app_idx = TAB_ORDER.index("Appendix")
                for wt in (
                    "Unit Economics",
                    "Chip & Cooling Specs",
                    "Sensitivities",
                    "Corporate Roll-Up",
                ):
                    sroot = sheets_by_name[wt]
                    nav_cells = [
                        c.get("r", "")
                        for c in sroot.iter(MAIN_NS + "c")
                        if "".join(c.itertext()).strip().lower() == "on this sheet"
                    ]
                    links = {hl.get("ref"): hl.get("location") for hl in sroot.iter(MAIN_NS + "hyperlink")}
                    if path == self.xlsx_path:
                        self.assertTrue(nav_cells, f"Missing fallback navigation on {wt}")
                    else:
                        self.assertFalse(nav_cells, f"Duplicate far-right navigation on {wt}")
                        self.assertIn(
                            "'Summary'!B3", [target for address, target in links.items() if address in {"A3", "B3"}]
                        )

                # Post-Appendix schedules (Tabs 9..17) must have Row 3 back-links to Summary and Appendix
                for sched in TAB_ORDER[app_idx + 1 :]:
                    sroot = sheets_by_name[sched]
                    r3_locs = {
                        hl.get("location")
                        for hl in sroot.iter(MAIN_NS + "hyperlink")
                        if hl.get("ref", "").endswith("3") and len(hl.get("ref", "")) == 2
                    }
                    summary_target = "B1" if sched == "Checks" else "B3"
                    self.assertIn(f"'Summary'!{summary_target}", r3_locs, f"Missing Summary Row-3 back-link on {sched}")
                    self.assertIn("'Appendix'!B3", r3_locs, f"Missing Appendix Row-3 back-link on {sched}")

                # Start Here and Appendix must carry internal jump hyperlinks
                for hub in ("Start Here", "Appendix"):
                    self.assertGreaterEqual(len(list(sheets_by_name[hub].iter(MAIN_NS + "hyperlink"))), 3, hub)

                # Every hyperlink in the workbook must be strictly internal (no r:id) and valid
                for sh_name, sroot in sheets_by_name.items():
                    for hl in sroot.iter(MAIN_NS + "hyperlink"):
                        self.assertIsNone(hl.get(REL_NS + "id"), f"External r:id on {sh_name}!{hl.get('ref')}")
                        loc = hl.get("location", "")
                        self.assertIn("!", loc)
                        sh_part, cell_part = loc.split("!", 1)
                        tgt_sh = sh_part[1:-1].replace("''", "'") if sh_part.startswith("'") else sh_part
                        self.assertIn(tgt_sh, valid_set)
                        c1, r1, c2, r2 = range_boundaries(cell_part)
                        self.assertIsNotNone(c1)
                        self.assertIsNotNone(r1)

    def test_freeze_panes_row_outlines_and_quarterly_column_outlines(self) -> None:
        for path in self._target_workbooks():
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                _, sheets_by_name, _ = sheet_xml_map(zin)

                app_idx = TAB_ORDER.index("Appendix")
                # Working & schedule tabs must have state='frozen' pane
                for frozen_sh in (
                    "Inputs",
                    "Unit Economics",
                    "Chip & Cooling Specs",
                    "Sensitivities",
                    "Corporate Roll-Up",
                    *TAB_ORDER[app_idx + 1 :],
                ):
                    pane = sheets_by_name[frozen_sh].find(f"{MAIN_NS}sheetViews/{MAIN_NS}sheetView/{MAIN_NS}pane")
                    self.assertIsNotNone(pane, f"Missing freeze pane on {frozen_sh}")
                    self.assertEqual(pane.get("state"), "frozen")

                # Inputs row groups on both synthetic and release workbooks
                in_root = sheets_by_name["Inputs"]
                in_out = in_root.find(f"{MAIN_NS}sheetPr/{MAIN_NS}outlinePr")
                self.assertIsNotNone(in_out)
                self.assertEqual(in_out.get("summaryBelow"), "0")
                self.assertEqual(in_out.get("summaryRight"), "0")
                self.assertEqual(in_out.get("showOutlineSymbols"), "1")
                grouped_rows = [
                    int(r.get("r"))
                    for r in in_root.findall(f"{MAIN_NS}sheetData/{MAIN_NS}row")
                    if r.get("outlineLevel") == "1"
                ]
                self.assertTrue(grouped_rows)

                # Capacity pilots quarterly collapse while the other schedules open expanded.
                for sched in TAB_ORDER[app_idx + 1 : -1]:
                    sroot = sheets_by_name[sched]
                    out_pr = sroot.find(f"{MAIN_NS}sheetPr/{MAIN_NS}outlinePr")
                    self.assertIsNotNone(out_pr, f"Missing outlinePr on {sched}")
                    self.assertEqual(out_pr.get("summaryBelow"), "0")
                    self.assertEqual(out_pr.get("summaryRight"), "0")
                    self.assertEqual(out_pr.get("showOutlineSymbols"), "1")

                    annual_first = sched == "Capacity & Power"
                    outlined_cols: set[int] = set()
                    markers: set[int] = set()
                    for col_el in sroot.findall(f"{MAIN_NS}cols/{MAIN_NS}col"):
                        if col_el.get("collapsed") == "1":
                            markers.update(range(int(col_el.get("min")), int(col_el.get("max")) + 1))
                        if col_el.get("outlineLevel") == "1":
                            self.assertEqual(col_el.get("hidden") == "1", annual_first)
                            self.assertNotIn(col_el.get("collapsed"), ("1", "true"))
                            for ci in range(int(col_el.get("min")), int(col_el.get("max")) + 1):
                                outlined_cols.add(ci)
                    self.assertEqual(outlined_cols, set(range(15, 55)), f"Quarterly O:BB outline mismatch on {sched}")
                    self.assertEqual(markers, {14} if annual_first else set())

    def test_capacity_outline_supports_default_widths(self) -> None:
        """Build the pilot marker even when a source workbook lacks explicit column widths."""
        path = self.xlsx_path.with_name("default-width-capacity.xlsx")
        wb = Workbook()
        wb.active.title = "Capacity & Power"
        wb.create_sheet("Summary")
        wb.create_sheet("Appendix")
        wb.save(path)
        wb.close()
        apply_post_save_layout(path, {})
        with ZipFile(path) as zin:
            _, sheets, _ = sheet_xml_map(zin)
            cols = sheets["Capacity & Power"].findall(f"{MAIN_NS}cols/{MAIN_NS}col")
            self.assertTrue(any(col.get("min") == "14" and col.get("collapsed") == "1" for col in cols))
            self.assertTrue(any(col.get("min") == "15" and col.get("hidden") == "1" for col in cols))

    def test_summary_four_page_letter_portrait_print_configuration(self) -> None:
        for path in self._target_workbooks():
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                wb_root, sheets_by_name, ordered_names = sheet_xml_map(zin)
                summary_idx = str(ordered_names.index("Summary"))

                pa_nodes = [
                    dn
                    for dn in wb_root.findall(f"{MAIN_NS}definedNames/{MAIN_NS}definedName")
                    if dn.get("name") == "_xlnm.Print_Area" and dn.get("localSheetId") == summary_idx
                ]
                self.assertEqual(len(pa_nodes), 1)
                self.assertTrue(pa_nodes[0].text.startswith("'Summary'!$B$2:$I$"))

                sroot = sheets_by_name["Summary"]
                ps_pr = sroot.find(f"{MAIN_NS}sheetPr/{MAIN_NS}pageSetUpPr")
                self.assertIsNotNone(ps_pr)
                self.assertEqual(ps_pr.get("fitToPage"), "1")

                po = sroot.find(MAIN_NS + "printOptions")
                self.assertEqual((po.get("horizontalCentered"), po.get("gridLines")), ("1", "0"))

                pm = sroot.find(MAIN_NS + "pageMargins")
                self.assertEqual(
                    (
                        pm.get("left"),
                        pm.get("right"),
                        pm.get("top"),
                        pm.get("bottom"),
                        pm.get("header"),
                        pm.get("footer"),
                    ),
                    ("0.35", "0.35", "0.40", "0.42", "0.22", "0.24"),
                )

                ps = sroot.find(MAIN_NS + "pageSetup")
                self.assertEqual(
                    (ps.get("paperSize"), ps.get("orientation"), ps.get("fitToWidth"), ps.get("fitToHeight")),
                    ("1", "portrait", "1", "0"),
                )

                odd_f = sroot.find(f"{MAIN_NS}headerFooter/{MAIN_NS}oddFooter")
                self.assertIsNotNone(odd_f)
                self.assertEqual(odd_f.text, SUMMARY_ODD_FOOTER)

                rb = sroot.find(MAIN_NS + "rowBreaks")
                self.assertIsNotNone(rb)
                brk_ids = tuple(int(b.get("id")) for b in rb.findall(MAIN_NS + "brk"))
                self.assertEqual(brk_ids, (36, 72, 108))

    def test_bit_for_bit_sha256_determinism_and_transient_part_removal(self) -> None:
        with TemporaryDirectory() as tmpdir:
            p1 = Path(tmpdir) / "build1.xlsx"
            p2 = Path(tmpdir) / "build2.xlsx"
            build_synthetic_15tab_workbook(p1, apply_layout=False, inject_cache=False)
            # Inject transient printerSettings, calcChain, and custom.xml into p1 before layout
            with ZipFile(p1, "a") as zmut:
                zmut.writestr("xl/calcChain.xml", b"<calcChain/>")
                zmut.writestr("xl/printerSettings/printerSettings1.bin", b"\x00\x01\x02")
                zmut.writestr("docProps/custom.xml", b"<Properties/>")
            apply_post_save_layout(p1, self.ref)
            evaluate_and_inject_cached_values(p1)

            build_synthetic_15tab_workbook(p2)

            h1 = hashlib.sha256(p1.read_bytes()).hexdigest()
            h2 = hashlib.sha256(p2.read_bytes()).hexdigest()
            self.assertEqual(h1, h2)
            with ZipFile(p1, "r") as zin:
                names = set(zin.namelist())
                self.assertNotIn("xl/calcChain.xml", names)
                self.assertNotIn("docProps/custom.xml", names)
                self.assertFalse(any(n.startswith("xl/printerSettings/") for n in names))

    def test_adversarial_overlapping_merge_and_covered_value_raise_value_error(self) -> None:
        # Case 1: Overlapping mergeCells (B12:D12 and D12:F12)
        with TemporaryDirectory() as tmpdir:
            bad_overlap = Path(tmpdir) / "overlap.xlsx"
            build_synthetic_15tab_workbook(bad_overlap, apply_layout=False, inject_cache=False)
            with ZipFile(bad_overlap, "r") as zin:
                entries = {i.filename: zin.read(i) for i in zin.infolist()}
                wb_root = ET.fromstring(entries["xl/workbook.xml"], SAFE_XML_PARSER)
                rels = ET.fromstring(entries["xl/_rels/workbook.xml.rels"], SAFE_XML_PARSER)
                rt = {r.get("Id"): r.get("Target", "") for r in rels}
                raw_tgt = next(
                    rt[s.get(REL_NS + "id")] for s in wb_root.find(MAIN_NS + "sheets") if s.get("name") == "Summary"
                )
                sum_part = raw_tgt.lstrip("/") if raw_tgt.startswith("/") else f"xl/{raw_tgt}"
            sroot = ET.fromstring(entries[sum_part], SAFE_XML_PARSER)
            mc = sroot.find(MAIN_NS + "mergeCells")
            ET.SubElement(mc, MAIN_NS + "mergeCell", ref="B25:D25")
            ET.SubElement(mc, MAIN_NS + "mergeCell", ref="D25:F25")
            entries[sum_part] = ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)
            with ZipFile(bad_overlap, "w") as zout:
                for k, v in entries.items():
                    zout.writestr(k, v)
            with self.assertRaisesRegex(ValueError, "Overlapping mergeCell"):
                apply_post_save_layout(bad_overlap, self.ref)

        # Case 2: Merge covering a populated formula/value cell (B16:D16 where C16 is populated)
        with TemporaryDirectory() as tmpdir:
            bad_cover = Path(tmpdir) / "cover.xlsx"
            build_synthetic_15tab_workbook(bad_cover, apply_layout=False, inject_cache=False)
            with ZipFile(bad_cover, "r") as zin:
                entries = {i.filename: zin.read(i) for i in zin.infolist()}
            sroot = ET.fromstring(entries[sum_part], SAFE_XML_PARSER)
            mc = sroot.find(MAIN_NS + "mergeCells")
            ET.SubElement(mc, MAIN_NS + "mergeCell", ref="B16:D16")
            entries[sum_part] = ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)
            with ZipFile(bad_cover, "w") as zout:
                for k, v in entries.items():
                    zout.writestr(k, v)
            with self.assertRaisesRegex(ValueError, "covers populated cell"):
                apply_post_save_layout(bad_cover, self.ref)


if __name__ == "__main__":
    unittest.main()
