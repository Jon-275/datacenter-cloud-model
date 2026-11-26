"""Unit tests for ModelContracts/v1, active ScenarioSnapshot digests, and WorkbookRegistry."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from contracts import (  # noqa: E402
    ContractValidationError,
    DEAL_PRESETS,
    TAB_COLORS,
    TAB_ORDER,
    ValidationRule,
    WorkbookRegistry,
    compute_active_digest,
    qsheet,
)
from model_data import DEFAULT_INPUTS  # noqa: E402


class ContractsAndRegistryTests(unittest.TestCase):
    def test_tab_order_and_colors_match_17_tab_architecture(self) -> None:
        self.assertEqual(len(TAB_ORDER), 17)
        self.assertEqual(TAB_ORDER[0], "Start Here")
        self.assertEqual(TAB_ORDER[1], "Inputs")
        self.assertEqual(TAB_ORDER[2], "Summary")
        self.assertEqual(TAB_ORDER[6], "Corporate Roll-Up")
        self.assertEqual(TAB_ORDER[7], "Appendix")
        self.assertEqual(TAB_ORDER[8], "Pre-NTP & Queue Security")
        self.assertEqual(TAB_ORDER[-1], "Checks")
        self.assertEqual(set(TAB_ORDER), set(TAB_COLORS.keys()))
        self.assertEqual(qsheet("Chip & Cooling Specs"), "'Chip & Cooling Specs'")
        self.assertEqual(qsheet("O'Brien"), "'O''Brien'")

    def test_five_deal_presets_cover_all_four_modes_and_retrofit(self) -> None:
        self.assertEqual([d.deal_id for d in DEAL_PRESETS], [1, 2, 3, 4, 5])
        modes = []
        for d in DEAL_PRESETS:
            merged = dict(DEFAULT_INPUTS)
            merged.update(d.overrides)
            modes.append(merged["operating_mode"])
        self.assertEqual(modes, [1, 2, 3, 4, 1])

    def test_active_digest_ignores_inactive_mode_inputs_and_changes_on_active_inputs(self) -> None:
        base = dict(DEFAULT_INPUTS)
        d0 = compute_active_digest(
            base, chip1_code="GB300_NVL72", chip2_code="RUBIN_NVL72", cooling_code="TIER_D_W45", scenario_id=1
        )
        # Mode 1 ignores colo_rent_kw_mo (Mode 2 only) and propco_lease_kw_mo (Mode 4 only)
        inactive_edit = dict(base, colo_rent_kw_mo=999.0, propco_lease_kw_mo=999.0)
        d_same = compute_active_digest(
            inactive_edit, chip1_code="GB300_NVL72", chip2_code="RUBIN_NVL72", cooling_code="TIER_D_W45", scenario_id=1
        )
        self.assertEqual(d0, d_same)

        # Active input grid_power_mwh changes digest immediately
        active_edit = dict(base, grid_power_mwh=85.0)
        d_diff = compute_active_digest(
            active_edit, chip1_code="GB300_NVL72", chip2_code="RUBIN_NVL72", cooling_code="TIER_D_W45", scenario_id=1
        )
        self.assertNotEqual(d0, d_diff)

        # Disabling Year-6 refresh makes digest invariant to refresh_chip_id
        no_ref_a = dict(base, enable_yr6_refresh=0, refresh_chip_id=5)
        no_ref_b = dict(base, enable_yr6_refresh=0, refresh_chip_id=7)
        self.assertEqual(
            compute_active_digest(no_ref_a, chip1_code="GB300", chip2_code="RUBIN", cooling_code="W45", scenario_id=1),
            compute_active_digest(no_ref_b, chip1_code="GB300", chip2_code="HELIOS", cooling_code="W45", scenario_id=1),
        )

    def test_workbook_registry_expands_ranges_and_blocks_duplicates(self) -> None:
        reg = WorkbookRegistry()
        rule = ValidationRule("whole", "between", "1", "5", "Choose deal 1..5.")
        c = reg.register_cell("inputs", "active_deal", "Inputs", "C", 4, editable=True, rule=rule)
        self.assertEqual(c.abs_ref, "'Inputs'!$C$4")
        reg.add_editable_range("Inputs", "E10:I10")
        self.assertEqual(reg.entry_cells("Inputs"), {"C4", "E10", "F10", "G10", "H10", "I10"})
        with self.assertRaises(ContractValidationError):
            reg.register_cell("inputs", "active_deal", "Inputs", "C", 5)


if __name__ == "__main__":
    unittest.main()
