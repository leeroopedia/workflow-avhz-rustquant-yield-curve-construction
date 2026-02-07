"""
Linear interpolation between yield curve nodes.

Mirrors the LinearInterpolator from RustQuant_math, operating on
(date, rate) pairs sorted by date.
"""

import bisect
from datetime import date
from typing import List, Optional, Tuple


class LinearInterpolator:
    """Linearly interpolates rates between observed tenor dates.

    Stores sorted (date, rate) pairs and interpolates by computing a
    weighted average between the two nearest bracketing observations.

    Args:
        dates: Sorted list of tenor dates.
        rates: Corresponding rate values.

    Raises:
        ValueError: If dates and rates have different lengths or fewer than 2 points.
    """

    def __init__(self, dates: List[date], rates: List[float]) -> None:
        if len(dates) != len(rates):
            raise ValueError(
                f"dates and rates must have equal length, got {len(dates)} and {len(rates)}"
            )
        if len(dates) < 2:
            raise ValueError("Need at least 2 data points for interpolation")

        # Sort by date
        pairs = sorted(zip(dates, rates), key=lambda p: p[0])
        self._dates = [p[0] for p in pairs]
        self._rates = [p[1] for p in pairs]

    @property
    def range(self) -> Tuple[date, date]:
        """Return the (min_date, max_date) range of the interpolator."""
        return (self._dates[0], self._dates[-1])

    def interpolate(self, target: date) -> Optional[float]:
        """Interpolate the rate at a given date.

        Args:
            target: The date to interpolate at.

        Returns:
            Interpolated rate value, or None if target is outside the range.
        """
        if target < self._dates[0] or target > self._dates[-1]:
            return None

        # Check for exact match
        idx = bisect.bisect_left(self._dates, target)
        if idx < len(self._dates) and self._dates[idx] == target:
            return self._rates[idx]

        # Linear interpolation between bracketing points
        idx_r = idx
        idx_l = idx - 1

        x_l = self._dates[idx_l].toordinal()
        x_r = self._dates[idx_r].toordinal()
        x = target.toordinal()

        y_l = self._rates[idx_l]
        y_r = self._rates[idx_r]

        t = (x - x_l) / (x_r - x_l)
        return y_l + (y_r - y_l) * t

    def add_point(self, d: date, rate: float) -> None:
        """Add a new (date, rate) point to the interpolator, maintaining sort order.

        Args:
            d: The date to insert.
            rate: The rate value at that date.
        """
        idx = bisect.bisect_left(self._dates, d)
        self._dates.insert(idx, d)
        self._rates.insert(idx, rate)
