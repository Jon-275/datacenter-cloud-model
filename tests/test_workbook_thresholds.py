"""Exercise the worksheet decision rules with exact ties, gaps, and direction changes."""

from pathlib import Path
import sys
import unittest

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from excel_eval import compile_workbook  # noqa: E402
from workbook_thresholds import GRID, _bounds, _first_fail  # noqa: E402


class WorkbookThresholdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Compile just the live boundary rows for deliberately small, artificial examples."""
        book = Workbook()
        sheet = book.active
        sheet.title = "Test"
        for row, metric, flag in ((149, "B", "E"), (150, "C", "F"), (151, "D", "G")):
            _bounds(sheet, row, metric, flag, "Target", "General")
        _first_fail(sheet)
        formulas = {("Test", c.coordinate): c.value[1:] for cells in sheet for c in cells if c.data_type == "f"}
        cls.graph = compile_workbook(formulas, {"Test"})
        book.close()

    def estimate(self, series: list[float | str], driver: str = "Power") -> dict[str, object]:
        """Use one return series with flat coverage and a funding limit crossed twice."""
        literals = {"B149": 4, "B150": 1, "B151": 6, "B113": 2, "B144": driver, "F145": "Ready"}
        for i, r in enumerate(GRID):
            literals.update({f"A{r}": i, f"B{r}": series[i], f"C{r}": 1.5, f"D{r}": 7 if i in (1, 5) else 6})
        values = self.graph.evaluate({("Test", key): value for key, value in literals.items()})
        return {addr: result for (_, addr), result in values.items()}

    def test_passing_side_and_first_failure(self) -> None:
        """An exact tie passes and the next power step fails the return hurdle alone."""
        values = self.estimate(list(reversed(range(9))))
        self.assertEqual([values[f"{c}149"] for c in "CDEFG"], ["Maximum", 4, 5, 4, 3])
        self.assertEqual((values["B153"], values["C153"]), (5, "Sponsor IRR"))
        self.assertEqual(values["C150"], "All pass")
        delay = self.estimate(list(range(9)), "Delay")
        self.assertEqual(delay["C151"], "Nonmonotone")
        self.assertEqual(delay["B152"], 3)

    def test_gaps_and_reversals(self) -> None:
        """Even a sub-tolerance direction change cannot create a spurious single threshold."""
        for series, status in (
            ([3] * 9, "None pass"),
            ([4] * 9, "All pass"),
            ([3] * 4 + ["N/A"] + [5] * 4, "Unavailable"),
            ([3, 4, 4 - 1e-11] + [5] * 6, "Nonmonotone"),
        ):
            with self.subTest(status=status):
                values = self.estimate(series)
                self.assertEqual([values[f"{c}149"] for c in "CDE"], [status, "N/A", "N/A"])
