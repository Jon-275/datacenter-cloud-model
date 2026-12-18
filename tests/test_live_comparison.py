"""A single selected property, five independent stress columns and one shared covenant window."""

from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from build_workbook import build_model_workbook  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from model_data import ScenarioSpec, run_model  # noqa: E402

SHEET = "Sensitivities"
DEBT = "Debt & Preferred"


class LiveComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        directory = TemporaryDirectory(prefix="live-comparison-")
        cls.addClassCleanup(directory.cleanup)
        cls.path = Path(directory.name) / "candidate.xlsx"
        cls.cached = build_model_workbook(cls.path)
        cls.literals, formulas, sheets = load_workbook_cells(cls.path)
        cls.compiled = compile_workbook(formulas, sheets)

    def test_same_deal_independent_model_all_modes_and_stresses(self) -> None:
        """All stresses use the selected property even when the selected stress changes."""
        for deal in range(1, 6):
            first, last = 2, 7
            values = self.compiled.evaluate(
                self.literals
                | {
                    ("Inputs", "C4"): deal,
                    ("Inputs", "C5"): "Delay",
                    (DEBT, "B51"): first,
                    (DEBT, "B52"): last,
                }
            )
            for scenario, col in enumerate("BCDE", 1):
                with self.subTest(deal=deal, stress=scenario):
                    result = run_model({"scenario_id": scenario}, deal_id=deal)
                    window = slice((first - 1) * 4, last * 4)
                    service = result["tot_debt_service"][window]
                    coverage = sum(result["cfads"][window]) / sum(service)
                    low, quarter = min(
                        (result["dscr"][i], i)
                        for i in range(window.start, window.stop)
                        if result["tot_debt_service"][i] > 0.05
                    )
                    expected = (
                        result["lev_irr"],
                        result["unlev_irr"],
                        sum(result["common_eq_issued"]),
                        max(result["propco_debt_end"] + result["ddtl_end"]),
                        coverage,
                        f"Q{quarter % 4 + 1} {2027 + quarter // 4}",
                        low,
                    )
                    for row, metric in enumerate(expected, 94):
                        value = values[SHEET, f"{col}{row}"]
                        if metric is None or isinstance(metric, str):
                            self.assertEqual(value, metric or "N/A")
                        else:
                            self.assertAlmostEqual(value, metric, delta=1e-6)
            for row, addr in enumerate(("I10", "I8", "I12", "I14", "I13"), 94):
                self.assertEqual(values[SHEET, f"E{row}"], values["Summary", addr])

    def test_custom_matches_edited_scenario_but_does_not_change_summary_or_snapshot(self) -> None:
        """A seven-input custom overlay matches independent edits in the Upside column."""
        edits = (0.97, -0.025, 1.07, 1, 1.1, 85, -0.11)
        modified = self.literals | {("Inputs", "E51"): 6.1}
        inputs = {("Inputs", f"F{i}"): v for i, v in enumerate(edits, 120)}
        custom = {(SHEET, f"F{i}"): v for i, v in enumerate(edits, 110)}
        before = self.compiled.evaluate(modified | inputs)
        after = self.compiled.evaluate(modified | inputs | custom)
        self.assertNotEqual(after[SHEET, "B94"], self.cached[SHEET, "B94"])
        for row in range(94, 101):
            self.assertEqual(before[SHEET, f"F{row}"], before[SHEET, f"B{row}"])
            self.assertEqual(after[SHEET, f"F{row}"], after[SHEET, f"C{row}"])
            self.assertEqual(before[SHEET, f"C{row}"], after[SHEET, f"C{row}"])
        for row, scale in enumerate((100, 100, 1, 1, 1), 94):
            change = (after[SHEET, f"F{row}"] - after[SHEET, f"B{row}"]) * scale
            self.assertAlmostEqual(after[SHEET, f"F{row + 8}"], change)
        self.assertEqual(before["Summary", "I10"], after["Summary", "I10"])
        self.assertEqual(after[SHEET, "D70"], self.cached[SHEET, "D70"])

    def test_missing_and_invalid_deal_terms_withhold_all_comparisons(self) -> None:
        """A missing, negative or text quote cannot turn into a valid-looking catalog return."""
        for price in (None, -1, "bad rate"):
            with self.subTest(price=price):
                values = self.compiled.evaluate(self.literals | {("Inputs", "E51"): price})
                self.assertEqual(values["Summary", "I10"], "N/A")
                self.assertEqual(values["Summary", "K29"], "N/A   /   N/A")
                self.assertEqual(values["Inputs", "D154"], "Check")
                self.assertEqual(values[SHEET, "B117"], "Check inputs")
                for address in ("B94", "D94", "F94", "C125"):
                    self.assertEqual(values[SHEET, address], "N/A")
        for edits in ({"E8": 1.5}, {"E9": 0, "E51": 6}, {"C4": 3, "G68": 1.5}, {"E143": 1.5}):
            with self.subTest(edits=edits):
                values = self.compiled.evaluate(
                    self.literals | {("Inputs", addr): value for addr, value in edits.items()}
                )
                self.assertEqual(values["Summary", "I10"], "N/A")
                self.assertEqual(values[SHEET, "B117"], "Check inputs")
        untouched = self.compiled.evaluate(self.literals | {("Inputs", "F51"): None})
        self.assertEqual(untouched[SHEET, "B94"], self.cached[SHEET, "B94"])

    def test_catalog_prices_required_only_when_used(self) -> None:
        """Check both generations before a catalog price can drive comparisons."""
        for cell, bad in (("W9", None), ("W9", -1), ("W9", "bad"), ("W10", None)):
            with self.subTest(cell=cell, bad=bad):
                edited = self.literals | {
                    ("Chip & Cooling Specs", cell): bad,
                    ("Inputs", "E10"): 5,
                    ("Inputs", "E15"): 1,
                }
                values = self.compiled.evaluate(edited)
                self.assertEqual(values["Inputs", "D154"], "Check")
                self.assertEqual(values["Summary", "E11"], "N/A")
                self.assertEqual(values[SHEET, "B117"], "Check inputs")
                override = self.compiled.evaluate(edited | {("Inputs", "E51"): 6.1})
                self.assertEqual(override["Inputs", "D154"], 6.1)
                self.assertEqual(override[SHEET, "B117"], "Ready")

    def test_invalid_pastes_and_covenant_exclusions(self) -> None:
        """A bad driver blocks only that scenario, while unavailable coverage has no change."""
        for coord, value in (("F110", 0), ("F111", None), ("F113", 1.5), ("F115", "5"), ("F116", True)):
            with self.subTest(coord=coord, value=value):
                values = self.compiled.evaluate(self.literals | {(SHEET, coord): value})
                self.assertEqual(values[SHEET, "F94"], "N/A")
                self.assertEqual(values[SHEET, "F102"], "N/A")
                self.assertEqual(values[SHEET, "B94"], self.cached[SHEET, "B94"])
                self.assertTrue(
                    any(
                        v == 1 and values.get(("Checks", "B" + cell[1:]), "").startswith(SHEET)
                        for (sheet, cell), v in values.items()
                        if sheet == "Checks" and cell.startswith("C")
                    )
                )
        for changes in ({(DEBT, "B51"): 8}, {("Inputs", "E93"): 0, ("Inputs", "E102"): 0}):
            values = self.compiled.evaluate(self.literals | changes)
            for col in "BCDEF":
                for row in (98, 99, 100, 106):
                    self.assertEqual(values[SHEET, f"{col}{row}"], "N/A")

            for row in range(125, 129):
                for col in "FG":
                    self.assertEqual(values[SHEET, f"{col}{row}"], "N/A")

    def test_invalid_standard_driver_does_not_taint_custom_or_other_scenarios(self) -> None:
        """Reject a blank pasted into a non-active, zero-permitted delta rather than using zero."""
        values = self.compiled.evaluate(self.literals | {("Inputs", "G121"): None})
        self.assertEqual(values[SHEET, "D94"], "N/A")
        self.assertEqual(values[SHEET, "D102"], "N/A")
        for col in "BCEF":
            self.assertEqual(values[SHEET, f"{col}94"], self.cached[SHEET, f"{col}94"])

    def test_invalid_active_selectors_never_display_live_results(self) -> None:
        """Reject a fractional ID even when INDEX would silently select a real deal."""
        for coord, value in (("C4", 1.5), ("C5", "bad"), ("C4", True), ("C5", False)):
            values = self.compiled.evaluate(self.literals | {("Inputs", coord): value})
            for col in "BCDEF":
                self.assertEqual(values[SHEET, f"{col}117"], "Check IDs")
                for row in (94, 96, 98, 102):
                    self.assertEqual(values[SHEET, f"{col}{row}"], "N/A")

    def test_ranked_shocks_change_one_driver_on_edited_base(self) -> None:
        """Compare a nonstandard Base and each separate shock to independent simulation."""
        edited = (1.08, 0.03, 1.04, 1, 0.94, 50.0, 0.03)
        values = self.compiled.evaluate(
            self.literals
            | {("Inputs", "C5"): "Downside"}
            | {("Inputs", f"E{row}"): x for row, x in enumerate(edited, 120)}
        )

        def metrics(drivers: tuple[float, ...]) -> tuple[float, float, float]:
            """Recalculate one temporary stress with the independent model."""
            with patch("model_data.get_scenario", return_value=ScenarioSpec(1, "Test", *drivers)):
                result = run_model()
            return (
                result["lev_irr"],
                sum(result["common_eq_issued"]),
                sum(result["cfads"][8:24]) / sum(result["tot_debt_service"][8:24]),
            )

        base = metrics(edited)
        impacts = {}
        for name, index, amount in (
            ("Selling price −15%", 0, edited[0] * 0.85),
            ("Utilization −10 pp", 1, edited[1] - 0.10),
            ("Service delay +2 quarters", 3, edited[3] + 2),
            ("Power tariff +10%", 4, edited[4] * 1.10),
        ):
            irr, equity, coverage = metrics(edited[:index] + (amount,) + edited[index + 1 :])
            impacts[name] = (irr, (irr - base[0]) * 100, equity - base[1], coverage, coverage - base[2])
        for rank, name in enumerate(sorted(impacts, key=lambda k: -abs(impacts[k][1])), 1):
            row = 124 + rank
            self.assertEqual(values[SHEET, f"A{row}"], name)
            self.assertEqual(values[SHEET, f"B{row}"], rank)
            for col, metric in zip("CDEFG", impacts[name], strict=True):
                self.assertAlmostEqual(values[SHEET, f"{col}{row}"], metric, delta=1e-6)

    def test_ranking_excludes_unsupported_and_out_of_bounds_shocks(self) -> None:
        """A landlord has no utilization stress and a seven-quarter Base cannot slip another two."""
        values = self.compiled.evaluate(self.literals | {("Inputs", "C4"): 4, ("Inputs", "E123"): 7})
        labels = {values[SHEET, f"A{r}"]: r for r in range(125, 129)}
        for label in ("Utilization −10 pp", "Service delay +2 quarters"):
            for col in "BCDEFG":
                self.assertEqual(values[SHEET, f"{col}{labels[label]}"], "N/A")

    def test_rank_by_funding_or_coverage(self) -> None:
        """Rerank by the requested metric and suppress unavailable ranks."""
        for metric, col in (("Equity", "E"), ("Coverage", "G")):
            values = self.compiled.evaluate(self.literals | {(SHEET, "B121"): metric})
            effects = [abs(values[SHEET, f"{col}{r}"]) for r in range(125, 129)]
            self.assertEqual(effects, sorted(effects, reverse=True))
        for changes in ({(SHEET, "B121"): "invalid"}, {(SHEET, "B121"): "Coverage", (DEBT, "B51"): 8}):
            values = self.compiled.evaluate(self.literals | changes)
            self.assertTrue(all(values[SHEET, f"B{row}"] == "N/A" for row in range(125, 129)))

    def test_leased_limits_and_delay(self) -> None:
        """Independently check every grid point and the brackets for both hurdles."""
        changes = {("Inputs", "C4"): 2, ("Inputs", "C5"): 3, ("Inputs", "F51"): 6.1}
        for driver, key, start, step in (
            ("Price", "price_mult", 0.4, 1.1 / 8),
            ("Power", "power_price_mult", 0, 3 / 8),
            ("Delay", "delay_quarters", 0, 1),
            ("Utilization", "spot_base_util", 0, 0.98 / 8),
        ):
            values = self.compiled.evaluate(self.literals | changes | {(SHEET, "B144"): driver})
            self.assertEqual(values[SHEET, "B133"], "Q3 2028")
            self.assertEqual(values[SHEET, "D133"], "Q3 2028")
            self.assertAlmostEqual(values["Summary", "I10"], 0.4202983318)
            for i in range(9):
                x = start + step * i
                terms = {"commit_rate_override_hr": 6.1}
                if driver == "Utilization":
                    model = run_model(terms | {key: x}, deal_id=2)
                else:
                    model = run_model(terms, deal_id=2, sensitivity=(key, x))
                equity = sum(model["common_eq_issued"])
                coverage = sum(model["cfads"][8:24]) / sum(model["tot_debt_service"][8:24])
                for col, metric in zip("BCD", (model["lev_irr"], coverage, equity), strict=True):
                    self.assertAlmostEqual(values[SHEET, f"{col}{155 + i}"], metric, delta=1e-6)
            if driver == "Price":
                for row, target in ((149, 0.2), (150, 1.25)):
                    self.assertEqual(values[SHEET, f"C{row}"], "Minimum")
                    for col in ("D", "E"):
                        point = values[SHEET, f"{col}{row}"]
                        model = run_model(terms, deal_id=2, sensitivity=("price_mult", point / 6.1))
                        result = (
                            model["lev_irr"]
                            if row == 149
                            else sum(model["cfads"][8:24]) / sum(model["tot_debt_service"][8:24])
                        )
                        self.assertEqual(result >= target, col == "D")
            if driver == "Delay":
                self.assertEqual(values[SHEET, "C150"], "Nonmonotone")
                self.assertEqual(values[SHEET, "B152"], 1)
                self.assertAlmostEqual(values[SHEET, "D156"], 848.996419819, delta=1e-6)

    def test_trial_overlays_preserve_edited_base_and_credit_years(self) -> None:
        """Apply a utilization test to a custom token Base with independent debt tests."""
        edits = (1.12, -0.04, 1.04, 1, 0.96, 75, -0.02)
        changes = {
            ("Inputs", "C4"): 3,
            ("Inputs", "C5"): "Delay",
            (SHEET, "B144"): "Utilization",
            (DEBT, "B51"): 2,
            (DEBT, "B52"): 7,
        } | {("Inputs", f"E{i}"): value for i, value in enumerate(edits, 120)}
        values = self.compiled.evaluate(self.literals | changes)
        self.assertEqual(values[SHEET, "A163"], 90)
        self.assertEqual(values[SHEET, "B145"], "%")
        scenario = ScenarioSpec(1, "Edited", edits[0], 0, *edits[2:])
        with patch("model_data.get_scenario", return_value=scenario):
            for row in (155, 161, 163):
                utilization = values[SHEET, f"A{row}"] / 100
                model = run_model({"inference_fleet_util": utilization}, deal_id=3)
                coverage = sum(model["cfads"][4:28]) / sum(model["tot_debt_service"][4:28])
                self.assertAlmostEqual(values[SHEET, f"C{row}"], coverage, delta=1e-6)
                self.assertAlmostEqual(values[SHEET, f"D{row}"], sum(model["common_eq_issued"]), delta=1e-6)

    def test_threshold_guards(self) -> None:
        """Do not coerce an invalid target, driver, landlord utilization or absent service to zero."""
        for edits, address, status in (
            ({(SHEET, "B144"): "Unknown"}, "C149", "Check inputs"),
            ({(SHEET, "D144"): None}, "C149", "Check inputs"),
            ({(SHEET, "F144"): -1}, "C151", "Check inputs"),
            ({("Inputs", "C4"): 4, (SHEET, "B144"): "Utilization"}, "C149", "Unsupported"),
            ({(DEBT, "B51"): 8}, "C150", "Unavailable"),
        ):
            values = self.compiled.evaluate(self.literals | edits)
            self.assertEqual(values[SHEET, address], status)
            self.assertEqual(values[SHEET, "D" + address[1:]], "N/A")
            if status == "Check inputs":
                self.assertTrue(
                    any(
                        value == 1 and values.get(("Checks", "B" + coord[1:]), "").startswith(SHEET)
                        for (sheet, coord), value in values.items()
                        if sheet == "Checks" and coord.startswith("C")
                    )
                )

    def test_navigation_validation_and_protection(self) -> None:
        """Exactly seven editable Custom cells carry the same rules as their Inputs counterparts."""
        book = load_workbook(self.path)
        self.addCleanup(book.close)
        sheet = book[SHEET]
        self.assertEqual(sheet["E1"].hyperlink.location, "'Sensitivities'!A90")
        self.assertEqual(sheet["G1"].hyperlink.location, "'Sensitivities'!A120")
        self.assertEqual(sheet["A132"].hyperlink.location, "'Sensitivities'!A90")
        self.assertEqual(sheet["C120"].hyperlink.location, "'Sensitivities'!A142")
        for cell in ("B121", "B144", "D144", "F144"):
            self.assertFalse(sheet[cell].protection.locked)
            self.assertTrue(any(cell in dv for dv in sheet.data_validations.dataValidation))
        self.assertTrue(sheet.protection.sheet)
        for tab in (sheet, book["Valuation & Returns"]):
            self.assertTrue(tab.row_dimensions[tab.max_row].hidden)
            self.assertEqual(tab.row_dimensions[tab.max_row].outlineLevel, 1)
            self.assertTrue(tab.print_area)
            self.assertTrue(tab.protection.sheet)
            self.assertTrue(all(c.protection.locked and not c.protection.hidden for c in tab[tab.max_row]))
        self.assertEqual(
            {
                cell.coordinate
                for row in sheet.iter_rows(min_row=90, max_row=117, max_col=7)
                for cell in row
                if not cell.protection.locked
            },
            {f"F{i}" for i in range(110, 117)},
        )
        for i in range(7):
            source = next(d for d in book["Inputs"].data_validations.dataValidation if f"E{120 + i}" in d)
            target = next(d for d in sheet.data_validations.dataValidation if f"F{110 + i}" in d)
            for attr in ("type", "operator", "formula1", "formula2", "allowBlank"):
                self.assertEqual(getattr(source, attr), getattr(target, attr))
