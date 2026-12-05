"""Opening-balance allocation for the accelerator reference benchmark."""

from __future__ import annotations

from collections.abc import Sequence

from contracts import PHYSICS


def property_balance_factor(phases: Sequence[tuple[float, int]], build_quarters: int, amort_quarters: int) -> float:
    """Average phased, uncapitalized property principal over the project forecast."""
    horizon = PHYSICS.n_quarters
    capacity = sum(mw for mw, _ in phases)
    if capacity <= 0:
        return 0.0
    draw_quarters = 0.0
    for mw, rfs in phases:
        start = max(1, rfs - build_quarters + 1)
        end = min(rfs, horizon)
        draws = max(0, end - start + 1)
        draw_quarters += mw * draws * (horizon - (start + end) / 2) / max(1, rfs - start + 1)
    last_rfs = max(rfs for mw, rfs in phases if mw > 0)
    amort = max(1, amort_quarters)
    payments = min(amort, max(0, horizon - last_rfs - 1))
    repaid_quarters = payments * (horizon - last_rfs - (payments + 1) / 2) / amort
    return max(0.0, (draw_quarters / capacity - repaid_quarters) / horizon)


def property_balance_formula(
    phases: Sequence[tuple[str, str]], build_quarters: str, last_rfs: str, amort_quarters: str
) -> str:
    """Express the normalized property balance in native workbook formulas."""
    horizon = PHYSICS.n_quarters
    capacity = "+".join(mw for mw, _ in phases)
    weighted_draws = []
    for mw, rfs in phases:
        start = f"MAX(1,{rfs}-{build_quarters}+1)"
        end = f"MIN({rfs},{horizon})"
        draws = f"MAX(0,{end}-{start}+1)"
        weighted_draws.append(f"{mw}*{draws}*({horizon}-({start}+{end})/2)/MAX(1,{rfs}-{start}+1)")
    amort = f"MAX(1,{amort_quarters})"
    payments = f"MIN({amort},MAX(0,{horizon}-{last_rfs}-1))"
    repaid = f"{payments}*({horizon}-{last_rfs}-({payments}+1)/2)/{amort}"
    return f"IF(({capacity})<=0,0,MAX(0,(SUM({','.join(weighted_draws)})/({capacity})-{repaid})/{horizon}))"


def gpu_balance_factor(contract_quarters: int, amort_quarters: int) -> float:
    """Average one GPU debt cohort over its configured contract period."""
    if amort_quarters <= 0:
        return 0.0
    horizon = max(1, contract_quarters)
    periods = min(horizon, amort_quarters)
    return periods * (1 - (periods - 1) / (2 * amort_quarters)) / horizon


def gpu_balance_formula(contract_quarters: str, amort_quarters: str) -> str:
    """Express the GPU loan's opening-balance average in Excel."""
    horizon = f"MAX(1,{contract_quarters})"
    periods = f"MIN({horizon},{amort_quarters})"
    return f"IF({amort_quarters}<=0,0,{periods}*(1-({periods}-1)/(2*MAX(1,{amort_quarters})))/{horizon})"
