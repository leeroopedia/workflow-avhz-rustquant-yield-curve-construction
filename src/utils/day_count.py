"""
Day count conventions for computing year fractions between dates.

Mirrors RustQuant's DayCountConvention used in yield curve calculations.
"""

from datetime import date
from enum import Enum
from typing import Union


class DayCountConvention(Enum):
    """Supported day count conventions."""

    ACTUAL_365_25 = "Actual/365.25"
    ACTUAL_365 = "Actual/365"
    ACTUAL_360 = "Actual/360"
    THIRTY_360 = "30/360"


def day_count_factor(
    start: date,
    end: date,
    convention: DayCountConvention = DayCountConvention.ACTUAL_365_25,
) -> float:
    """Compute the year fraction between two dates.

    Args:
        start: Start date.
        end: End date.
        convention: Day count convention to use.

    Returns:
        Year fraction as a float.

    Raises:
        ValueError: If convention is not recognized.
    """
    delta = (end - start).days

    if convention == DayCountConvention.ACTUAL_365_25:
        return delta / 365.25
    elif convention == DayCountConvention.ACTUAL_365:
        return delta / 365.0
    elif convention == DayCountConvention.ACTUAL_360:
        return delta / 360.0
    elif convention == DayCountConvention.THIRTY_360:
        d1 = min(start.day, 30)
        d2 = min(end.day, 30) if d1 == 30 else end.day
        return (
            360 * (end.year - start.year)
            + 30 * (end.month - start.month)
            + (d2 - d1)
        ) / 360.0
    else:
        raise ValueError(f"Unknown day count convention: {convention}")
