"""Tests for parametric yield curve models."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.models.nelson_siegel import NelsonSiegel
from src.models.nelson_siegel_svensson import NelsonSiegelSvensson


class TestNelsonSiegel:
    def setup_method(self):
        self.ns = NelsonSiegel(beta0=0.06, beta1=-0.02, beta2=-0.03, lambda_=1.5)

    def test_spot_rate_positive_tau(self):
        rate = self.ns.spot_rate(1.0)
        assert isinstance(rate, float)

    def test_spot_rate_long_maturity(self):
        rate = self.ns.spot_rate(30.0)
        # At long maturities, should converge to beta0
        assert abs(rate - self.ns.beta0) < 0.01

    def test_forward_rate(self):
        rate = self.ns.forward_rate(1.0)
        assert isinstance(rate, float)

    def test_negative_tau(self):
        with pytest.raises(ValueError):
            self.ns.spot_rate(-1.0)

    def test_zero_tau(self):
        with pytest.raises(ValueError):
            self.ns.spot_rate(0.0)


class TestNelsonSiegelSvensson:
    def setup_method(self):
        self.nss = NelsonSiegelSvensson(
            beta0=0.0806, beta1=-0.0031, beta2=-0.0625,
            beta3=-0.0198, lambda1=1.58, lambda2=0.15,
        )

    def test_spot_rate(self):
        rate = self.nss.spot_rate(1.0)
        assert isinstance(rate, float)

    def test_spot_rate_long_maturity(self):
        rate = self.nss.spot_rate(30.0)
        assert abs(rate - self.nss.beta0) < 0.01

    def test_forward_rate(self):
        rate = self.nss.forward_rate(1.0)
        assert isinstance(rate, float)

    def test_discount_factor(self):
        df = self.nss.discount_factor(1.0)
        assert 0 < df <= 1.0

    def test_negative_tau(self):
        with pytest.raises(ValueError):
            self.nss.spot_rate(-1.0)
