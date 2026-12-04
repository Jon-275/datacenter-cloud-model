"""Regression coverage for workbook decision and schedule evidence views."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import load_workbook

from test_report_structure import build_model_workbook, compile_workbook, load_workbook_cells, q_col


class ModelDecisionViewsTests(unittest.TestCase):
    """Exercise the normal build and recalculate cases through the workbook evaluator."""

    @classmethod
    def setUpClass(cls) -> None:
        """Build one synthetic workbook for independent scenario probes."""
        cls.scratch = TemporaryDirectory()
        path = Path(cls.scratch.name) / "model.xlsx"
        build_model_workbook(path)
        cls.book = load_workbook(path)
        cls.literals, cls.formulas, cls.sheets = load_workbook_cells(path)
        cls.compiled = compile_workbook(cls.formulas, cls.sheets)

    @classmethod
    def tearDownClass(cls) -> None:
        """Release the test workbook and its temporary directory."""
        cls.book.close()
        cls.scratch.cleanup()

    def _find_row(self, sheet: str, text: str) -> int:
        """Find a named support row in the first column of a sheet."""
        return next(cell.row for (cell,) in self.book[sheet].iter_rows(max_col=1) if cell.value == text)

    def test_open_diligence_and_engineering_evidence_are_reachable(self) -> None:
        """Carry readable case and exception context to the owning schedules."""
        checks = self.book["Checks"]
        summary = self.book["Summary"]
        self.assertEqual(summary["B6"].hyperlink.location, "'Checks'!B45")
        for flag in ("B13", "B14"):
            self.assertIn("'Chip & Cooling Specs'!", checks[flag].hyperlink.location)
        self.assertGreaterEqual(summary.row_dimensions[6].height, summary["K6"].font.sz + 2)
        for addr in ("K37", "K73", "K109"):
            self.assertEqual(summary[addr].hyperlink.location, "'Summary'!B2")
        for deal, stress, air, case_word in (
            (1, 1, "Site air review required", "Base"),
            (2, 1, "Host review", "Base"),
            (5, 4, "Site air review required", "Delay"),
        ):
            with self.subTest(deal=deal, stress=stress):
                values = self.compiled.evaluate(self.literals | {("Inputs", "C4"): deal, ("Inputs", "C5"): stress})
                self.assertIn(air, values[("Summary", "B6")])
                self.assertIn(case_word, values[("Checks", "D3")])
                self.assertIn(case_word, values[("Debt & Preferred", "A2")])
                if deal == 5:
                    self.assertIn("138", values[("Checks", "F13")])
                    self.assertIn("210", values[("Checks", "F13")])
                    self.assertIn("50", values[("Checks", "F13")])
                    self.assertIn("Q5", values[("Checks", "F13")])
                    self.assertIn("Q25", values[("Checks", "F14")])
        above = self.compiled.evaluate(
            self.literals
            | {
                ("Pre-NTP & Queue Security", "E12"): 2,
                ("Pre-NTP & Queue Security", "E13"): 1.5,
                ("Pre-NTP & Queue Security", "E14"): 500,
            }
        )
        self.assertIn("At or over", above[("Summary", "B6")])

    def test_peak_debt_quarter_and_dscr_bridge_use_their_owning_schedule(self) -> None:
        """Tie amounts and labels to the same quarters used by the debt schedule."""
        base = self.compiled.evaluate(self.literals)
        self.assertIn("Q4 2028", base[("Summary", "B14")])
        self.assertIn("10-year sources and uses", base[("Summary", "B74")])
        bridge = base[("Summary", "B85")]
        self.assertIn("$5,796.1M", bridge)
        self.assertIn("$2,274.2M", bridge)
        self.assertAlmostEqual(base[("Summary", "E88")], 5796.087917930654 / 2274.2441430875306)
        self.assertIn("'Debt & Preferred'!", self.book["Summary"]["B14"].hyperlink.location)
        delay = self.compiled.evaluate(self.literals | {("Inputs", "C5"): 4})
        self.assertIn("Q2 2029", delay[("Summary", "B14")])
        self.assertAlmostEqual(delay[("Summary", "I14")], 2690.6, places=1)
        no_debt = self.compiled.evaluate(self.literals | {("Inputs", "E93"): 0, ("Inputs", "E102"): 0})
        self.assertEqual(no_debt[("Summary", "I14")], 0)
        self.assertIn("No debt", no_debt[("Summary", "B14")])
        self.assertIn("no material debt service", no_debt[("Summary", "B85")])

    def test_peak_security_reads_all_components_at_the_same_quarter(self) -> None:
        """Use the gross peak period and a separately labeled year-end snapshot."""
        sheet = "Pre-NTP & Queue Security"
        row = self._find_row(sheet, "Peak gross security")
        end_row = self._find_row(sheet, "FY2027 year-end security")
        for share in (0, 1):
            with self.subTest(share=share):
                values = self.compiled.evaluate(self.literals | {(sheet, "E23"): share})
                for line, gross in ((row, 48.0), (end_row, 40.375)):
                    self.assertAlmostEqual(values[(sheet, f"C{line}")], gross)
                    self.assertAlmostEqual(values[(sheet, f"D{line}")], gross * (1 - share))
                    self.assertAlmostEqual(values[(sheet, f"E{line}")], gross * share)
                self.assertEqual(values[(sheet, f"B{row}")], "Q1 2027")

    def test_earliest_peak_is_used_when_two_quarters_tie(self) -> None:
        """Exercise the positive tie rule independently of financial assumptions."""
        keys = [("Debt & Preferred", f"{q_col(q)}32") for q in range(1, 41)]
        formulas = {key: formula for key, formula in self.formulas.items() if key not in keys}
        literals = self.literals | dict.fromkeys(keys, 10_000)
        values = compile_workbook(formulas, self.sheets).evaluate(literals)
        self.assertEqual(values[("Summary", "I14")], 10_000)
        self.assertIn("Q1 2027", values[("Summary", "B14")])
