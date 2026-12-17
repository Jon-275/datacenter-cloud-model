"""Campus capacity and utility consumption on a one-based operating calendar."""

from collections.abc import Mapping
from dataclasses import dataclass
import numpy as np

from contracts import PHYSICS


@dataclass(frozen=True)
class OperatingCalendar:
    """A phase starts service at RFS and loses service at its first uncovered quarter."""

    phase_mw: tuple[float, ...]
    rfs: tuple[int, ...]
    contract: int
    host_term: int | None
    operates_fleet: bool
    refresh: bool

    @classmethod
    def from_inputs(cls, inputs: Mapping[str, float], delay: int) -> "OperatingCalendar":
        """Apply the case delay and scale physical MW once by the number of identical sites."""
        mode = int(inputs["operating_mode"])
        return cls(
            tuple(float(inputs["campus_dc_count"]) * float(inputs[f"phase{i}_mw"]) for i in (1, 2, 3)),
            tuple(int(inputs[f"phase{i}_rfs_q"]) + delay for i in (1, 2, 3)),
            int(inputs["contract_term_qtrs"]),
            int(inputs["colo_lease_term_qtrs"]) if mode == 2 else None,
            mode != 4,
            mode != 4 and inputs["enable_yr6_refresh"] == 1,
        )

    @property
    def last_rfs(self) -> int:
        """Exclude unused phase placeholders from stabilization and repayment timing."""
        return max((q for q, mw in zip(self.rfs, self.phase_mw, strict=True) if mw > 0), default=0)

    def service_end(self, start: int) -> int:
        """Return the first quarter excluded by lease expiry or the end of the forecast."""
        end = PHYSICS.n_quarters + 1
        return min(end, start + self.host_term) if self.host_term else end


@dataclass(frozen=True)
class Capacity:
    """Energized MW, separated by generation and service commitment."""

    active: np.ndarray
    original: np.ndarray
    replacement: np.ndarray
    original_in_term: np.ndarray
    original_after_term: np.ndarray
    replacement_in_term: np.ndarray


def capacity_schedule(calendar: OperatingCalendar) -> Capacity:
    """Transfer covered capacity between contract buckets on the refresh date."""
    mw = Capacity(*(np.zeros(PHYSICS.n_quarters) for _ in range(6)))
    for start, size in zip(calendar.rfs, calendar.phase_mw, strict=True):
        end = calendar.service_end(start) - 1
        first = start - 1
        rollover = first + calendar.contract
        mw.active[first:end] += size
        if not calendar.operates_fleet:
            continue
        mw.original_in_term[first : min(end, rollover)] += size
        if calendar.refresh:
            mw.original[first : min(end, rollover)] += size
            mw.replacement[rollover:end] += size
            mw.replacement_in_term[rollover : min(end, rollover + calendar.contract)] += size
        else:
            mw.original[first:end] += size
            mw.original_after_term[rollover:end] += size
    return mw


def metered_power(
    active: np.ndarray,
    original: np.ndarray,
    replacement: np.ndarray,
    operates_fleet: bool,
    utilization: np.ndarray,
    pue: float,
    refresh_pue: float,
    load: float,
    refresh_load: float,
) -> np.ndarray:
    """Convert coincident rack MW into quarterly utility MWh including powered idle demand."""
    if not operates_fleet:
        demand = active * PHYSICS.propco_default_thermal_lf * pue * utilization
    else:
        running = (original * load * pue + replacement * refresh_load * refresh_pue) * utilization
        idle = (original * pue + replacement * refresh_pue) * PHYSICS.powered_idle_it_load_ratio
        demand = np.maximum(running, idle)
    return demand * PHYSICS.hours_per_quarter
