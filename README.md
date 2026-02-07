# Yield Curve Construction

> Construct yield curves from market interest rate data, interpolate between tenors, and generate continuous rate term structures for fixed-income pricing.

## Overview

### What is this?

A Python toolkit for building yield curves from discrete market rate observations (like US Treasury yields). It takes a handful of observed rates at standard maturities and produces a continuous curve that can provide interest rates at any date within the range --- enabling bond pricing, discounting, and risk analysis.

### Why use this?

Interest rate markets publish yields at standard tenors (1-month, 3-month, 1-year, 10-year, etc.), but real-world pricing requires rates at arbitrary dates. This workflow bridges that gap by constructing interpolated curves from sparse observations, computing discount factors, deriving forward rates, and fitting parametric models (Nelson-Siegel-Svensson) for smooth analytical representations.

### When to use this?

Use this when you have observed market interest rates at discrete maturities and need to:

- Price a bond maturing on a non-standard date
- Compute discount factors for cash flow present-value calculations
- Derive implied forward rates between any two dates
- Perform sensitivity analysis (parallel shifts / DV01)
- Fit a parametric model to the term structure

**Example use cases:**
- Pricing a corporate bond maturing in 4.7 years using a Treasury spot curve
- Computing discount factors for a swap valuation
- Analyzing the impact of a 25bp parallel shift on a portfolio
- Fitting Nelson-Siegel-Svensson parameters for a central bank curve publication

---

## Quick Start

### Prerequisites

- Python 3.10+
- No external dependencies for core functionality (standard library only)
- `PyYAML` for config file loading (optional)
- `scipy` for Nelson-Siegel-Svensson model fitting (optional)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-avhz-rustquant-yield-curve-construction.git
cd workflow-avhz-rustquant-yield-curve-construction
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the full workflow with default US Treasury data
python scripts/build_curve.py

# Interpolate at every calendar day
python scripts/build_curve.py --interpolate-daily

# Use exponential interpolation
python scripts/build_curve.py --interpolation exponential

# Apply a +25bp parallel shift for sensitivity analysis
python scripts/build_curve.py --shift 0.25

# Fit a Nelson-Siegel-Svensson parametric model
python scripts/fit_nss.py

# Run the example
python examples/us_treasury_curve.py
```

---

## Project Structure

```
workflow-avhz-rustquant-yield-curve-construction/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default curve configuration
├── src/
│   ├── __init__.py
│   ├── curves/
│   │   ├── __init__.py
│   │   └── curve.py              # Core Curve class with interpolation and pricing
│   ├── interpolation/
│   │   ├── __init__.py
│   │   ├── linear.py             # Linear interpolation between tenors
│   │   └── exponential.py        # Exponential (log-space) interpolation
│   ├── models/
│   │   ├── __init__.py
│   │   ├── nelson_siegel.py      # Nelson-Siegel (1987) 3-factor model
│   │   └── nelson_siegel_svensson.py  # NSS (1994) 6-parameter model
│   └── utils/
│       ├── __init__.py
│       └── day_count.py          # Day count conventions (ACT/365.25, etc.)
├── scripts/
│   ├── build_curve.py            # Main workflow entry point
│   └── fit_nss.py                # NSS model calibration script
├── examples/
│   └── us_treasury_curve.py      # Complete worked example
└── tests/
    ├── __init__.py
    ├── test_curve.py             # Curve construction and query tests
    ├── test_interpolation.py     # Interpolation method tests
    └── test_models.py            # Parametric model tests
```

**Why this structure?** The code is organized by responsibility in quantitative finance convention: `curves/` handles the core data structure and operations, `interpolation/` provides pluggable interpolation backends, `models/` contains parametric term structure models, and `utils/` holds shared financial math. This separates concerns cleanly and allows each component to be tested and extended independently.

---

## Configuration

Configuration is loaded from YAML files. The default config at `config/default.yaml` uses US Treasury yields from August 1, 2024.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `market_data.base_date` | Valuation date | `2024-08-01` |
| `market_data.tenors` | Tenor label to days mapping | 1M through 30Y |
| `market_data.rates` | Observed rates in percent | US Treasury yields |
| `curve.type` | Curve type: `spot`, `forward`, `discount`, `flat` | `spot` |
| `curve.interpolation` | Interpolation: `linear`, `exponential` | `linear` |

---

## Detailed Usage

### Step-by-Step Guide

The workflow follows four steps, mirroring the [RustQuant](https://github.com/avhz/RustQuant) Curve API:

**Step 1: Assemble Market Rate Data**

```python
from datetime import date, timedelta

base = date(2024, 8, 1)
dates = [base + timedelta(days=d) for d in [30, 60, 90, 180, 365, 730, 3650]]
rates = [5.55, 5.46, 5.37, 5.08, 4.62, 4.16, 3.99]
```

**Step 2: Construct the Curve**

```python
from src.curves.curve import Curve, CurveType, InterpolationMethod

curve = Curve(dates, rates, CurveType.SPOT, InterpolationMethod.LINEAR)
```

**Step 3: Interpolate at Arbitrary Dates**

```python
# Single date
rate = curve.get_rate(date(2025, 3, 15))

# Multiple dates with caching
quarterly = [base + timedelta(days=90*i) for i in range(1, 40)]
curve.get_rates_and_insert(quarterly)
```

**Step 4: Use Curve for Pricing**

```python
# Discount factor
df = curve.discount_factor(date(2029, 8, 1), reference=base)

# Forward rate
fwd = curve.forward_rate(date(2025, 8, 1), date(2026, 8, 1), reference=base)

# Parallel shift for sensitivity analysis
curve.shift(0.01)  # +1bp shift
```

### Advanced: Nelson-Siegel-Svensson Fitting

```python
# Requires scipy
nss = curve.fit_nss(max_iter=1000)

# Use the parametric model directly
rate_5y = nss.spot_rate(5.0)
fwd_5y = nss.forward_rate(5.0)
df_5y = nss.discount_factor(5.0)
```

### Script Options

```
python scripts/build_curve.py --help

Options:
  --config PATH          Configuration file (default: config/default.yaml)
  --curve-type TYPE      Override curve type: spot, forward, discount, flat
  --interpolation METHOD Override interpolation: linear, exponential
  --interpolate-daily    Fill every calendar day in the tenor range
  --shift AMOUNT         Parallel shift in rate units (e.g., 0.25 for +25bp)
  --output PATH          Write interpolated curve to JSON
  --fit-nss              Fit a Nelson-Siegel-Svensson model
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

The project uses type hints throughout and follows standard Python conventions. No external linting configuration is enforced --- use your preferred tools.

---

## References

- [RustQuant](https://github.com/avhz/RustQuant) --- Original Rust implementation of quantitative finance tools
- [RustQuant Documentation](https://docs.rs/RustQuant/latest/RustQuant/) --- API reference
- Nelson, C.R. and Siegel, A.F. (1987). "Parsimonious Modeling of Yield Curves." *Journal of Business*, 60(4), 473--489.
- Svensson, L.E.O. (1994). "Estimating and Interpreting Forward Interest Rates: Sweden 1992--1994." *IMF Working Paper*, WP/94/114.

---

## License

This project is provided under the MIT License. The original RustQuant library is dual-licensed under Apache 2.0 and MIT.
