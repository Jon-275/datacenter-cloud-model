"""Workbook metric bindings survive copy edits and fail closed on identity drift."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from openpyxl import Workbook, load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from contracts import CellRef, ContractValidationError, WorkbookRegistry  # noqa: E402
from export_metrics import load_metrics, save_metrics  # noqa: E402


class ExportMetricsTests(unittest.TestCase):
    """Use synthetic cross-sheet bindings so no row positions are taken from the real grids."""

    def setUp(self) -> None:
        """Bind two distinct measures with identical labels and units."""
        self.wb = Workbook()
        self.wb.active.title = "Receipts"
        self.reg = WorkbookRegistry()
        for index, key in enumerate(("cash", "accrual"), 1):
            self.wb.active.append(["Sales", index])
            ref = CellRef("Receipts", "B", index)
            self.reg.register_metric("fin", key, ref, "$M", "quarter", "sum")
        save_metrics(self.wb, self.reg)

    def test_roundtrip(self) -> None:
        """Changing a caption must not switch between cash and accrual."""
        self.wb.active["A2"] = "New description"
        with TemporaryDirectory() as folder:
            path = Path(folder) / "example.xlsx"
            self.wb.save(path)
            wb = load_workbook(path)
            try:
                metric = load_metrics(wb)["fin.accrual"]
                self.assertEqual((metric.unit, metric.period, metric.aggregation), ("$M", "quarter", "sum"))
                self.assertEqual(wb[metric.ref.sheet][metric.ref.coord].value, 2)
            finally:
                wb.close()

    def test_rejects_duplicate_and_incomplete_metadata(self) -> None:
        """Invalid metadata fails before generating the workbook."""
        for name, unit in (("cash", "$M"), ("debt", "")):
            with self.assertRaises(ContractValidationError):
                self.reg.register_metric("fin", name, CellRef("Receipts", "B", 1), unit, "quarter", "sum")

    def test_rejects_changed_name_range_or_metadata(self) -> None:
        """Test a missing name, changed unit and a redirect to a valid but wrong metric."""
        names = self.wb.defined_names
        key = "DCM.fin.cash"
        entry = names[key]
        for field, value in (("comment", "USD"), ("attr_text", names["DCM.fin.accrual"].attr_text)):
            before = getattr(entry, field)
            setattr(entry, field, value)
            with self.assertRaises(ContractValidationError):
                load_metrics(self.wb)
            setattr(entry, field, before)
        del names[key]
        with self.assertRaises(ContractValidationError):
            load_metrics(self.wb)
        names.clear()
        with self.assertRaises(ContractValidationError):
            load_metrics(self.wb)
