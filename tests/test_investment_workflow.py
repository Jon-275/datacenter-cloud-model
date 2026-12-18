"""Regression tests for deal evidence and the investment comparison."""

from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from analyst_reports import offer_comparison
from contracts import WorkbookRegistry
from deal_setup import build_deal_setup
from excel_eval import compile_workbook, load_workbook_cells
from sheets_core import build_assumptions_sheet, build_chip_cooling_specs_sheet
from workbook_navigation import build_preset_status


class InvestmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Check real worksheet formulas and the complete source registry."""
        cls.reg = WorkbookRegistry()
        cls.ref = {"reg": cls.reg}
        cls.wb = Workbook()
        cls.addClassCleanup(cls.wb.close)
        build_assumptions_sheet(cls.wb, cls.ref)
        build_chip_cooling_specs_sheet(cls.wb, cls.ref)
        build_preset_status(cls.wb, cls.ref)
        build_deal_setup(cls.wb, cls.ref)
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / "test.xlsx"
            cls.wb.save(path)
            cls.lit, formulas, sheets = load_workbook_cells(path)
        cls.formulas = formulas
        cls.sheets = sheets
        cls.model = compile_workbook(formulas, sheets)

    def test_formula_is_not_evidence(self) -> None:
        """Referencing the live value cannot verify subsequent edits."""
        row = self.ref["evidence"][2, 1, "commit_rate_override_hr"]
        formulas = self.formulas | {("Inputs", f"D{row}"): f"=C{row}"}
        values = compile_workbook(formulas, self.sheets).evaluate(
            self.lit
            | {
                ("Inputs", "C4"): 2,
                ("Inputs", "F51"): 6.1,
                ("Inputs", f"E{row}"): "Quote",
                ("Inputs", f"F{row}"): 46000,
                ("Inputs", f"G{row}"): "Test quote",
            }
        )
        self.assertEqual(values["Inputs", "F158"], "Open")

    def test_comparison_keeps_same_offer(self) -> None:
        """A lower NPV or a persuasive name cannot redefine the downside."""
        base = {"terms": {}, "stress": 1, "metrics": {"equity": 791.04882, "equity_irr": 0.848575036, "dscr": 3.12}}
        stress = {"terms": {}, "stress": 3, "metrics": {"equity": 1242.05909, "equity_irr": 0.420298332, "dscr": 2.39}}
        severe = stress | {"name": "Downside", "terms": {"price": {"normalized": 4}}, "metrics": {"equity": 9999}}
        for phrase in ("$451.0M", "42.83", "2.39x"):
            self.assertIn(phrase, offer_comparison([base, severe, stress]))
        self.assertNotIn("9999", offer_comparison([base, severe]))
        self.assertNotIn("451", offer_comparison([base, stress | {"stress": 4}]))

    def test_fixed_sources(self) -> None:
        """A guided term is a single editable cell at a stable address."""
        fields = self.ref["fields"]
        sources = [f.source(i) for f in fields.values() for i in range(1, 6)]
        self.assertEqual(len(set(sources)), len(sources))
        self.assertTrue(set(sources) <= self.reg.entry_cells("Inputs"))
        self.assertEqual(fields["commit_rate_override_hr"].source(2), "F51")
        self.assertEqual(fields["commit_rate_override_hr"].review_modes, (1, 2))
        self.assertEqual(fields["propco_lease_kw_mo"].review_modes, (4,))
        self.assertEqual(fields["propco_underwriting_owner_cost_m_mw_yr"].unit, "$M/MW-yr")
        self.assertEqual(self.wb["Inputs"].auto_filter.ref, "D6:D117")
        self.assertFalse(self.wb["Inputs"].row_dimensions[51].hidden)
        self.assertTrue(self.wb["Inputs"].row_dimensions[83].hidden)

    def test_isolated_confirmation(self) -> None:
        """A changed value, missing source or different case invalidates confirmation."""

        def status(**changes: object) -> str:
            inputs = {"C4": 2, "C5": 1, "F51": 6.10} | changes
            return self.model.evaluate(self.lit | {("Inputs", k): v for k, v in inputs.items()})["Inputs", "F158"]

        row = self.ref["evidence"][2, 1, "commit_rate_override_hr"]
        edits = {f"D{row}": 6.1, f"E{row}": "Contract", f"F{row}": 46000, f"G{row}": "Test quote"}
        self.assertIn("Open", status())
        self.assertIn("Confirmed", status(**edits))
        for override in (
            {"C5": 3},
            {"C4": 1},
            {"F51": 6.2},
            {f"E{row}": "Estimate"},
            {f"F{row}": -1},
            {f"G{row}": " "},
        ):
            self.assertNotIn("Confirmed", status(**(edits | override)))

    def test_invalid_share_never_confirms(self) -> None:
        """Even a matching document value cannot clear an impossible share."""
        row = self.ref["evidence"][2, 1, "committed_share"]
        edits = {
            "C4": 2,
            "F54": 1.25,
            f"D{row}": 1.25,
            f"E{row}": "Contract",
            f"F{row}": 46000,
            f"G{row}": "Test quote",
        }
        values = self.model.evaluate(self.lit | {("Inputs", key): v for key, v in edits.items()})
        self.assertEqual(values["Inputs", "F159"], "Open")
        self.assertEqual(values["Inputs", "C159"], "Check")
