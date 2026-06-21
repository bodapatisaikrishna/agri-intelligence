"""Tests for the market intelligence forecaster."""
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(ROOT, "market", "artifacts", "price_lstm.pt")

model_required = pytest.mark.skipif(
    not os.path.exists(ART), reason="price model not trained yet")


@pytest.fixture(scope="module")
def fc():
    from market.pipeline import get_forecaster
    return get_forecaster()


@model_required
def test_forecast_length_matches_horizon(fc):
    out = fc.forecast("Wheat", months=6)
    assert len(out["forecast"]) == 6


@model_required
def test_forecast_bands_are_ordered(fc):
    out = fc.forecast("Rice", months=6)
    for p in out["forecast"]:
        assert p["low"] <= p["price"] <= p["high"]


@model_required
def test_uncertainty_widens_with_horizon(fc):
    out = fc.forecast("Maize", months=6)
    spreads = [p["high"] - p["low"] for p in out["forecast"]]
    assert spreads[-1] > spreads[0]  # bands widen as sqrt(horizon)


@model_required
def test_decision_is_valid(fc):
    out = fc.forecast("Cotton", months=6)
    assert out["decision"]["action"] in {"store", "sell_now"}


@model_required
def test_unknown_commodity_raises(fc):
    with pytest.raises(ValueError):
        fc.forecast("Unobtanium", months=3)
