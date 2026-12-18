"""Shared numeric rules for workbook and Python model inputs."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import math
from numbers import Rational, Real

from contracts import MODE_INACTIVE_KEYS, ContractValidationError, ValidationRule


def applicable_modes(key: str) -> tuple[int, ...]:
    """Use the same operating scope for the model, the guide and private requests."""
    return tuple(m for m in range(1, 5) if key not in MODE_INACTIVE_KEYS[m])


RULE_DEAL_ID = ValidationRule("whole", "between", "1", "5", "Choose reference deal 1, 2, 3, 4, or 5.")
RULE_CORPORATE_ARCHETYPE = ValidationRule(
    "whole",
    "between",
    "0",
    "5",
    "Choose Archetype 0 (Active Single-Campus Exact Link) or Reference Archetype 1..5.",
)
RULE_SCEN_ID = ValidationRule(
    "whole", "between", "1", "4", "Choose Scenario 1 (Base), 2 (Upside), 3 (Downside), or 4 (6-Mo Delay)."
)
RULE_MODE = ValidationRule(
    "whole",
    "between",
    "1",
    "4",
    "Enter Operating Mode 1 (Self-Build), 2 (Leased Colo), 3 (Token Factory), or 4 (PropCo Landlord).",
)
RULE_SKU = ValidationRule("whole", "between", "1", "9", "Choose an Accelerator SKU from 1 to 9.")
RULE_COOL = ValidationRule("whole", "between", "1", "4", "Choose Cooling Tier 1, 2, 3, or 4.")
RULE_GPU_LIFE = ValidationRule("whole", "between", "4", "6", "Enter a whole GPU useful life of 4, 5, or 6 years.")
RULE_WORKLOAD = ValidationRule("whole", "between", "1", "4", "Choose Workload Profile 1, 2, 3, or 4.")
RULE_BIN = ValidationRule("whole", "between", "0", "1", "Enter 1 to enable this option or 0 to turn it off.")
RULE_TERM_METH = ValidationRule("whole", "between", "1", "2", "Choose Terminal Method 1 (Multiple/Cap) or 2 (Salvage).")
RULE_PROPCO_BASIS = ValidationRule("whole", "between", "1", "2", "Choose 1 for integrated or 2 for standalone NOI.")
RULE_DC_COUNT = ValidationRule(
    "whole", "between", "1", "200", "Enter 1 to 200 modular data centers scaled across this campus or cluster."
)
RULE_RFS_Q = ValidationRule(
    "whole", "between", "1", "32", "Enter a base energization quarter from 1 to 32 (within the 40-quarter horizon)."
)
RULE_QTRS = ValidationRule("whole", "between", "1", "120", "Enter a whole number of quarters from 1 to 120.")
RULE_LIFE_YRS = ValidationRule("whole", "between", "1", "60", "Enter a whole asset useful life from 1 to 60 years.")
RULE_PCT_0_1 = ValidationRule("decimal", "between", "0", "1", "Enter a percentage between 0% and 100%.")
RULE_RATE_HURDLE = ValidationRule("decimal", "between", "0.01", "0.50", "Enter an annual rate between 1.0% and 50.0%.")
RULE_NONNEG = ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive amount.")
RULE_POS = ValidationRule("decimal", "greaterThan", "0", None, "Enter a strictly positive amount.")

RULE_REGIME = ValidationRule(
    "whole",
    "between",
    "1",
    "5",
    "Choose Regime 1 (FERC 2023), 2 (PJM M14H/GS-5), 3 (ERCOT Batch Zero/SB6), 4 (Industrial Brownfield), or 5 (Hydro Basin).",
)
RULE_LEAD_Q = ValidationRule("whole", "between", "0", "24", "Enter pre-NTP lead time from 0 to 24 quarters.")
RULE_AIR_PATH = ValidationRule(
    "whole",
    "between",
    "1",
    "3",
    "Choose generator case 1 (Tier 4 SCR), 2 (Tier 2 diesel) or 3 (grid/fuel cell).",
)
RULE_GEN_SHARE = ValidationRule(
    "decimal", "between", "0", "1.5", "Enter standby engine sizing between 0% and 150% of IT MW."
)
RULE_GEN_HRS = ValidationRule(
    "decimal", "between", "0", "500", "Enter annual generator runtime between 0 and 500 hours/yr."
)
RULE_REL_Q = ValidationRule("whole", "between", "1", "40", "Enter collateral release tenor from 1 to 40 quarters.")
RULE_ESA_LIFE = ValidationRule(
    "whole", "between", "5", "40", "Enter ESA connection rights useful life from 5 to 40 years."
)
RULE_ARO_DISC = ValidationRule(
    "decimal", "between", "0.01", "0.25", "Enter an annual ARO discount rate between 1% and 25%."
)

PHASE_CAPACITY_KEYS = ("phase1_mw", "phase2_mw", "phase3_mw")

MODEL_INPUT_RULES: dict[str, ValidationRule] = {
    "active_deal_id": RULE_DEAL_ID,
    "scenario_id": RULE_SCEN_ID,
    # Inputs
    "operating_mode": RULE_MODE,
    "primary_chip_id": RULE_SKU,
    "refresh_chip_id": RULE_SKU,
    "cooling_tier_id": RULE_COOL,
    "gpu_useful_life_yrs": RULE_GPU_LIFE,
    "workload_profile_id": RULE_WORKLOAD,
    "use_fp4_precision": RULE_BIN,
    "enable_yr6_refresh": RULE_BIN,
    "campus_dc_count": RULE_DC_COUNT,
    "phase1_mw": RULE_NONNEG,
    "phase1_rfs_q": RULE_RFS_Q,
    "phase2_mw": RULE_NONNEG,
    "phase2_rfs_q": RULE_RFS_Q,
    "phase3_mw": RULE_NONNEG,
    "phase3_rfs_q": RULE_RFS_Q,
    "land_interconnect_m_mw": RULE_NONNEG,
    "core_shell_m_mw": RULE_NONNEG,
    "base_mep_m_mw": RULE_NONNEG,
    "build_quarters": RULE_QTRS,
    "sales_tax_rate": RULE_PCT_0_1,
    "dc_tax_exemption_pct": RULE_PCT_0_1,
    "shell_life_yrs": RULE_LIFE_YRS,
    "mep_life_yrs": RULE_LIFE_YRS,
    "maint_capex_pct_rev": RULE_PCT_0_1,
    "propco_lease_kw_mo": RULE_NONNEG,
    "propco_annual_escalator": RULE_PCT_0_1,
    "propco_nnn_passthrough": RULE_PCT_0_1,
    "cross_connect_rack_mo": RULE_NONNEG,
    "compute_it_share": RULE_PCT_0_1,
    "rma_spare_buffer": RULE_PCT_0_1,
    "commit_rate_override_hr": RULE_NONNEG,
    "committed_share": RULE_PCT_0_1,
    "contract_term_qtrs": RULE_QTRS,
    "customer_prepay_pct": RULE_PCT_0_1,
    "spot_base_util": RULE_PCT_0_1,
    "secondary_rate_retain": RULE_PCT_0_1,
    "hw_vendor_deposit_pct": RULE_PCT_0_1,
    "unpaid_capex_ap_pct": RULE_PCT_0_1,
    "colo_rent_kw_mo": RULE_NONNEG,
    "colo_lease_term_qtrs": RULE_QTRS,
    "asc842_discount_rate": RULE_RATE_HURDLE,
    "input_price_m_tok": RULE_NONNEG,
    "cached_input_disc": RULE_PCT_0_1,
    "output_price_m_tok": RULE_NONNEG,
    "output_token_share": RULE_PCT_0_1,
    "prompt_cache_hit_rate": RULE_PCT_0_1,
    "fp4_throughput_mult": RULE_POS,
    "pd_disagg_mult": RULE_POS,
    "inference_fleet_util": RULE_PCT_0_1,
    "grid_power_mwh": RULE_NONNEG,
    "btm_gas_share": RULE_PCT_0_1,
    "btm_power_mwh": RULE_NONNEG,
    "power_annual_esc": RULE_PCT_0_1,
    "water_chem_mwh": RULE_NONNEG,
    "dc_ops_staff_mw_yr": RULE_NONNEG,
    "rma_maint_pct_it": RULE_PCT_0_1,
    "prop_tax_ins_mw_yr": RULE_NONNEG,
    "sre_infra_pct_rev": RULE_PCT_0_1,
    "rd_base_qtr_m": RULE_NONNEG,
    "rd_pct_rev": RULE_PCT_0_1,
    "sga_base_qtr_m": RULE_NONNEG,
    "sga_pct_rev": RULE_PCT_0_1,
    "ar_days": RULE_NONNEG,
    "ap_days": RULE_NONNEG,
    "base_sofr": RULE_PCT_0_1,
    "propco_max_ltc": RULE_PCT_0_1,
    "propco_spread_bps": RULE_NONNEG,
    "propco_amort_qtrs": RULE_QTRS,
    "propco_min_dscr_cov": RULE_POS,
    "propco_min_debt_yield": RULE_RATE_HURDLE,
    "propco_underwriting_basis": RULE_PROPCO_BASIS,
    "propco_underwriting_rent_kw_mo": RULE_NONNEG,
    "propco_underwriting_owner_cost_m_mw_yr": RULE_NONNEG,
    "propco_underwriting_reserve_m_mw_yr": RULE_NONNEG,
    "enable_pref_equity": RULE_BIN,
    "pref_share_of_fac": RULE_PCT_0_1,
    "pref_pik_div_rate": RULE_PCT_0_1,
    "pref_moic_floor": RULE_POS,
    "ddtl_advance_rate": RULE_PCT_0_1,
    "ddtl_spread_bps": RULE_NONNEG,
    "ddtl_amort_qtrs": RULE_QTRS,
    "debt_upfront_fee_pct": RULE_PCT_0_1,
    "fee_amort_qtrs": RULE_QTRS,
    "corp_tax_rate": RULE_PCT_0_1,
    "year1_bonus_depr_pct": RULE_PCT_0_1,
    "original_gpu_bonus_eligible_share": RULE_PCT_0_1,
    "refresh_bonus_depr_pct": RULE_PCT_0_1,
    "refresh_gpu_bonus_eligible_share": RULE_PCT_0_1,
    "min_cash_buffer_m": RULE_NONNEG,
    "cash_sweep_threshold_m": RULE_NONNEG,
    "common_dist_sweep_pct": RULE_PCT_0_1,
    "wacc": RULE_RATE_HURDLE,
    "cost_of_equity": RULE_RATE_HURDLE,
    "exit_cap_rate": RULE_RATE_HURDLE,
    "exit_ebitda_mult": RULE_POS,
    "terminal_method": RULE_TERM_METH,
    "hw_salvage_pct": RULE_PCT_0_1,
    "exit_renew_expiring_host_lease": RULE_BIN,
    "exit_host_renewal_cost_m": RULE_NONNEG,
    "exit_gpu_replacement_cost_m": RULE_NONNEG,
    "exit_closure_cost_m": RULE_NONNEG,
    # Pre-NTP & Queue Security
    "prentp_regime_id": RULE_REGIME,
    "zoning_water_lead_qtrs": RULE_LEAD_Q,
    "queue_study_lead_qtrs": RULE_LEAD_Q,
    "mpt_lead_qtrs": RULE_LEAD_Q,
    "air_permit_pathway": RULE_AIR_PATH,
    "backup_gen_share_mw": RULE_GEN_SHARE,
    "backup_gen_test_hrs_yr": RULE_GEN_HRS,
    "queue_study_crd_m_mw": RULE_NONNEG,
    "substation_upgrade_sec_m_mw": RULE_NONNEG,
    "utility_lease_sec_m_mw": RULE_NONNEG,
    "lc_surety_sub_share": RULE_PCT_0_1,
    "lc_annual_fee_bps": RULE_NONNEG,
    "collateral_release_qtrs": RULE_REL_Q,
    "mpt_slot_deposit_pct": RULE_PCT_0_1,
    "prentp_devex_m_mw": RULE_NONNEG,
    "prentp_pursuit_exp_share": RULE_PCT_0_1,
    "esa_dev_rights_m_mw": RULE_NONNEG,
    "esa_amort_yrs": RULE_ESA_LIFE,
    "brownfield_aro_m_mw": RULE_NONNEG,
    "aro_discount_rate": RULE_ARO_DISC,
}


def validate_model_input(key: str, value: object, *, label: str | None = None) -> int | float:
    """Check one value against its workbook rule and return a normalized number."""
    rule = MODEL_INPUT_RULES.get(key)
    if rule is None:
        raise ContractValidationError(f"Unknown model input {key!r}")
    return validate_numeric_input(rule, value, name=label or key)


def validate_numeric_input(rule: ValidationRule, value: object, *, name: str) -> int | float:
    """Enforce a numeric workbook rule before returning a model-native number."""
    if rule.kind not in ("decimal", "whole"):
        raise RuntimeError(f"Unsupported model validation kind for {name}: {rule.kind}")
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
        raise ContractValidationError(f"{name} must be a number. {rule.error_msg}")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ContractValidationError(f"{name} must be finite. {rule.error_msg}") from error
    if not math.isfinite(number):
        raise ContractValidationError(f"{name} must be finite. {rule.error_msg}")
    if number == 0 and value != 0:
        raise ContractValidationError(f"{name} is too close to zero to represent as a model input. {rule.error_msg}")
    if rule.kind == "whole" and value != int(value):
        raise ContractValidationError(f"{name} must be a whole number. {rule.error_msg}")

    if isinstance(value, Decimal):
        parse_bound = Decimal
    elif isinstance(value, Rational):
        parse_bound = Fraction
    else:
        parse_bound = float
    minimum = parse_bound(rule.formula1)
    if rule.operator == "between" and rule.formula2 is not None:
        valid = minimum <= value <= parse_bound(rule.formula2)
    elif rule.operator == "greaterThanOrEqual":
        valid = value >= minimum
    elif rule.operator == "greaterThan":
        valid = value > minimum
    else:
        raise RuntimeError(f"Unsupported model validation bounds for {name}: {rule.operator}")
    if not valid:
        raise ContractValidationError(f"{name} is outside its allowed range. {rule.error_msg}")
    return int(number) if rule.kind == "whole" else number
