"""Fund parent cash shortfalls and settle parent-level claims once."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ParentCash:
    """Quarterly parent cash before liquidation and owner proceeds in $M."""

    cash: np.ndarray
    calls: np.ndarray
    distributions: np.ndarray
    exit_equity: float
    shortfall: float

    def owner_flows(self) -> np.ndarray:
        """Only calls, distributions and net sale proceeds enter the owner's return."""
        flows = self.distributions - self.calls
        flows[-1] += self.exit_equity
        return flows


def settle_parent(flow: np.ndarray, draws: np.ndarray, claims: np.ndarray, campus_proceeds: float) -> ParentCash:
    """Use borrowing for funding, retain cash up to claims, sell SPVs and settle debt at exit.

    Campus proceeds include full escrow. Outstanding L/C substitutions and convertible
    principal therefore rank ahead of common at HoldCo. A deficit after liquidation
    is a separate claim shortfall, under the limited-liability assumption.
    """
    cash = np.zeros_like(flow)
    calls = np.zeros_like(flow)
    distributions = np.zeros_like(flow)
    opening = 0.0
    for q, amount in enumerate(flow):
        available = opening + amount + draws[q]
        calls[q] = max(0.0, -available)
        distributions[q] = max(0.0, available - claims[q])
        cash[q] = available + calls[q] - distributions[q]
        opening = cash[q]
    residual = float(cash[-1] + campus_proceeds - claims[-1])
    return ParentCash(cash, calls, distributions, max(0.0, residual), max(0.0, -residual))
