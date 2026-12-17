"""Independent workbook probes for the v0.4.0 audit cases."""

from pathlib import Path
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from xl_styles import q_col, fy_col  # noqa: E402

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

    def test_slot_blockers_and_exit(self) -> None:
        """A green active deal cannot excuse an unresolved or overfunded campus."""
        one = {(CORP, f"B{r}"): 0 for r in range(7, 11)} | {(CORP, "E6"): 1, (CORP, "F6"): 100}
        zero = one | {(INPUTS, "C4"): 2} | {(INPUTS, f"E{r}"): 0 for r in (23, 25, 27)}
        bad = self.calc.evaluate(self.cells | zero)
        self.assertEqual(bad["Checks", "D27"], "FAIL")
        self.assertIn("AUDIT FAIL", bad["Summary", "B5"])
        self.assertFalse(isinstance(bad[CORP, "D59"], (float, int)))
        self.assertIn("MW", bad[CORP, "C6"])
        off = self.calc.evaluate(self.cells | zero | {(CORP, "B6"): 0})
        self.assertIn("No campuses", off[CORP, "E2"])
        self.assertEqual(off["Checks", "D27"], "PASS")
        advance = {
            (INPUTS, f"E{r}"): v
            for r, v in {15: 0, 23: 100, 24: 3, 25: 0, 27: 0, 51: 2, 54: 1, 55: 1, 56: 0.30}.items()
        }
        bad = self.calc.evaluate(self.cells | one | advance)
        self.assertIn("AUDIT FAIL", bad["Summary", "B5"])
        self.assertIn("advance", bad[CORP, "C6"].lower())
        self.assertEqual(bad["Checks", "D27"], "FAIL")
        self.assertFalse(isinstance(bad[CORP, "D59"], (float, int)))
        leased = (
            one
            | {(CORP, "D6"): 2, (INPUTS, "C4"): 2}
            | {(INPUTS, f"F{r}"): v for r, v in {15: 0, 23: 100, 24: 3, 25: 0, 27: 0, 55: 38, 62: 38, 131: 0}.items()}
        )
        for year in (1, 2, 3):
            term = 38 - (year - 1) * 4
            case = leased | {(CORP, "H6"): year, (INPUTS, "F55"): term, (INPUTS, "F62"): term}
            for mode, stake in ((1, 1), (2, 0.6), (3, 0.25)):
                result = self.calc.evaluate(self.cells | case | {(CORP, "I6"): mode, (CORP, "J6"): stake})
                self.assertEqual(result["Checks", "D27"], "PASS")
                # A hall with no continuing rights still owns its unspent cash.
                enterprise = self.row("Valuation & Returns", "Enterprise value")
                self.assertAlmostEqual(result["Valuation & Returns", f"{fy_col(11 - year)}{enterprise}"], 0, places=7)
                cash = self.row(CORP, "Parent cash before sale")
                claims = self.row(CORP, "Parent claims")
                bank = self.row(CORP, "Campus unrestricted cash")
                if mode != 3:
                    residual = max(
                        0, stake * result[CORP, f"BB{bank}"] + result[CORP, f"BB{cash}"] - result[CORP, f"BB{claims}"]
                    )
                    self.assertAlmostEqual(result[CORP, "BB59"] - result[CORP, "BB58"], residual, places=6)
                else:
                    no_multiple = self.calc.evaluate(
                        self.cells | case | {(CORP, "I6"): mode, (CORP, "J6"): stake, (CORP, "J21"): 1}
                    )
                    self.assertAlmostEqual(result[CORP, "D59"], no_multiple[CORP, "D59"], places=6)
            renewed = self.calc.evaluate(self.cells | case | {(INPUTS, "F131"): 1})
            self.assertGreater(renewed[CORP, "BB59"] - renewed[CORP, "BB58"], 100)

    def test_invalid_slot_pastes(self) -> None:
        """Keep malformed pasted inputs out of parent NPV."""
        for cell, value in (("K6", -1), ("B6", 2), ("H6", 1.5), ("F6", "bad"), ("E6", 201), ("J6", "bad")):
            with self.subTest(cell=cell):
                result = self.calc.evaluate(self.cells | {(CORP, cell): value})
                self.assertEqual(result["Checks", "D27"], "FAIL")
                self.assertEqual(result[CORP, "D59"], "Check slots")

    def test_preoperating(self) -> None:
        """An unresolved claim needs its own visible warning even if the math balances."""
        edits = {(CORP, f"B{i}"): 0 for i in range(7, 11)} | {(CORP, "H6"): 10, (INPUTS, "E24"): 5}
        v = self.calc.evaluate(self.cells | edits)
        self.assertIn("Before operations", v[CORP, "E2"])
        self.assertIn("unpaid", v[CORP, "E2"].lower())

    def test_local_lease_period_and_runoff(self) -> None:
        """Do not count a refresh after sale or overlook service between fiscal closes."""
        slot = {(CORP, f"B{i}"): 0 for i in range(7, 11)} | {
            (CORP, "E6"): 1,
            (CORP, "F6"): 100,
            (CORP, "D6"): 2,
            (INPUTS, "F62"): 20,
        }
        for year, expected in [(7, "PASS"), (6, "PASS"), (5, "FAIL")]:
            result = self.calc.evaluate(self.cells | slot | {(CORP, "H6"): year})
            self.assertEqual(result["Checks", "D27"], expected)
        short = {(INPUTS, f"F{i}"): v for i, v in {15: 0, 23: 100, 24: 2, 25: 0, 27: 0, 55: 2, 62: 2, 56: 0}.items()}
        self.assertIn("Run-off", self.calc.evaluate(self.cells | slot | short)[CORP, "E2"])

    def test_deferred_payment_at_sale(self) -> None:
        """Changing the unpaid percentage must not create cash on delivery at closing."""
        edits = {(INPUTS, f"E{i}"): 20 for i in (24, 26, 28)}
        paid, credit = [self.calc.evaluate(self.cells | edits | {(INPUTS, "E60"): frac}) for frac in (0, 0.2)]
        for addr in ("BB10", "BB15"):
            self.assertAlmostEqual(paid["Valuation & Returns", addr], credit["Valuation & Returns", addr])

    def test_reference_window_mismatch(self) -> None:
        """A preset reference is meaningful only for its own loan window."""
        first = self.row(DEBT, "First covenant year")
        case = self.calc.evaluate(self.cells | {(DEBT, f"B{first}"): 1, (DEBT, f"B{first + 1}"): 1})
        self.assertEqual(case["Sensitivities", "E73"], "N/A")
        self.assertIn("Y1", case["Sensitivities", "A73"])
