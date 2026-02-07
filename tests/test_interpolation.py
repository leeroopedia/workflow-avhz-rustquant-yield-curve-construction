"""Tests for interpolation methods."""

import math
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.interpolation.linear import LinearInterpolator
from src.interpolation.exponential import ExponentialInterpolator


class TestLinearInterpolator:
    def setup_method(self):
        self.dates = [date(2024, 1, 1) + timedelta(days=i * 30) for i in range(5)]
        self.rates = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.interp = LinearInterpolator(self.dates, self.rates)

    def test_exact_match(self):
        assert self.interp.interpolate(self.dates[0]) == 1.0
        assert self.interp.interpolate(self.dates[2]) == 3.0

    def test_midpoint_interpolation(self):
        mid = self.dates[0] + timedelta(days=15)
        result = self.interp.interpolate(mid)
        assert result is not None
        assert 1.0 < result < 2.0

    def test_out_of_range(self):
        before = self.dates[0] - timedelta(days=1)
        after = self.dates[-1] + timedelta(days=1)
        assert self.interp.interpolate(before) is None
        assert self.interp.interpolate(after) is None

    def test_unequal_lengths(self):
        with pytest.raises(ValueError):
            LinearInterpolator([date(2024, 1, 1)], [1.0, 2.0])

    def test_too_few_points(self):
        with pytest.raises(ValueError):
            LinearInterpolator([date(2024, 1, 1)], [1.0])


class TestExponentialInterpolator:
    def setup_method(self):
        self.dates = [date(2024, 1, 1) + timedelta(days=i * 30) for i in range(5)]
        self.rates = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.interp = ExponentialInterpolator(self.dates, self.rates)

    def test_exact_match(self):
        assert self.interp.interpolate(self.dates[0]) == 1.0
        assert self.interp.interpolate(self.dates[2]) == 3.0

    def test_midpoint_interpolation(self):
        mid = self.dates[0] + timedelta(days=15)
        result = self.interp.interpolate(mid)
        assert result is not None
        assert 1.0 < result < 2.0

    def test_out_of_range(self):
        before = self.dates[0] - timedelta(days=1)
        assert self.interp.interpolate(before) is None

    def test_non_positive_rates(self):
        with pytest.raises(ValueError):
            ExponentialInterpolator(self.dates, [1.0, -2.0, 3.0, 4.0, 5.0])
