"""Comprehensive audit & stress test suite for workbook/datacenter-neocloud-model.xlsx."""

from __future__ import annotations

import math
from pathlib import Path
import sys

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_workbook import TAB_ORDER  # noqa: E402
from excel_eval import evaluate_workbook_dict, load_workbook_cells  # noqa: E402
from xl_styles import fy_col, q_col  # noqa: E402


ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:")


def verify_workbook(xlsx_path: Path) -> None:
    assert xlsx_path.is_file(), f"Missing workbook: {xlsx_path}"

    # 1. Verify sheet inventory & cached values via data_only=True
    wb_f = load_workbook(xlsx_path, data_only=False)
    wb_v = load_workbook(xlsx_path, data_only=True)

    assert wb_f.sheetnames == TAB_ORDER, f"Unexpected tabs: {wb_f.sheetnames}"

    formula_count = 0
    missing_cache = 0
    for sname in wb_f.sheetnames:
        ws_f = wb_f[sname]
        ws_v = wb_v[sname]
        for row_f, row_v in zip(ws_f.iter_rows(), ws_v.iter_rows()):
            for cf, cv in zip(row_f, row_v):
                if isinstance(cf.value, str) and cf.value.startswith("="):
                    formula_count += 1
                    if cv.value is None:
                        missing_cache += 1
                    if isinstance(cv.value, str):
                        for tok in ERROR_TOKENS:
                            assert tok not in cv.value, f"Error token {tok} in {sname}!{cf.coordinate}"

    assert formula_count > 10000, f"Expected >10,000 live formulas, found {formula_count}"
    assert missing_cache == 0, f"Found {missing_cache} formula cells without cached <v> results"

    # 2. Load raw workbook formulas and verify topological DAG + dynamic recalculation across modes/chips/scenarios
    literals, formulas, valid_sheets = load_workbook_cells(xlsx_path)
    base_vals, topo_order = evaluate_workbook_dict(literals, formulas, valid_sheets)
    assert len(topo_order) == formula_count

    # Verify Master Check cell on 00_Cover_Checks
    assert base_vals[("00_Cover_Checks", "D16")] == "ALL CHECKS PASS", (
        f"Base case master check failed: {base_vals[('00_Cover_Checks', 'D16')]}"
    )

    # Locate selector cells in 02_Assumptions
    ws_a = wb_f["02_Assumptions"]
    label_to_coord: dict[str, str] = {}
    for r in range(5, ws_a.max_row + 1):
        lbl = ws_a.cell(r, 1).value
        if isinstance(lbl, str):
            label_to_coord[lbl] = f"C{r}"

    mode_cell = label_to_coord["Operating Mode Selector (1-4)"]
    chip_cell = label_to_coord["Gen-1 Primary Chip Architecture (1-9)"]
    cool_cell = label_to_coord["Facility Cooling Architecture Tier (1-4)"]
    scen_cell = label_to_coord["Active Financial Scenario (1-4)"]
    life_cell = label_to_coord["GPU & Networking GAAP Useful Life"]

    # Locate Balance Sheet Check row on 10_Three_Statements
    ws_ts = wb_f["10_Three_Statements"]
    bs_chk_row = None
    for r in range(6, ws_ts.max_row + 1):
        if ws_ts.cell(r, 1).value == "Balance Sheet Check (Assets - L&E)":
            bs_chk_row = r
            break
    assert bs_chk_row is not None, "Could not find Balance Sheet Check row"

    # Stress-test live Excel formulas across Operating Modes (1..4), Chip SKUs (1..9), Cooling Tiers (1..4), Scenarios (1..4), GPU Lives (4,5,6)
    test_cases = [
        {"name": "Mode 1 Base GB300 W45", mode_cell: 1, chip_cell: 4, cool_cell: 4, scen_cell: 1, life_cell: 5},
        {"name": "Mode 2 Leased Colo GB300", mode_cell: 2, chip_cell: 4, cool_cell: 4, scen_cell: 1, life_cell: 6},
        {"name": "Mode 3 Token Factory Rubin", mode_cell: 3, chip_cell: 5, cool_cell: 4, scen_cell: 1, life_cell: 5},
        {"name": "Mode 4 Pure PropCo Landlord", mode_cell: 4, chip_cell: 4, cool_cell: 3, scen_cell: 1, life_cell: 5},
        {
            "name": "Downside 4-Yr Nebius Depreciation",
            mode_cell: 1,
            chip_cell: 3,
            cool_cell: 3,
            scen_cell: 3,
            life_cell: 4,
        },
        {
            "name": "6-Month Delay + Air Hall Retrofit Trigger",
            mode_cell: 1,
            chip_cell: 4,
            cool_cell: 1,
            scen_cell: 4,
            life_cell: 5,
        },
        {
            "name": "AMD Helios ORW Double-Wide DLC",
            mode_cell: 1,
            chip_cell: 7,
            cool_cell: 4,
            scen_cell: 2,
            life_cell: 5,
        },
        {
            "name": "Google TPU v7 Ironwood Token Mode",
            mode_cell: 3,
            chip_cell: 8,
            cool_cell: 3,
            scen_cell: 1,
            life_cell: 5,
        },
        {"name": "AWS Trainium3 Air Hall Native", mode_cell: 2, chip_cell: 9, cool_cell: 1, scen_cell: 1, life_cell: 5},
        {"name": "Hopper H200 Air Hall", mode_cell: 2, chip_cell: 1, cool_cell: 1, scen_cell: 1, life_cell: 4},
        {"name": "AMD MI355X Chiller DLC", mode_cell: 1, chip_cell: 6, cool_cell: 3, scen_cell: 1, life_cell: 5},
        {"name": "DGX B200 Air/Sidecar Tier B", mode_cell: 1, chip_cell: 2, cool_cell: 2, scen_cell: 1, life_cell: 6},
    ]

    max_bs_err = 0.0
    print(
        f"Workbook structure verified: {len(TAB_ORDER)} sheets, {formula_count:,} live formulas, 0 circular dependencies."
    )
    print("-" * 105)
    print(
        f"{'Test Scenario':<42} | {'Status':<15} | {'Max BS Diff':<11} | {'Unlev IRR':<9} | {'Lev IRR':<9} | {'Avg DSCR'}"
    )
    print("-" * 105)

    for tc in test_cases:
        mut = dict(literals)
        for k, v in tc.items():
            if k != "name":
                mut[("02_Assumptions", k)] = v
        vals, _ = evaluate_workbook_dict(mut, formulas, valid_sheets)

        q_diffs = [abs(float(vals[("10_Three_Statements", f"{q_col(q)}{bs_chk_row}")])) for q in range(1, 41)]
        fy_diffs = [abs(float(vals[("10_Three_Statements", f"{fy_col(y)}{bs_chk_row}")])) for y in range(1, 11)]
        worst = max(max(q_diffs), max(fy_diffs))
        max_bs_err = max(max_bs_err, worst)

        status = vals[("00_Cover_Checks", "D16")]
        u_irr = float(vals[("01_Dashboard_IC", "H15")])
        l_irr = float(vals[("01_Dashboard_IC", "H18")])
        avg_dscr = float(vals[("01_Dashboard_IC", "H23")])

        assert worst < 1e-6, f"Balance sheet mismatch {worst} in {tc['name']}"
        assert status == "ALL CHECKS PASS", f"Audit check failed in {tc['name']}: {status}"
        assert math.isfinite(u_irr) and math.isfinite(l_irr)

        print(f"{tc['name']:<42} | {status:<15} | {worst:11.3e} | {u_irr:8.1%} | {l_irr:8.1%} | {avg_dscr:6.2f}x")

    print("-" * 105)
    print(f"ALL {len(test_cases)} STRESS CASES PASSED. Worst 40-quarter Balance Sheet variance: {max_bs_err:.3e} ($M).")


if __name__ == "__main__":
    verify_workbook(ROOT / "workbook" / "datacenter-neocloud-model.xlsx")
