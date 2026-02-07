"""
Nelson-Siegel-Svensson (1994) yield curve model.

Extends Nelson-Siegel with a second hump term for better fit to yield curves
that exhibit complex shapes (e.g., double-humped forward curves).
"""

import math
from dataclasses import dataclass
from datetime import date
from typing import Optional

from src.utils.day_count import DayCountConvention, day_count_factor


@dataclass
class NelsonSiegelSvensson:
    """Nelson-Siegel-Svensson (1994) model for yield curve fitting.

    The spot rate at maturity tau is:
        r(tau) = beta0
               + beta1 * ((1 - exp(-tau/lambda1)) / (tau/lambda1))
               + beta2 * ((1 - exp(-tau/lambda1)) / (tau/lambda1) - exp(-tau/lambda1))
               + beta3 * ((1 - exp(-tau/lambda2)) / (tau/lambda2) - exp(-tau/lambda2))

    Attributes:
        beta0: Long-term rate level.
        beta1: Short-term component (slope).
        beta2: Medium-term component (first curvature).
        beta3: Medium-term component (second curvature).
        lambda1: First decay factor.
        lambda2: Second decay factor.
    """

    beta0: float
    beta1: float
    beta2: float
    beta3: float
    lambda1: float
    lambda2: float

    def spot_rate(self, tau: float) -> float:
        """Compute the spot rate at a given time to maturity.

        Args:
            tau: Time to maturity in years (must be > 0).

        Returns:
            The spot rate at maturity tau.
        """
        if tau <= 0:
            raise ValueError("tau must be positive")

        x1 = tau / self.lambda1
        x2 = tau / self.lambda2

        factor1 = (1.0 - math.exp(-x1)) / x1
        factor2 = factor1 - math.exp(-x1)
        factor3 = (1.0 - math.exp(-x2)) / x2 - math.exp(-x2)

        return (
            self.beta0
            + self.beta1 * factor1
            + self.beta2 * factor2
            + self.beta3 * factor3
        )

    def forward_rate(self, tau: float) -> float:
        """Compute the instantaneous forward rate at maturity tau.

        Args:
            tau: Time to maturity in years (must be > 0).

        Returns:
            The instantaneous forward rate at maturity tau.
        """
        if tau <= 0:
            raise ValueError("tau must be positive")

        x1 = tau / self.lambda1
        x2 = tau / self.lambda2

        term1 = math.exp(-x1)
        term2 = x1 * term1
        term3 = x2 * math.exp(-x2)

        return self.beta0 + self.beta1 * term1 + self.beta2 * term2 + self.beta3 * term3

    def discount_factor(self, tau: float) -> float:
        """Compute the discount factor at maturity tau.

        Args:
            tau: Time to maturity in years (must be > 0).

        Returns:
            The discount factor exp(-r(tau) * tau / 100).
        """
        return math.exp(-self.spot_rate(tau) * tau / 100.0)

    def spot_rate_at_date(
        self,
        target: date,
        today: Optional[date] = None,
        convention: DayCountConvention = DayCountConvention.ACTUAL_365_25,
    ) -> float:
        """Compute the spot rate for a specific future date.

        Args:
            target: Future date to compute the rate for.
            today: Reference date (defaults to today).
            convention: Day count convention.

        Returns:
            The spot rate at the given date.
        """
        if today is None:
            today = date.today()
        tau = day_count_factor(today, target, convention)
        return self.spot_rate(tau)

    def forward_rate_at_date(
        self,
        target: date,
        today: Optional[date] = None,
        convention: DayCountConvention = DayCountConvention.ACTUAL_365_25,
    ) -> float:
        """Compute the forward rate for a specific future date.

        Args:
            target: Future date to compute the rate for.
            today: Reference date (defaults to today).
            convention: Day count convention.

        Returns:
            The forward rate at the given date.
        """
        if today is None:
            today = date.today()
        tau = day_count_factor(today, target, convention)
        return self.forward_rate(tau)
