"""Cash, contract and project economics from independently reconciled cases."""

import unittest
from typing import Any

import numpy as np
from test_contracts_and_invariants import compile_core_finance_engine, strip_ref_coord

from model_data import get_chip, run_model
from xl_styles import q_col


ONE_HALL = dict(phase1_mw=100, phase2_mw=0, phase3_mw=0, phase1_rfs_q=3)
ONE_TERM = ONE_HALL | dict(
    committed_share=1, contract_term_qtrs=1, commit_rate_override_hr=2, enable_yr6_refresh=0, customer_prepay_pct=0.30
)


class CampusEconomicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _, cls.ref, _, cls.literals, _, cls.calc = compile_core_finance_engine()

    def project(self, changes: dict[str, float]) -> dict[tuple[str, str], Any]:
        rows = self.ref["assump"]
        adjustments = {("Inputs", f"E{rows[key + '_row']}"): value for key, value in changes.items()}
        return self.calc.evaluate(self.literals | adjustments)

    def test_overpayment_cannot_disappear(self) -> None:
        result = run_model(ONE_TERM, 1)
        values = self.project(ONE_TERM)
        rv = self.ref["rev"]
        paid, booked = sum(result["prepay_cash_in"]), sum(result["new_rpo_bookings"])
        self.assertAlmostEqual(paid, 1081.75, places=2)
        self.assertAlmostEqual(booked, 195.066, places=2)
        self.assertAlmostEqual(sum(result["prepay_rev_amort"]), booked)
        self.assertAlmostEqual(result["advance_excess_m"], paid - booked)
        self.assertAlmostEqual(result["def_rev_end"][-1], paid - booked)
        self.assertAlmostEqual(values["Revenue & RPO", rv["advance_excess_m"]], paid - booked)
        self.assertAlmostEqual(values["Revenue & RPO", f"{q_col(40)}{rv['def_end']}"], paid - booked)
        for key in ("lev_npv", "unlev_npv", "lev_irr", "unlev_irr", "lev_moic", "unlev_moic"):
            self.assertIsNone(result[key])
            self.assertEqual(values[strip_ref_coord(self.ref["val"][key])], "N/A")
        self.assertIn("advance", result["return_status"].lower())

    def test_spare_revenue_cannot_fund_a_different_cohort(self) -> None:
        # At $2 per chip-hour, lower-cost original hardware clears while the replacement fails.
        case = ONE_TERM | dict(primary_chip_id=1, refresh_chip_id=7, enable_yr6_refresh=1, customer_prepay_pct=0.05)
        result = run_model(case, 1)
        values = self.project(case)
        advance = result["prepay_cash_in"]
        sales = result["new_rpo_bookings"]
        self.assertLess(advance[1], sales[1])
        self.assertGreater(advance[2], sales[2])
        self.assertGreater(sum(sales), sum(advance))
        self.assertAlmostEqual(result["advance_excess_m"], advance[2] - sales[2])
        self.assertAlmostEqual(values["Revenue & RPO", self.ref["rev"]["advance_excess_m"]], advance[2] - sales[2])

    def test_cash_identity(self) -> None:
        for term in (1, 8, 20, 40):
            for advance in (0, 0.05, 0.30):
                result = run_model(
                    ONE_TERM | dict(customer_prepay_pct=advance, contract_term_qtrs=term, enable_yr6_refresh=1), 1
                )
                actual = np.cumsum(result["prepay_cash_in"] + result["customer_collections_m"])
                expected = np.cumsum(result["total_rev_m"]) + result["def_rev_end"] - result["ar_end"]
                np.testing.assert_allclose(actual, expected, atol=1e-8)
                np.testing.assert_allclose(result["bs_diff"], 0, atol=1e-9)

    def test_project_financing_neutrality(self) -> None:
        for method in (1, 2):
            case = dict(terminal_method=method)
            debt = run_model(case, 1)
            unfinanced = run_model(case | dict(propco_max_ltc=0), 1)
            self.assertGreater(sum(debt["cap_idc_m"]), 0)
            self.assertNotEqual(debt["lev_npv"], unfinanced["lev_npv"])
            funded = self.project(case)
            for key in (
                "unlev_cf_vec",
                "unlev_irr",
                "unlev_npv",
                "unlev_moic",
                "project_ebit",
                "project_cfi",
                "term_ev",
            ):
                np.testing.assert_allclose(debt[key], unfinanced[key], rtol=0, atol=1e-8)
            for key in ("unlev_npv", "unlev_moic", "unlev_irr"):
                self.assertAlmostEqual(funded[strip_ref_coord(self.ref["val"][key])], unfinanced[key], places=7)
            for q, value in enumerate(unfinanced["unlev_cf_vec"], 1):
                self.assertAlmostEqual(
                    funded["Valuation & Returns", f"{q_col(q)}{self.ref['val']['unlev_tot_cf']}"], value, places=8
                )

    def test_mi455x_peak_bandwidth_per_gpu(self) -> None:
        self.assertEqual(get_chip(7).hbm_bw_tbs_chip, 23.3)

    def test_rolling_credit_terms(self) -> None:
        for days in (0, 91.25, 136.875, 225, 5000):
            changes = ONE_HALL | {"ar_days": days, "ap_days": days}
            result = run_model(changes, 1)
            projected = self.project(changes)
            self.assertGreaterEqual(result["customer_collections_m"].min(), -1e-8)
            for q in range(1, 41):
                for key in ("ar_end", "ap_end"):
                    amount = projected["Three Statements", f"{q_col(q)}{self.ref['fin'][key]}"]
                    self.assertAlmostEqual(amount, result[key][q - 1], places=8)
            if days == 136.875:
                billed = result["cash_billed_rev_m"]
                self.assertAlmostEqual(result["ar_end"][2], billed[2])
                self.assertAlmostEqual(result["ar_end"][3], billed[3] + 0.50 * billed[2])

    def test_sweep_preserves_cash_minimum(self) -> None:
        terms = dict(cash_sweep_threshold_m=0, min_cash_buffer_m=100.0, common_dist_sweep_pct=1)
        result = run_model(terms, 1)
        projected = self.project(terms)
        self.assertGreater(sum(result["common_cash_dist"]), 0)
        for q, cash in enumerate(result["cash_end"], 1):
            self.assertGreaterEqual(cash, 100.0 - 1e-8)
            self.assertAlmostEqual(
                cash, projected["Three Statements", f"{q_col(q)}{self.ref['fin']['cash_end_cfs']}"], places=8
            )

    def test_fractional_it_allocations_preserve_booking_units(self) -> None:
        for share in (1e-6, 0):
            changes = ONE_TERM | dict(compute_it_share=share)
            projection = self.project(changes)
            result = run_model(changes, 1)
            rv = self.ref["rev"]
            self.assertAlmostEqual(
                projection["Revenue & RPO", rv["advance_excess_m"]], result["advance_excess_m"], places=10
            )
            self.assertAlmostEqual(
                projection["Revenue & RPO", f"D{rv['rpo_book']}"], sum(result["new_rpo_bookings"]), places=10
            )
