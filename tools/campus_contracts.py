"""Dated customer commitments. All amounts use $M and local quarters start at one."""

from dataclasses import dataclass
import numpy as np

from contracts import PHYSICS

EXCESS_TOLERANCE_M = 1e-8
ADVANCE_WARNING = "Customer advance exceeds committed contract value"


@dataclass(frozen=True)
class RentalCommitment:
    """A phase and hardware generation have one service window and one consideration limit."""

    start: int
    term: int
    first_uncovered: int
    quarterly_revenue: float
    advance: float

    @property
    def booked(self) -> float:
        """Show the entire signed commitment even when delivery is outside the forecast."""
        return self.quarterly_revenue * self.term

    @property
    def excess(self) -> float:
        """Identify unsupported advances before combining phases or generations."""
        return max(0.0, self.advance - self.booked)

    def post(self, bookings: np.ndarray, receipts: np.ndarray, applied: np.ndarray) -> None:
        """Collect before start. Leave excess and undelivered service as deferred consideration."""
        signing = max(1, self.start - 1)
        bookings[signing - 1] += self.booked
        receipts[signing - 1] += self.advance
        until = min(self.first_uncovered, self.start + self.term)
        applied[self.start - 1 : until - 1] += min(self.quarterly_revenue, self.advance / self.term)


def rental_commitment(
    start: int,
    term: int,
    first_uncovered: int,
    billable_chips: float,
    rate_per_hour: float,
    hardware: float,
    committed_share: float,
    advance_share: float,
) -> RentalCommitment:
    """Convert billable chips and a hardware-based advance into contract dollars."""
    return RentalCommitment(
        start,
        term,
        first_uncovered,
        billable_chips * committed_share * PHYSICS.hours_per_quarter * rate_per_hour / 1e6,
        hardware * committed_share * advance_share,
    )
