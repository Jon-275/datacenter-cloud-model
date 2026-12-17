"""Settlement belongs to the local operating age and the JV pays the sponsor."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from model_data import run_model  # noqa: E402


class CampusSettlementTests(unittest.TestCase):
    def test_operating_rights_at_local_exit(self) -> None:
        inputs = dict(
            phase1_mw=100,
            phase2_mw=0,
            phase3_mw=0,
            phase1_rfs_q=3,
            enable_yr6_refresh=0,
            contract_term_qtrs=10,
            colo_lease_term_qtrs=10,
            exit_renew_expiring_host_lease=0,
        )
        expired = run_model(inputs, 2, exit_quarter=12)
        renewed = run_model(inputs | dict(exit_renew_expiring_host_lease=1), 2, exit_quarter=12, exit_multiple=5)
        self.assertEqual(expired["term_ev"], 0)
        self.assertGreater(renewed["term_ev"], 0)
        self.assertAlmostEqual(renewed["term_ev"], 5 * 4 * renewed["adj_ebitda"][11])
        self.assertEqual(renewed["host_lease_gap"], 0)
        self.assertAlmostEqual(
            renewed["unlev_cf_vec"][11],
            renewed["unlev_op_cf"][11]
            + renewed["project_cfi"][11]
            + renewed["term_ev"]
            + renewed["restr_cash_end"][11]
            - renewed["aro_liab_end"][11]
            - renewed["exit_cost_m"],
        )
        np.testing.assert_array_equal(renewed["lev_cf_vec"][12:], np.zeros(28))
        np.testing.assert_array_equal(renewed["unlev_cf_vec"][12:], np.zeros(28))

    def test_fee_expensed_and_settled_each_quarter(self) -> None:
        base = run_model(deal_id=4)
        paid = run_model(deal_id=4, jv_fee_pct=0.04)
        fee = base["total_rev_m"] * 0.04
        np.testing.assert_allclose(paid["jv_fee_m"], fee)
        np.testing.assert_allclose(base["adj_ebitda"] - paid["adj_ebitda"], fee, atol=1e-10)
        np.testing.assert_allclose(base["ebit"] - paid["ebit"], fee, atol=1e-10)
        np.testing.assert_array_equal(base["ap_end"], paid["ap_end"])
        np.testing.assert_allclose(
            base["cfo"] - paid["cfo"], fee + paid["cash_tax_paid"] - base["cash_tax_paid"], atol=1e-10
        )
        np.testing.assert_allclose(paid["bs_diff"], 0, atol=1e-9)

    def test_invalid_local_age_or_fee(self) -> None:
        for age in (0, -1, 41, 1.5):
            with self.assertRaises(ValueError):
                run_model(exit_quarter=age)
        for fee in (-1, 2, float("nan")):
            with self.assertRaises(ValueError):
                run_model(jv_fee_pct=fee)

    def test_salvage_settles_unearned_consideration(self) -> None:
        case = run_model(
            {"phase1_mw": 100, "phase2_mw": 0, "phase3_mw": 0, "phase1_rfs_q": 32, "terminal_method": 2}, 1
        )
        advance = case["def_rev_end"][-1]
        self.assertGreater(advance, 0)
        net_ev = case["term_ev"] + case["restr_cash_end"][-1] - case["aro_liab_end"][-1] - case["exit_cost_m"] - advance
        self.assertAlmostEqual(case["unlev_cf_vec"][-1] - case["unlev_op_cf"][-1] - case["project_cfi"][-1], net_ev)
        pref = max(case["pref_end"][-1], sum(case["pref_draw"]) * case["inp"]["pref_moic_floor"])
        self.assertAlmostEqual(
            case["net_exit_eq"],
            max(0, net_ev + case["cash_end"][-1] - case["ddtl_end"][-1] - case["propco_debt_end"][-1] - pref),
        )
