"""Comprehensive audit, cached-value reconciliation & stress test suite for workbook/datacenter-neocloud-model.xlsx (see README.md)."""

from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl import load_workbook
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_workbook import TAB_ORDER  # noqa: E402
from contracts import DEAL_PRESETS  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from xl_styles import fy_col, q_col  # noqa: E402

ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:")
MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
SAFE_XML_PARSER = ET.XMLParser(
    resolve_entities=False,
    load_dtd=False,
    no_network=True,
    huge_tree=False,
)


def _verify_calc_properties(xlsx_path: Path) -> None:
    """Verify xl/workbook.xml carries calcPr with fullCalcOnLoad='1' and automatic calculation."""
    with ZipFile(xlsx_path, "r") as zf:
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"), SAFE_XML_PARSER)
    calc_pr = wb_root.find(MAIN_NS + "calcPr")
    assert calc_pr is not None, "Missing <calcPr> element in xl/workbook.xml"
    full_calc = calc_pr.get("fullCalcOnLoad")
    assert full_calc == "1", f"Expected calcPr/@fullCalcOnLoad='1', got {full_calc!r}"
    calc_mode = calc_pr.get("calcMode")
    assert calc_mode in (None, "auto"), f"Disallowed calcPr/@calcMode={calc_mode!r}; expected None or 'auto'"


def _reconcile_scalar(cached_val: Any, exp_val: Any, location: str) -> None:
    """Assert 1:1 equality (1e-9 numeric tolerance, exact bool/str) between cached and evaluated cell values."""
    if isinstance(exp_val, bool):
        assert isinstance(cached_val, bool) and cached_val is exp_val, (
            f"Stale boolean cached value at {location}: cached={cached_val!r} != evaluated={exp_val!r}"
        )
    elif isinstance(exp_val, str):
        if exp_val == "" and cached_val is None:
            return
        assert isinstance(cached_val, str) and cached_val == exp_val, (
            f"Stale string cached value at {location}: cached={cached_val!r} != evaluated={exp_val!r}"
        )
    elif isinstance(exp_val, (int, float)):
        assert isinstance(cached_val, (int, float)) and not isinstance(cached_val, bool), (
            f"Missing or non-numeric cached value at {location}: cached={cached_val!r} != evaluated={exp_val!r}"
        )
        c_num = float(cached_val)
        e_num = float(exp_val)
        assert math.isfinite(c_num) and math.isfinite(e_num), (
            f"Non-finite cached/evaluated value at {location}: cached={c_num!r}, evaluated={e_num!r}"
        )
        assert abs(c_num - e_num) <= 1e-9, (
            f"Stale numeric cached value at {location}: cached={c_num!r} != evaluated={e_num!r}"
        )
    else:
        raise AssertionError(f"Unsupported evaluated value type at {location}: {exp_val!r}")


def _verify_xml_cached_values(
    xlsx_path: Path,
    base_vals: dict[tuple[str, str], Any] | None = None,
) -> tuple[int, int]:
    """Verify directly in worksheet XML that every <f> formula has a non-empty, reconciled <v> cached value."""
    formula_count = 0
    missing_cache = 0
    with ZipFile(xlsx_path, "r") as zf:
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"), SAFE_XML_PARSER)
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"), SAFE_XML_PARSER)
        rel_targets = {r.get("Id"): r.get("Target", "") for r in rels_root}
        part_to_sheet: dict[str, str] = {}
        sheets_el = wb_root.find(MAIN_NS + "sheets")
        assert sheets_el is not None, "Missing <sheets> in xl/workbook.xml"
        for s_el in sheets_el:
            sname = s_el.get("name", "")
            tgt = rel_targets[s_el.get(REL_NS + "id", "")]
            part = tgt.lstrip("/") if tgt.startswith("/") else f"xl/{tgt}"
            part_to_sheet[part] = sname

        for name in sorted(zf.namelist()):
            if not (name.startswith("xl/worksheets/sheet") and name.endswith(".xml")):
                continue
            sname = part_to_sheet.get(name, name)
            root = ET.fromstring(zf.read(name), SAFE_XML_PARSER)
            for cell in root.iter(MAIN_NS + "c"):
                coord = cell.get("r", "")
                cell_t = cell.get("t")
                assert cell_t != "e", f"Excel error cell @t='e' in {sname}!{coord}"

                f_el = cell.find(MAIN_NS + "f")
                if f_el is not None:
                    formula_count += 1
                    v_el = cell.find(MAIN_NS + "v")
                    exp_val = base_vals.get((sname, coord)) if base_vals is not None else None
                    if v_el is None:
                        missing_cache += 1
                        continue
                    if v_el.text is None:
                        if cell_t == "str" and (base_vals is None or (isinstance(exp_val, str) and exp_val == "")):
                            continue
                        missing_cache += 1
                        continue

                    for tok in ERROR_TOKENS:
                        assert tok not in v_el.text, f"Error token {tok} in {sname}!{coord}"

                    if base_vals is not None:
                        assert (sname, coord) in base_vals, f"Unregistered formula cell {sname}!{coord}"
                        loc = f"{sname}!{coord} (XML <v>)"
                        if isinstance(exp_val, bool):
                            assert cell_t == "b" and v_el.text in ("0", "1"), (
                                f"Invalid boolean XML cache at {loc}: @t={cell_t!r}, v={v_el.text!r}"
                            )
                            _reconcile_scalar(v_el.text == "1", exp_val, loc)
                        elif isinstance(exp_val, str):
                            assert cell_t == "str", f"Expected @t='str' at {loc}, got {cell_t!r}"
                            _reconcile_scalar(v_el.text, exp_val, loc)
                        else:
                            assert cell_t in (None, "n"), f"Expected numeric @t at {loc}, got {cell_t!r}"
                            try:
                                parsed_num = float(v_el.text)
                            except ValueError as exc:
                                raise AssertionError(f"Invalid numeric <v>={v_el.text!r} at {loc}") from exc
                            _reconcile_scalar(parsed_num, exp_val, loc)
    return formula_count, missing_cache


def _find_row_by_label(ws, label: str, start_row: int = 1) -> int:
    for r in range(start_row, ws.max_row + 1):
        val = ws.cell(r, 1).value
        if isinstance(val, str) and val.strip() == label:
            return r
    raise AssertionError(f"Could not find row label {label!r} on {ws.title}")


def verify_workbook(xlsx_path: Path) -> None:
    assert xlsx_path.is_file(), f"Missing workbook: {xlsx_path}"
    _verify_calc_properties(xlsx_path)

    literals, formulas, valid_sheets = load_workbook_cells(xlsx_path)
    compiled = compile_workbook(formulas, valid_sheets)
    base_vals = compiled.evaluate(literals)

    formula_count, missing_cache = _verify_xml_cached_values(xlsx_path, base_vals)
    assert formula_count > 10000, f"Expected >10,000 live formulas, found {formula_count}"
    assert missing_cache == 0, f"Found {missing_cache} formula cells with missing or empty cached <v> elements"
    assert len(compiled.topo_order) == formula_count

    with xlsx_path.open("rb") as fh_f, xlsx_path.open("rb") as fh_v:
        wb_f = load_workbook(fh_f, data_only=False)
        wb_v = load_workbook(fh_v, data_only=True)
        try:
            assert wb_f.sheetnames == TAB_ORDER, f"Unexpected tabs: {wb_f.sheetnames}"

            seen_cached_keys: set[tuple[str, str]] = set()
            for sname in wb_v.sheetnames:
                ws_v = wb_v[sname]
                for row_v in ws_v.iter_rows():
                    for cv in row_v:
                        key = (sname, cv.coordinate)
                        if isinstance(cv.value, str):
                            for tok in ERROR_TOKENS:
                                assert tok not in cv.value, f"Error token {tok} in {sname}!{cv.coordinate}"
                        if cv.value is not None:
                            assert key in base_vals, f"Unexpected cached value at {sname}!{cv.coordinate}: {cv.value!r}"
                            _reconcile_scalar(cv.value, base_vals[key], f"{sname}!{cv.coordinate} (data_only)")
                            seen_cached_keys.add(key)

            for key, exp_val in base_vals.items():
                if key not in seen_cached_keys:
                    col_s, row_i = coordinate_from_string(key[1])
                    ws_cell_val = wb_v[key[0]].cell(row_i, column_index_from_string(col_s)).value
                    _reconcile_scalar(ws_cell_val, exp_val, f"{key[0]}!{key[1]} (data_only)")

            ws_in = wb_f["Inputs"]
            mode_row = _find_row_by_label(ws_in, "Operating Mode Selector (1-4)", 5)
            chip_row = _find_row_by_label(ws_in, "Gen-1 Primary Chip Architecture (1-9)", 5)
            cool_row = _find_row_by_label(ws_in, "Facility Cooling Architecture Tier (1-4)", 5)
            life_row = _find_row_by_label(ws_in, "GPU & Networking GAAP Useful Life", 5)

            ws_ts = wb_f["Three Statements"]
            bs_chk_row = _find_row_by_label(ws_ts, "Balance Sheet Check (Assets - L&E)", 6)

            ws_val = wb_f["Valuation & Returns"]
            unlev_irr_row = _find_row_by_label(ws_val, "Unlevered Project IRR (Annualized)", 6)
            lev_irr_row = _find_row_by_label(ws_val, "Levered Sponsor Equity IRR (Annualized)", 6)

            ws_debt = wb_f["Debt & Preferred"]
            dscr_row = _find_row_by_label(ws_debt, "Consolidated Debt Service Coverage Ratio (DSCR)", 6)

            ws_chk = wb_f["Checks"]
            master_coord = None
            fail_coord = None
            for r in range(5, ws_chk.max_row + 1):
                v = ws_chk.cell(r, 1).value
                if isinstance(v, str) and v.strip().upper() == "MASTER":
                    fail_coord = f"C{r}"
                    master_coord = f"D{r}"
                    break
            assert master_coord is not None and fail_coord is not None, "Could not locate MASTER row on Checks"
        finally:
            wb_f.close()
            wb_v.close()

    assert base_vals[("Checks", master_coord)] == "ALL CHECKS PASS", (
        f"Base case master check failed: {base_vals[('Checks', master_coord)]}"
    )

    # 1. All 5 Reference Deals across Base & Stress Overlays + 8 Custom Deal-5 Hardware/Mode Permutations
    test_cases: list[tuple[str, dict[tuple[str, str], object], bool]] = []
    for deal in DEAL_PRESETS:
        test_cases.append(
            (
                f"Deal {deal.deal_id}: {deal.short_label} (Base)",
                {("Inputs", "C4"): deal.deal_id, ("Inputs", "C5"): 1},
                True,
            )
        )
        test_cases.append(
            (
                f"Deal {deal.deal_id}: {deal.short_label} (Downside)",
                {("Inputs", "C4"): deal.deal_id, ("Inputs", "C5"): 3},
                False,
            )
        )
        test_cases.append(
            (
                f"Deal {deal.deal_id}: {deal.short_label} (6-Mo Delay)",
                {("Inputs", "C4"): deal.deal_id, ("Inputs", "C5"): 4},
                False,
            )
        )

    custom_cases = [
        ("Custom: Downside 4-Yr Nebius Depreciation", 1, 3, 3, 3, 4, False),
        ("Custom: AMD Helios ORW Double-Wide DLC", 1, 7, 4, 2, 5, True),
        ("Custom: Google TPU v7 Ironwood Token Mode", 3, 8, 3, 1, 5, True),
        ("Custom: AWS Trainium3 Air Hall Native", 2, 9, 1, 1, 5, True),
        ("Custom: Hopper H200 Air Hall", 2, 1, 1, 1, 4, True),
        ("Custom: AMD MI355X Chiller DLC", 1, 6, 3, 1, 5, True),
        ("Custom: DGX B200 Hybrid Sidecar Tier 2", 1, 2, 2, 1, 6, True),
    ]
    for name, m_id, ch_id, cl_id, sc_id, lf_yrs, req_strict_pass in custom_cases:
        test_cases.append(
            (
                name,
                {
                    ("Inputs", "C4"): 5,
                    ("Inputs", "C5"): sc_id,
                    ("Inputs", f"I{mode_row}"): m_id,
                    ("Inputs", f"I{chip_row}"): ch_id,
                    ("Inputs", f"I{cool_row}"): cl_id,
                    ("Inputs", f"I{life_row}"): lf_yrs,
                },
                req_strict_pass,
            )
        )

    max_bs_err = 0.0
    print(
        f"Workbook structure verified: {len(TAB_ORDER)} sheets, {formula_count:,} live formulas, 0 circular dependencies."
    )
    print("-" * 112)
    print(
        f"{'Test Scenario':<46} | {'Status':<26} | {'Max BS Diff':<11} | {'Unlev IRR':<9} | {'Lev IRR':<9} | {'10Y DSCR'}"
    )
    print("-" * 112)

    for name, overrides, strict_pass in test_cases:
        mut = dict(literals)
        mut.update(overrides)
        vals = compiled.evaluate(mut)
        q_diffs = [abs(float(vals[("Three Statements", f"{q_col(q)}{bs_chk_row}")])) for q in range(1, 41)]
        fy_diffs = [abs(float(vals[("Three Statements", f"{fy_col(y)}{bs_chk_row}")])) for y in range(1, 11)]
        worst = max(max(q_diffs), max(fy_diffs))
        max_bs_err = max(max_bs_err, worst)

        fails = int(round(float(vals[("Checks", fail_coord)])))
        status = str(vals[("Checks", master_coord)])
        u_irr = float(vals[("Valuation & Returns", f"D{unlev_irr_row}")])
        l_irr = float(vals[("Valuation & Returns", f"D{lev_irr_row}")])
        avg_dscr = float(vals[("Debt & Preferred", f"D{dscr_row}")])

        assert worst < 1e-6, f"Balance sheet mismatch {worst} in {name}"
        assert fails == 0, f"Accounting/conservation FAIL ({fails}) in {name}: {status}"
        if strict_pass:
            assert status == "ALL CHECKS PASS", f"Expected ALL CHECKS PASS in {name}, got {status}"
        else:
            assert status in ("ALL CHECKS PASS", "REVIEW — COVENANT WARNING"), f"Unexpected status in {name}: {status}"
        assert math.isfinite(u_irr) and math.isfinite(l_irr)

        print(f"{name:<46} | {status:<26} | {worst:11.3e} | {u_irr:8.1%} | {l_irr:8.1%} | {avg_dscr:6.2f}x")

    print("-" * 112)
    print(f"ALL {len(test_cases)} STRESS CASES PASSED. Worst 40-quarter Balance Sheet variance: {max_bs_err:.3e} ($M).")


if __name__ == "__main__":
    verify_workbook(ROOT / "workbook" / "datacenter-neocloud-model.xlsx")
