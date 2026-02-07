#!/usr/bin/env python3
"""
Fit a Nelson-Siegel-Svensson parametric model to observed yield curve data.

Takes market rate data and calibrates the 6-parameter NSS model using
global optimization (differential evolution), then reports the fitted
parameters and compares fitted vs observed rates.

Usage:
    python scripts/fit_nss.py --config config/default.yaml
    python scripts/fit_nss.py --help
"""

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.curves.curve import Curve, CurveType, InterpolationMethod
from src.models.nelson_siegel_svensson import NelsonSiegelSvensson

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to configuration file",
    )
    parser.add_argument(
        "--max-iter",
        type=int,
        default=1000,
        help="Maximum optimization iterations (default: 1000)",
    )
    args = parser.parse_args()

    # Use the same default market data as build_curve.py
    base_date = date(2024, 8, 1)
    tenor_days = [30, 60, 90, 120, 180, 365, 730, 1095, 1825, 2555, 3650, 7300, 10950]
    rates = [5.55, 5.46, 5.37, 5.28, 5.08, 4.62, 4.16, 3.96, 3.84, 3.89, 3.99, 4.35, 4.27]
    dates = [base_date + timedelta(days=d) for d in tenor_days]

    logger.info("Building curve from %d market observations...", len(dates))
    curve = Curve(dates, rates, CurveType.SPOT, InterpolationMethod.LINEAR)

    logger.info("Fitting Nelson-Siegel-Svensson model (max_iter=%d)...", args.max_iter)
    nss = curve.fit_nss(max_iter=args.max_iter)

    print("\n" + "=" * 60)
    print("Nelson-Siegel-Svensson Fitted Parameters")
    print("=" * 60)
    print(f"  beta0   (level):      {nss.beta0:>10.6f}")
    print(f"  beta1   (slope):      {nss.beta1:>10.6f}")
    print(f"  beta2   (curvature1): {nss.beta2:>10.6f}")
    print(f"  beta3   (curvature2): {nss.beta3:>10.6f}")
    print(f"  lambda1 (decay1):     {nss.lambda1:>10.6f}")
    print(f"  lambda2 (decay2):     {nss.lambda2:>10.6f}")
    print("=" * 60)

    # Compare fitted vs observed
    print(f"\n{'Tenor':<10} {'Observed':>10} {'Fitted':>10} {'Error':>10}")
    print("-" * 42)
    tenor_names = ["1M", "2M", "3M", "4M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
    for name, days, obs in zip(tenor_names, tenor_days, rates):
        tau = days / 365.25
        fitted = nss.spot_rate(tau)
        err = fitted - obs
        print(f"  {name:<8} {obs:>10.4f} {fitted:>10.4f} {err:>+10.4f}")

    logger.info("NSS fitting completed successfully.")


if __name__ == "__main__":
    main()
