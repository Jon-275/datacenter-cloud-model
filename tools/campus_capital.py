"""Dated construction commitments and operating, book and tax asset bases."""

from collections.abc import Mapping
from dataclasses import dataclass
import numpy as np

from campus_operations import OperatingCalendar
from contracts import ACCOUNTING, PHYSICS

N_QUARTERS = PHYSICS.n_quarters


def z() -> np.ndarray:
    """Create an independent dollar schedule for one forecast."""
    return np.zeros(N_QUARTERS)


def construction_spend(
    calendar: OperatingCalendar, duration: int, land_shell: float, mep: float, repower: float, deposit_share: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Spread build costs through handover and apply the reservation deposit exactly once."""
    shell_cost, equipment, paid, applied = z(), z(), z(), z()
    if calendar.host_term is None:
        for start, mw in zip(calendar.rfs, calendar.phase_mw, strict=True):
            first = max(0, start - duration)
            length = start - first
            shell_cost[first:start] += mw * land_shell / length
            equipment[first:start] += mw * mep / length
            if start <= N_QUARTERS:
                deposit = mw * mep * deposit_share
                paid[max(0, first - ACCOUNTING.mpt_slot_deposit_lead_qtrs)] += deposit
                applied[first:start] += deposit / length
            if calendar.refresh and start + calendar.contract <= N_QUARTERS:
                equipment[start + calendar.contract - 1] += mw * repower
    return shell_cost, equipment, paid, applied


@dataclass(frozen=True)
class Depreciation:
    """Book expenses and tax deductions. Interest and remediation are memo components."""

    shell: np.ndarray
    mep: np.ndarray
    hardware: np.ndarray
    tax: np.ndarray
    interest: np.ndarray
    esa: np.ndarray
    remediation: np.ndarray


def depreciation(
    calendar: OperatingCalendar,
    inp: Mapping[str, float],
    init_raw_fac: float,
    cap_idc_m: np.ndarray,
    shell_mw: float,
    mep_mw: float,
    repower_mep_mw: float,
    aro_per_mw: float,
    cap_esa_per_mw: float,
    esa_amort_q: int,
    it_g1_gaap_add: np.ndarray,
    it_g2_gaap_add: np.ndarray,
    maint_capex_m: np.ndarray,
) -> Depreciation:
    """Start depreciation on each handover. Keep non-financing costs separate from capitalized interest."""
    has_propco = calendar.host_term is None
    esa_intang_amort, aro_asset_da = z(), z()
    gpu_life_q = max(1, int(inp["gpu_useful_life_yrs"]) * 4)
    shell_life_q = max(1, int(inp["shell_life_yrs"]) * 4)
    mep_life_q = max(1, int(inp["mep_life_yrs"]) * 4)
    # Causal Initial-Build IDC Markup & Book/Tax Depreciation (EC-06 & EC-07)
    idc_da = z()
    fac_shell_da = z()
    fac_mep_da = z()
    it_book_da = z()
    tax_depr_m = z()

    tot_idc = float(np.sum(cap_idc_m))
    idc_markup = (init_raw_fac + tot_idc) / init_raw_fac if init_raw_fac > 0.0 else 1.0

    for rq, mw in zip(calendar.rfs, calendar.phase_mw, strict=True):
        ref_q = rq + calendar.contract
        if has_propco and 1 <= rq <= N_QUARTERS:
            shell_pis = mw * shell_mw * idc_markup
            mep_pis = mw * mep_mw * idc_markup
            aro_pis = mw * aro_per_mw
            esa_pis = mw * cap_esa_per_mw
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + shell_life_q)):
                idc_da[k] += (shell_pis - mw * shell_mw) / shell_life_q
                fac_shell_da[k] += (shell_pis + aro_pis) / shell_life_q
                aro_asset_da[k] += aro_pis / shell_life_q
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + mep_life_q)):
                idc_da[k] += (mep_pis - mw * mep_mw) / mep_life_q
                fac_mep_da[k] += mep_pis / mep_life_q
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + esa_amort_q)):
                esa_intang_amort[k] += esa_pis / esa_amort_q
            # Planning lives: 39-year shell, 15-year MEP and straight-line ESA amortization.
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + ACCOUNTING.shell_tax_depr_qtrs)):
                tax_depr_m[k] += shell_pis / ACCOUNTING.shell_tax_depr_qtrs
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + ACCOUNTING.mep_tax_depr_qtrs)):
                tax_depr_m[k] += mep_pis / ACCOUNTING.mep_tax_depr_qtrs
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + esa_amort_q)):
                tax_depr_m[k] += esa_pis / esa_amort_q

        if calendar.refresh and has_propco and 1 <= ref_q <= N_QUARTERS:
            rep_pis = mw * repower_mep_mw
            for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + mep_life_q)):
                fac_mep_da[k] += rep_pis / mep_life_q
            for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + ACCOUNTING.mep_tax_depr_qtrs)):
                tax_depr_m[k] += rep_pis / ACCOUNTING.mep_tax_depr_qtrs

    original_bonus_share = inp["year1_bonus_depr_pct"] * inp["original_gpu_bonus_eligible_share"]
    refresh_bonus_share = inp["refresh_bonus_depr_pct"] * inp["refresh_gpu_bonus_eligible_share"]
    for q in range(N_QUARTERS):
        it_pis = it_g1_gaap_add[q] + it_g2_gaap_add[q]
        if it_pis > 0.0:
            for k in range(q, min(N_QUARTERS, q + gpu_life_q)):
                it_book_da[k] += it_pis / gpu_life_q
            bonus_it = it_g1_gaap_add[q] * original_bonus_share + it_g2_gaap_add[q] * refresh_bonus_share
            tax_depr_m[q] += bonus_it
            for k in range(q, min(N_QUARTERS, q + ACCOUNTING.it_macrs_depr_qtrs)):
                tax_depr_m[k] += (it_pis - bonus_it) / ACCOUNTING.it_macrs_depr_qtrs

    # Maintenance CapEx uses a twenty-quarter straight-line life for book and planning tax.
    maint_da = z()
    for q in range(N_QUARTERS):
        for k in range(q, min(N_QUARTERS, q + ACCOUNTING.maint_capex_depr_qtrs)):
            maint_da[k] += maint_capex_m[q] / ACCOUNTING.maint_capex_depr_qtrs
    fac_mep_da_tot = fac_mep_da + maint_da
    tax_depr_m = tax_depr_m + maint_da

    return Depreciation(fac_shell_da, fac_mep_da_tot, it_book_da, tax_depr_m, idc_da, esa_intang_amort, aro_asset_da)
