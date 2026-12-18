"""Regression coverage for workbook decision and schedule evidence views."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import load_workbook

from test_report_structure import build_model_workbook, compile_workbook, load_workbook_cells, q_col
from report_spec import REPORT_CHARTS, SOURCE_COL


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

    def test_optional_sources_and_portfolio_switch_pastes(self) -> None:
        """Invalid optional entries need attention even though the economics are unchanged."""
        baseline = self.compiled.evaluate(self.literals)
        self.assertEqual(baseline["Checks", "D16"], "PASS")
        for address, value in (("E178", "A" * 81), ("F182", -1), ("E182", "Unknown"), ("G899", "  "), ("D182", "bad")):
            with self.subTest(address=address):
                edited = self.compiled.evaluate(self.literals | {("Inputs", address): value})
                self.assertEqual(edited["Checks", "D16"], "FAIL")
                self.assertEqual(edited["Checks", "D18"], "AUDIT FAIL")
                self.assertEqual(edited["Summary", "E8"], baseline["Summary", "E8"])
        sheet = "Corporate Roll-Up"
        cleared = self.compiled.evaluate(self.literals | {(sheet, "D6"): None})
        self.assertEqual(cleared["Checks", "D16"], "FAIL")
        for switch, expected in ((None, "Check inputs"), (0, "Disabled")):
            edited = self.compiled.evaluate(self.literals | {(sheet, "B6"): switch})
            self.assertEqual(edited[sheet, "N6"], expected)

    def test_analyst_links_between_edit_results_and_evidence(self) -> None:
        """Keep the edit, check and comparison loop in each first view."""
        for sheet, address, target in (
            ("Inputs", "A3", "'Checks'!A20"),
            ("Inputs", "D1", "'Sensitivities'!A90"),
            ("Summary", "B1", "'Checks'!A20"),
            ("Summary", "D1", "'Sensitivities'!A90"),
            ("Sensitivities", "F68", "'Summary'!B1"),
            ("Pre-NTP & Queue Security", "E3", "'Pre-NTP & Queue Security'!A53"),
            ("Pre-NTP & Queue Security", "A57", "'Pre-NTP & Queue Security'!A23"),
        ):
            with self.subTest(sheet=sheet, address=address):
                self.assertEqual(self.book[sheet][address].hyperlink.location, target)
        debt = self.book["Debt & Preferred"]
        bridge = self.book["Checks"]["B15"].hyperlink.location
        self.assertEqual(self.book["Summary"]["B85"].hyperlink.location, bridge)
        heading = debt[bridge.split("!")[-1]].row
        self.assertEqual(debt[f"C{heading + 1}"].value, "Combined CFADS ($M)")
        self.assertEqual(debt[f"D{heading + 1}"].value, "Combined cash debt service ($M)")

    def test_invalid_inputs_withhold_the_entire_accelerator_row(self) -> None:
        """Do not print a plausible SKU or partial MW alongside unavailable forecasts."""
        for address, value in (("E23", None), ("E9", 3.5), ("E11", -3), ("C5", None), ("E51", -1)):
            with self.subTest(address=address):
                result = self.compiled.evaluate(self.literals | {("Inputs", address): value})
                self.assertEqual(result["Checks", "D18"], "AUDIT FAIL")
                for col in "BDEFGHI":
                    self.assertEqual(result["Summary", f"{col}52"], "N/A")
                for row in range(42, 50):
                    self.assertEqual(result["Summary", f"H{row}"], "N/A")
                self.assertNotIn("MW", result["Summary", "B4"])
                for banner in ("B5", "B75", "B148"):
                    self.assertIn("AUDIT FAIL", result["Summary", banner])
                    self.assertNotIn("PASS", result["Summary", banner])
                for chart in REPORT_CHARTS:
                    for row in range(chart.row + 1, chart.row + len(chart.series) + 1):
                        for column in range(SOURCE_COL, SOURCE_COL + chart.count):
                            plotted = self.book["Summary"].cell(row, column).coordinate
                            self.assertEqual(result["Summary", plotted], "", plotted)
        restored = self.compiled.evaluate(self.literals)
        self.assertEqual(restored["Summary", "B52"], "GB300")
        self.assertAlmostEqual(restored["Summary", "D52"], 100.0)

    def test_printed_comparison_keeps_the_offer_when_the_report_changes(self) -> None:
        """Tie both columns to separate active cases, including the peak and weakest quarters."""
        inputs = self.literals | {("Inputs", "C4"): 2, ("Inputs", "F51"): 6.10}
        report = self.compiled.evaluate(inputs | {("Inputs", "C5"): 4})
        self.assertIn("Delay", report["Summary", "B2"])
        for col, scenario in (("D", 1), ("F", 3)):
            active = self.compiled.evaluate(inputs | {("Inputs", "C5"): scenario})
            for row, source in ((16, "I10"), (17, "I8"), (18, "I12"), (19, "I14"), (21, "I13")):
                self.assertAlmostEqual(report["Summary", f"{col}{row}"], active["Summary", source])
            self.assertIn(report["Summary", f"{col}20"], active["Summary", "B14"])
            low = active["Debt & Preferred", "C54"]
            quarter = active["Debt & Preferred", "B54"]
            self.assertEqual(report["Summary", f"{col}22"], f"{low:.2f}x in {quarter}")
        for row, expected in ((16, -42.83), (18, 451.0)):
            self.assertAlmostEqual(report["Summary", f"H{row}"], expected, places=2 if row == 16 else 1)
        self.assertEqual(report["Summary", "F15"], "Downside · no delay")
        self.assertIn("One change to Base at a time", report["Summary", "B23"])
        delayed = self.compiled.evaluate(inputs | {("Inputs", "G123"): 2})
        self.assertEqual(delayed["Summary", "F15"], "Downside · 2Q delay")
        missing = self.compiled.evaluate(inputs | {("Inputs", "G123"): None})
        self.assertEqual(missing["Summary", "F15"], "Downside · check")
        for rank in (125, 126):
            self.assertIn(report["Sensitivities", f"A{rank}"], report["Summary", "B23"])
        cash = self.compiled.evaluate(self.literals | {("Inputs", "E93"): 0, ("Inputs", "E102"): 0})
        for row in (20, 21, 22):
            for col in ("D", "F"):
                self.assertEqual(cash["Summary", f"{col}{row}"], "N/A")
        self.assertEqual(cash["Summary", "H21"], "N/A")
        heading = int(self.book["Checks"]["B24"].hyperlink.location.split("!A")[1])
        self.assertEqual(cash["Checks", f"D{heading + 4}"], "N/A")
        invalid = self.compiled.evaluate(inputs | {("Inputs", "F51"): None})
        for cell in ("E12", "E13", "I10", "E54", "I57", "I46", "I48", "E82", "I93"):
            self.assertEqual(invalid["Summary", cell], "N/A", cell)
        self.assertIn("Input validity", invalid["Checks", f"A{heading + 1}"])

    def test_live_case_and_diligence(self) -> None:
        """One named selection must feed the summary, live deltas and action list."""
        named = self.compiled.evaluate(
            self.literals | {("Inputs", "C4"): "Leased colo", ("Inputs", "C5"): "Downside", ("Inputs", "F51"): 6.10}
        )
        self.assertAlmostEqual(named["Summary", "I10"], 0.420298, places=5)
        self.assertAlmostEqual(named["Summary", "D16"], 0.8486, places=4)
        self.assertEqual(named["Summary", "F16"], named["Summary", "I10"])
        self.assertIn("Downside", named["Corporate Roll-Up", "A12"])
        checks = self.book["Checks"]
        target = checks["B24"].hyperlink.location.split("!")[-1]
        start = checks[target].row
        self.assertEqual(named["Checks", target], "Due diligence")
        self.assertIn("host", str(named["Checks", f"E{start + 5}"]).lower())
        self.assertIn("Review", str(named["Checks", f"A{start + 5}"]))
        self.assertEqual(named["Checks", "D16"], "PASS")
        self.assertEqual(named["Inputs", "G2"], "Custom assumptions")
        self.assertEqual(named["Checks", "D18"], "PASS")
        bad = self.compiled.evaluate(self.literals | {("Inputs", "E120"): "bad rate"})
        self.assertEqual(bad["Checks", "D16"], "FAIL")
        self.assertEqual(bad["Summary", "I10"], "N/A")
        self.assertEqual(bad["Inputs", "D154"], "Check")
        self.assertIn("Downside", named["Summary", "B2"])
        self.assertIn("Leased", named["Checks", "D3"])

    def test_scoped_pass_can_coexist_with_open_reviews_and_modeled_adjustments(self) -> None:
        """Put site and engineering decisions directly below the scoped verdict."""
        checks = self.book["Checks"]
        self.assertEqual(checks["B18"].value, "Model integrity and required debt coverage")
        values = self.compiled.evaluate(self.literals | {("Inputs", "C4"): 5, ("Inputs", "C5"): 4})
        self.assertEqual(values[("Checks", "D18")], "PASS")
        self.assertIn("site air review", values[("Checks", "C21")].lower())
        self.assertIn("Q5", values[("Checks", "C22")])
        self.assertIn("Q25", values[("Checks", "C23")])
        leased = self.compiled.evaluate(self.literals | {("Inputs", "C4"): 2})
        self.assertIn("host", leased[("Checks", "C21")].lower())
        self.assertEqual(leased[("Checks", "D14")], "REVIEW HOST SLAB")
        self.assertIn("Obtain rack and floor ratings from the host", leased[("Checks", "C23")])
        tenant = self.compiled.evaluate(
            self.literals | {("Inputs", "C4"): 4, ("Inputs", "H9"): 5, ("Inputs", "H11"): 1, ("Inputs", "H24"): 2}
        )
        self.assertEqual(tenant[("Checks", "D13")], "REVIEW TENANT COOLING")
        self.assertIn("with the tenant", tenant[("Checks", "C22")])
        unsupported = self.compiled.evaluate(
            self.literals
            | {
                ("Inputs", "E9"): 1,
                ("Inputs", "E11"): 1,
                ("Chip & Cooling Specs", "F6"): 1800.01,
                ("Chip & Cooling Specs", "Q6"): 50_000,
                ("Chip & Cooling Specs", "R6"): 100,
            }
        )
        self.assertEqual(unsupported[("Checks", "D13")], "FAIL")
        self.assertIn("Resolve unsupported rack cooling", unsupported[("Checks", "C22")])

    def test_custom_caption_tracks_only_selected_source_edits_and_clears_on_restore(self) -> None:
        """Detect a source edit, preserve the fixed comparator, and restore the preset display."""
        selected = {("Inputs", "C4"): 2, ("Inputs", "C5"): 3, ("Sensitivities", "B66"): 2}
        baseline = self.compiled.evaluate(self.literals | selected)
        self.assertNotIn("Custom assumptions", baseline[("Summary", "B2")])
        for sheet, address, edit in (
            ("Inputs", "F51", 6.10),
            ("Inputs", "G120", 0.82),
            ("Pre-NTP & Queue Security", "F23", 1),
            ("Chip & Cooling Specs", "W9", 6.50),
        ):
            with self.subTest(sheet=sheet, address=address):
                custom = self.compiled.evaluate(self.literals | selected | {(sheet, address): edit})
                for destination in (("Summary", "B2"), ("Summary", "B109"), ("Sensitivities", "B67")):
                    self.assertIn("Custom assumptions", custom[destination])
                self.assertEqual(custom[("Sensitivities", "D72")], baseline[("Sensitivities", "D72")])
        custom = self.compiled.evaluate(self.literals | selected | {("Inputs", "F51"): 6.10})
        self.assertEqual(custom[("Summary", "I124")], "$5.185 / $5.185")
        inactive = {
            ("Inputs", "E51"): 6.10,
            ("Inputs", "F120"): 1.15,
            ("Pre-NTP & Queue Security", "E23"): 1,
            ("Chip & Cooling Specs", "W6"): 6.50,
        }
        restored = self.compiled.evaluate(self.literals | selected | inactive)
        self.assertEqual(restored[("Summary", "B2")], baseline[("Summary", "B2")])
        invalid = self.compiled.evaluate(self.literals | selected | {("Inputs", "C5"): "bad", ("Inputs", "F51"): 6.10})
        self.assertIn("Invalid", invalid[("Summary", "B2")])
        self.assertIn("Check", invalid["Summary", "B3"])
        self.assertEqual(invalid["Summary", "I10"], "N/A")
        self.assertEqual(invalid["Checks", "D16"], "FAIL")
        self.assertNotIn("Custom assumptions", invalid[("Summary", "B2")])

    def test_open_diligence_and_engineering_evidence_are_reachable(self) -> None:
        """Carry readable case and exception context to the owning schedules."""
        checks = self.book["Checks"]
        summary = self.book["Summary"]
        air_check = summary["B6"].hyperlink.location.split("!")[-1]
        self.assertEqual(checks[air_check].value, "Air planning screen")
        for flag in ("B13", "B14"):
            self.assertIn("'Chip & Cooling Specs'!", checks[flag].hyperlink.location)
        self.assertGreaterEqual(summary.row_dimensions[6].height, summary["K6"].font.sz + 2)
        for addr in ("K37", "K73", "K109"):
            self.assertEqual(summary[addr].hyperlink.location, "'Summary'!B2")
        for deal, stress, air, case_word in (
            (1, 1, "Site air review required", "Base"),
            (2, 1, "Get emissions data from the site host", "Base"),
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
        review = self.compiled.evaluate(self.literals | {("Inputs", "C5"): 3, ("Inputs", "G120"): 0.4})
        self.assertIn("DSCR: REVIEW", review[("Summary", "B5")])
        self.assertIn("cash debt service", review[("Summary", "B85")])

    def test_sponsor_and_lender_evidence_reconcile_with_live_schedules(self) -> None:
        """Show exit cash flows and the debt-peak ratios for the same active case."""
        debt = "Debt & Preferred"
        ltv = self._find_row(debt, "Debt / net PP&E")
        rpo = self._find_row(debt, "RPO / GPU debt")
        base = self.compiled.evaluate(self.literals)
        self.assertAlmostEqual(base[(debt, f"D{ltv}")], base[(debt, "V38")])
        self.assertAlmostEqual(base[(debt, f"D{rpo}")], base[(debt, "V39")])
        for evidence_row, schedule_row in ((ltv, 38), (rpo, 39)):
            peak = base[(debt, f"C{evidence_row}")]
            quarter = next(q for q in range(1, 41) if base[(debt, f"{q_col(q)}{schedule_row}")] == peak)
            label = base[(debt, f"{q_col(quarter)}4")].replace("'", " 20")
            self.assertEqual(base[(debt, f"B{evidence_row}")], label)
        returns = "Valuation & Returns"
        exit_row = self._find_row(returns, "Net common equity exit proceeds")
        terminal_row = self._find_row("Inputs", "Neocloud / Token Terminal EV/EBITDA Multiple")
        revised = self.compiled.evaluate(
            self.literals | {("Inputs", f"E{terminal_row}"): float(self.literals[("Inputs", f"E{terminal_row}")]) + 1}
        )
        self.assertAlmostEqual(base[(returns, f"C{exit_row}")], base[(returns, "D14")])
        self.assertAlmostEqual(revised[(returns, f"C{exit_row}")], revised[(returns, "D14")])
        self.assertGreater(revised[(returns, f"C{exit_row}")], base[(returns, f"C{exit_row}")])
        self.assertGreater(revised[("Summary", "I10")], base[("Summary", "I10")])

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

    def test_phase_handoff_uses_actual_effective_capacity_and_utility_power(self) -> None:
        """Keep the prerequisite basis explicit and reconcile each live RFS quarter."""
        sheet = "Capacity & Power"
        first = self._find_row(sheet, "Phase 1")
        for stress, base_quarters, effective_quarters in (
            (1, (3, 5, 8), (3, 5, 8)),
            (4, (3, 5, 8), (5, 7, 10)),
        ):
            with self.subTest(stress=stress):
                values = self.compiled.evaluate(self.literals | {("Inputs", "C5"): stress})
                for offset, (original, actual, cumulative, facility) in enumerate(
                    zip(base_quarters, effective_quarters, (25, 60, 100), (28.5, 68.4, 114.0), strict=True)
                ):
                    row = first + offset
                    self.assertEqual(
                        values[(sheet, f"B{row}")], values[(sheet, f"{q_col(original)}4")].replace("'", " 20")
                    )
                    self.assertEqual(
                        values[(sheet, f"C{row}")], values[(sheet, f"{q_col(actual)}4")].replace("'", " 20")
                    )
                    self.assertEqual(values[(sheet, f"E{row}")], cumulative)
                    self.assertAlmostEqual(values[(sheet, f"F{row}")], facility)
                self.assertIn("Lead-time start unspecified", values[(sheet, f"A{first - 2}")])
                window = values[(sheet, f"A{first + 3}")]
                if stress == 1:
                    self.assertIn("Phase 1 uses 3 of 4 planned build quarters", window)
                else:
                    self.assertEqual(window, "Full build duration fits for active phases.")
        inactive = self.compiled.evaluate(self.literals | {("Inputs", "E23"): 0})
        self.assertEqual(inactive[(sheet, f"C{first}")], "Inactive")
        self.assertEqual(inactive[(sheet, f"D{first}")], 0)

    def test_active_billing_basis_and_report_use_reconciled_mode_values(self) -> None:
        """Keep token components additive and landlord economics out of compute margins."""
        sheet = "Unit Economics"
        for deal, basis in ((1, "Chip-hour"), (2, "Chip-hour"), (3, "Million blended tokens"), (4, "kW-month")):
            with self.subTest(deal=deal):
                values = self.compiled.evaluate(self.literals | {("Inputs", "C4"): deal})
                self.assertIn(basis, values[(sheet, "H18")])
                if deal == 4:
                    self.assertIn("rent", values[("Summary", "B42")].lower())
                    self.assertIn("NOI", values[("Summary", "B44")])
                    self.assertEqual(values[(sheet, "I25")], "N/A")
                    continue
                components = sum(values[("Summary", f"E{row}")] for row in (42, 43, 44))
                self.assertAlmostEqual(components, values[("Summary", "E45")], places=10)
                self.assertAlmostEqual(components, values[(sheet, "I22")], places=10)
                self.assertAlmostEqual(values[(sheet, "I24")], values[("Summary", "E46")] - values[("Summary", "E45")])
                if deal == 3:
                    self.assertTrue(all(values[("Summary", f"D{row}")] == "$/1M Tok" for row in (42, 43, 44)))
