"""Unit tests for Pre-NTP & Queue Security physics/accounting and 17-tab Corporate Roll-Up Excel parity."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from typing import Any
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from contracts import DEAL_PRESETS, TAB_ORDER, compute_active_digest  # noqa: E402
from build_workbook import build_model_workbook  # noqa: E402
from corporate_engine import DEFAULT_CORPORATE_SLOTS, DEFAULT_HOLDCO, run_corporate_portfolio  # noqa: E402
from excel_eval import CompiledWorkbook, compile_workbook, load_workbook_cells  # noqa: E402
from input_validation import expand_sqref  # noqa: E402
from model_data import DEFAULT_INPUTS, run_model  # noqa: E402
from xl_styles import q_col  # noqa: E402


class PreNtpAndCorporateRollupSheetTests(unittest.TestCase):
    def test_numbered_profiles_match_the_same_active_40_quarter_case(self) -> None:
        """Recalculate the candidate's live profile rows across every deal and stress."""
        with TemporaryDirectory() as temporary:
            candidate = Path(temporary) / "model.xlsx"
            build_model_workbook(candidate)
            literals, formulas, sheets = load_workbook_cells(candidate)
        compiled = compile_workbook(formulas, sheets)
        sheet = "Corporate Roll-Up"
        active_rows = {
            str(label).split(" — ")[0]: int(address[1:])
            for (tab, address), label in literals.items()
            if tab == sheet and address.startswith("A") and str(label).endswith("[0: Active Schedule]")
        }
        money_tolerance = 0.01
        closing_balances = {
            "Ending Cash Utility & Queue Escrow",
            "Ending Non-Recourse SPV Debt + Preferred",
            "Ending Campus Book Tax Loss Carryforward",
            "Ending Campus Cash Tax Loss Carryforward",
        }
        for stress in range(1, 5):
            for deal in range(1, 6):
                with self.subTest(stress=stress, deal=deal):
                    values = compiled.evaluate(literals | {("Inputs", "C4"): deal, ("Inputs", "C5"): stress})
                    for name, row in active_rows.items():
                        for year, column in enumerate("EFGHIJKLMN"):
                            active = values[sheet, f"{column}{row}"]
                            self.assertAlmostEqual(
                                active,
                                values[sheet, f"{column}{row + deal}"],
                                delta=money_tolerance,
                                msg=f"{name} in column {column}",
                            )
                            if name.startswith(("Active Critical IT MW", "Campus Net Terminal Equity Value")):
                                continue
                            quarters = range(year * 4 + 1, year * 4 + 5)
                            live = [values[sheet, f"{q_col(q)}{row}"] for q in quarters]
                            numbered = [values[sheet, f"{q_col(q)}{row + deal}"] for q in quarters]
                            np.testing.assert_allclose(numbered, live, rtol=0.0, atol=money_tolerance, err_msg=name)
                            roll_up = live[-1] if name in closing_balances else sum(live)
                            self.assertAlmostEqual(active, roll_up, delta=money_tolerance, msg=name)

        revenue = active_rows["Annual GAAP Revenue (100 MW Base)"]
        base = compiled.evaluate(literals)
        edited = compiled.evaluate(literals | {("Inputs", "F51"): 6.10})
        edited_active = compiled.evaluate(literals | {("Inputs", "F51"): 6.10, ("Inputs", "C4"): 2})
        self.assertEqual(edited[sheet, f"D{revenue + 1}"], base[sheet, f"D{revenue + 1}"])
        self.assertNotAlmostEqual(edited[sheet, f"D{revenue + 2}"], base[sheet, f"D{revenue + 2}"], delta=0.01)
        self.assertAlmostEqual(edited[sheet, f"D{revenue + 2}"], edited_active[sheet, f"D{revenue}"], delta=0.01)

    def test_workbook_and_python_portfolios_use_the_same_quarters(self) -> None:
        """Compare cash flows, equity NPV, and signed ownership attribution on the same basis."""
        with TemporaryDirectory() as temporary:
            candidate = Path(temporary) / "model.xlsx"
            build_model_workbook(candidate)
            self._check_portfolio_lists(candidate)
            literals, formulas, sheets = load_workbook_cells(candidate)
        compiled = compile_workbook(formulas, sheets)
        sheet = "Corporate Roll-Up"
        labels = {
            label: int(address[1:])
            for (tab, address), label in literals.items()
            if tab == sheet and address.startswith(("A", "E")) and address[1:].isdigit()
        }
        self._check_portfolio_sources(compiled, literals)
        self._check_named_portfolio(compiled, literals, labels)
        row_by_key = {
            "corp_total_rev_m": "Total Consolidated Corporate Revenue",
            "corp_adj_ebitda_m": "Consolidated Corporate Adjusted EBITDA",
            "corp_cash_tax_m": "Consolidated Corporate Cash Income Taxes",
            "corp_net_inc_parent_m": "Consolidated Net Income Attributable to Parent",
            "corp_fcfe_vec": "Total Corporate Equity Cash Flow (incl. FY36 Terminal Exit)",
            "jv_equity_income_m": "Memo: After-Tax Equity in Earnings of Unconsolidated JVs",
            "parent_cash_m": "Parent cash before sale",
            "parent_calls_m": "Parent common contributions",
            "parent_dist_m": "Parent common distributions",
            "parent_flow_m": "Parent cash before funding",
            "convert_draw_m": "HoldCo note draw",
            "cash_residual_m": "Cash bridge difference",
            "net_nol_dta_m": "Net NOL deferred tax asset",
            "corp_tax_expense_m": "Book tax expense",
            "nol_end_m": "Ending Corporate Federal NOL Carryforward Pool",
            "net_restr_cash_end_m": "Net Trapped Corporate Utility Restricted Cash",
        }
        balance_keys = {"parent_cash_m", "net_nol_dta_m", "nol_end_m", "net_restr_cash_end_m"}
        disabled = {(sheet, f"B{row}"): 0 for row in range(7, 11)}
        for mode, stake in ((0, 1.0), (1, 1.0), (2, 0.60), (3, 0.25)):
            with self.subTest(mode=mode):
                if mode:
                    archetype = 4 if mode == 3 else 1
                    slot = {
                        (sheet, "D6"): archetype,
                        (sheet, "E6"): 1,
                        (sheet, "F6"): 100.0,
                        (sheet, "I6"): mode,
                        (sheet, "J6"): stake,
                    }
                    edits = disabled | slot
                    portfolio = (
                        replace(
                            DEFAULT_CORPORATE_SLOTS[0],
                            archetype_id=archetype,
                            dc_count=1,
                            mw_per_dc=100.0,
                            consolidation_mode=mode,
                            sponsor_stake_pct=stake,
                        ),
                    )
                else:
                    edits = {}
                    portfolio = DEFAULT_CORPORATE_SLOTS
                view = compiled.evaluate(literals | edits)
                result = run_corporate_portfolio(portfolio, DEFAULT_HOLDCO)
                for key, label in row_by_key.items():
                    row = labels[label]
                    actual = [view[sheet, f"{q_col(q)}{row}"] for q in range(1, 41)]
                    np.testing.assert_allclose(actual, result[key], rtol=0.0, atol=0.01, err_msg=label)
                    yearly = result[key][3::4] if key in balance_keys else result[key].reshape(10, 4).sum(axis=1)
                    annual = [view[sheet, f"{column}{row}"] for column in "EFGHIJKLMN"]
                    np.testing.assert_allclose(annual, yearly, rtol=0.0, atol=0.01, err_msg=label)
                npv_row = labels[row_by_key["corp_fcfe_vec"]]
                self.assertAlmostEqual(view[sheet, f"D{npv_row}"], result["corp_lev_npv"], delta=0.01)
                self.assertAlmostEqual(
                    view[sheet, f"D{labels['Common sale proceeds']}"], result["corp_net_exit_eq"], delta=1e-6
                )
                self.assertAlmostEqual(
                    view[sheet, f"D{labels['Unpaid parent claims']}"], result["exit_shortfall_m"], delta=1e-6
                )
                if mode == 0:
                    allowance_row = next(
                        r for key, r in labels.items() if str(key).startswith("ASC 740 Full Valuation")
                    )
                    with_allowance = compiled.evaluate(literals | {(sheet, f"J{allowance_row}"): 1})
                    tax_row = labels[row_by_key["corp_cash_tax_m"]]
                    self.assertAlmostEqual(view[sheet, f"D{tax_row}"], with_allowance[sheet, f"D{tax_row}"])
                    dta_row = labels[row_by_key["net_nol_dta_m"]]
                    self.assertGreater(view[sheet, f"{q_col(1)}{dta_row}"], 0)
                    self.assertEqual(with_allowance[sheet, f"{q_col(1)}{dta_row}"], 0)
                if mode == 2:
                    self.assertLess(float(result["vie_nci_net_inc_m"].min()), 0.0)
                if mode == 3:
                    standalone = run_model(deal_id=4, jv_fee_pct=DEFAULT_HOLDCO.jv_mgmt_fee_pct_rev)
                    np.testing.assert_allclose(
                        result["jv_equity_income_m"], stake * standalone["net_income_common"], rtol=0.0, atol=0.01
                    )
                    unshielded_book_tax = np.maximum(0.0, standalone["ebt"]) * standalone["inp"]["corp_tax_rate"]
                    self.assertGreater(float(np.max(unshielded_book_tax - standalone["book_tax_prov"])), 0.01)

    def _check_portfolio_lists(self, candidate: Path) -> None:
        """Assert that the exported menus present names first and retain every numeric code."""
        sheet = TAB_ORDER.index("Corporate Roll-Up") + 1
        with ZipFile(candidate) as package:
            xml = ElementTree.fromstring(package.read(f"xl/worksheets/sheet{sheet}.xml"))
        menus = {
            address: rule.findtext("{*}formula1", "").strip('"').split(",")
            for rule in xml.findall(".//{*}dataValidation[@type='list']")
            for address in expand_sqref(rule.attrib["sqref"])
        }
        for row in range(6, 11):
            for col, names, start in (
                ("D", ["Follow active", "Self-build", "Leased colo", "Token sales", "Landlord", "Retrofit"], 0),
                ("H", [f"FY{year}" for year in range(2027, 2037)], 1),
                ("I", ["Wholly owned", "Consolidated VIE", "Equity-method JV"], 1),
            ):
                self.assertEqual(menus[f"{col}{row}"], names + [str(i) for i in range(start, start + len(names))])
        link = xml.find(".//{*}hyperlink[@ref='H3']")
        self.assertIsNotNone(link)
        self.assertEqual(link.attrib["location"], "'Corporate Roll-Up'!A232")

    def _check_portfolio_sources(self, compiled: CompiledWorkbook, literals: dict[tuple[str, str], Any]) -> None:
        """A fixed campus must validate its own terms and the shared scenario before showing totals."""
        sheet = "Corporate Roll-Up"
        sample = literals | {("Inputs", "C4"): "Self-build", ("Inputs", "C5"): "Base", (sheet, "D7"): "Leased colo"}
        for source, bad, issue in (
            ("F51", None, "deal terms"),
            ("F51", -1, "deal terms"),
            ("E120", None, "scenario"),
            ("E123", 1.5, "scenario"),
            ("C5", "Invalid", "scenario"),
        ):
            with self.subTest(source=source, bad=bad):
                result = compiled.evaluate(sample | {("Inputs", source): bad})
                for address in ("A2", "C2", "H2", "D59"):
                    self.assertIn("Check", str(result[sheet, address]))
                self.assertIn(issue, result[sheet, "C7"])
        # An explicit zero requests catalog pricing. Disabled sites and unused scenarios are isolated.
        for edits in (
            {("Inputs", "F51"): 0, ("Inputs", "G120"): None},
            {("Inputs", "F51"): None, (sheet, "B7"): 0},
        ):
            self.assertIsInstance(compiled.evaluate(sample | edits)[sheet, "D59"], (int, float))

    def _check_named_portfolio(
        self, compiled: CompiledWorkbook, literals: dict[tuple[str, str], Any], labels: dict[str, int]
    ) -> None:
        """Check named choices, legacy IDs, parent liquidity and a reversible JV ownership edit."""
        sheet = "Corporate Roll-Up"
        self.assertEqual(literals[sheet, "D9"], "Landlord")
        self.assertEqual(literals[sheet, "H9"], "FY2027")
        self.assertEqual(literals[sheet, "I9"], "Equity-method JV")
        flow_row = labels["Parent cash before funding"]
        available = labels["Cash before common flows"]
        equity = labels["Total Corporate Equity Cash Flow (incl. FY36 Terminal Exit)"]

        def flows(values: dict[tuple[str, str], Any]) -> list[float]:
            """Compare quarterly cash to catch offsetting timing changes."""
            return [values[sheet, f"{q_col(q)}{flow_row}"] for q in range(1, 41)]

        base = compiled.evaluate(literals)
        self.assertEqual((base[sheet, "D29"], base[sheet, "D30"], base[sheet, "G9"]), (1200, 800, 400))
        self.assertLess(base[sheet, f"N{available}"], 0)
        self.assertIn(f"-${abs(base[sheet, f'N{available}']):,.1f}M", base[sheet, "H2"])
        self.assertIn("Fixed", base[sheet, "C9"])
        self.assertEqual(base[sheet, "L9"], 600)
        full = literals | {(sheet, "I9"): "Wholly owned", (sheet, "J9"): 1}
        changed = compiled.evaluate(full)
        self.assertEqual((changed[sheet, "D29"], changed[sheet, "D30"]), (1200, 1200))
        self.assertNotEqual(flows(changed), flows(base))
        slots = list(DEFAULT_CORPORATE_SLOTS)
        slots[3] = replace(slots[3], consolidation_mode=1, sponsor_stake_pct=1)
        expected = run_corporate_portfolio(slots, DEFAULT_HOLDCO)
        np.testing.assert_allclose(flows(changed), expected["parent_flow_m"], rtol=0, atol=0.01)
        restored = compiled.evaluate(full | {(sheet, "I9"): "Equity-method JV", (sheet, "J9"): 0.25})
        self.assertEqual(restored[sheet, "D30"], 800)
        self.assertEqual(flows(restored), flows(base))
        fixed = literals | {("Inputs", "C4"): "Leased colo", (sheet, "I6"): "Consolidated VIE", (sheet, "H6"): "FY2028"}
        follow = compiled.evaluate(fixed | {(sheet, "D6"): "Follow active"})
        self.assertIn("Active", follow[sheet, "C6"])
        self.assertEqual(flows(follow), flows(compiled.evaluate(fixed | {(sheet, "D6"): "Leased colo"})))
        numeric = fixed | {(sheet, "D6"): 0, (sheet, "I6"): 2, (sheet, "H6"): 2}
        self.assertEqual(flows(follow), flows(compiled.evaluate(numeric)))
        self.assertNotEqual(flows(follow), flows(compiled.evaluate(fixed)))
        for coord, bad in (("D6", None), ("D6", "Missing"), ("H6", "FY2037"), ("I6", "JV")):
            with self.subTest(coord=coord, bad=bad):
                result = compiled.evaluate(literals | {(sheet, coord): bad})
                self.assertEqual(result[sheet, f"D{equity}"], "Check slots")
                for address in ("A2", "C2", "H2", "D29", "D30", "D31"):
                    self.assertIn("Check", result[sheet, address])

    def test_air_screen_compares_generator_cases_on_a_300mw_campus(self) -> None:
        m_tier2 = run_model(
            {
                "phase1_mw": 100.0,
                "phase2_mw": 100.0,
                "phase3_mw": 100.0,
                "air_permit_pathway": 2,
                "backup_gen_share_mw": 1.0,
                "backup_gen_test_hrs_yr": 50.0,
            }
        )
        self.assertAlmostEqual(m_tier2["nox_tons_yr"], 105.8218858, places=4)
        self.assertEqual(m_tier2["nox_screen_tpy"], 250.0)
        self.assertEqual(m_tier2["air_lead_qtrs"], 6)

        m_tier4 = run_model(
            {
                "phase1_mw": 100.0,
                "phase2_mw": 100.0,
                "phase3_mw": 100.0,
                "air_permit_pathway": 1,
                "backup_gen_share_mw": 1.0,
                "backup_gen_test_hrs_yr": 50.0,
            }
        )
        self.assertAlmostEqual(m_tier4["nox_tons_yr"], 11.0782474, places=4)
        self.assertEqual(m_tier4["nox_screen_tpy"], 100.0)
        self.assertEqual(m_tier4["nox_screen_result"], "Below screen")

        m_breach = run_model(
            {
                "phase1_mw": 200.0,
                "phase2_mw": 200.0,
                "phase3_mw": 200.0,
                "air_permit_pathway": 1,
                "backup_gen_share_mw": 1.0,
                "backup_gen_test_hrs_yr": 300.0,
            }
        )
        self.assertGreater(m_breach["nox_tons_yr"], 100.0)
        self.assertEqual(m_breach["nox_screen_result"], "At or over")

    def test_prentp_balance_sheet_conservation_holdco_lc_release_and_aro(self) -> None:
        for preset in DEAL_PRESETS:
            for scen_id in (1, 2, 3, 4):
                m = run_model({"scenario_id": scen_id}, deal_id=preset.deal_id)
                self.assertLess(float(np.max(np.abs(m["bs_diff"]))), 1e-10)
                self.assertTrue(np.all(m["mpt_dep_end"] >= -1e-12))
                self.assertTrue(np.all(m["restr_cash_end"] >= -1e-12))
                self.assertTrue(np.all(m["esa_intang_end"] >= -1e-12))
                self.assertTrue(np.all(m["aro_liab_end"] >= -1e-12))
                last_rfs = (
                    max(
                        int(m["inp"]["phase1_rfs_q"]),
                        int(m["inp"]["phase2_rfs_q"]),
                        int(m["inp"]["phase3_rfs_q"]),
                    )
                    + m["scen"].delay_quarters
                )
                if last_rfs <= 40:
                    self.assertLess(abs(float(m["mpt_dep_end"][last_rfs - 1])), 1e-10)

        d5 = run_model(deal_id=5)
        self.assertGreater(float(d5["aro_init_add"][0]), 0.0)
        self.assertGreater(float(d5["aro_liab_end"][39]), float(d5["aro_init_add"][0]))

        corp5 = run_corporate_portfolio(DEFAULT_CORPORATE_SLOTS, DEFAULT_HOLDCO)
        peak_gross_escrow = float(corp5["cons_gross_restr_cash_m"].max())
        peak_net_escrow = float(corp5["net_restr_cash_end_m"].max())
        self.assertGreater(peak_gross_escrow, 0.0)
        self.assertAlmostEqual(peak_net_escrow, peak_gross_escrow * 0.20, places=9)

        m2_base = dict(DEFAULT_INPUTS, **DEAL_PRESETS[1].overrides)
        dig_a = compute_active_digest(m2_base, chip1_code="GB300", chip2_code="RUBIN", cooling_code="T3", scenario_id=1)
        dig_b = compute_active_digest(
            dict(m2_base, mpt_lead_qtrs=16, brownfield_aro_m_mw=0.99, esa_dev_rights_m_mw=2.5),
            chip1_code="GB300",
            chip2_code="RUBIN",
            cooling_code="T3",
            scenario_id=1,
        )
        self.assertEqual(dig_a, dig_b)

    def test_excel_corporate_rollup_collapse_and_vie_nci_attribution(self) -> None:
        literals, formulas, valid_sheets = load_workbook_cells(ROOT / "workbook" / "datacenter-neocloud-model.xlsx")
        compiled = compile_workbook(formulas, valid_sheets)
        corp_rows = {
            v: int(c[1:])
            for (sh, c), v in literals.items()
            if sh == "Corporate Roll-Up" and c.startswith("A") and c[1:].isdigit()
        }
        r_rev = next(r for k, r in corp_rows.items() if "Total Consolidated Corporate Revenue" in str(k))
        r_eb = next(r for k, r in corp_rows.items() if "Consolidated Corporate Adjusted EBITDA" in str(k))
        r_fcfe = next(r for k, r in corp_rows.items() if "Annual Levered Free Cash Flow" in str(k))
        r_npv = next(r for k, r in corp_rows.items() if "Total Corporate Equity Cash Flow" in str(k))

        ov_own = dict(literals)
        ov_own[("Corporate Roll-Up", "I6")] = 1
        ov_own[("Corporate Roll-Up", "J6")] = 1.0
        ov_vie = dict(literals)
        ov_vie[("Corporate Roll-Up", "I6")] = 2
        ov_vie[("Corporate Roll-Up", "J6")] = 0.60
        ev_own = compiled.evaluate(ov_own)
        ev_vie = compiled.evaluate(ov_vie)
        self.assertLess(
            float(ev_vie[("Corporate Roll-Up", f"D{r_fcfe}")]),
            float(ev_own[("Corporate Roll-Up", f"D{r_fcfe}")]),
        )
        self.assertLess(
            float(ev_vie[("Corporate Roll-Up", f"D{r_npv}")]),
            float(ev_own[("Corporate Roll-Up", f"D{r_npv}")]),
        )

        # Verify single-campus collapse AND variable 1..N data center scaling on Deal 1 & Deal 4
        for deal_idx in (1, 4):
            ov = dict(literals)
            ov[("Inputs", "C4")] = deal_idx
            ov[("Corporate Roll-Up", "D6")] = 0
            ov[("Corporate Roll-Up", "E6")] = 1
            ov[("Corporate Roll-Up", "F6")] = 100.0
            ov[("Corporate Roll-Up", "I6")] = 1
            for sr in (7, 8, 9, 10):
                ov[("Corporate Roll-Up", f"B{sr}")] = 0
            for col_l in ("D", "J"):
                for hr in range(13, 25):
                    if ("Corporate Roll-Up", f"{col_l}{hr}") in ov and isinstance(
                        ov[("Corporate Roll-Up", f"{col_l}{hr}")], (int, float)
                    ):
                        lbl_c = "A" if col_l == "D" else "E"
                        lbl_v = str(literals.get(("Corporate Roll-Up", f"{lbl_c}{hr}"), ""))
                        if any(w in lbl_v for w in ("Cost of Equity", "Exit", "80%", "Statutory")):
                            continue
                        ov[("Corporate Roll-Up", f"{col_l}{hr}")] = 0.0
            ev = compiled.evaluate(ov)
            py = run_model(deal_id=deal_idx)
            self.assertAlmostEqual(
                float(ev[("Corporate Roll-Up", f"D{r_rev}")]), float(py["total_rev_m"].sum()), places=7
            )
            self.assertAlmostEqual(
                float(ev[("Corporate Roll-Up", f"D{r_eb}")]), float(py["adj_ebitda"].sum()), places=7
            )

        # Verify modular 1..N data center count + variable MW scaling (e.g., 3 DCs x 45 MW = 135 MW)
        in_rows_mod = {
            v: int(c[1:]) for (sh, c), v in literals.items() if sh == "Inputs" and c.startswith("A") and c[1:].isdigit()
        }
        r_dcc = next(r for k, r in in_rows_mod.items() if "Data Centers in Campus" in str(k))
        r_p1 = next(r for k, r in in_rows_mod.items() if "Phase 1 Critical IT Load" in str(k))
        r_p2 = next(r for k, r in in_rows_mod.items() if "Phase 2 Critical IT Load" in str(k))
        r_p3 = next(r for k, r in in_rows_mod.items() if "Phase 3 Critical IT Load" in str(k))
        ov_mod = dict(literals)
        ov_mod[("Inputs", f"E{r_dcc}")] = 3
        ov_mod[("Inputs", f"E{r_p1}")] = 20.0
        ov_mod[("Inputs", f"E{r_p2}")] = 25.0
        ov_mod[("Inputs", f"E{r_p3}")] = 0.0
        ev_mod = compiled.evaluate(ov_mod)
        self.assertEqual(ev_mod[("Checks", "D18")], "PASS")
        self.assertAlmostEqual(float(ev_mod[("Summary", "E8")]), 135.0, places=6)
        self.assertAlmostEqual(float(ev_mod[("Unit Economics", "E9")]), 135.0, places=6)

        # Verify Corporate Roll-Up scales 1..N data centers x variable MW/DC (e.g., 4 DCs x 60 MW = 240 MW)
        ov_corp_dc = dict(literals)
        ov_corp_dc[("Corporate Roll-Up", "E6")] = 4
        ov_corp_dc[("Corporate Roll-Up", "F6")] = 60.0
        for sr_off in (7, 8, 9, 10):
            ov_corp_dc[("Corporate Roll-Up", f"B{sr_off}")] = 0
        ev_corp_dc = compiled.evaluate(ov_corp_dc)
        self.assertEqual(ev_corp_dc[("Checks", "D18")], "PASS")
        self.assertAlmostEqual(float(ev_corp_dc[("Corporate Roll-Up", "G6")]), 240.0, places=6)
        self.assertEqual(int(round(float(ev_corp_dc[("Corporate Roll-Up", "E11")]))), 4)

        # Verify 100 MW normalization holds (CHK-13 = PASS) even when Deal 1 MW is edited to 155 MW,
        # Year-3 delayed RFS charges IT CapEx, and enable_yr6_refresh=0 suppresses Year-6 DDTL re-draw
        in_rows = {
            v: int(c[1:]) for (sh, c), v in literals.items() if sh == "Inputs" and c.startswith("A") and c[1:].isdigit()
        }
        r_p1mw = next(r for k, r in in_rows.items() if "Phase 1 Critical IT Load" in str(k))
        r_p3q = next(r for k, r in in_rows.items() if "Phase 3 Base RFS Quarter" in str(k))
        r_ref6 = next(r for k, r in in_rows.items() if "Enable Mid-Life Fleet Refresh" in str(k))
        ov_norm = dict(literals)
        ov_norm[("Inputs", f"E{r_p1mw}")] = 80.0
        ov_norm[("Inputs", f"E{r_p3q}")] = 10
        ov_norm[("Inputs", f"E{r_ref6}")] = 0
        ev_norm = compiled.evaluate(ov_norm)
        self.assertEqual(ev_norm[("Checks", "D18")], "PASS")

        # Verify Deal 5 FFO includes non-cash ARO accretion
        d5 = run_model(deal_id=5)
        np.testing.assert_allclose(
            d5["ffo"],
            d5["net_income"] + d5["fac_book_da"] + d5["esa_intang_amort"] + d5["aro_accretion"],
            atol=1e-12,
        )


if __name__ == "__main__":
    unittest.main()
