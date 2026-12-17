"""Verify the pricing routes and text cues in the compiled Inputs sheet."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import openpyxl
from openpyxl.utils.cell import coordinate_from_string, column_index_from_string

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_workbook import build_model_workbook  # noqa: E402
from contracts import DEAL_PRESETS  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from model_data import SCENARIOS  # noqa: E402


class InputsNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scratch = TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        path = Path(scratch.name) / "model.xlsx"
        cls.base_values = build_model_workbook(path)
        cls.workbook = openpyxl.load_workbook(path)
        cls.addClassCleanup(cls.workbook.close)
        cls.inputs = cls.workbook["Inputs"]
        cls.literals, cls.formulas, cls.sheets = load_workbook_cells(path)

    def test_pricing_links_open_owning_rows_from_frozen_controls(self) -> None:
        """Each operating mode has a direct route to the relevant editable pricing row."""
        expected = {
            "Committed chip-hour pricing": "Committed Rate Override (0 = Use Chip Catalog)",
            "Token pricing": "API Uncached Input Token Price",
            "Landlord rent": "PropCo Base Triple-Net Lease Rate",
        }
        col, row = coordinate_from_string(self.inputs.freeze_panes)
        links = {
            cell.value: cell
            for cells in self.inputs.iter_rows(max_row=row - 1, max_col=column_index_from_string(col) - 1)
            for cell in cells
            if cell.hyperlink is not None
        }
        for label, target_label in expected.items():
            with self.subTest(label=label):
                self.assertIn(label, links)
                cell = links[label]
                self.assertIsNone(cell.hyperlink.target)
                destination, coord = cell.hyperlink.location.split("!", 1)
                self.assertEqual(destination, "'Inputs'")
                self.assertEqual(self.inputs[coord].value, target_label)
                destination_row = self.inputs[coord].row
                self.assertTrue(self.inputs[f"C{destination_row}"].protection.locked)
                for source_column in "EFGHI":
                    self.assertFalse(self.inputs[f"{source_column}{destination_row}"].protection.locked)
                self.assertGreaterEqual(self.inputs.row_dimensions[cell.row].height, 28)
                self.assertEqual(cell.font.underline, "single")
        self.assertEqual(links["Review Summary"].hyperlink.location, "'Summary'!B1")
        self.assertFalse(self.inputs.protection.selectLockedCells)

    def test_text_cues_track_named_cases_without_changing_numeric_selectors(self) -> None:
        """The frozen text follows the selected source column and explicitly handles pastes."""
        for address, upper_limit in (("C4", "5"), ("C5", "4")):
            with self.subTest(address=address):
                cell = self.inputs[address]
                self.assertEqual((cell.data_type, cell.value), ("n", 1))
                self.assertNotIn("$", cell.number_format)
                self.assertFalse(cell.protection.locked)
                (rule,) = [rule for rule in self.inputs.data_validations.dataValidation if address in rule]
                self.assertEqual(rule.type, "list")
                self.assertIn("Leased" if address == "C4" else "Downside", rule.formula1)
                self.assertIn(upper_limit, rule.formula1)
                self.assertTrue(rule.showErrorMessage)
        display_coords = ("B4", "B5", "D4", "D5", "K6", "K7")
        for address in display_coords:
            self.assertTrue(self.inputs[address].protection.locked)
        self.assertEqual(self.inputs["C6"].value, "Assumption\nRead-only")
        formulas = {
            key: formula for key, formula in self.formulas.items() if key[0] == "Inputs" and key[1] in display_coords
        }
        display = compile_workbook(formulas, self.sheets)
        for deal, deal_column in zip(DEAL_PRESETS, "EFGHI", strict=True):
            for scenario, scenario_column in zip(SCENARIOS, "EFGH", strict=True):
                with self.subTest(deal=deal.deal_id, stress=scenario.scen_id):
                    values = display.evaluate(
                        self.literals | {("Inputs", "C4"): deal.deal_id, ("Inputs", "C5"): scenario.scen_id}
                    )
                    self.assertEqual(values[("Inputs", "B4")], f"Edit {deal_column}")
                    self.assertEqual(values[("Inputs", "B5")], f"Edit {scenario_column}")
                    self.assertIn(deal.short_label, values[("Inputs", "D4")])
                    self.assertIn(f"{scenario.scen_id}: {scenario.name}", values[("Inputs", "D5")])
        named = display.evaluate(self.literals | {("Inputs", "C4"): "Leased colo", ("Inputs", "C5"): "Downside"})
        self.assertEqual((named["Inputs", "B4"], named["Inputs", "B5"]), ("Edit F", "Edit G"))
        for invalid in (0, 2.5, 6, "2", "bad"):
            with self.subTest(invalid=invalid):
                values = display.evaluate(self.literals | {("Inputs", "C4"): invalid, ("Inputs", "C5"): invalid})
                self.assertEqual(values[("Inputs", "B4")], "Invalid ID")
                self.assertEqual(values[("Inputs", "B5")], "Invalid ID")

    def test_pricing_edit_flows_from_the_selected_source_to_summary(self) -> None:
        """A pricing edit in another deal's column cannot change the reviewed deal."""
        route = next(
            (cell.hyperlink for cell in self.inputs[2] if cell.value == "Committed chip-hour pricing"),
            None,
        )
        self.assertIsNotNone(route)
        row = self.inputs[route.location.split("!", 1)[1]].row
        model = compile_workbook(self.formulas, self.sheets)
        for deal_id in (1, 2):
            with self.subTest(deal_id=deal_id):
                values = model.evaluate(self.literals | {("Inputs", "C4"): deal_id, ("Inputs", f"F{row}"): 6.10})
                read_only = ("Inputs", f"C{row}")
                result = ("Summary", "I124")
                if deal_id == 2:
                    self.assertEqual(values[read_only], 6.10)
                    self.assertIn("$6.10", values[result])
                else:
                    self.assertEqual(values[read_only], self.base_values[read_only])
                    self.assertEqual(values[result], self.base_values[result])

    def test_setup_is_always_reachable_and_only_links_to_editable_sources(self) -> None:
        """Allow return from any edit, with no second set of inputs."""
        sheet = self.inputs
        self.assertEqual(sheet["A1"].hyperlink.location, "'Inputs'!A150")
        self.assertEqual(sheet["A150"].value, "Deal Setup")
        self.assertEqual(sheet["D1"].hyperlink.location, "'Sensitivities'!A90")
        self.assertEqual(sheet["B150"].hyperlink.location, "'Inputs'!A7")
        for cells in sheet.iter_rows(min_row=150, max_row=175, max_col=9):
            self.assertTrue(all(cell.protection.locked for cell in cells))
        for row in (154, *range(157, 176)):
            link = sheet[f"E{row}"]
            self.assertIn("HYPERLINK(\"#'Inputs'!\"", link.value)
            self.assertEqual(link.font.underline, "single")
            label = self.base_values["Inputs", link.coordinate]
            self.assertTrue(label.startswith("Edit "))
            self.assertFalse(sheet[label[5:]].protection.locked)
