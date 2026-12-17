"""Small hand-checked schedule boundaries for local calendar and financing."""

from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from campus_operations import OperatingCalendar, capacity_schedule, metered_power  # noqa: E402
from contracts import PHYSICS  # noqa: E402
from model_data import resolve_inputs, run_model  # noqa: E402


class CampusScheduleTests(unittest.TestCase):
    def test_lease_expires_between_original_and_refresh_service(self) -> None:
        inputs = resolve_inputs(
            dict(
                phase1_mw=5,
                phase1_rfs_q=1,
                phase2_mw=0,
                phase3_mw=0,
                campus_dc_count=3,
                contract_term_qtrs=2,
                colo_lease_term_qtrs=3,
                enable_yr6_refresh=1,
            ),
            2,
        )
        calendar = OperatingCalendar.from_inputs(inputs, 1)
        self.assertEqual(calendar.last_rfs, 2)
        supply = capacity_schedule(calendar)
        np.testing.assert_array_equal(supply.active[:5], [0, 15, 15, 15, 0])
        np.testing.assert_array_equal(supply.original_in_term[:5], [0, 15, 15, 0, 0])
        np.testing.assert_array_equal(supply.replacement_in_term[:5], [0, 0, 0, 15, 0])

    def test_meter_has_idle_floor_only_on_powered_racks(self) -> None:
        active = np.array([1.0, 2.0, 0.0])
        power = metered_power(active, active, np.zeros(3), True, np.array([0.0, 0.8, 0.0]), 1.5, 1.1, 0.5, 0.4)
        np.testing.assert_allclose(
            power / PHYSICS.hours_per_quarter, [1.5 * PHYSICS.powered_idle_it_load_ratio, 1.2, 0]
        )

    def test_spend_evenly_through_handover(self) -> None:
        sample = run_model(dict(phase1_mw=100, phase1_rfs_q=8, phase2_mw=0, phase3_mw=0, build_quarters=4), 1)
        raw = sample["fac_land_shell_add"] + sample["fac_mep_add"]
        np.testing.assert_allclose(raw[:4], 0)
        np.testing.assert_allclose(raw[4:8], 311.807275, atol=0.000001)
        np.testing.assert_allclose(raw[8:12], 0)

    def test_cash_cures_and_retained_balances(self) -> None:
        from campus_financing import settle_cash

        cash = np.array([-20.0, 40.0, 60.0, -30.0, -80.0])
        zeros = np.zeros_like(cash)
        state = settle_cash(cash, zeros, zeros, zeros, 25.0, 60.0, 0.50, 1)
        self.assertAlmostEqual(state.calls[0], 45.0)
        self.assertTrue(np.all(state.ending >= 25.0))
        self.assertTrue(np.all((state.calls == 0) | (state.distributions == 0)))
        np.testing.assert_allclose(state.ending, np.cumsum(cash + state.calls - state.distributions))

    def test_tax_expense_and_cash_have_separate_bases(self) -> None:
        from campus_tax import tax_schedule

        tax = tax_schedule(np.array([0.0, 0.0, 10.0, 0.0]), np.array([-80.0, 0.0, 120.0, 0.0]), 0.25)
        self.assertEqual(sum(tax.payments), 10.0)
        self.assertEqual(sum(tax.expense), sum(tax.payments) + tax.deferred_balance[-1])
