"""Timing, rights and claims at a campus exit, in local quarters and $M."""

from dataclasses import dataclass
import math

import numpy as np
from contracts import PHYSICS


@dataclass(frozen=True)
class ExitWindow:
    """Translate a portfolio close into the operating age of a campus."""

    quarter: int
    multiple: float

    def __post_init__(self) -> None:
        """Reject a negative multiple or an exit outside the campus forecast."""
        if type(self.quarter) is not int or not 1 <= self.quarter <= PHYSICS.n_quarters:
            raise ValueError("Exit quarter must be an integer in the forecast.")
        if not math.isfinite(self.multiple) or self.multiple < 0:
            raise ValueError("Exit multiple must be finite and nonnegative.")

    @property
    def last(self) -> int:
        """Return the zero-based index of the last owned quarter."""
        return self.quarter - 1

    def trailing(self, amounts: np.ndarray) -> float:
        """Sum the four quarters through exit, with zero before inception."""
        return float(np.sum(amounts[max(0, self.quarter - 4) : self.quarter]))

    def settle(self, flows: np.ndarray, proceeds: float) -> np.ndarray:
        """Settle once in the exit quarter and cut off later cash flows."""
        result = flows.copy()
        result[self.last] += proceeds
        result[self.quarter :] = 0
        return result


def common_proceeds(
    project_proceeds: float, cash: float, debt: float, preferred_balance: float, preferred_paid_in: float, floor: float
) -> float:
    """Honor the preferred floor before applying the limited-liability floor to common."""
    preferred = max(preferred_balance, preferred_paid_in * floor)
    return max(0.0, project_proceeds + cash - debt - preferred)
