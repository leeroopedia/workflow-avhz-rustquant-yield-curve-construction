"""
Core yield curve data structure.

Provides the Curve class that stores date-rate pairs in a sorted mapping,
supports interpolation at arbitrary dates, parallel shifts for sensitivity
analysis, and fitting to Nelson-Siegel-Svensson parametric models.

This mirrors the Curve struct from RustQuant's data module.
"""

import logging
from collections import OrderedDict
from datetime import date, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple

from src.interpolation.exponential import ExponentialInterpolator
from src.interpolation.linear import LinearInterpolator
from src.models.nelson_siegel_svensson import NelsonSiegelSvensson

logger = logging.getLogger(__name__)


class CurveType(Enum):
    """Type of yield curve."""

    FLAT = "flat"
    SPOT = "spot"
    FORWARD = "forward"
    DISCOUNT = "discount"


class InterpolationMethod(Enum):
    """Interpolation method for the curve."""

    LINEAR = "linear"
    EXPONENTIAL = "exponential"


class Curve:
    """Yield curve backed by a sorted date-rate mapping with interpolation.

    Stores observed (date, rate) nodes in sorted order and uses a configurable
    interpolation backend (linear or exponential) to produce rates at arbitrary
    dates within the observed range.

    Args:
        dates: Tenor dates for the observed rates.
        rates: Rate values corresponding to each date.
        curve_type: The type of curve (spot, forward, discount, flat).
        interpolation_method: Method used for interpolating between nodes.

    Raises:
        ValueError: If dates and rates have mismatched lengths.
    """

    def __init__(
        self,
        dates: List[date],
        rates: List[float],
        curve_type: CurveType = CurveType.SPOT,
        interpolation_method: InterpolationMethod = InterpolationMethod.LINEAR,
    ) -> None:
        if len(dates) != len(rates):
            raise ValueError(
                f"dates and rates must have equal length, got {len(dates)} and {len(rates)}"
            )

        # Store nodes in sorted order
        pairs = sorted(zip(dates, rates), key=lambda p: p[0])
        self._nodes: OrderedDict[date, float] = OrderedDict(pairs)
        self._curve_type = curve_type
        self._interpolation_method = interpolation_method
        self._nss: Optional[NelsonSiegelSvensson] = None

        # Build interpolator
        sorted_dates = [p[0] for p in pairs]
        sorted_rates = [p[1] for p in pairs]
        self._interpolator = self._build_interpolator(sorted_dates, sorted_rates)

        logger.info(
            "Constructed %s curve with %d nodes, interpolation=%s",
            curve_type.value,
            len(self._nodes),
            interpolation_method.value,
        )

    def _build_interpolator(self, dates: List[date], rates: List[float]):
        """Build the interpolator backend from the current nodes."""
        if self._interpolation_method == InterpolationMethod.LINEAR:
            return LinearInterpolator(dates, rates)
        elif self._interpolation_method == InterpolationMethod.EXPONENTIAL:
            return ExponentialInterpolator(dates, rates)
        else:
            raise ValueError(f"Unknown interpolation method: {self._interpolation_method}")

    @classmethod
    def from_nodes(
        cls,
        nodes: Dict[date, float],
        curve_type: CurveType = CurveType.SPOT,
        interpolation_method: InterpolationMethod = InterpolationMethod.LINEAR,
    ) -> "Curve":
        """Create a Curve from a dictionary of date-rate nodes.

        Args:
            nodes: Mapping of dates to rates.
            curve_type: The type of curve.
            interpolation_method: Interpolation method.

        Returns:
            A new Curve instance.
        """
        dates = list(nodes.keys())
        rates = list(nodes.values())
        return cls(dates, rates, curve_type, interpolation_method)

    @property
    def curve_type(self) -> CurveType:
        """The type of this curve."""
        return self._curve_type

    @property
    def interpolation_method(self) -> InterpolationMethod:
        """The interpolation method used by this curve."""
        return self._interpolation_method

    @property
    def nodes(self) -> OrderedDict[date, float]:
        """The date-rate nodes of the curve (read-only copy)."""
        return OrderedDict(self._nodes)

    def dates(self) -> List[date]:
        """Return all tenor dates in the curve."""
        return list(self._nodes.keys())

    def rates(self) -> List[float]:
        """Return all rate values in the curve."""
        return list(self._nodes.values())

    def __len__(self) -> int:
        return len(self._nodes)

    def is_empty(self) -> bool:
        """Check if the curve has no nodes."""
        return len(self._nodes) == 0

    def first_date(self) -> Optional[date]:
        """Return the earliest date in the curve."""
        if self._nodes:
            return next(iter(self._nodes))
        return None

    def last_date(self) -> Optional[date]:
        """Return the latest date in the curve."""
        if self._nodes:
            return next(reversed(self._nodes))
        return None

    def first_rate(self) -> Optional[float]:
        """Return the rate at the earliest date."""
        if self._nodes:
            return next(iter(self._nodes.values()))
        return None

    def last_rate(self) -> Optional[float]:
        """Return the rate at the latest date."""
        if self._nodes:
            return next(reversed(self._nodes.values()))
        return None

    def get_rate(self, target: date) -> Optional[float]:
        """Get the rate at a specific date, interpolating if necessary.

        Args:
            target: The date to query.

        Returns:
            The rate at that date, or None if outside the interpolation range.
        """
        if target in self._nodes:
            return self._nodes[target]
        return self._interpolator.interpolate(target)

    def get_rate_and_insert(self, target: date) -> Optional[float]:
        """Get the rate at a date and cache the interpolated result.

        If the date is not already in the curve, interpolates the rate and
        inserts it into the node map for future lookups.

        Args:
            target: The date to query.

        Returns:
            The rate at that date, or None if outside the interpolation range.
        """
        if target in self._nodes:
            return self._nodes[target]
        rate = self._interpolator.interpolate(target)
        if rate is not None:
            self._nodes[target] = rate
            # Re-sort after insertion
            self._nodes = OrderedDict(sorted(self._nodes.items()))
        return rate

    def get_rates(self, targets: List[date]) -> List[Optional[float]]:
        """Get rates at multiple dates.

        Args:
            targets: List of dates to query.

        Returns:
            List of rates (None for dates outside the range).
        """
        return [self.get_rate(d) for d in targets]

    def get_rates_and_insert(self, targets: List[date]) -> List[Optional[float]]:
        """Get rates at multiple dates, caching all interpolated results.

        Args:
            targets: List of dates to query.

        Returns:
            List of rates (None for dates outside the range).
        """
        results = [self.get_rate_and_insert(d) for d in targets]
        logger.info("Interpolated and inserted %d points into the curve", len(targets))
        return results

    def set_rate(self, d: date, rate: float) -> None:
        """Set or update a rate at a specific date.

        Args:
            d: The date.
            rate: The rate value.
        """
        self._nodes[d] = rate
        self._nodes = OrderedDict(sorted(self._nodes.items()))

    def shift(self, amount: float) -> None:
        """Apply a parallel shift to all rates in the curve.

        Useful for sensitivity analysis (e.g., DV01 computation).

        Args:
            amount: The amount to add to every rate (in the same units as rates).
        """
        for d in self._nodes:
            self._nodes[d] += amount
        logger.info("Applied parallel shift of %+.4f to all %d nodes", amount, len(self._nodes))

    def get_brackets(self, target: date) -> Tuple[date, date]:
        """Find the two dates that bracket a target date.

        Args:
            target: The date to bracket.

        Returns:
            Tuple of (left_date, right_date) bracketing the target.
        """
        dates_list = list(self._nodes.keys())
        if target <= dates_list[0]:
            return (dates_list[0], dates_list[0])
        if target >= dates_list[-1]:
            return (dates_list[-1], dates_list[-1])

        for i in range(len(dates_list) - 1):
            if dates_list[i] <= target <= dates_list[i + 1]:
                return (dates_list[i], dates_list[i + 1])

        return (dates_list[0], dates_list[-1])

    def discount_factor(self, target: date, reference: Optional[date] = None) -> Optional[float]:
        """Compute the discount factor for a target date.

        Uses the formula: DF = exp(-r * tau) where r is the rate (as decimal)
        and tau is the year fraction.

        Args:
            target: The future date to discount to.
            reference: The reference (valuation) date. Defaults to the first curve date.

        Returns:
            The discount factor, or None if the rate cannot be determined.
        """
        import math

        rate = self.get_rate(target)
        if rate is None:
            return None

        ref = reference or self.first_date()
        if ref is None:
            return None

        tau = (target - ref).days / 365.25
        # Rates stored as percentages (e.g. 5.55 means 5.55%)
        return math.exp(-rate / 100.0 * tau)

    def forward_rate(
        self, start: date, end: date, reference: Optional[date] = None
    ) -> Optional[float]:
        """Compute the implied forward rate between two dates.

        Uses the relationship: F(t1, t2) = (r2*t2 - r1*t1) / (t2 - t1)
        where r1, r2 are spot rates and t1, t2 are year fractions.

        Args:
            start: Start date of the forward period.
            end: End date of the forward period.
            reference: Reference date for year fraction computation.

        Returns:
            The forward rate, or None if spot rates are unavailable.
        """
        r1 = self.get_rate(start)
        r2 = self.get_rate(end)
        if r1 is None or r2 is None:
            return None

        ref = reference or self.first_date()
        if ref is None:
            return None

        t1 = (start - ref).days / 365.25
        t2 = (end - ref).days / 365.25

        if t2 == t1:
            return r1

        return (r2 * t2 - r1 * t1) / (t2 - t1)

    def fit_nss(
        self,
        initial_params: Optional[List[float]] = None,
        max_iter: int = 1000,
    ) -> NelsonSiegelSvensson:
        """Fit a Nelson-Siegel-Svensson model to the curve data.

        Uses scipy.optimize.minimize to find NSS parameters that best fit
        the observed rates via a log-cosh loss function (matching RustQuant).

        Args:
            initial_params: Starting parameter guess [beta0, beta1, beta2, beta3, lambda1, lambda2].
            max_iter: Maximum optimization iterations.

        Returns:
            The fitted NelsonSiegelSvensson model.

        Raises:
            ImportError: If scipy is not installed.
        """
        try:
            from scipy.optimize import differential_evolution
        except ImportError:
            raise ImportError("scipy is required for NSS fitting: pip install scipy")

        import math

        ref = self.first_date()
        taus = [(d - ref).days / 365.25 for d in self._nodes.keys()]
        observed = list(self._nodes.values())

        def log_cosh_loss(params):
            beta0, beta1, beta2, beta3, lam1, lam2 = params
            nss = NelsonSiegelSvensson(beta0, beta1, beta2, beta3, lam1, lam2)
            total = 0.0
            for tau, obs in zip(taus, observed):
                if tau <= 0:
                    continue
                pred = nss.spot_rate(tau)
                total += math.log(math.cosh(pred - obs))
            return total / len(observed)

        bounds = [
            (1e-10, 15.0),   # beta0
            (-15.0, 15.0),   # beta1
            (-15.0, 15.0),   # beta2
            (-15.0, 15.0),   # beta3
            (1e-10, 5.0),    # lambda1
            (1e-10, 5.0),    # lambda2
        ]

        result = differential_evolution(log_cosh_loss, bounds, maxiter=max_iter, seed=42)

        self._nss = NelsonSiegelSvensson(*result.x)
        logger.info(
            "Fitted NSS model: beta0=%.4f, beta1=%.4f, beta2=%.4f, beta3=%.4f, "
            "lambda1=%.4f, lambda2=%.4f (loss=%.6f)",
            *result.x,
            result.fun,
        )
        return self._nss

    def summary(self) -> str:
        """Return a human-readable summary of the curve.

        Returns:
            Multi-line string with curve details.
        """
        lines = [
            f"Curve Summary",
            f"  Type: {self._curve_type.value}",
            f"  Interpolation: {self._interpolation_method.value}",
            f"  Nodes: {len(self._nodes)}",
            f"  Date Range: {self.first_date()} to {self.last_date()}",
            f"  Rate Range: {min(self._nodes.values()):.4f} to {max(self._nodes.values()):.4f}",
        ]
        if self._nss:
            lines.append(f"  NSS Model: fitted")
        return "\n".join(lines)
