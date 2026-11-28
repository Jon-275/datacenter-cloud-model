"""Unit tests for ModelContracts/v1, active ScenarioSnapshot digests, and WorkbookRegistry."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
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
from model_data import DEFAULT_INPUTS, get_scenario, resolve_inputs, run_model  # noqa: E402
from model_input_rules import MODEL_INPUT_RULES  # noqa: E402


class ContractsAndRegistryTests(unittest.TestCase):
    def test_shared_rules_cover_defaults_and_each_reference_deal(self) -> None:
        """Keep the input inventory and default presets within the workbook domains."""
        self.assertEqual(MODEL_INPUT_RULES.keys(), DEFAULT_INPUTS.keys())
        self.assertEqual(resolve_inputs(), DEFAULT_INPUTS)
        for preset in DEAL_PRESETS:
            with self.subTest(deal_id=preset.deal_id):
                self.assertEqual(
                    resolve_inputs({"active_deal_id": preset.deal_id}),
                    DEFAULT_INPUTS | preset.overrides | {"active_deal_id": preset.deal_id},
                )

    def test_python_inputs_reject_values_the_workbook_cannot_accept(self) -> None:
        """Reject unsupported inputs before constructing model results."""
        invalid = (
            ("active_deal_id", 1.5),
            ("scenario_id", 2.5),
            ("scenario_id", "2"),
            ("primary_chip_id", 3.5),
            ("workload_profile_id", 0),
            ("campus_dc_count", 201),
            ("phase1_mw", -100),
            ("phase1_rfs_q", 33),
            ("phase1_mww", 99),
            ("compute_it_share", float("nan")),
            ("committed_share", float("inf")),
            ("committed_share", Decimal("1.0000000000000000000001")),
            ("enable_yr6_refresh", True),
            ("backup_gen_test_hrs_yr", 501),
            ("air_permit_pathway", 4),
            ("aro_discount_rate", 0),
        )
        for key, value in invalid:
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ContractValidationError, key):
                run_model({key: value})

    def test_python_selectors_are_validated_before_conversion(self) -> None:
        """Treat whole-valued numbers as selectors and reject silent truncation."""
        for invalid in (0, 6, 2.5, True, "2", float("inf")):
            with self.subTest(deal_id=invalid), self.assertRaisesRegex(ContractValidationError, "deal_id"):
                resolve_inputs(deal_id=invalid)
        with self.assertRaisesRegex(ContractValidationError, "active_deal_id"):
            resolve_inputs({"active_deal_id": 2.5}, deal_id=2)
        with self.assertRaisesRegex(ContractValidationError, "scenario_id"):
            get_scenario(2.5)

        chosen = resolve_inputs({"scenario_id": 4.0, "phase2_mw": 0, "phase3_mw": 0}, deal_id=2.0)
        self.assertEqual(chosen["active_deal_id"], 2)
        self.assertEqual(chosen["operating_mode"], 2)
        self.assertEqual(chosen["scenario_id"], 4)
        chosen_explicitly = resolve_inputs({"active_deal_id": 3}, deal_id=2)
        self.assertEqual(chosen_explicitly["active_deal_id"], 2)
        self.assertEqual(chosen_explicitly["operating_mode"], 2)

    def test_python_rejects_the_empty_campus_audit_case(self) -> None:
        """A worksheet audit failure for zero active capacity also fails in Python."""
        with self.assertRaisesRegex(ContractValidationError, "positive capacity"):
            run_model({"phase1_mw": 0, "phase2_mw": 0, "phase3_mw": 0}, deal_id=1)

    def test_input_normalization_retains_exact_numeric_boundaries(self) -> None:
        """Compare the supplied rational to the exact boundary before normalization."""
        resolved = resolve_inputs(
            {
                "wacc": Fraction(1, 100),
                "cost_of_equity": Fraction(1, 2),
                "phase1_mw": Decimal("5.125"),
                "campus_dc_count": Fraction(3),
            }
        )
        self.assertEqual(resolved["wacc"], 0.01)
        self.assertEqual(resolved["cost_of_equity"], 0.50)
        self.assertEqual(resolved["phase1_mw"], 5.125)
        self.assertEqual(resolved["campus_dc_count"], 3)
        with self.assertRaisesRegex(ContractValidationError, "wacc"):
            resolve_inputs({"wacc": Fraction(10**30 - 1, 10**32)})

    def test_input_normalization_rejects_underflow_to_zero(self) -> None:
        """A nonzero input must retain its sign and nonzero value in the model."""
        for key in ("exit_ebitda_mult", "phase1_mw"):
            with self.subTest(key=key), self.assertRaisesRegex(ContractValidationError, key):
                resolve_inputs({key: Decimal("1e-1000")})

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
