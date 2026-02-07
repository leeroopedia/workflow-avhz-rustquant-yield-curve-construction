"""Tests for the Curve class."""

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.curves.curve import Curve, CurveType, InterpolationMethod


class TestCurve:
    def setup_method(self):
        self.base = date(2024, 8, 1)
        self.dates = [
            self.base + timedelta(days=30),
            self.base + timedelta(days=60),
            self.base + timedelta(days=90),
            self.base + timedelta(days=180),
            self.base + timedelta(days=365),
            self.base + timedelta(days=730),
        ]
        self.rates = [5.55, 5.46, 5.37, 5.08, 4.62, 4.16]
        self.curve = Curve(self.dates, self.rates, CurveType.SPOT, InterpolationMethod.LINEAR)

    def test_construction(self):
        assert len(self.curve) == 6
        assert not self.curve.is_empty()

    def test_first_last(self):
        assert self.curve.first_date() == self.dates[0]
        assert self.curve.last_date() == self.dates[-1]
        assert self.curve.first_rate() == 5.55
        assert self.curve.last_rate() == 4.16

    def test_exact_rate(self):
        assert self.curve.get_rate(self.dates[0]) == 5.55

    def test_interpolated_rate(self):
        mid = self.base + timedelta(days=45)
        rate = self.curve.get_rate(mid)
        assert rate is not None
        assert 5.46 < rate < 5.55

    def test_get_rate_and_insert(self):
        mid = self.base + timedelta(days=45)
        rate = self.curve.get_rate_and_insert(mid)
        assert rate is not None
        # Now it should be in the nodes
        assert len(self.curve) == 7

    def test_shift(self):
        original = self.curve.get_rate(self.dates[0])
        self.curve.shift(0.25)
        shifted = self.curve.get_rate(self.dates[0])
        assert abs(shifted - original - 0.25) < 1e-10

    def test_discount_factor(self):
        df = self.curve.discount_factor(self.dates[0], reference=self.base)
        assert df is not None
        assert 0 < df < 1

    def test_forward_rate(self):
        fwd = self.curve.forward_rate(self.dates[0], self.dates[-1], reference=self.base)
        assert fwd is not None

    def test_mismatched_lengths(self):
        with pytest.raises(ValueError):
            Curve([date(2024, 1, 1)], [1.0, 2.0])

    def test_from_nodes(self):
        nodes = {d: r for d, r in zip(self.dates, self.rates)}
        curve = Curve.from_nodes(nodes, CurveType.SPOT, InterpolationMethod.LINEAR)
        assert len(curve) == 6

    def test_summary(self):
        s = self.curve.summary()
        assert "spot" in s
        assert "linear" in s
