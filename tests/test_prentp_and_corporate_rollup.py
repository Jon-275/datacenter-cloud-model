"""Unit tests for Pre-NTP & Queue Security physics/accounting and 17-tab Corporate Roll-Up Excel parity."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from contracts import DEAL_PRESETS, compute_active_digest  # noqa: E402
from corporate_engine import DEFAULT_CORPORATE_SLOTS, DEFAULT_HOLDCO, run_corporate_portfolio  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from model_data import DEFAULT_INPUTS, run_model  # noqa: E402


class PreNtpAndCorporateRollupSheetTests(unittest.TestCase):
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
        self.assertEqual(ev_mod[("Checks", "D18")], "ALL CHECKS PASS")
        self.assertAlmostEqual(float(ev_mod[("Summary", "E8")]), 135.0, places=6)
        self.assertAlmostEqual(float(ev_mod[("Unit Economics", "E9")]), 135.0, places=6)

        # Verify Corporate Roll-Up scales 1..N data centers x variable MW/DC (e.g., 4 DCs x 60 MW = 240 MW)
        ov_corp_dc = dict(literals)
        ov_corp_dc[("Corporate Roll-Up", "E6")] = 4
        ov_corp_dc[("Corporate Roll-Up", "F6")] = 60.0
        for sr_off in (7, 8, 9, 10):
            ov_corp_dc[("Corporate Roll-Up", f"B{sr_off}")] = 0
        ev_corp_dc = compiled.evaluate(ov_corp_dc)
        self.assertEqual(ev_corp_dc[("Checks", "D18")], "ALL CHECKS PASS")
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
        self.assertEqual(ev_norm[("Checks", "D18")], "ALL CHECKS PASS")

        # Verify Deal 5 FFO includes non-cash ARO accretion
        d5 = run_model(deal_id=5)
        np.testing.assert_allclose(
            d5["ffo"],
            d5["net_income"] + d5["fac_book_da"] + d5["esa_intang_amort"] + d5["aro_accretion"],
            atol=1e-12,
        )


if __name__ == "__main__":
    unittest.main()
