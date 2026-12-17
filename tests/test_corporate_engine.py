"""Unit tests for the standalone 1..N Multi-Campus Corporate Portfolio Engine (`corporate_engine.py`)."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest
from dataclasses import replace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from contracts import ContractValidationError  # noqa: E402
from corporate_engine import (  # noqa: E402
    CONSOLIDATION_EQUITY_METHOD_JV,
    CONSOLIDATION_VIE_WITH_NCI,
    CONSOLIDATION_WHOLLY_OWNED,
    CampusSlotSpec,
    DEFAULT_CORPORATE_SLOTS,
    DEFAULT_HOLDCO,
    HoldCoConfig,
    compute_parametric_archetype_10y,
    run_corporate_portfolio,
)
from model_data import N_QUARTERS, run_model  # noqa: E402


class CorporatePortfolioEngineTests(unittest.TestCase):
    def test_reject_invalid_capacity_or_dates_before_cast_or_division(self) -> None:
        """Invalid slot inputs must not silently round into feasible configurations."""
        slot = CampusSlotSpec(1, "Invalid")
        for key, value in (
            ("target_it_mw", 0),
            ("mw_per_dc", float("nan")),
            ("dc_count", 1.5),
            ("ntp_start_qtr", 41),
            ("ntp_start_year", 1.75),
            ("pipeline_mult", -1),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ContractValidationError, key):
                run_corporate_portfolio([replace(slot, **{key: value})])
        bad = replace(slot, overrides={"phase1_mw": 0, "phase2_mw": 0, "phase3_mw": 0})
        with self.assertRaisesRegex(ContractValidationError, "Slot 1.*phase"):
            run_corporate_portfolio([bad], active_deal_id=2)
        self.assertEqual(run_corporate_portfolio([replace(bad, enabled=0)])["portfolio_status"], "empty")

    def test_empty_and_preoperating_states_have_no_invented_return(self) -> None:
        """An undrawn letter of credit still costs cash even without active assets."""
        empty = run_corporate_portfolio([])
        self.assertEqual(empty["portfolio_status"], "empty")
        self.assertLess(empty["corp_lev_npv"], 0)
        for key in ("corp_lev_irr", "corp_unlev_irr"):
            self.assertIsNone(empty[key])
            self.assertIn("positive", empty[key + "_reason"])
        pending = run_corporate_portfolio([CampusSlotSpec(1, "Late", ntp_start_qtr=40)])
        self.assertEqual(pending["portfolio_status"], "pre-operating")

    def test_model_selectors_reach_shared_validation_without_truncation(self) -> None:
        """Apply the campus selector contract to public portfolio entry points."""
        with self.assertRaisesRegex(ContractValidationError, "active_deal_id"):
            run_corporate_portfolio(active_deal_id=2.5)
        with self.assertRaisesRegex(ContractValidationError, "scenario_id"):
            run_corporate_portfolio(scenario_id=2.5)
        with self.assertRaisesRegex(ContractValidationError, "deal_id"):
            compute_parametric_archetype_10y(deal_id=2.5)
        with self.assertRaisesRegex(ContractValidationError, "scenario_id"):
            compute_parametric_archetype_10y(deal_id=2, scenario_id=2.5)

    def test_corporate_archetype_requires_a_whole_numeric_selector(self) -> None:
        """Apply the same zero-or-reference-deal domain as the corporate worksheet."""
        for invalid in (1.5, "2", True, float("inf"), -1, 6):
            with (
                self.subTest(archetype_id=invalid),
                self.assertRaisesRegex(ContractValidationError, "slot.archetype_id"),
            ):
                run_corporate_portfolio((CampusSlotSpec(slot_id=1, name="Fictional", archetype_id=invalid),))

        active = (CampusSlotSpec(slot_id=1, name="Fictional", archetype_id=0.0),)
        fixed = (CampusSlotSpec(slot_id=1, name="Fictional", archetype_id=2.0),)
        active_result = run_corporate_portfolio(active, active_deal_id=2)
        fixed_result = run_corporate_portfolio(fixed, active_deal_id=1)
        np.testing.assert_array_equal(active_result["corp_total_rev_m"], fixed_result["corp_total_rev_m"])

    def test_single_campus_collapse_parity_between_run_model_and_corporate_engine(self) -> None:
        single_slot = (CampusSlotSpec(slot_id=1, name="Single", archetype_id=0, target_it_mw=100.0, pipeline_mult=0.0),)
        zero_hc = HoldCoConfig(
            holdco_ga_base_yr_m=0.0,
            holdco_ga_pct_rev=0.0,
            holdco_rd_base_yr_m=0.0,
            holdco_sbc_pct_rev=0.0,
            jv_mgmt_fee_pct_rev=0.0,
            lc_facility_limit_m=0.0,
            lc_escrow_sub_target_pct=0.0,
            holdco_lc_issued_bps=0.0,
            holdco_lc_undrawn_bps=0.0,
            holdco_convert_principal_m=0.0,
            holdco_convert_coupon_pct=0.0,
            opening_nol_pool_m=0.0,
        )
        for deal_id in (1, 2, 3, 4, 5):
            m1 = run_model(deal_id=deal_id)
            corp = run_corporate_portfolio(single_slot, zero_hc, active_deal_id=deal_id, scenario_id=1)
            np.testing.assert_allclose(corp["stage5_active_consolidated_mw"], m1["active_it_mw"], atol=1e-12)
            np.testing.assert_allclose(corp["corp_total_rev_m"], m1["total_rev_m"], atol=1e-12)
            np.testing.assert_allclose(corp["corp_adj_ebitda_m"], m1["adj_ebitda"], atol=1e-12)
            np.testing.assert_allclose(corp["corp_ebit_m"], m1["ebit"], atol=1e-12)
            np.testing.assert_allclose(corp["corp_ebt_m"], m1["ebt"], atol=1e-12)
            np.testing.assert_allclose(corp["corp_fcff_vec"][:39], (m1["unlev_op_cf"] + m1["cfi"])[:39], atol=1e-12)
            rc = m1.get("restr_cash_end", np.zeros(N_QUARTERS, dtype=float))
            np.testing.assert_allclose(corp["net_restr_cash_end_m"], rc, atol=1e-12)

    def test_multi_campus_scaling_vie_nci_jv_deconsolidation_and_nol_cap(self) -> None:
        corp5 = run_corporate_portfolio(DEFAULT_CORPORATE_SLOTS, DEFAULT_HOLDCO)
        self.assertAlmostEqual(float(corp5["stage5_active_managed_mw"].max()), 1200.0, places=9)
        self.assertAlmostEqual(float(corp5["stage5_active_consolidated_mw"].max()), 800.0, places=9)
        self.assertGreater(float(corp5["jv_mgmt_fee_m"].sum()), 0.0)
        self.assertGreater(float(corp5["vie_nci_net_inc_m"].sum()), 0.0)
        s_jv = (CampusSlotSpec(slot_id=1, name="JV", target_it_mw=200.0, consolidation_mode=3, sponsor_stake_pct=0.25),)
        c_jv = run_corporate_portfolio(s_jv, HoldCoConfig(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))
        self.assertEqual(float(c_jv["corp_ebit_m"].sum()), 0.0)
        self.assertEqual(float(c_jv["corp_cash_tax_m"].sum()), 0.0)
        np.testing.assert_array_equal(c_jv["corp_fcff_vec"], np.zeros(N_QUARTERS))
        self.assertEqual(c_jv["corp_term_ev"], 0.0)
        self.assertGreater(c_jv["corp_net_exit_eq"], 0.0)

        s_own = (CampusSlotSpec(slot_id=1, name="C1", target_it_mw=300.0, consolidation_mode=1, sponsor_stake_pct=1.0),)
        s_vie = (CampusSlotSpec(slot_id=1, name="C1", target_it_mw=300.0, consolidation_mode=2, sponsor_stake_pct=0.6),)
        c_own = run_corporate_portfolio(s_own, HoldCoConfig())
        c_vie = run_corporate_portfolio(s_vie, HoldCoConfig())
        self.assertLess(float(c_vie["corp_fcfe_vec"].sum()), float(c_own["corp_fcfe_vec"].sum()))
        self.assertLess(float(c_vie["corp_net_exit_eq"]), float(c_own["corp_net_exit_eq"]))

        modes = (
            CONSOLIDATION_WHOLLY_OWNED,
            CONSOLIDATION_WHOLLY_OWNED,
            CONSOLIDATION_VIE_WITH_NCI,
            CONSOLIDATION_EQUITY_METHOD_JV,
        )
        stakes = (1.0, 1.0, 0.85, 0.20)
        many = tuple(
            CampusSlotSpec(
                i + 1, f"Cluster {i + 1}", 1, (i % 5) + 1, 200.0, 1, (i % 12) + 1, modes[i % 4], stakes[i % 4], 1.25
            )
            for i in range(16)
        )
        corp16 = run_corporate_portfolio(many, DEFAULT_HOLDCO)
        self.assertEqual(len(corp16["campuses"]), 16)
        self.assertAlmostEqual(float(corp16["stage5_active_managed_mw"].max()), 3200.0, places=6)

        corp_va = run_corporate_portfolio(
            DEFAULT_CORPORATE_SLOTS, HoldCoConfig(opening_nol_pool_m=500.0, valuation_allowance_flag=1)
        )
        corp_no_va = run_corporate_portfolio(
            DEFAULT_CORPORATE_SLOTS, HoldCoConfig(opening_nol_pool_m=500.0, valuation_allowance_flag=0)
        )
        np.testing.assert_array_equal(corp_va["nol_used_m"], corp_no_va["nol_used_m"])
        np.testing.assert_array_equal(corp_va["corp_cash_tax_m"], corp_no_va["corp_cash_tax_m"])
        self.assertFalse(corp_va["net_nol_dta_m"].any())
        np.testing.assert_allclose(corp_no_va["net_nol_dta_m"], corp_no_va["nol_end_m"] * 0.21)
        self.assertGreater(corp_no_va["net_nol_dta_m"].max(), 0)
        blocked = run_corporate_portfolio(holdco=HoldCoConfig(opening_nol_pool_m=500, nol_offset_cap_pct=0))
        self.assertFalse(blocked["nol_used_m"].any())
        self.assertGreater(float(corp_no_va["nol_used_m"].sum()), 0.0)
        self.assertGreater(float(blocked["corp_cash_tax_m"].sum()), float(corp_no_va["corp_cash_tax_m"].sum()))

        with self.assertRaises(ContractValidationError):
            run_corporate_portfolio((CampusSlotSpec(slot_id=1, name="Bad", consolidation_mode=9),))


if __name__ == "__main__":
    unittest.main()
