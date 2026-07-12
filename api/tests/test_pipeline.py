"""Tests for the crop recommendation pipeline."""
import warnings

import pytest

warnings.filterwarnings("ignore")

from api.pipeline import FEATURE_ORDER, get_recommender

RICE_SAMPLE = {
    "N": 90, "P": 42, "K": 43,
    "temperature": 20.9, "humidity": 82.0, "ph": 6.5, "rainfall": 202.9,
}


@pytest.fixture(scope="module")
def rec():
    return get_recommender()


def test_predict_returns_requested_top_k(rec):
    out = rec.predict(RICE_SAMPLE, top_k=5)
    assert len(out["recommendations"]) == 5


def test_recommendations_ranked_by_confidence(rec):
    recs = rec.predict(RICE_SAMPLE, top_k=5)["recommendations"]
    confs = [r["confidence"] for r in recs]
    assert confs == sorted(confs, reverse=True)
    assert recs[0]["rank"] == 1


def test_rice_sample_predicts_rice(rec):
    top = rec.predict(RICE_SAMPLE, top_k=1)["recommendations"][0]
    assert top["crop"] == "rice"
    assert top["confidence"] > 0.5


def test_every_recommendation_has_shap_explanation(rec):
    for r in rec.predict(RICE_SAMPLE, top_k=5)["recommendations"]:
        drivers = r["explanation"]["top_drivers"]
        assert {d["feature"] for d in drivers} == set(rec.selected_features)
        assert all(isinstance(d["shap_value"], float) for d in drivers)


def test_confidences_are_valid_probabilities(rec):
    for r in rec.predict(RICE_SAMPLE, top_k=22)["recommendations"]:
        assert 0.0 <= r["confidence"] <= 1.0


def test_feature_order_is_seven(rec):
    assert len(FEATURE_ORDER) == 7


def test_top_k_is_clamped(rec):
    # top_k above the class count clamps to n_classes; zero/negative clamp to 1.
    assert len(rec.predict(RICE_SAMPLE, top_k=999)["recommendations"]) == rec.n_classes
    assert len(rec.predict(RICE_SAMPLE, top_k=0)["recommendations"]) == 1
    assert len(rec.predict(RICE_SAMPLE, top_k=-5)["recommendations"]) == 1


def test_in_range_input_marked_reliable(rec):
    check = rec.predict(RICE_SAMPLE, top_k=1)["input_check"]
    assert check["reliable"] is True
    assert check["out_of_range"] == []


def test_out_of_range_input_flagged(rec):
    weird = {**RICE_SAMPLE, "rainfall": 4000, "ph": 13.5}
    check = rec.predict(weird, top_k=1)["input_check"]
    assert check["reliable"] is False
    flagged = {d["feature"] for d in check["out_of_range"]}
    assert "rainfall" in flagged and "ph" in flagged
