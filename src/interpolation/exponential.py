"""
Exponential interpolation between yield curve nodes.

Provides smoother curvature than linear interpolation by interpolating
in log-space, producing naturally convex rate curves.
"""

import bisect
import math
from datetime import date
from typing import List, Optional, Tuple


class ExponentialInterpolator:
    """Exponentially interpolates rates between observed tenor dates.

    Interpolates in log-space: the interpolated value is
    ``exp(log(y_l) + (log(y_r) - log(y_l)) * t)`` where t is the
    fractional distance between bracketing dates.

    Args:
        dates: Sorted list of tenor dates.
        rates: Corresponding rate values (must be positive).

    Raises:
        ValueError: If dates and rates have different lengths, fewer than 2 points,
            or rates contain non-positive values.
    """

    def __init__(self, dates: List[date], rates: List[float]) -> None:
        if len(dates) != len(rates):
            raise ValueError(
                f"dates and rates must have equal length, got {len(dates)} and {len(rates)}"
            )
        if len(dates) < 2:
            raise ValueError("Need at least 2 data points for interpolation")
        if any(r <= 0 for r in rates):
            raise ValueError("All rates must be positive for exponential interpolation")

        pairs = sorted(zip(dates, rates), key=lambda p: p[0])
        self._dates = [p[0] for p in pairs]
        self._rates = [p[1] for p in pairs]

    @property
    def range(self) -> Tuple[date, date]:
        """Return the (min_date, max_date) range of the interpolator."""
        return (self._dates[0], self._dates[-1])

    def interpolate(self, target: date) -> Optional[float]:
        """Interpolate the rate at a given date using exponential interpolation.

        Args:
            target: The date to interpolate at.

        Returns:
            Interpolated rate value, or None if target is outside the range.
        """
        if target < self._dates[0] or target > self._dates[-1]:
            return None

        idx = bisect.bisect_left(self._dates, target)
        if idx < len(self._dates) and self._dates[idx] == target:
            return self._rates[idx]

        idx_r = idx
        idx_l = idx - 1

        x_l = self._dates[idx_l].toordinal()
        x_r = self._dates[idx_r].toordinal()
        x = target.toordinal()

        y_l = self._rates[idx_l]
        y_r = self._rates[idx_r]

        t = (x - x_l) / (x_r - x_l)
        log_y = math.log(y_l) + (math.log(y_r) - math.log(y_l)) * t
        return math.exp(log_y)

    def add_point(self, d: date, rate: float) -> None:
        """Add a new (date, rate) point to the interpolator.

        Args:
            d: The date to insert.
            rate: The rate value (must be positive).

        Raises:
            ValueError: If rate is not positive.
        """
        if rate <= 0:
            raise ValueError("Rate must be positive for exponential interpolation")
        idx = bisect.bisect_left(self._dates, d)
        self._dates.insert(idx, d)
        self._rates.insert(idx, rate)
