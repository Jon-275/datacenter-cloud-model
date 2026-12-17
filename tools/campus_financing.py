"""Draws, debt service, preferred claims and minimum-cash cures in $M."""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
from campus_operations import OperatingCalendar
from contracts import ACCOUNTING, PHYSICS

N_QUARTERS = PHYSICS.n_quarters


@dataclass(frozen=True)
class Financing:
    """Property, equipment, fee and preferred balances by local quarter."""

    propco_debt_beg: np.ndarray
    propco_debt_draw: np.ndarray
    propco_debt_repay: np.ndarray
    propco_debt_end: np.ndarray
    cap_idc_m: np.ndarray
    propco_cash_int_m: np.ndarray
    pref_beg: np.ndarray
    pref_draw: np.ndarray
    pref_pik: np.ndarray
    pref_cash_div: np.ndarray
    pref_end: np.ndarray
    ddtl_beg: np.ndarray
    ddtl_draw: np.ndarray
    ddtl_repay: np.ndarray
    ddtl_end: np.ndarray
    ddtl_cash_int_m: np.ndarray
    debt_fees_paid: np.ndarray
    fee_amort_m: np.ndarray
    unamort_fees_end: np.ndarray


def debt_schedule(
    calendar: OperatingCalendar,
    inp: Mapping[str, float],
    active_it_mw: np.ndarray,
    facility_additions: np.ndarray,
    hardware_additions: np.ndarray,
    *,
    propco_rate_q: float,
    ddtl_rate_q: float,
    pref_rate_q: float,
    eff_propco_ltc: float,
    eff_pref_share: float,
    eff_ddtl_advance_rate: float,
    eff_ddtl_amort_q: int,
) -> Financing:
    """Size draws from this quarter's investment and calculate interest only on opening debt."""

    def z() -> np.ndarray:
        """Allocate one schedule per forecast line."""
        return np.zeros(N_QUARTERS)

    # Debt & IDC Setup (PropCo Loan, GPU DDTL, Preferred Equity)
    propco_debt_beg, propco_debt_draw, propco_debt_repay, propco_debt_end = z(), z(), z(), z()
    cap_idc_m, propco_cash_int_m = z(), z()
    pref_beg, pref_draw, pref_pik, pref_cash_div, pref_end = z(), z(), z(), z(), z()

    ddtl_beg, ddtl_draw, ddtl_repay, ddtl_end, ddtl_cash_int_m = z(), z(), z(), z(), z()
    debt_fees_paid, unamort_fees_beg, fee_amort_m, unamort_fees_end = z(), z(), z(), z()

    eff_tot_campus_mw = max(0.001, sum(calendar.phase_mw))

    for q in range(N_QUARTERS):
        q1 = q + 1
        propco_debt_beg[q] = propco_debt_end[q - 1] if q > 0 else 0.0
        raw_fac_spend = facility_additions[q]
        # Exact un-energized MW fraction for IDC capitalization (EC-07)
        in_build_share = max(0.0, 1.0 - active_it_mw[q] / eff_tot_campus_mw)
        cap_idc_m[q] = propco_debt_beg[q] * propco_rate_q * in_build_share
        propco_cash_int_m[q] = propco_debt_beg[q] * propco_rate_q * (1.0 - in_build_share)

        tot_fac_cap_q = raw_fac_spend + cap_idc_m[q]
        propco_debt_draw[q] = tot_fac_cap_q * eff_propco_ltc
        if q1 > calendar.last_rfs and propco_debt_beg[q] > 0:
            rem_q = max(1, int(inp["propco_amort_qtrs"]) - (q1 - calendar.last_rfs - 1))
            propco_debt_repay[q] = min(propco_debt_beg[q], propco_debt_beg[q] / rem_q)
        propco_debt_end[q] = propco_debt_beg[q] + propco_debt_draw[q] - propco_debt_repay[q]

        # Preferred Equity
        pref_beg[q] = pref_end[q - 1] if q > 0 else 0.0
        pref_draw[q] = tot_fac_cap_q * eff_pref_share
        if q1 <= calendar.last_rfs:
            pref_pik[q] = pref_beg[q] * pref_rate_q
        else:
            pref_cash_div[q] = pref_beg[q] * pref_rate_q
        pref_end[q] = pref_beg[q] + pref_draw[q] + pref_pik[q]

        # GPU DDTL SPV Debt
        ddtl_beg[q] = ddtl_end[q - 1] if q > 0 else 0.0
        it_add_q = hardware_additions[q]
        net_unprepaid_it = it_add_q * (
            1.0 - (inp["committed_share"] * inp["customer_prepay_pct"] if inp["operating_mode"] != 3 else 0.0)
        )
        ddtl_draw[q] = net_unprepaid_it * eff_ddtl_advance_rate
        ddtl_cash_int_m[q] = ddtl_beg[q] * ddtl_rate_q

        sched_ddtl_rep = 0.0
        for past_q in range(max(0, q - eff_ddtl_amort_q), q):
            sched_ddtl_rep += ddtl_draw[past_q] / eff_ddtl_amort_q
        ddtl_repay[q] = min(ddtl_beg[q], sched_ddtl_rep)
        ddtl_end[q] = ddtl_beg[q] + ddtl_draw[q] - ddtl_repay[q]

        # Debt Issuance Fees
        unamort_fees_beg[q] = unamort_fees_end[q - 1] if q > 0 else 0.0
        debt_fees_paid[q] = (propco_debt_draw[q] + ddtl_draw[q]) * inp["debt_upfront_fee_pct"]
        fee_amort_n = max(1, int(inp["fee_amort_qtrs"]))
        sched_fee_am = 0.0
        for past_q in range(max(0, q - fee_amort_n + 1), q + 1):
            sched_fee_am += debt_fees_paid[past_q] / fee_amort_n
        fee_amort_m[q] = min(unamort_fees_beg[q] + debt_fees_paid[q], sched_fee_am)
        unamort_fees_end[q] = unamort_fees_beg[q] + debt_fees_paid[q] - fee_amort_m[q]

    return Financing(
        propco_debt_beg,
        propco_debt_draw,
        propco_debt_repay,
        propco_debt_end,
        cap_idc_m,
        propco_cash_int_m,
        pref_beg,
        pref_draw,
        pref_pik,
        pref_cash_div,
        pref_end,
        ddtl_beg,
        ddtl_draw,
        ddtl_repay,
        ddtl_end,
        ddtl_cash_int_m,
        debt_fees_paid,
        fee_amort_m,
        unamort_fees_end,
    )


@dataclass(frozen=True)
class Treasury:
    """Quarterly equity flows and the balances they fund."""

    calls: np.ndarray
    distributions: np.ndarray
    ending: np.ndarray
    paid_in: np.ndarray
    retained: np.ndarray


def settle_cash(
    cfo: np.ndarray,
    cfi: np.ndarray,
    debt_pref_cff: np.ndarray,
    net_income_common: np.ndarray,
    minimum: float,
    sweep_threshold: float,
    sweep_share: float,
    last_rfs_q: int,
    *,
    sale_quarter: int | None = None,
    closing_invoice: float = 0.0,
) -> Treasury:
    """Fund deficits first. Only distribute free cash after the campus stabilizes."""

    def z() -> np.ndarray:
        """Use the local forecast length."""
        return np.zeros(len(cfo))

    sweep_threshold = max(minimum, sweep_threshold)
    cash_beg, cash_end = z(), z()
    common_eq_issued, common_cash_dist = z(), z()
    common_pic_beg, common_pic_end = z(), z()
    ret_earn_beg, ret_earn_end = z(), z()

    for q in range(len(cfo)):
        q1 = q + 1
        cash_beg[q] = cash_end[q - 1] if q > 0 else 0.0
        common_pic_beg[q] = common_pic_end[q - 1] if q > 0 else 0.0
        ret_earn_beg[q] = ret_earn_end[q - 1] if q > 0 else 0.0

        pre_common_cash = cash_beg[q] + cfo[q] + cfi[q] + debt_pref_cff[q]
        # Reserve vendor credit before the cash cure. Only the waterfall pays common at sale.
        at_sale = q1 == sale_quarter
        required = minimum + (closing_invoice if at_sale else 0.0)
        if pre_common_cash < required:
            common_eq_issued[q] = required - pre_common_cash
        elif (
            not at_sale
            and q1 > last_rfs_q + ACCOUNTING.sweep_stabilization_lag_qtrs
            and pre_common_cash > sweep_threshold
        ):
            common_cash_dist[q] = (pre_common_cash - sweep_threshold) * sweep_share

        cash_end[q] = pre_common_cash + common_eq_issued[q] - common_cash_dist[q]
        common_pic_end[q] = common_pic_beg[q] + common_eq_issued[q]
        ret_earn_end[q] = ret_earn_beg[q] + net_income_common[q] - common_cash_dist[q]

    return Treasury(common_eq_issued, common_cash_dist, cash_end, common_pic_end, ret_earn_end)
