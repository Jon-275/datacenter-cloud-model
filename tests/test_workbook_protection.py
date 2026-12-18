"""Unit and adversarial tests for input_validation.py and workbook_protection.py."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl import Workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "tools", ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from contracts import TAB_ORDER, ValidationRule, WorkbookRegistry  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
import input_validation  # noqa: E402
from sheets_corporate import build_corporate_rollup_sheet  # noqa: E402
from sheets_core import (  # noqa: E402
    build_assumptions_sheet,
    build_capacity_sheet,
    build_capex_sheet,
    build_chip_cooling_specs_sheet,
    build_unit_economics_sheet,
    finalize_capex_links,
)
from deal_setup import build_deal_setup  # noqa: E402
from workbook_navigation import build_preset_status  # noqa: E402
from live_comparison import build_live_comparison  # noqa: E402
from sheets_exec import build_cover_checks_sheet, build_dashboard_sheet, build_sensitivities_sheet  # noqa: E402
from sheets_finance import (  # noqa: E402
    build_debt_preferred_sheet,
    build_opex_leases_sheet,
    build_revenue_rpo_sheet,
    build_three_statements_sheet,
    build_valuation_sheet,
)
from sheets_prentp import build_prentp_sheet  # noqa: E402
from start_here import build_appendix_sheet, build_start_here_sheet  # noqa: E402
from test_workbook_layout import (  # noqa: E402
    build_synthetic_15tab_workbook,
    integrated_release_workbook,
    sheet_xml_map,
)
from workbook_layout import SAFE_XML_PARSER  # noqa: E402
from workbook_protection import MAIN_NS, WorksheetProtector  # noqa: E402


def _build_release_registry() -> WorkbookRegistry:
    wb = Workbook()
    wb.remove(wb.active)
    reg = WorkbookRegistry()
    ref: dict[str, object] = {"reg": reg}
    try:
        build_start_here_sheet(wb, ref)
        build_assumptions_sheet(wb, ref)
        build_chip_cooling_specs_sheet(wb, ref)
        build_capacity_sheet(wb, ref)
        build_prentp_sheet(wb, ref)
        build_capex_sheet(wb, ref)
        build_unit_economics_sheet(wb, ref)
        build_opex_leases_sheet(wb, ref)
        build_revenue_rpo_sheet(wb, ref)
        build_debt_preferred_sheet(wb, ref)
        finalize_capex_links(wb, ref)
        build_three_statements_sheet(wb, ref)
        build_valuation_sheet(wb, ref)
        build_corporate_rollup_sheet(wb, ref)
        build_cover_checks_sheet(wb, ref)
        build_appendix_sheet(wb, ref)
        build_dashboard_sheet(wb, ref)
        build_sensitivities_sheet(wb, ref)
        build_preset_status(wb, ref)
        build_deal_setup(wb, ref)
        build_live_comparison(wb, ref)
        wb._sheets = [wb[n] for n in TAB_ORDER]
        return reg
    finally:
        wb.close()


def _expand_range_set(ref_str: str) -> set[str]:
    c1, r1, c2, r2 = range_boundaries(ref_str)
    assert c1 is not None and r1 is not None and c2 is not None and r2 is not None
    return {f"{get_column_letter(c)}{r}" for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)}


class WorkbookProtectionAndValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = TemporaryDirectory(prefix="dc-prot-test-")
        cls.xlsx_path = Path(cls._tmpdir.name) / "protected-model.xlsx"
        cls.ref, cls.values = build_synthetic_15tab_workbook(cls.xlsx_path)
        cls.reg: WorkbookRegistry = cls.ref["reg"]
        cls.release_reg: WorkbookRegistry = _build_release_registry()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def _target_workbooks(self) -> list[Path]:
        paths = [self.xlsx_path]
        rel = integrated_release_workbook()
        if rel is not None:
            paths.append(rel)
        return paths

    def test_passwordless_sheet_protection_and_100pct_visible_formulas(self) -> None:
        forbidden_pw_attrs = ("password", "hashValue", "saltValue", "algorithmName", "spinCount")

        for path in self._target_workbooks():
            active_reg = self.reg if path == self.xlsx_path else self.release_reg
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                styles_root = ET.fromstring(zin.read("xl/styles.xml"), SAFE_XML_PARSER)
                unlocked_xf_ids: set[str] = set()

                for coll_name in ("cellStyleXfs", "cellXfs"):
                    coll = styles_root.find(MAIN_NS + coll_name)
                    if coll is None:
                        continue
                    for idx, xf in enumerate(coll.findall(MAIN_NS + "xf")):
                        prot = xf.find(MAIN_NS + "protection")
                        self.assertIsNotNone(prot, f"Missing <protection> on {coll_name}[{idx}]")
                        self.assertEqual(prot.get("hidden"), "0", f"{coll_name}[{idx}] hides formulas!")
                        if coll_name == "cellXfs" and prot.get("locked") == "0":
                            unlocked_xf_ids.add(str(idx))

                _, sheets_by_name, ordered_names = sheet_xml_map(zin)
                total_formulas = 0
                for sh_name in ordered_names:
                    sroot = sheets_by_name[sh_name]
                    sp = sroot.find(MAIN_NS + "sheetProtection")
                    self.assertIsNotNone(sp, f"Missing <sheetProtection> on {sh_name}")
                    for attr, exp in (
                        ("sheet", "1"),
                        ("objects", "1"),
                        ("scenarios", "1"),
                        ("selectLockedCells", "0"),
                        ("selectUnlockedCells", "0"),
                        ("autoFilter", "0"),
                        ("formatRows", "0"),
                        ("formatColumns", "0"),
                    ):
                        self.assertEqual(sp.get(attr), exp, f"{sh_name} sheetProtection @{attr}")
                    for pw_attr in forbidden_pw_attrs:
                        self.assertIsNone(sp.get(pw_attr), f"Password attribute {pw_attr} found on {sh_name}")

                    unlocked_on_sheet = {
                        c.get("r") for c in sroot.iter(MAIN_NS + "c") if c.get("s", "0") in unlocked_xf_ids
                    }
                    # Zero formula cells may ever be unlocked
                    for f_el in sroot.iter(MAIN_NS + "f"):
                        total_formulas += 1
                        c_coord = f_el.getparent().get("r")
                        self.assertNotIn(c_coord, unlocked_on_sheet, f"Unlocked formula at {sh_name}!{c_coord}")

                    expected_entries = set(active_reg.entry_cells(sh_name))
                    for m_el in sroot.iter(MAIN_NS + "mergeCell"):
                        m_ref = m_el.get("ref", "")
                        if m_ref.split(":")[0] in expected_entries:
                            expected_entries.update(_expand_range_set(m_ref))
                    self.assertEqual(unlocked_on_sheet, expected_entries, f"Unlocked cell mismatch on {sh_name}")

                self.assertGreater(total_formulas, 50)

    def test_merged_entry_field_populates_and_unlocks_every_constituent_cell(self) -> None:
        with ZipFile(self.xlsx_path, "r") as zin:
            styles_root = ET.fromstring(zin.read("xl/styles.xml"), SAFE_XML_PARSER)
            unlocked_ids = {
                str(i)
                for i, xf in enumerate(styles_root.find(MAIN_NS + "cellXfs"))
                if xf.find(MAIN_NS + "protection").get("locked") == "0"
            }
            _, sheets_by_name, _ = sheet_xml_map(zin)
            in_root = sheets_by_name["Inputs"]
            # Merged scenario label box E{r_note}:G{r_note} had only E{r_note} registered; E, F, G must all exist & be unlocked
            merges = [
                m.get("ref", "")
                for m in in_root.iter(MAIN_NS + "mergeCell")
                if m.get("ref", "").startswith("E") and ":G" in m.get("ref", "")
            ]
            self.assertEqual(len(merges), 1)
            for member in _expand_range_set(merges[0]):
                c_el = in_root.find(f".//{MAIN_NS}c[@r='{member}']")
                self.assertIsNotNone(c_el, f"Missing constituent cell {member} in merged entry range")
                self.assertIn(c_el.get("s"), unlocked_ids)

    def test_data_validations_schema_attributes_and_1to1_cell_coverage(self) -> None:
        for path in self._target_workbooks():
            with self.subTest(workbook=path.name), ZipFile(path, "r") as zin:
                _, sheets_by_name, _ = sheet_xml_map(zin)
                self.assertIsNone(sheets_by_name["Start Here"].find(MAIN_NS + "dataValidations"))

                in_root = sheets_by_name["Inputs"]
                dvs = in_root.find(MAIN_NS + "dataValidations")
                self.assertIsNotNone(dvs)
                dv_items = dvs.findall(MAIN_NS + "dataValidation")
                self.assertEqual(dvs.get("count"), str(len(dv_items)))
                self.assertGreater(len(dv_items), 0)

                covered = Counter()
                for dv in dv_items:
                    for address in input_validation.expand_sqref(dv.get("sqref", "")):
                        optional = int(address[1:]) >= 178
                        self.assertEqual(dv.get("allowBlank"), "1" if optional else "0")
                    self.assertEqual(dv.get("showInputMessage"), "1")
                    self.assertEqual(dv.get("showErrorMessage"), "1")
                    self.assertEqual(dv.get("errorStyle"), "stop")
                    self.assertEqual(dv.get("errorTitle"), "Check this input")
                    err_txt = dv.get("error", "")
                    self.assertTrue(len(err_txt) >= 10, f"Error message too short: {err_txt!r}")
                    f1 = dv.find(MAIN_NS + "formula1")
                    self.assertIsNotNone(f1)
                    self.assertTrue(bool(f1.text))
                    for coord in input_validation.expand_sqref(dv.get("sqref", "")):
                        covered[coord] += 1

                # Every validated cell appears in at most one rule (count == 1)
                duplicates = {c: cnt for c, cnt in covered.items() if cnt != 1}
                self.assertEqual(duplicates, {})

    def test_copy_paste_bounds_guard_catches_out_of_range_pasted_input(self) -> None:
        for path in self._target_workbooks():
            with self.subTest(workbook=path.name):
                literals, formulas, valid_sheets = load_workbook_cells(path)
                compiled = compile_workbook(formulas, valid_sheets)

                chk11_r = next(
                    int(coord[1:])
                    for (sh, coord), val in literals.items()
                    if sh == "Checks" and coord.startswith("A") and coord[1:].isdigit() and str(val).strip() == "CHK-11"
                )
                master_r = next(
                    int(coord[1:])
                    for (sh, coord), val in literals.items()
                    if sh == "Checks"
                    and coord.startswith("A")
                    and coord[1:].isdigit()
                    and str(val).strip().upper() == "MASTER"
                )

                def _find_in_row(substr: str) -> int:
                    return next(
                        int(coord[1:])
                        for (sh, coord), val in literals.items()
                        if sh == "Inputs"
                        and coord.startswith("A")
                        and coord[1:].isdigit()
                        and ("Inputs", f"C{coord[1:]}") in formulas
                        and substr.lower() in str(val).lower()
                    )

                mode_r = _find_in_row("operating mode")
                life_r = _find_in_row("useful life")
                wacc_r = _find_in_row("wacc")

                clean_vals = compiled.evaluate(literals)
                self.assertEqual(clean_vals[("Checks", f"C{chk11_r}")], 0.0)
                self.assertEqual(clean_vals[("Checks", f"D{chk11_r}")], "PASS")
                self.assertEqual(clean_vals[("Checks", f"D{master_r}")], "PASS")

                for label, bad_coord, bad_val in (
                    ("operating_mode=99", f"E{mode_r}", 99),
                    ("gpu_useful_life=99", f"E{life_r}", 99),
                    ("wacc=0.95", f"E{wacc_r}", 0.95),
                ):
                    with self.subTest(workbook=path.name, probe=label):
                        bad_literals = dict(literals)
                        bad_literals[("Inputs", bad_coord)] = bad_val
                        bad_vals = compiled.evaluate(bad_literals)
                        self.assertGreaterEqual(bad_vals[("Checks", f"C{chk11_r}")], 1.0)
                        self.assertEqual(bad_vals[("Checks", f"D{chk11_r}")], "FAIL")
                        self.assertEqual(bad_vals[("Checks", f"D{master_r}")], "AUDIT FAIL")

    def test_adversarial_unlocked_formula_and_partial_merge_and_conflicting_rules_fail(self) -> None:
        ns = MAIN_NS[1:-1]
        # 1. Missing cellXfs raises ValueError
        with self.assertRaisesRegex(ValueError, "cellXfs"):
            WorksheetProtector(ET.fromstring(f'<styleSheet xmlns="{ns}"/>', SAFE_XML_PARSER))

        # 2. Formula cell registered as editable raises ValueError
        styles = ET.fromstring(
            f'<styleSheet xmlns="{ns}"><cellStyleXfs><xf/></cellStyleXfs>'
            f'<cellXfs count="1"><xf><protection locked="0" hidden="1"/><extLst/></xf></cellXfs></styleSheet>',
            SAFE_XML_PARSER,
        )
        protector = WorksheetProtector(styles)
        self.assertEqual(
            (
                styles.find(f"{MAIN_NS}cellXfs/{MAIN_NS}xf/{MAIN_NS}protection").get("locked"),
                styles.find(f"{MAIN_NS}cellXfs/{MAIN_NS}xf/{MAIN_NS}protection").get("hidden"),
            ),
            ("1", "0"),
        )
        sheet_with_formula = ET.fromstring(
            f'<worksheet xmlns="{ns}"><sheetData><row r="4"><c r="C4"><f>SUM(E4:I4)</f></c></row></sheetData></worksheet>',
            SAFE_XML_PARSER,
        )
        reg_bad = WorkbookRegistry()
        reg_bad.add_editable_range("Inputs", "C4")
        with self.assertRaisesRegex(ValueError, "Formula overlaps an editable cell at Inputs!C4"):
            protector.apply("Inputs", sheet_with_formula, reg_bad)

        # 3. Partial merge overlap without top-left cell unlocked raises ValueError
        sheet_partial_merge = ET.fromstring(
            f'<worksheet xmlns="{ns}"><sheetData><row r="10"><c r="D10"/><c r="E10"/></row></sheetData>'
            f'<mergeCells count="1"><mergeCell ref="D10:F10"/></mergeCells></worksheet>',
            SAFE_XML_PARSER,
        )
        reg_partial = WorkbookRegistry()
        reg_partial.add_editable_range("Inputs", "E10")
        with self.assertRaisesRegex(ValueError, "partially overlaps"):
            protector.apply("Inputs", sheet_partial_merge, reg_partial)

        # 4. Conflicting ValidationRules on the same cell raise ValueError
        sroot_dv = ET.fromstring(f'<worksheet xmlns="{ns}"><sheetData/></worksheet>', SAFE_XML_PARSER)
        reg_conflict = WorkbookRegistry()
        reg_conflict.add_editable_range("Inputs", "C4", ValidationRule("whole", "between", "1", "5", "Choose 1 to 5."))
        reg_conflict.add_editable_range("Inputs", "C4", ValidationRule("whole", "between", "1", "3", "Choose 1 to 3."))
        with self.assertRaisesRegex(ValueError, "Conflicting validation rules"):
            input_validation.apply_validations("Inputs", sroot_dv, reg_conflict)

        # 5. Useful-life year inputs (shell_life_yrs, mep_life_yrs) use years-denominated validation prompt (1..60 years)
        year_rules = [
            rule
            for sh, sqref, rule in self.release_reg.editable_ranges
            if sh == "Inputs" and rule is not None and "useful life from 1 to 60 years" in rule.error_msg
        ]
        self.assertGreaterEqual(len(year_rules), 2)

        # 6. Numeric validation guard supports equal/notEqual/notBetween and fails closed on invalid operators
        reg_ops = WorkbookRegistry()
        reg_ops.add_editable_range("Inputs", "C10", ValidationRule("whole", "equal", "4", None, "Must equal 4."))
        reg_ops.add_editable_range("Inputs", "C11", ValidationRule("decimal", "notEqual", "0", None, "Non-zero."))
        reg_ops.add_editable_range(
            "Inputs", "C12", ValidationRule("decimal", "notBetween", "-1", "1", "Outside [-1,1].")
        )
        guard_f = input_validation.build_checks_guard_formula(reg_ops, "Inputs")
        self.assertIn("'Inputs'!C10=4", guard_f)
        self.assertIn("'Inputs'!C11<>0", guard_f)
        self.assertIn("OR('Inputs'!C12<-1,'Inputs'!C12>1)", guard_f)

        reg_bad_op = WorkbookRegistry()
        reg_bad_op.add_editable_range("Inputs", "C13", ValidationRule("whole", "between", "1", None, "Missing hi."))
        with self.assertRaisesRegex(ValueError, "requires formula2"):
            input_validation.build_checks_guard_formula(reg_bad_op, "Inputs")


if __name__ == "__main__":
    unittest.main()
