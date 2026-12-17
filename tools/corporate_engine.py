"""Modular Multi-Campus Corporate Portfolio & HoldCo Roll-Up Engine (1..N Campuses).

Scales the single-campus 40-quarter physics & accounting engine (`model_data.run_model`)
to an arbitrary corporate portfolio of `1..N` heterogeneous regional campuses with:
  - 5-stage GW capacity funnel (Prospective -> Pre-NTP Queue -> Contracted -> Under Construction -> Active IT MW)
  - Per-campus MW scaling, quarter/year NTP staggering, and 3 consolidation modes:
      1 = 100% Wholly-Owned Consolidated Campus
      2 = Consolidated VIE with Noncontrolling Interest (e.g., TopCo / Preferred JV)
      3 = Unconsolidated Equity-Method JV + HoldCo Asset/Development Management Fees (e.g., xScale / Private Fund JV)
  - Unallocated Corporate HoldCo Platform R&D, Executive/Public-Co G&A, and Stock-Based Compensation (SBC)
  - HoldCo Revolving Letter of Credit (L/C) Facility substituting Standby L/Cs for trapped campus cash utility escrows
  - HoldCo Convertible Senior Notes & Consolidated Federal NOL Tax Shield (ASC 740 / IRC Sec. 172 80% cap + VA toggle)
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np


from contracts import ACCOUNTING, ContractValidationError, ValidationRule
from irr_policy import annualized_irr
from model_data import N_QUARTERS, run_model, resolve_inputs
from portfolio_treasury import settle_parent
from model_input_rules import (
    PHASE_CAPACITY_KEYS,
    RULE_BIN,
    RULE_DC_COUNT,
    RULE_NONNEG,
    RULE_PCT_0_1,
    RULE_POS,
    RULE_RATE_HURDLE,
    RULE_CORPORATE_ARCHETYPE,
    validate_model_input,
    validate_numeric_input,
)


CONSOLIDATION_WHOLLY_OWNED = 1
CONSOLIDATION_VIE_WITH_NCI = 2
CONSOLIDATION_EQUITY_METHOD_JV = 3


@dataclass(frozen=True, slots=True)
class CampusSlotSpec:
    """Configuration for one regional cluster (1..N data centers of variable MW) in a 1..N corporate portfolio."""

    slot_id: int
    name: str
    enabled: int = 1
    archetype_id: int | float = 1  # 0 = Active Deal, 1..5 = Reference Deals 1..5
    target_it_mw: float = 100.0  # Total cluster MW, superseded by explicit mw_per_dc
    ntp_start_year: int = 1  # 1..10 (maps to ntp_start_qtr = (year - 1) * 4 + 1 unless overridden)
    ntp_start_qtr: int | None = None  # Optional 1..40 quarter-granular start override
    consolidation_mode: int = CONSOLIDATION_WHOLLY_OWNED  # 1=Consolidated, 2=VIE w/ NCI, 3=Equity-Method JV
    sponsor_stake_pct: float = 1.00  # 0.0..1.0 sponsor economic ownership
    pipeline_mult: float = 1.50  # Pre-NTP load-study & early pipeline MW per contracted MW
    overrides: dict[str, Any] = field(default_factory=dict)
    dc_count: int = 1  # 1..N modular data centers in this regional cluster
    mw_per_dc: float | None = None  # Optional variable Critical IT MW per data center

    @property
    def effective_start_qtr(self) -> int:
        if self.ntp_start_qtr is not None:
            return int(self.ntp_start_qtr)
        return (int(self.ntp_start_year) - 1) * 4 + 1

    @property
    def effective_mw_per_dc(self) -> float:
        if self.mw_per_dc is not None:
            return float(self.mw_per_dc)
        return float(self.target_it_mw) / max(1, int(self.dc_count))

    @property
    def effective_it_mw(self) -> float:
        if self.mw_per_dc is not None:
            return float(self.dc_count) * float(self.mw_per_dc)
        return float(self.target_it_mw)


@dataclass(frozen=True, slots=True)
class HoldCoConfig:
    """Corporate HoldCo overhead, L/C treasury, convertible debt, and consolidated tax/NOL parameters."""

    holdco_ga_base_yr_m: float = 28.0  # Unallocated corporate executive, legal, audit & public-co G&A ($M/yr)
    holdco_ga_pct_rev: float = 0.015  # Variable HoldCo G&A (% of consolidated ex-power revenue)
    holdco_rd_base_yr_m: float = 20.0  # Shared corporate orchestration & software platform R&D ($M/yr)
    holdco_sbc_pct_rev: float = 0.020  # Non-cash corporate SBC (% of consolidated revenue)
    jv_mgmt_fee_pct_rev: float = 0.040  # HoldCo dev/asset/leasing fee (% of gross unconsolidated JV revenue)
    lc_facility_limit_m: float = 250.0  # HoldCo Revolving L/C Facility commitment ($M)
    lc_escrow_sub_target_pct: float = 0.80  # Target share of consolidated campus cash utility escrows replaced by L/Cs
    holdco_lc_issued_bps: float = 150.0  # Annual fee on issued HoldCo Standby L/Cs (bps)
    holdco_lc_undrawn_bps: float = 35.0  # Annual commitment fee on undrawn HoldCo L/C revolver capacity (bps)
    holdco_convert_principal_m: float = 400.0  # HoldCo Convertible Senior Notes principal issued at Q1 ($M)
    holdco_convert_coupon_pct: float = 0.0275  # HoldCo Convertible Senior Notes cash coupon (2.75%)
    opening_nol_pool_m: float = 120.0  # Opening federal Net Operating Loss (NOL) carryforward ($M)
    corp_tax_rate: float = 0.21  # Statutory federal/blended corporate tax rate
    nol_offset_cap_pct: float = getattr(ACCOUNTING, "irc172_nol_offset_cap", 0.80)  # IRC Sec. 172 80% cap
    valuation_allowance_flag: int = 0  # 1 = full valuation allowance against NOL deferred tax assets
    corp_wacc: float = 0.095  # Consolidated corporate WACC
    corp_ke: float = 0.145  # Corporate sponsor cost of equity
    corp_exit_ebitda_mult: float = 6.50  # Terminal EV / Year-10 Consolidated Corporate Adjusted EBITDA multiple


# Default Modular Multi-Campus Corporate Fleet (5 Regional Clusters / 13 Variable-Size Data Centers = 1,200 MW; pass any 1..N sequence)
DEFAULT_CORPORATE_SLOTS: tuple[CampusSlotSpec, ...] = (
    CampusSlotSpec(
        slot_id=1,
        name="Cluster 1 — Northern Plains Cool-Climate AI Factory",
        enabled=1,
        archetype_id=1,
        target_it_mw=300.0,
        ntp_start_year=1,
        consolidation_mode=CONSOLIDATION_WHOLLY_OWNED,
        sponsor_stake_pct=1.00,
        pipeline_mult=1.50,
        dc_count=3,
        mw_per_dc=100.0,
    ),
    CampusSlotSpec(
        slot_id=2,
        name="Cluster 2 — Tier-1 Metro Leased-Colo Cluster",
        enabled=1,
        archetype_id=2,
        target_it_mw=150.0,
        ntp_start_year=1,
        consolidation_mode=CONSOLIDATION_WHOLLY_OWNED,
        sponsor_stake_pct=1.00,
        pipeline_mult=1.00,
        dc_count=2,
        mw_per_dc=75.0,
    ),
    CampusSlotSpec(
        slot_id=3,
        name="Cluster 3 — Hydro Basin Managed Token Factory",
        enabled=1,
        archetype_id=3,
        target_it_mw=100.0,
        ntp_start_year=2,
        consolidation_mode=CONSOLIDATION_WHOLLY_OWNED,
        sponsor_stake_pct=1.00,
        pipeline_mult=2.00,
        dc_count=2,
        mw_per_dc=50.0,
    ),
    CampusSlotSpec(
        slot_id=4,
        name="Cluster 4 — Hyperscale Turnkey PropCo JV (xScale Style)",
        enabled=1,
        archetype_id=4,
        target_it_mw=400.0,
        ntp_start_year=1,
        consolidation_mode=CONSOLIDATION_EQUITY_METHOD_JV,
        sponsor_stake_pct=0.25,
        pipeline_mult=1.50,
        dc_count=4,
        mw_per_dc=100.0,
    ),
    CampusSlotSpec(
        slot_id=5,
        name="Cluster 5 — Industrial Brownfield Smelter Yard (VIE)",
        enabled=1,
        archetype_id=5,
        target_it_mw=250.0,
        ntp_start_year=2,
        consolidation_mode=CONSOLIDATION_VIE_WITH_NCI,
        sponsor_stake_pct=0.85,
        pipeline_mult=1.50,
        dc_count=2,
        mw_per_dc=125.0,
    ),
)

DEFAULT_HOLDCO = HoldCoConfig()


def _shift_40q(arr: np.ndarray, start_qtr: int) -> np.ndarray:
    """Map a sized campus schedule to the parent calendar, truncating at Q40."""
    out = np.zeros(N_QUARTERS, dtype=float)
    offset = start_qtr - 1
    out[offset:] = arr[: N_QUARTERS - offset]
    return out


def _run_slot(slot: CampusSlotSpec, deal_id: int, scenario_id: int, holdco: HoldCoConfig) -> dict[str, Any]:
    """Scale each phase before running operating costs, treasury and local exit."""
    try:
        inputs = resolve_inputs({"scenario_id": scenario_id, **slot.overrides}, deal_id=deal_id)
        source_mw = sum(inputs[key] for key in PHASE_CAPACITY_KEYS)
        for key in PHASE_CAPACITY_KEYS:
            inputs[key] = inputs[key] / source_mw * slot.effective_mw_per_dc
        inputs["campus_dc_count"] = slot.dc_count
        site = run_model(
            inputs,
            deal_id=deal_id,
            exit_quarter=N_QUARTERS + 1 - slot.effective_start_qtr,
            exit_multiple=holdco.corp_exit_ebitda_mult,
            jv_fee_pct=holdco.jv_mgmt_fee_pct_rev if slot.consolidation_mode == CONSOLIDATION_EQUITY_METHOD_JV else 0.0,
        )
        if site["host_lease_gap"] > 0:
            raise ContractValidationError("The host lease ends before the customer contract.")
        if site["advance_excess_m"] > 1e-8:
            raise ContractValidationError("The advance exceeds committed bookings.")
        return site
    except ContractValidationError as error:
        raise ContractValidationError(f"Slot {slot.slot_id}, Deal {deal_id}: {error}") from error


def validate_slot(slot: CampusSlotSpec) -> None:
    """Reject fractional counts, non-finite values and out-of-horizon starts before casting."""
    checks = {
        "enabled": RULE_BIN,
        "archetype_id": RULE_CORPORATE_ARCHETYPE,
        "dc_count": RULE_DC_COUNT,
        "consolidation_mode": ValidationRule("whole", "between", "1", "3", "Choose ownership mode 1, 2 or 3."),
        "sponsor_stake_pct": RULE_PCT_0_1,
        "pipeline_mult": RULE_NONNEG,
        "ntp_start_year": ValidationRule("whole", "between", "1", "10", "Enter start year 1 to 10."),
    }
    if slot.ntp_start_qtr is not None:
        checks["ntp_start_qtr"] = ValidationRule("whole", "between", "1", "40", "Enter start quarter 1 to 40.")
    capacity = "target_it_mw" if slot.mw_per_dc is None else "mw_per_dc"
    checks[capacity] = RULE_POS if slot.enabled else RULE_NONNEG
    for name, rule in checks.items():
        validate_numeric_input(rule, getattr(slot, name), name=f"slot.{name}")
    if slot.effective_mw_per_dc > 5000:
        raise ContractValidationError(f"slot.{capacity} exceeds 5,000 MW per data center.")


def _validate_holdco(holdco: HoldCoConfig) -> None:
    """Validate parent controls against workbook-compatible bounds."""
    checks = {
        RULE_NONNEG: (
            "holdco_ga_base_yr_m",
            "holdco_rd_base_yr_m",
            "lc_facility_limit_m",
            "holdco_lc_issued_bps",
            "holdco_lc_undrawn_bps",
            "holdco_convert_principal_m",
            "opening_nol_pool_m",
        ),
        RULE_PCT_0_1: (
            "holdco_ga_pct_rev",
            "holdco_sbc_pct_rev",
            "jv_mgmt_fee_pct_rev",
            "lc_escrow_sub_target_pct",
            "holdco_convert_coupon_pct",
            "corp_tax_rate",
            "nol_offset_cap_pct",
        ),
        RULE_RATE_HURDLE: ("corp_wacc", "corp_ke"),
        RULE_BIN: ("valuation_allowance_flag",),
        RULE_POS: ("corp_exit_ebitda_mult",),
    }
    for rule, names in checks.items():
        for name in names:
            validate_numeric_input(rule, getattr(holdco, name), name=f"holdco.{name}")


def _portfolio_status(managed: np.ndarray, enabled: bool) -> str:
    """Distinguish an empty fleet from accepted deals awaiting service or in run-off."""
    if not enabled:
        return "empty"
    if managed[-1] > 0:
        return "operating"
    return "run-off" if managed.any() else "pre-operating"


def _return_reason(cash: np.ndarray, irr: float | None) -> str | None:
    """Keep a valid zero rate distinct from an unsupported or non-unique result."""
    if irr is not None:
        return None
    if not (np.any(cash > 0) and np.any(cash < 0)):
        return "IRR needs both positive and negative cash flows."
    return "No unique quarterly return could be verified."


def run_corporate_portfolio(
    campuses: Sequence[CampusSlotSpec] = DEFAULT_CORPORATE_SLOTS,
    holdco: HoldCoConfig = DEFAULT_HOLDCO,
    *,
    active_deal_id: int | float = 1,
    scenario_id: int | float = 1,
) -> dict[str, Any]:
    """Run full 40-quarter corporate simulation across 1..N heterogeneous campuses."""
    _validate_holdco(holdco)
    selected_deal = int(validate_model_input("active_deal_id", active_deal_id))
    selected_scenario = int(validate_model_input("scenario_id", scenario_id))

    def z() -> np.ndarray:
        """Allocate an independent quarterly series."""
        return np.zeros(N_QUARTERS, dtype=float)

    # 5-Stage GW/MW Capacity Funnel (40 quarters)
    stage1_prospective_mw = z()
    stage2_prentp_queue_mw = z()
    stage3_contracted_prebuild_mw = z()
    stage4_under_construction_mw = z()
    stage5_active_managed_mw = z()
    stage5_active_consolidated_mw = z()

    # Consolidated Campus Segment Roll-Up (40 quarters)
    cons_rev_m = z()
    cons_ex_pwr_rev_m = z()
    cons_seg_ebitda_m = z()
    cons_da_m = z()
    cons_spv_int_m = z()
    cons_spv_fee_amort_m = z()
    cons_capex_cfi_ex_restr_m = z()
    cons_wc_prepay_cfo_m = z()
    cons_lease_cfo_m = z()
    cons_gross_restr_cash_m = z()
    cons_spv_debt_end_m = z()
    cons_pref_end_m = z()
    cons_spv_cff_m = z()
    cons_rpo_end_m = z()

    # Noncontrolling Interest (Mode 2 VIE) & Unconsolidated Equity-Method JV (Mode 3)
    vie_nci_net_inc_m = z()
    vie_nci_cf_leak_m = z()
    jv_gross_rev_m = z()
    jv_equity_income_m = z()
    jv_mgmt_fee_m = z()
    jv_equity_contrib_m = z()
    jv_cash_div_in_m = z()
    jv_exit_proceeds_m = 0.0
    vie_exit_nci_leak_m = 0.0

    cons_cash_m = z()
    cons_cash_tax_m = z()
    cons_common_m = z()
    cons_project_cf_m = z()
    cons_exit_m = 0.0
    corp_term_ev = 0.0
    campus_results: list[dict[str, Any]] = []

    for slot in campuses:
        validate_slot(slot)
        tot_slot_mw = slot.effective_it_mw
        if slot.enabled == 0 or tot_slot_mw <= 0.0:
            continue

        deal_id = int(slot.archetype_id) or selected_deal
        site = _run_slot(slot, deal_id, selected_scenario, holdco)
        sq = slot.effective_start_qtr
        stake = float(slot.sponsor_stake_pct)
        cmode = int(slot.consolidation_mode)

        act_mw = _shift_40q(site["active_it_mw"], sq)
        pipe_mw = tot_slot_mw * float(slot.pipeline_mult)

        # Before sq: campus is in Stage 3 (Contracted Pre-Build); from sq onward: un-energized MW is Stage 4 (CIP)
        for q in range(N_QUARTERS):
            q1 = q + 1
            stage1_prospective_mw[q] += pipe_mw * 0.60
            stage2_prentp_queue_mw[q] += pipe_mw * 0.40
            if q1 < sq:
                stage3_contracted_prebuild_mw[q] += tot_slot_mw
            else:
                stage4_under_construction_mw[q] += max(0.0, tot_slot_mw - act_mw[q])
            stage5_active_managed_mw[q] += act_mw[q]
            if cmode in (CONSOLIDATION_WHOLLY_OWNED, CONSOLIDATION_VIE_WITH_NCI):
                stage5_active_consolidated_mw[q] += act_mw[q]

        rev = _shift_40q(site["total_rev_m"], sq)
        ex_rev = _shift_40q(site["ex_pwr_rev_m"], sq)
        ebitda = _shift_40q(site["adj_ebitda"], sq)
        da_tot = _shift_40q(
            site["fac_book_da"]
            + site["it_book_da"]
            + site.get("esa_intang_amort", 0.0)
            + site.get("aro_accretion", 0.0),
            sq,
        )
        spv_int = _shift_40q(site["tot_cash_interest"], sq)
        fee_am = _shift_40q(site["fee_amort_m"], sq)
        cfi_ex_restr = _shift_40q(site["cfi"] - site.get("cfi_restr_cash", 0.0), sq)
        wc_cfo = _shift_40q(
            -(site["ar_end"] - np.concatenate(([0.0], site["ar_end"][:-1])))
            + (site["ap_end"] - np.concatenate(([0.0], site["ap_end"][:-1])))
            + (site["def_rev_end"] - np.concatenate(([0.0], site["def_rev_end"][:-1]))),
            sq,
        )
        lease_cfo = _shift_40q(site["cfo_lease_adj"], sq)
        restr_end = _shift_40q(site.get("restr_cash_end", np.zeros(N_QUARTERS, dtype=float)), sq)
        spv_debt = _shift_40q(site["propco_debt_end"] + site["ddtl_end"], sq)
        pref_end = _shift_40q(site["pref_end"], sq)
        spv_cff = _shift_40q(
            site["propco_debt_draw"]
            - site["propco_debt_repay"]
            + site["ddtl_draw"]
            - site["ddtl_repay"]
            - (site["propco_debt_draw"] + site["ddtl_draw"]) * float(site["inp"]["debt_upfront_fee_pct"])
            + site["pref_draw"]
            - site["pref_cash_div"],
            sq,
        )
        rpo_end = _shift_40q(site["rpo_end"], sq)
        net_inc_campus = _shift_40q(site["net_income_common"], sq)
        eq_iss = _shift_40q(site["common_eq_issued"], sq)
        eq_dist = _shift_40q(site["common_cash_dist"], sq)

        if cmode in (CONSOLIDATION_WHOLLY_OWNED, CONSOLIDATION_VIE_WITH_NCI):
            cons_cash_m += _shift_40q(site["cash_end"], sq)
            cons_cash_tax_m += _shift_40q(site["cash_tax_paid"], sq)
            cons_common_m += eq_dist - eq_iss
            cons_project_cf_m += _shift_40q(site["unlev_cf_vec"], sq)
            cons_exit_m += site["net_exit_eq"]
            corp_term_ev += site["term_ev"]
            cons_rev_m += rev
            cons_ex_pwr_rev_m += ex_rev
            cons_seg_ebitda_m += ebitda
            cons_da_m += da_tot
            cons_spv_int_m += spv_int
            cons_spv_fee_amort_m += fee_am
            cons_capex_cfi_ex_restr_m += cfi_ex_restr
            cons_wc_prepay_cfo_m += wc_cfo
            cons_lease_cfo_m += lease_cfo
            cons_gross_restr_cash_m += restr_end
            cons_spv_debt_end_m += spv_debt
            cons_pref_end_m += pref_end
            cons_spv_cff_m += spv_cff
            cons_rpo_end_m += rpo_end

            if cmode == CONSOLIDATION_VIE_WITH_NCI and stake < 1.0:
                nci_share = 1.0 - stake
                vie_nci_net_inc_m += net_inc_campus * nci_share
                vie_nci_cf_leak_m += (eq_dist - eq_iss) * nci_share
                vie_exit_nci_leak_m += site["net_exit_eq"] * nci_share
        else:
            # Unconsolidated Equity-Method JV (e.g., xScale 25% / Hyperscale Fund 20%)
            jv_gross_rev_m += rev
            jv_mgmt_fee_m += _shift_40q(site["jv_fee_m"], sq)
            jv_equity_income_m += net_inc_campus * stake
            jv_equity_contrib_m += eq_iss * stake
            jv_cash_div_in_m += eq_dist * stake
            jv_exit_proceeds_m += site["net_exit_eq"] * stake

        campus_results.append(
            {
                "slot": slot,
                "common_eq_issued": eq_iss,
                "common_cash_dist": eq_dist,
                "jv_fee_m": _shift_40q(site["jv_fee_m"], sq),
                "net_exit_eq": site["net_exit_eq"],
                "term_ev": site["term_ev"],
                "active_it_mw": act_mw,
                "rev_m": rev,
                "seg_ebitda_m": ebitda,
                "spv_debt_end_m": spv_debt,
            }
        )

    # HoldCo Revolving L/C Facility substituting Standby L/Cs for Campus Cash Utility Escrows
    holdco_lc_sub_m = np.minimum(
        float(holdco.lc_facility_limit_m),
        cons_gross_restr_cash_m * float(holdco.lc_escrow_sub_target_pct),
    )
    net_restr_cash_end_m = np.maximum(0.0, cons_gross_restr_cash_m - holdco_lc_sub_m)
    net_restr_cash_beg_m = np.concatenate(([0.0], net_restr_cash_end_m[:-1]))
    corp_cfi_restr_cash_m = -(net_restr_cash_end_m - net_restr_cash_beg_m)

    lc_unused_m = np.maximum(0.0, float(holdco.lc_facility_limit_m) - holdco_lc_sub_m)
    holdco_lc_fee_m = (
        holdco_lc_sub_m * (float(holdco.holdco_lc_issued_bps) / 10000.0) / 4.0
        + lc_unused_m * (float(holdco.holdco_lc_undrawn_bps) / 10000.0) / 4.0
    )

    # Unallocated Corporate HoldCo Overhead & Convertible Notes
    has_any_active = (
        float(np.max(stage5_active_managed_mw + stage4_under_construction_mw + stage3_contracted_prebuild_mw)) > 0.0
    )
    holdco_rd_m = np.full(N_QUARTERS, float(holdco.holdco_rd_base_yr_m) / 4.0 if has_any_active else 0.0)
    holdco_ga_m = (float(holdco.holdco_ga_base_yr_m) / 4.0 if has_any_active else 0.0) + cons_ex_pwr_rev_m * float(
        holdco.holdco_ga_pct_rev
    )
    holdco_sbc_m = cons_rev_m * float(holdco.holdco_sbc_pct_rev)

    corp_total_rev_m = cons_rev_m + jv_mgmt_fee_m
    corp_adj_ebitda_m = cons_seg_ebitda_m + jv_mgmt_fee_m - holdco_rd_m - holdco_ga_m
    corp_ebit_m = corp_adj_ebitda_m - cons_da_m - holdco_sbc_m

    convert_bal_m = np.full(N_QUARTERS, float(holdco.holdco_convert_principal_m) if has_any_active else 0.0)
    convert_int_m = convert_bal_m * (float(holdco.holdco_convert_coupon_pct) / 4.0)
    corp_ebt_m = corp_ebit_m - cons_spv_int_m - cons_spv_fee_amort_m - convert_int_m - holdco_lc_fee_m

    # Consolidated Corporate Tax & Federal NOL Carryforward Pool (IRC Sec. 172 80% cap + Valuation Allowance toggle)
    nol_beg_m, nol_gen_m, nol_used_m, nol_end_m = z(), z(), z(), z()
    corp_cash_tax_m = z()
    va_on = holdco.valuation_allowance_flag == 1
    nol_cap = float(holdco.nol_offset_cap_pct)
    tax_rate = float(holdco.corp_tax_rate)

    # Settle HoldCo tax and carryforwards on annual EBT at the fourth-quarter close.
    nol_pool = float(holdco.opening_nol_pool_m)
    for start in range(0, N_QUARTERS, 4):
        close = start + 3
        ebt_year = float(corp_ebt_m[start : close + 1].sum())
        nol_beg_m[start : close + 1] = nol_pool
        nol_end_m[start:close] = nol_pool
        nol_gen_m[close] = max(0.0, -ebt_year)
        nol_used_m[close] = min(nol_pool, max(0.0, ebt_year) * nol_cap)
        nol_pool += nol_gen_m[close] - nol_used_m[close]
        nol_end_m[close] = nol_pool
        corp_cash_tax_m[close] = max(0.0, ebt_year - nol_used_m[close]) * tax_rate

    # Book EBT is a planning proxy. The allowance affects only the recognized asset and book expense.
    net_nol_dta_m = z() if va_on else nol_end_m * tax_rate
    opening_dta = 0.0 if va_on else holdco.opening_nol_pool_m * tax_rate
    corp_tax_expense_m = corp_cash_tax_m - np.diff(net_nol_dta_m, prepend=opening_dta)
    corp_net_income_m = corp_ebt_m - corp_tax_expense_m + jv_equity_income_m
    corp_net_inc_parent_m = corp_net_income_m - vie_nci_net_inc_m

    # Consolidated Free Cash Flow to Equity (FCFE) & Corporate Platform Valuation
    convert_draw_m = z()
    if has_any_active and float(holdco.holdco_convert_principal_m) > 0.0:
        convert_draw_m[0] = float(holdco.holdco_convert_principal_m)

    corp_cfo_m = (
        corp_adj_ebitda_m
        - cons_spv_int_m
        - convert_int_m
        - holdco_lc_fee_m
        - corp_cash_tax_m
        + cons_wc_prepay_cfo_m
        + cons_lease_cfo_m
        + jv_cash_div_in_m
    )
    cons_cfi_m = cons_capex_cfi_ex_restr_m + corp_cfi_restr_cash_m
    corp_cfi_m = cons_cfi_m - jv_equity_contrib_m
    # Project returns include consolidated debt-free projects and incremental platform costs.
    # The platform and its management contracts end upon sale of the underlying campuses.
    platform_ebitda = jv_mgmt_fee_m - holdco_rd_m - holdco_ga_m
    platform_tax = np.maximum(0.0, platform_ebitda - holdco_sbc_m) * tax_rate
    fcff_vec = cons_project_cf_m + platform_ebitda - platform_tax
    campus_exit_m = cons_exit_m - vie_exit_nci_leak_m + jv_exit_proceeds_m
    parent_flow_m = (
        cons_common_m
        - vie_nci_cf_leak_m
        + jv_cash_div_in_m
        - jv_equity_contrib_m
        + platform_ebitda
        - convert_int_m
        - holdco_lc_fee_m
        + cons_cash_tax_m
        - corp_cash_tax_m
        + np.diff(holdco_lc_sub_m, prepend=0.0)
    )
    parent = settle_parent(parent_flow_m, convert_draw_m, convert_bal_m + holdco_lc_sub_m, campus_exit_m)
    fcfe_vec = parent.owner_flows()
    # Independently rebuild parent cash from the consolidated statements and SPV cash roll.
    cash_residual_m = (
        corp_cfo_m
        + corp_cfi_m
        + cons_spv_cff_m
        - vie_nci_cf_leak_m
        - np.diff(cons_cash_m, prepend=0.0)
        + convert_draw_m
        + parent.calls
        - parent.distributions
        - np.diff(parent.cash, prepend=0.0)
    )
    q_wacc = (1.0 + float(holdco.corp_wacc)) ** 0.25 - 1.0
    q_ke = (1.0 + float(holdco.corp_ke)) ** 0.25 - 1.0

    corp_unlev_npv = float(np.sum(fcff_vec / ((1.0 + q_wacc) ** np.arange(1, N_QUARTERS + 1))))
    corp_lev_npv = float(np.sum(fcfe_vec / ((1.0 + q_ke) ** np.arange(1, N_QUARTERS + 1))))

    corp_unlev_irr = annualized_irr(fcff_vec)
    corp_lev_irr = annualized_irr(fcfe_vec)

    neg_fcfe = float(-np.sum(np.minimum(0.0, fcfe_vec)))
    pos_fcfe = float(np.sum(np.maximum(0.0, fcfe_vec)))
    corp_lev_moic = (pos_fcfe / neg_fcfe) if neg_fcfe > 0.0 else None

    return {
        "portfolio_status": _portfolio_status(stage5_active_managed_mw, has_any_active),
        "corp_lev_irr_reason": _return_reason(fcfe_vec, corp_lev_irr),
        "corp_unlev_irr_reason": _return_reason(fcff_vec, corp_unlev_irr),
        "net_nol_dta_m": net_nol_dta_m,
        "corp_tax_expense_m": corp_tax_expense_m,
        "campuses": campus_results,
        "holdco": holdco,
        "stage1_prospective_mw": stage1_prospective_mw,
        "stage2_prentp_queue_mw": stage2_prentp_queue_mw,
        "stage3_contracted_prebuild_mw": stage3_contracted_prebuild_mw,
        "stage4_under_construction_mw": stage4_under_construction_mw,
        "stage5_active_managed_mw": stage5_active_managed_mw,
        "stage5_active_consolidated_mw": stage5_active_consolidated_mw,
        "total_runway_peak_mw": float(
            np.max(
                stage1_prospective_mw
                + stage2_prentp_queue_mw
                + stage3_contracted_prebuild_mw
                + stage4_under_construction_mw
                + stage5_active_managed_mw
            )
        ),
        "cons_rev_m": cons_rev_m,
        "cons_ex_pwr_rev_m": cons_ex_pwr_rev_m,
        "cons_seg_ebitda_m": cons_seg_ebitda_m,
        "cons_da_m": cons_da_m,
        "cons_spv_int_m": cons_spv_int_m,
        "cons_rpo_end_m": cons_rpo_end_m,
        "jv_gross_rev_m": jv_gross_rev_m,
        "jv_mgmt_fee_m": jv_mgmt_fee_m,
        "jv_equity_income_m": jv_equity_income_m,
        "vie_nci_net_inc_m": vie_nci_net_inc_m,
        "holdco_rd_m": holdco_rd_m,
        "holdco_ga_m": holdco_ga_m,
        "holdco_sbc_m": holdco_sbc_m,
        "cons_gross_restr_cash_m": cons_gross_restr_cash_m,
        "holdco_lc_sub_m": holdco_lc_sub_m,
        "net_restr_cash_end_m": net_restr_cash_end_m,
        "holdco_lc_fee_m": holdco_lc_fee_m,
        "cons_spv_debt_end_m": cons_spv_debt_end_m,
        "cons_pref_end_m": cons_pref_end_m,
        "convert_bal_m": convert_bal_m,
        "convert_int_m": convert_int_m,
        "corp_total_rev_m": corp_total_rev_m,
        "corp_adj_ebitda_m": corp_adj_ebitda_m,
        "corp_ebit_m": corp_ebit_m,
        "corp_ebt_m": corp_ebt_m,
        "nol_beg_m": nol_beg_m,
        "nol_gen_m": nol_gen_m,
        "nol_used_m": nol_used_m,
        "nol_end_m": nol_end_m,
        "corp_cash_tax_m": corp_cash_tax_m,
        "corp_net_income_m": corp_net_income_m,
        "corp_net_inc_parent_m": corp_net_inc_parent_m,
        "corp_cfo_m": corp_cfo_m,
        "corp_cfi_m": corp_cfi_m,
        "corp_fcff_vec": fcff_vec,
        "corp_fcfe_vec": fcfe_vec,
        "corp_term_ev": corp_term_ev,
        "corp_net_exit_eq": parent.exit_equity,
        "exit_shortfall_m": parent.shortfall,
        "campus_exit_m": campus_exit_m,
        "cons_exit_m": cons_exit_m,
        "vie_exit_nci_m": vie_exit_nci_leak_m,
        "jv_exit_m": jv_exit_proceeds_m,
        "jv_cash_div_in_m": jv_cash_div_in_m,
        "jv_equity_contrib_m": jv_equity_contrib_m,
        "convert_draw_m": convert_draw_m,
        "parent_flow_m": parent_flow_m,
        "parent_cash_m": parent.cash,
        "parent_calls_m": parent.calls,
        "parent_dist_m": parent.distributions,
        "cash_residual_m": cash_residual_m,
        "corp_unlev_irr": corp_unlev_irr,
        "corp_unlev_npv": corp_unlev_npv,
        "corp_lev_irr": corp_lev_irr,
        "corp_lev_npv": corp_lev_npv,
        "corp_lev_moic": corp_lev_moic,
    }


def compute_parametric_archetype_10y(deal_id: int | float, scenario_id: int | float = 1) -> dict[str, np.ndarray]:
    """Compute exact 10-year (FY1..FY10) 100-MW archetype vectors from `run_model`."""
    act_mw_y = np.zeros(10, dtype=float)
    rev_y = np.zeros(10, dtype=float)
    ex_rev_y = np.zeros(10, dtype=float)
    ebitda_y = np.zeros(10, dtype=float)
    da_y = np.zeros(10, dtype=float)
    capex_y = np.zeros(10, dtype=float)
    restr_y = np.zeros(10, dtype=float)
    spv_debt_y = np.zeros(10, dtype=float)
    spv_int_y = np.zeros(10, dtype=float)

    m = run_model({"scenario_id": scenario_id}, deal_id=deal_id)
    esa_am = m.get("esa_intang_amort", 0.0)
    aro_ac = m.get("aro_accretion", 0.0)
    cfi_rc = m.get("cfi_restr_cash", 0.0)
    rc_end = m.get("restr_cash_end", np.zeros(N_QUARTERS, dtype=float))
    for y in range(10):
        q0, q1 = y * 4, (y + 1) * 4
        act_mw_y[y] = float(m["active_it_mw"][q1 - 1])
        rev_y[y] = float(np.sum(m["total_rev_m"][q0:q1]))
        ex_rev_y[y] = float(np.sum(m["ex_pwr_rev_m"][q0:q1]))
        ebitda_y[y] = float(np.sum(m["adj_ebitda"][q0:q1]))
        da_y[y] = float(np.sum((m["fac_book_da"] + m["it_book_da"] + esa_am + aro_ac)[q0:q1]))
        capex_y[y] = float(-np.sum((m["cfi"] - cfi_rc)[q0:q1]))
        restr_y[y] = float(rc_end[q1 - 1])
        spv_debt_y[y] = float((m["propco_debt_end"] + m["ddtl_end"] + m["pref_end"])[q1 - 1])
        spv_int_y[y] = float(np.sum((m["tot_cash_interest"] + m["fee_amort_m"])[q0:q1]))

    return {
        "active_it_mw": act_mw_y,
        "rev_m": rev_y,
        "ex_pwr_rev_m": ex_rev_y,
        "seg_ebitda_m": ebitda_y,
        "da_m": da_y,
        "capex_m": capex_y,
        "restr_cash_m": restr_y,
        "spv_debt_m": spv_debt_y,
        "spv_int_m": spv_int_y,
    }
