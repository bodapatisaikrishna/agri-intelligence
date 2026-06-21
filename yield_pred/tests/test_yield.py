"""Tests for the yield prediction module."""
import os
import warnings

import pytest

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(ROOT, "yield_pred", "artifacts", "yield_q50.pkl")

model_required = pytest.mark.skipif(
    not os.path.exists(ART), reason="yield model not trained yet"
)

SAMPLE = {
    "Area": "India", "Item": "Rice, paddy", "Year": 2013,
    "average_rain_fall_mm_per_year": 1100, "pesticides_tonnes": 75000, "avg_temp": 25.0,
}


@pytest.fixture(scope="module")
def predictor():
    from yield_pred.pipeline import get_predictor
    return get_predictor()


@model_required
def test_prediction_band_ordered(predictor):
    out = predictor.predict(SAMPLE)
    assert out["worst_case_t_ha"] <= out["expected_yield_t_ha"] <= out["best_case_t_ha"]


@model_required
def test_expected_yield_is_plausible(predictor):
    out = predictor.predict(SAMPLE)
    # Rice in India is roughly 2-5 t/ha historically.
    assert 1.0 < out["expected_yield_t_ha"] < 8.0


@model_required
def test_shap_drivers_cover_all_features(predictor):
    out = predictor.predict(SAMPLE)
    feats = {d["feature"] for d in out["explanation"]["top_drivers"]}
    assert feats == set(predictor.features)


@model_required
def test_unknown_country_raises(predictor):
    with pytest.raises(ValueError):
        predictor.predict({**SAMPLE, "Area": "Atlantis"})
