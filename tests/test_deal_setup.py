"""Deal Setup projects a single selected source and never infers evidence from edits."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from contracts import WorkbookRegistry  # noqa: E402
from deal_setup import build_deal_setup  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from sheets_core import build_assumptions_sheet, build_chip_cooling_specs_sheet  # noqa: E402
from workbook_navigation import build_preset_status  # noqa: E402


class DealSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Compile just the input, hardware and setup formulas for repeated edits."""
        wb = Workbook()
        cls.addClassCleanup(wb.close)
        reg = WorkbookRegistry()
        ref = {"reg": reg}
        build_assumptions_sheet(wb, ref)
        build_chip_cooling_specs_sheet(wb, ref)
        build_preset_status(wb, ref)
        cls.sources = reg.entry_cells("Inputs")
        build_deal_setup(wb, ref)
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / "setup.xlsx"
            wb.save(path)
            cls.literals, formulas, sheets = load_workbook_cells(path)
        cls.model = compile_workbook(formulas, sheets)

    def case(self, **changes: object) -> dict[str, object]:
        """Apply source edits and read the projected Inputs view."""
        values = self.model.evaluate(self.literals | {("Inputs", addr): value for addr, value in changes.items()})
        return {addr: val for (sheet, addr), val in values.items() if sheet == "Inputs"}

    def test_terms_follow_the_selected_source_and_stress(self) -> None:
        """All nineteen terms lead to distinct, editable sources in this deal."""
        for deal, col in enumerate("EFGHI", 1):
            for stress, scenario_col in enumerate("EFGH", 1):
                with self.subTest(deal=deal, stress=stress):
                    view = self.case(C4=deal, C5=stress)
                    self.assertEqual(view["E154"], f"Edit {scenario_col}120")
                    self.assertEqual(view["F154"], "Sample")
                    targets = set()
                    for row in range(157, 176):
                        link = view[f"E{row}"]
                        self.assertTrue(link.startswith(f"Edit {col}"))
                        source = link[5:]
                        self.assertIn(source, self.sources)
                        targets.add(source)
                        self.assertEqual(view[f"D{row}"], "Sample")
                        self.assertEqual(view[f"C{row}"], view[source])
                    self.assertEqual(len(targets), 19)

    def test_opening_rate_tracks_catalog_override_token_mix_and_rent(self) -> None:
        """A change of mode in the same column must change prices, units and links."""
        for mode, unit, source, effective in (
            (1, "$/chip-hour", "E51", "C52"),
            (2, "$/chip-hour", "E51", "C52"),
            (3, "$/1M tokens", "E65", "C73"),
            (4, "$/kW-month", "E44", None),
        ):
            with self.subTest(mode=mode):
                view = self.case(E8=mode, C5=3, G120=0.82, E65=2.1, E44=168, E51=6.1)
                self.assertIn(unit, view["A154"])
                self.assertEqual(view["E158"], f"Edit {source}")
                self.assertEqual(view["D158"], "Changed")
                self.assertEqual(view["F154"], "Changed")
                self.assertEqual(view["C154"], 0.82)
                self.assertAlmostEqual(view["D154"], view[effective] if effective else 168 * 0.82)
                self.assertAlmostEqual(view["B154"] * view["C154"], view["D154"])
        catalog = self.case(E51=0, C5=2)
        self.assertIn("catalog", catalog["D152"].lower())
        self.assertAlmostEqual(catalog["B154"], self.literals["Chip & Cooling Specs", "W9"])
        self.assertAlmostEqual(catalog["D154"], catalog["C52"])

    def test_changes_are_scoped_and_separate_from_evidence(self) -> None:
        """An inactive edit is invisible and a changed price remains unverified."""
        original = self.case(F51=6.1, F120=0.81)
        changed = self.case(E51=6.1, E120=0.81)
        self.assertEqual((original["D158"], original["F154"]), ("Sample", "Sample"))
        self.assertEqual((changed["D158"], changed["F154"]), ("Changed", "Changed"))
        self.assertIn("evidence", changed["D155"].lower())
        self.assertEqual(changed["D155"], original["D155"])

    def test_bad_selectors_do_not_suggest_a_rate_or_source(self) -> None:
        """No fallback price or edit link to another deal on an invalid selection."""
        for edits in ({"C4": 6}, {"C5": 2.5}, {"E8": 5}, {"E120": 0}):
            with self.subTest(edits=edits):
                view = self.case(**edits)
                self.assertEqual(view["D154"], "Check")
                if "E120" not in edits:
                    self.assertEqual(view["E158"], "")

    def test_named_choices_route_to_same_cells_as_numeric_ids(self) -> None:
        """A first-time user can navigate without learning selector numbers."""
        for deal, label in enumerate(("Self-build", "Leased colo", "Token sales", "Landlord", "Retrofit"), 1):
            for stress, name in enumerate(("Base", "Upside", "Downside", "Delay"), 1):
                with self.subTest(deal=label, stress=name):
                    named = self.case(C4=label, C5=name)
                    numbered = self.case(C4=deal, C5=stress)
                    for address in ("A154", "D154", "E154", "E158", "C174"):
                        self.assertEqual(named[address], numbered[address])

    def test_pasted_bad_pricing_is_flagged_without_hiding_the_edit_link(self) -> None:
        """Invalid commercial terms cannot silently resolve to a fallback price."""
        for edits in ({"E51": -1}, {"E9": 0}, {"C4": 3, "G68": 1.5}, {"C4": 4, "H44": -1}):
            with self.subTest(edits=edits):
                view = self.case(**edits)
                self.assertEqual((view["B154"], view["D154"]), ("Check", "Check"))
                self.assertTrue(view["E158"].startswith("Edit "))
        self.assertEqual(self.case(C5="invalid")["H157"], "Self-build")

    def test_each_visible_field_tracks_its_own_baseline(self) -> None:
        """Editing a source changes its own status and leaves unrelated terms unchanged."""
        for deal in range(1, 6):
            baseline = self.case(C4=deal)
            for row in range(157, 176):
                source = baseline[f"E{row}"][5:]
                with self.subTest(deal=deal, source=source):
                    value = baseline[source]
                    replacement = 0.123 if source[1:] in ("112", "114", "46") else 2 if value == 1 else 1
                    view = self.case(C4=deal, **{source: replacement})
                    self.assertEqual(view[f"D{row}"], "Changed")
                    if row != 157:
                        self.assertEqual(view[f"C{row}"], replacement)
                        other = 158 if row != 158 else 159
                        self.assertEqual(view[f"D{other}"], "Sample")

    def test_blank_input_is_distinct_from_a_zero_override(self) -> None:
        """An empty quote must never silently select catalog pricing."""
        view = self.case(E51=None)
        self.assertEqual((view["C158"], view["D154"]), ("Check", "Check"))
        self.assertEqual(view["E158"], "Edit E51")
