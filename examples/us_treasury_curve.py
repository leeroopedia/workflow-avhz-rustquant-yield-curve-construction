#!/usr/bin/env python3
"""
Example: Construct a US Treasury yield curve.

Replicates the RustQuant curve example using US Treasury yields
from August 1, 2024 and demonstrates the full workflow.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.curves.curve import Curve, CurveType, InterpolationMethod


def main():
    # --- Step 1: Assemble Market Rate Data ---
    # US Treasury yields from August 1, 2024
    # Tenors: 1M  2M   3M   4M   6M   1Y   2Y   3Y   5Y   7Y   10Y  20Y  30Y
    today = date(2024, 8, 1)

    dates = [
        today + timedelta(days=30),
        today + timedelta(days=60),
        today + timedelta(days=90),
        today + timedelta(days=120),
        today + timedelta(days=180),
        today + timedelta(days=365),
        today + timedelta(days=365 * 2),
        today + timedelta(days=365 * 3),
        today + timedelta(days=365 * 5),
        today + timedelta(days=365 * 7),
        today + timedelta(days=365 * 10),
        today + timedelta(days=365 * 20),
        today + timedelta(days=365 * 30),
    ]

    rates = [5.55, 5.46, 5.37, 5.28, 5.08, 4.62, 4.16, 3.96, 3.84, 3.89, 3.99, 4.35, 4.27]

    # --- Step 2: Construct the Curve ---
    curve = Curve(dates, rates, CurveType.SPOT, InterpolationMethod.LINEAR)
    print(curve.summary())
    print()

    # --- Step 3: Interpolate at arbitrary dates ---
    # Interpolate at every day for 30 years
    new_dates = [today + timedelta(days=i) for i in range(1, 365 * 30)]
    curve.get_rates_and_insert(new_dates)
    print(f"Curve now has {len(curve)} nodes after daily interpolation")
    print()

    # --- Step 4: Use curve for pricing ---
    # Sample discount factors
    print("Discount Factors:")
    for years in [0.25, 0.5, 1, 2, 5, 10, 30]:
        mat = today + timedelta(days=int(years * 365))
        df = curve.discount_factor(mat, reference=today)
        rate = curve.get_rate(mat)
        if df is not None and rate is not None:
            print(f"  {years:>5.2f}Y  rate={rate:.4f}%  DF={df:.6f}")

    # Sample forward rates
    print("\nForward Rates:")
    pairs = [
        (1, 2), (2, 5), (5, 10), (10, 30),
    ]
    for y1, y2 in pairs:
        d1 = today + timedelta(days=y1 * 365)
        d2 = today + timedelta(days=y2 * 365)
        fwd = curve.forward_rate(d1, d2, reference=today)
        if fwd is not None:
            print(f"  {y1}Y -> {y2}Y  forward={fwd:.4f}%")

    # Sensitivity analysis: parallel shift
    print("\nSensitivity Analysis (+25bp shift):")
    curve.shift(0.25)
    for years in [1, 5, 10]:
        mat = today + timedelta(days=years * 365)
        rate = curve.get_rate(mat)
        df = curve.discount_factor(mat, reference=today)
        if rate is not None and df is not None:
            print(f"  {years:>2}Y  shifted_rate={rate:.4f}%  DF={df:.6f}")


if __name__ == "__main__":
    main()
