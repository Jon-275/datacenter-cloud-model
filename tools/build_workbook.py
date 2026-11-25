"""Build and verify the 13-sheet Data Center, Neocloud & AI Compute Financial Model (.xlsx)."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation

from excel_eval import evaluate_and_inject_cached_values
from sheets_core import (
    build_assumptions_sheet,
    build_capacity_sheet,
    build_capex_sheet,
    build_chip_cooling_specs_sheet,
    build_unit_economics_sheet,
    finalize_capex_links,
)
from sheets_exec import build_cover_checks_sheet, build_dashboard_sheet, build_sensitivities_sheet
from sheets_finance import (
    build_debt_preferred_sheet,
    build_opex_leases_sheet,
    build_revenue_rpo_sheet,
    build_three_statements_sheet,
    build_valuation_sheet,
)


TAB_ORDER = [
    "00_Cover_Checks",
    "01_Dashboard_IC",
    "02_Assumptions",
    "03_Chip_Cooling_Specs",
    "04_Capacity_Space_Power",
    "05_CapEx_Depreciation",
    "06_Unit_Economics_Tokens",
    "07_Revenue_RPO",
    "08_OpEx_Leases",
    "09_Debt_Preferred",
    "10_Three_Statements",
    "11_Valuation_Returns",
    "12_Sensitivities",
]


def add_selector_validations(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb["02_Assumptions"]
    a = ref["assump"]
    rules = [
        (a["operating_mode_row"], '"1,2,3,4"'),
        (a["primary_chip_id_row"], '"1,2,3,4,5,6,7,8,9"'),
        (a["refresh_chip_id_row"], '"1,2,3,4,5,6,7,8,9"'),
        (a["cooling_tier_id_row"], '"1,2,3,4"'),
        (a["scenario_id_row"], '"1,2,3,4"'),
        (a["gpu_useful_life_yrs_row"], '"4,5,6"'),
        (a["workload_profile_id_row"], '"1,2,3,4"'),
        (a["use_fp4_precision_row"], '"0,1"'),
        (a["enable_yr6_refresh_row"], '"0,1"'),
        (a["enable_pref_equity_row"], '"0,1"'),
        (a["terminal_method_row"], '"1,2"'),
    ]
    for r_str, formula_list in rules:
        dv = DataValidation(type="list", formula1=formula_list, allow_blank=False)
        ws.add_data_validation(dv)
        dv.add(f"C{r_str}")


def build_model_workbook(output_path: Path) -> dict[tuple[str, str], Any]:
    wb = Workbook()
    # Remove default sheet created by openpyxl
    wb.remove(wb.active)

    ref: dict[str, dict[str, Any]] = {}

    # 1. Core Inputs & Physical / CapEx / Unit Economics Schedules
    build_assumptions_sheet(wb, ref)
    build_chip_cooling_specs_sheet(wb, ref)
    build_capacity_sheet(wb, ref)
    build_capex_sheet(wb, ref)
    build_unit_economics_sheet(wb, ref)

    # 2. Commercial, OpEx/Leases, Debt/Preferred, 3-Statements & Valuation
    build_opex_leases_sheet(wb, ref)
    build_revenue_rpo_sheet(wb, ref)
    build_debt_preferred_sheet(wb, ref)
    finalize_capex_links(wb, ref)
    build_three_statements_sheet(wb, ref)
    build_valuation_sheet(wb, ref)

    # 3. Cover/Audit, Executive Dashboard & Dynamic Sensitivity Matrices
    build_cover_checks_sheet(wb, ref)
    build_dashboard_sheet(wb, ref)
    build_sensitivities_sheet(wb, ref)

    add_selector_validations(wb, ref)

    # Enforce exact 13-sheet tab order and set 01_Dashboard_IC active on open
    wb._sheets = [wb[name] for name in TAB_ORDER]
    for idx, s in enumerate(wb._sheets):
        s.views.sheetView[0].tabSelected = idx == 1
    wb.active = 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)

    # Topologically verify all formulas (0 cycles, 0 errors) and inject exact <v> cached values + fullCalcOnLoad
    values = evaluate_and_inject_cached_values(output_path)
    return values


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out_file = root / "workbook" / "datacenter-neocloud-model.xlsx"
    vals = build_model_workbook(out_file)
    print(f"Built & verified {out_file} ({len(vals):,} evaluated cells across {len(TAB_ORDER)} tabs).")
