#!/usr/bin/env python3
"""
Build a yield curve from market rate data and interpolate at arbitrary dates.

This is the main entry point for the Yield Curve Construction workflow.
It follows the four-step process:
  1. Assemble market rate data
  2. Construct the Curve object
  3. Interpolate at arbitrary dates
  4. Use the curve for pricing (discount factors, forward rates)

Usage:
    python scripts/build_curve.py --config config/default.yaml
    python scripts/build_curve.py --help
"""

import argparse
import json
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.curves.curve import Curve, CurveType, InterpolationMethod

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration from a YAML file.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        Configuration dictionary.
    """
    try:
        import yaml

        with open(config_path) as f:
            return yaml.safe_load(f)
    except ImportError:
        logger.warning("PyYAML not installed, using built-in defaults")
        return {}


def parse_market_data(config: dict) -> tuple:
    """Parse market data from config or use defaults.

    Returns:
        Tuple of (base_date, dates, rates, tenors).
    """
    market_data = config.get("market_data", {})

    base_date_str = market_data.get("base_date", "2024-08-01")
    base_date = date.fromisoformat(base_date_str)

    default_tenors = {
        "1M": 30, "2M": 60, "3M": 90, "4M": 120, "6M": 180,
        "1Y": 365, "2Y": 730, "3Y": 1095, "5Y": 1825,
        "7Y": 2555, "10Y": 3650, "20Y": 7300, "30Y": 10950,
    }
    default_rates = [5.55, 5.46, 5.37, 5.28, 5.08, 4.62, 4.16, 3.96, 3.84, 3.89, 3.99, 4.35, 4.27]

    tenors = market_data.get("tenors", default_tenors)
    rates = market_data.get("rates", default_rates)

    if isinstance(tenors, dict):
        days = list(tenors.values())
        tenor_names = list(tenors.keys())
    else:
        days = tenors
        tenor_names = [f"{d}D" for d in days]

    dates = [base_date + timedelta(days=d) for d in days]
    return base_date, dates, rates, tenor_names


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to configuration file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--curve-type",
        type=str,
        choices=["spot", "forward", "discount", "flat"],
        default=None,
        help="Override curve type from config",
    )
    parser.add_argument(
        "--interpolation",
        type=str,
        choices=["linear", "exponential"],
        default=None,
        help="Override interpolation method from config",
    )
    parser.add_argument(
        "--interpolate-daily",
        action="store_true",
        help="Interpolate at every calendar day within the tenor range",
    )
    parser.add_argument(
        "--shift",
        type=float,
        default=None,
        help="Apply a parallel shift (in rate units) for sensitivity analysis",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Path to write output JSON with interpolated rates",
    )
    parser.add_argument(
        "--fit-nss",
        action="store_true",
        help="Fit a Nelson-Siegel-Svensson model to the curve",
    )
    args = parser.parse_args()

    # Step 1: Load configuration and assemble market data
    logger.info("Step 1: Assembling market rate data...")
    config = load_config(args.config)
    base_date, dates, rates, tenor_names = parse_market_data(config)

    logger.info("Base date: %s", base_date)
    logger.info("Tenors: %s", ", ".join(tenor_names))
    logger.info("Rates:  %s", ", ".join(f"{r:.2f}" for r in rates))

    # Step 2: Construct the Curve object
    logger.info("Step 2: Constructing curve...")
    curve_cfg = config.get("curve", {})
    ct_str = args.curve_type or curve_cfg.get("type", "spot")
    im_str = args.interpolation or curve_cfg.get("interpolation", "linear")

    curve_type = CurveType(ct_str)
    interp_method = InterpolationMethod(im_str)

    curve = Curve(dates, rates, curve_type, interp_method)
    logger.info(curve.summary())

    # Step 3: Interpolate at arbitrary dates
    if args.interpolate_daily:
        logger.info("Step 3: Interpolating at daily frequency...")
        first = curve.first_date()
        last = curve.last_date()
        num_days = (last - first).days
        daily_dates = [first + timedelta(days=i) for i in range(1, num_days)]
        daily_rates = curve.get_rates_and_insert(daily_dates)
        valid = sum(1 for r in daily_rates if r is not None)
        logger.info("Interpolated %d / %d daily points", valid, len(daily_dates))
    else:
        # Interpolate at some representative dates
        logger.info("Step 3: Interpolating at sample dates...")
        first = curve.first_date()
        sample_offsets = [45, 150, 270, 500, 1000, 2000, 5000, 8000]
        sample_dates = [base_date + timedelta(days=d) for d in sample_offsets]
        for sd in sample_dates:
            rate = curve.get_rate(sd)
            if rate is not None:
                logger.info("  %s -> %.4f", sd.isoformat(), rate)
            else:
                logger.info("  %s -> outside range", sd.isoformat())

    # Apply parallel shift if requested
    if args.shift is not None:
        logger.info("Applying parallel shift of %+.4f...", args.shift)
        curve.shift(args.shift)

    # Step 4: Use curve for pricing
    logger.info("Step 4: Computing discount factors and forward rates...")
    sample_maturities = [
        base_date + timedelta(days=d) for d in [90, 365, 730, 1825, 3650]
    ]
    for mat in sample_maturities:
        df = curve.discount_factor(mat, reference=base_date)
        rate = curve.get_rate(mat)
        if df is not None and rate is not None:
            logger.info(
                "  Maturity %s: rate=%.4f%%, DF=%.6f",
                mat.isoformat(),
                rate,
                df,
            )

    # Compute sample forward rates
    forward_pairs = [
        (base_date + timedelta(days=365), base_date + timedelta(days=730)),
        (base_date + timedelta(days=730), base_date + timedelta(days=1825)),
        (base_date + timedelta(days=1825), base_date + timedelta(days=3650)),
    ]
    for start, end in forward_pairs:
        fwd = curve.forward_rate(start, end, reference=base_date)
        if fwd is not None:
            logger.info(
                "  Forward %s -> %s: %.4f%%",
                start.isoformat(),
                end.isoformat(),
                fwd,
            )

    # Fit NSS model if requested
    if args.fit_nss:
        logger.info("Fitting Nelson-Siegel-Svensson model...")
        nss = curve.fit_nss()
        logger.info(
            "NSS params: beta0=%.4f, beta1=%.4f, beta2=%.4f, beta3=%.4f, "
            "lambda1=%.4f, lambda2=%.4f",
            nss.beta0, nss.beta1, nss.beta2, nss.beta3,
            nss.lambda1, nss.lambda2,
        )

    # Write output if requested
    if args.output:
        output_data = {
            "base_date": base_date.isoformat(),
            "curve_type": curve_type.value,
            "interpolation_method": interp_method.value,
            "nodes": {d.isoformat(): r for d, r in zip(curve.dates(), curve.rates())},
        }
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(output_data, f, indent=2)
        logger.info("Output written to %s", args.output)

    logger.info("Yield curve construction completed successfully.")


if __name__ == "__main__":
    main()
