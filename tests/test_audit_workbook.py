"""Independent workbook probes for the v0.4.0 audit cases."""

from pathlib import Path
import unittest
from excel_eval import compile_workbook, load_workbook_cells
from xl_styles import q_col

CORP = "Corporate Roll-Up"
DEBT = "Debt & Preferred"
INPUTS = "Inputs"


class AuditWorkbookTests(unittest.TestCase):
    """Exercise the saved workbook so an obsolete generated file also fails."""

    @classmethod
    def setUpClass(cls) -> None:
        """Compile the actual candidate once."""
        path = Path(__file__).resolve().parents[1] / "workbook/datacenter-neocloud-model.xlsx"
        cls.cells, formulas, sheets = load_workbook_cells(path)
        cls.calc = compile_workbook(formulas, sheets)

    def row(self, sheet: str, label: str) -> int:
        """Find one visible schedule row by its business caption."""
        (row,) = [
            int(a[1:])
            for (s, a), v in self.cells.items()
            if s == sheet and a.startswith("A") and a[1:].isdigit() and str(v).startswith(label)
        ]
        return row

    def test_window(self) -> None:
        """Rebuild a one-year lender test independently from individual quarters."""
        first = self.row(DEBT, "First covenant year")
        low = self.row(DEBT, "Lowest quarterly DSCR")
        cf = self.row(DEBT, "Cash Flow Available for Debt Service")
        service = self.row(DEBT, "Total Cash Debt Service")
        edits = {(DEBT, f"B{first}"): 2, (DEBT, f"B{first + 1}"): 2}
        result = self.calc.evaluate(self.cells | edits)
        numer = [result[DEBT, f"{q_col(q)}{cf}"] for q in range(5, 9)]
        denom = [result[DEBT, f"{q_col(q)}{service}"] for q in range(5, 9)]
        self.assertAlmostEqual(result["Summary", "E88"], sum(numer) / sum(denom))
        observed = [(n / d, i) for i, (n, d) in enumerate(zip(numer, denom), 5) if d > 0.05]
        self.assertAlmostEqual(result[DEBT, f"C{low}"], min(observed)[0])
        self.assertEqual(result[DEBT, f"F{low}"], min(observed)[1])
        self.assertEqual(result[DEBT, f"D{low}"], 4 - len(observed))
        self.assertIn("Lowest", result["Summary", "B94"])
        for invalid in (3, 1.5, 0, 11, "oops"):
            bad = self.calc.evaluate(self.cells | edits | {(DEBT, f"B{first}"): invalid})
            self.assertEqual(bad["Checks", "D18"], "AUDIT FAIL")
            self.assertEqual(bad["Summary", "E88"], "N/A")
        none = self.calc.evaluate(self.cells | {(INPUTS, "E93"): 0, (INPUTS, "E102"): 0})
        self.assertEqual(none[DEBT, f"C{low}"], "N/A")
        self.assertEqual(none[DEBT, f"D{low}"], 16)
