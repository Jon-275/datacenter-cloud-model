"""Reference snapshots reconcile to the source workbook and stay fixed when active assumptions change."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_workbook import build_model_workbook  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402

SOURCE_REVISION = "050ff78bea08159e5c62409008986d84b7f938b5"
SOURCE_DIGEST = "8cbf7cb83883ac103551db42de38e7a5fba0878a1abeb5603d19fbcdcbafbc71"
WORKBOOK_FILE = "workbook/datacenter-neocloud-model.xlsx"
SHEET = "Sensitivities"
SELECTOR = (SHEET, "B66")
METRICS = (
    (70, "I10", 100, 2),
    (71, "I12", 1, 1),
    (72, "I14", 1, 1),
    (73, "I13", 1, 2),
)


class ReferenceComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        directory = TemporaryDirectory(prefix="dc-reference-comparison-")
        cls.addClassCleanup(directory.cleanup)
        cls.candidate = Path(directory.name) / "candidate.xlsx"
        build_model_workbook(cls.candidate)
        cls.literals, formulas, sheets = load_workbook_cells(cls.candidate)
        cls.compiled = compile_workbook(formulas, sheets)

    def test_snapshots_match_individually_selected_source_cases(self) -> None:
        """Evaluate the actual reviewed workbook for each named preset and stress."""
        source = self.candidate.with_name("source.xlsx")
        baseline_bytes = (ROOT / WORKBOOK_FILE).read_bytes()
        if sha256(baseline_bytes).hexdigest() != SOURCE_DIGEST:
            baseline_bytes = subprocess.check_output(["git", "show", f"{SOURCE_REVISION}:{WORKBOOK_FILE}"], cwd=ROOT)
        self.assertEqual(sha256(baseline_bytes).hexdigest(), SOURCE_DIGEST)
        source.write_bytes(baseline_bytes)
        baseline_literals, formulas, sheets = load_workbook_cells(source)
        baseline = compile_workbook(formulas, sheets)

        for snapshot, deal, stress, name, basis in (
            (1, 1, 1, "Deal 1 Base", "Q3/Q5/Q8"),
            (2, 2, 1, "Deal 2 Base", "$165/kW-mo"),
            (3, 1, 3, "Deal 1 Downside", "+150 bps"),
        ):
            with self.subTest(reference=name):
                selectors = {("Inputs", "C4"): deal, ("Inputs", "C5"): stress}
                expected = baseline.evaluate({**baseline_literals, **selectors})
                actual = self.compiled.evaluate({**self.literals, **selectors, SELECTOR: snapshot})
                self.assertEqual(actual[(SHEET, "B68")], name)
                self.assertIn(basis, actual[(SHEET, "B76")])
                self.assertEqual(actual[(SHEET, "B77")], "2026-12-03")
                self.assertEqual(actual[(SHEET, "B78")], SOURCE_REVISION)
                self.assertEqual(actual[(SHEET, "B79")], SOURCE_DIGEST)
                for row, summary, scale, places in METRICS:
                    live = actual[(SHEET, f"C{row}")]
                    captured = actual[(SHEET, f"D{row}")]
                    self.assertEqual(live, actual[("Summary", summary)])
                    self.assertAlmostEqual(captured, expected[("Summary", summary)], places=9)
                    self.assertAlmostEqual(actual[(SHEET, f"E{row}")], round((live - captured) * scale, places))

    def test_edit_updates_active_case_and_delta_while_snapshot_stays_fixed(self) -> None:
        """Recalculate after editing active committed pricing without changing the reference."""
        before = self.compiled.evaluate(self.literals)
        after = self.compiled.evaluate({**self.literals, ("Inputs", "E51"): 6.10})
        self.assertNotEqual(after[(SHEET, "C70")], before[(SHEET, "C70")])
        self.assertNotEqual(after[(SHEET, "E70")], before[(SHEET, "E70")])
        for row, summary, scale, places in METRICS:
            captured = before[(SHEET, f"D{row}")]
            self.assertEqual(after[(SHEET, f"D{row}")], captured)
            self.assertEqual(after[(SHEET, f"C{row}")], after[("Summary", summary)])
            self.assertAlmostEqual(
                after[(SHEET, f"E{row}")], round((after[("Summary", summary)] - captured) * scale, places)
            )

        other_reference = self.compiled.evaluate({**self.literals, ("Inputs", "E51"): 6.10, SELECTOR: 2})
        self.assertEqual(other_reference[("Inputs", "C4")], after[("Inputs", "C4")])
        self.assertEqual(other_reference[("Inputs", "C5")], after[("Inputs", "C5")])
        self.assertEqual(other_reference[(SHEET, "C70")], after[(SHEET, "C70")])
        self.assertNotEqual(other_reference[(SHEET, "D70")], after[(SHEET, "D70")])

    def test_invalid_reference_and_inapplicable_dscr_show_na(self) -> None:
        """Reject invalid reference pastes and preserve Summary's debt-free DSCR marker."""
        original = self.compiled.evaluate(self.literals)
        for pasted in (None, "2", True, 1.5, 0, 4):
            with self.subTest(pasted=pasted):
                values = self.compiled.evaluate({**self.literals, SELECTOR: pasted})
                self.assertEqual(values[(SHEET, "B68")], "Invalid reference ID")
                self.assertEqual(values[(SHEET, "B76")], "N/A")
                self.assertEqual(values[(SHEET, "C70")], original[(SHEET, "C70")])
                for row, _, _, _ in METRICS:
                    self.assertEqual(values[(SHEET, f"D{row}")], "N/A")
                    self.assertEqual(values[(SHEET, f"E{row}")], "N/A")
                failed = [
                    coord
                    for (sheet, coord), amount in values.items()
                    if sheet == "Checks"
                    and coord.startswith("C")
                    and amount == 1
                    and values.get(("Checks", "B" + coord[1:]), "").startswith("Sensitivities")
                ]
                self.assertTrue(failed, "Paste guard must report the invalid reference on Sensitivities")

        no_debt = self.compiled.evaluate({**self.literals, ("Inputs", "E93"): 0, ("Inputs", "E102"): 0})
        self.assertEqual(no_debt[(SHEET, "C72")], 0)
        self.assertEqual(no_debt[(SHEET, "C73")], "N/A")
        self.assertIsInstance(no_debt[(SHEET, "D73")], float)
        self.assertEqual(no_debt[(SHEET, "E73")], "N/A")

    def test_panel_links_validation_protection_and_cached_values(self) -> None:
        """Keep only the reference selector editable and preserve navigation and readable delta units."""
        workbook = load_workbook(self.candidate)
        self.addCleanup(workbook.close)
        sheet = workbook[SHEET]

        self.assertEqual(sheet["A65"].value, "Historical comparison · fixed synthetic snapshots")
        self.assertEqual(sheet["C1"].hyperlink.location, "'Sensitivities'!A65")
        self.assertEqual(sheet["F67"].hyperlink.location, "'Inputs'!C4")
        self.assertTrue(sheet.protection.sheet)
        editable = {
            cell.coordinate
            for row in sheet.iter_rows(min_row=65, max_row=79, max_col=7)
            for cell in row
            if not cell.protection.locked
        }
        self.assertEqual(editable, {"B66"})
        selector_validation = next(rule for rule in sheet.data_validations.dataValidation if "B66" in rule)
        self.assertEqual(
            (
                selector_validation.type,
                selector_validation.operator,
                selector_validation.formula1,
                selector_validation.formula2,
            ),
            ("whole", "between", "1", "3"),
        )
        self.assertEqual([sheet[f"F{row}"].value for row, _, _, _ in METRICS], ["pp", "$M", "$M", "x"])
        self.assertEqual(sheet["C70"].value, "='Summary'!$I$10")
        self.assertEqual(sheet["C71"].value, "='Summary'!$I$12")
        self.assertEqual(sheet["C72"].value, "='Summary'!$I$14")
        self.assertEqual(sheet["C73"].value, "='Summary'!$I$13")

        cached = load_workbook(self.candidate, data_only=True)
        self.addCleanup(cached.close)
        self.assertEqual(cached[SHEET]["B68"].value, "Deal 1 Base")
        self.assertAlmostEqual(cached[SHEET]["D72"].value, 2488.672143169844, places=9)
        self.assertEqual(cached[SHEET]["E72"].value, 0)
