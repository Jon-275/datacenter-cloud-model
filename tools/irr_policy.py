"""Verify periodic IRR roots with shared residual, uniqueness and fallback rules."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from math import comb, fsum, isfinite
from typing import Literal

from numpy.linalg import LinAlgError
import numpy_financial as npf

RESIDUAL_TOL = 1e-8
COEFFICIENT_TOL = 1e-12
BISECTION_STEPS = 44
CERTIFICATE_STEPS = 10
MIN_PERIOD_FACTOR = 0.01
MAX_PERIOD_FACTOR = 100
RootSide = Literal["positive", "negative", "zero"]


def coefficient_weights(size: int, coefficient: int, side: RootSide) -> list[tuple[int, float]]:
    """Return normalized weights for one transformed discount polynomial coefficient."""
    degree = size - 1
    if side == "positive":
        raw = [(i, comb(degree - i, coefficient - i)) for i in range(coefficient + 1)]
    else:
        raw = [(i, comb(i, coefficient)) for i in range(coefficient, size)]
    scale = sum(weight for _, weight in raw)
    return [(i, weight / scale) for i, weight in raw]


def sign_changes(values: Iterable[float]) -> int:
    """Count sign changes after removing zero coefficients."""
    signs = [value > 0 for value in values if value != 0]
    return sum(left != right for left, right in zip(signs, signs[1:]))


def _transformed_sign_changes(cash: Sequence[float], side: RootSide, zero_root: bool) -> int | None:
    """Apply Descartes' rule on one side of the unit discount factor."""
    coefficients = []
    boundary_index = len(cash) - 1 if side == "positive" else 0
    for j in range(len(cash)):
        if zero_root and j == boundary_index:
            coefficients.append(0.0)
            continue
        weighted = [cash[i] * weight for i, weight in coefficient_weights(len(cash), j, side)]
        value = fsum(weighted)
        scale = fsum(abs(term) for term in weighted)
        if scale and abs(value) < COEFFICIENT_TOL * scale:
            return None
        coefficients.append(value)
    return sign_changes(coefficients)


def _certify_positive_rate(cash: Sequence[float], at_zero: float) -> bool:
    """Certify uniqueness from a signed synthetic quotient and anchor residual."""
    lo, hi = MIN_PERIOD_FACTOR, 1.0
    initial = fsum(value * lo**i for i, value in enumerate(cash))
    at_zero_margin = COEFFICIENT_TOL * fsum(abs(value) for value in cash)
    if initial == 0 or abs(at_zero) <= at_zero_margin or (initial > 0) == (at_zero > 0):
        return False
    for _ in range(CERTIFICATE_STEPS):
        mid = (lo + hi) / 2
        residual = fsum(value * mid**i for i, value in enumerate(cash))
        if residual != 0 and (residual > 0) == (initial > 0):
            lo = mid
        else:
            hi = mid
    cut = lo
    direction = 1 if at_zero > 0 else -1
    quotient, scale = 0.0, 0.0
    for value in reversed(cash[1:]):
        quotient = value + cut * quotient
        scale = abs(value) + cut * scale
        if scale and direction * quotient <= COEFFICIENT_TOL * scale:
            return False
    # P(x) = P(cut) + (x-cut)Q(x). A one-sign Q and an opposite P(cut)
    # imply no root before the cut, and a strictly monotone crossing after it.
    anchor = cash[0] + cut * quotient
    return direction * anchor < -COEFFICIENT_TOL * (abs(cash[0]) + cut * scale)


def _root_side(cash: Sequence[float]) -> RootSide | None:
    """Certify one simple root above, below, or at a quarterly return of zero."""
    changes = sign_changes(cash)
    if changes == 0:
        return None
    at_zero = fsum(cash)
    if changes == 1:
        if at_zero == 0:
            return "zero"
        first_nonzero = next(value for value in cash if value)
        return "positive" if (at_zero > 0) != (first_nonzero > 0) else "negative"
    if _certify_positive_rate(cash, at_zero):
        return "positive"
    positive = _transformed_sign_changes(cash, "positive", at_zero == 0)
    negative = _transformed_sign_changes(cash, "negative", at_zero == 0)
    if positive is None or negative is None or positive + negative + int(at_zero == 0) != 1:
        return None
    if at_zero == 0:
        derivative_terms = [i * value for i, value in enumerate(cash)]
        simple = abs(fsum(derivative_terms)) > COEFFICIENT_TOL * fsum(abs(value) for value in derivative_terms)
        return "zero" if simple else None
    return "positive" if positive else "negative"


def _verified(cash: Sequence[float], rate: float) -> bool:
    """Validate an engine candidate against its scaled discounted cash-flow residual."""
    if not isfinite(rate) or not MIN_PERIOD_FACTOR <= 1 + rate <= MAX_PERIOD_FACTOR:
        return False
    try:
        discounted = [value / (1 + rate) ** (i + 1) for i, value in enumerate(cash)]
        scale = fsum(abs(value) for value in discounted)
        return scale > 0 and abs(fsum(discounted)) <= RESIDUAL_TOL * scale
    except (ArithmeticError, ValueError):
        return False


def _bisect(cash: Sequence[float], side: RootSide) -> float | None:
    """Solve with a bounded variable whose powers stay between zero and one."""
    coefficients = cash if side == "positive" else tuple(reversed(cash))
    upper_is_positive = fsum(cash) > 0
    lower, upper = MIN_PERIOD_FACTOR, 1.0
    lower_residual = fsum(value * lower**i for i, value in enumerate(coefficients))
    if lower_residual != 0 and (lower_residual > 0) == upper_is_positive:
        return None
    for _ in range(BISECTION_STEPS):
        midpoint = (lower + upper) / 2
        residual = fsum(value * midpoint**i for i, value in enumerate(coefficients))
        if residual == 0 or (residual > 0) == upper_is_positive:
            upper = midpoint
        else:
            lower = midpoint
    midpoint = (lower + upper) / 2
    return 1 / midpoint - 1 if side == "positive" else midpoint - 1


def annualized_irr(values: Iterable[float]) -> float | None:
    """Return a verified annual rate when the quarterly cash flows certify one root."""
    cash = tuple(float(value) for value in values)
    if not all(isfinite(value) for value in cash):
        return None
    side = _root_side(cash)
    if side is None:
        return None
    if side == "zero":
        return 0.0
    try:
        rate = float(npf.irr(cash))
    except (ArithmeticError, LinAlgError, ValueError):
        rate = None
    if rate is None or not _verified(cash, rate):
        rate = _bisect(cash, side)
    return (1 + rate) ** 4 - 1 if rate is not None and _verified(cash, rate) else None
