"""
Nelson-Siegel (1987) yield curve model.

A three-factor parametric model for the term structure of interest rates.
The factors correspond to the level, slope, and curvature of the yield curve.
"""

import math
from dataclasses import dataclass


@dataclass
class NelsonSiegel:
    """Nelson-Siegel (1987) model for yield curve fitting.

    The spot rate at maturity tau is:
        r(tau) = beta0 + beta1 * ((1 - exp(-tau/lambda)) / (tau/lambda))
                       + beta2 * ((1 - exp(-tau/lambda)) / (tau/lambda) - exp(-tau/lambda))

    Attributes:
        beta0: Long-term rate level.
        beta1: Short-term component (slope).
        beta2: Medium-term component (curvature).
        lambda_: Decay factor controlling where the curvature peaks.
    """

    beta0: float
    beta1: float
    beta2: float
    lambda_: float

    def spot_rate(self, tau: float) -> float:
        """Compute the spot rate at a given time to maturity.

        Args:
            tau: Time to maturity in years (must be > 0).

        Returns:
            The spot rate at maturity tau.
        """
        if tau <= 0:
            raise ValueError("tau must be positive")

        x = tau / self.lambda_
        factor1 = (1.0 - math.exp(-x)) / x
        factor2 = factor1 - math.exp(-x)

        return self.beta0 + self.beta1 * factor1 + self.beta2 * factor2

    def forward_rate(self, tau: float) -> float:
        """Compute the instantaneous forward rate at maturity tau.

        Args:
            tau: Time to maturity in years (must be > 0).

        Returns:
            The instantaneous forward rate at maturity tau.
        """
        if tau <= 0:
            raise ValueError("tau must be positive")

        x = tau / self.lambda_
        exp_x = math.exp(-x)

        return self.beta0 + self.beta1 * exp_x + self.beta2 * x * exp_x
