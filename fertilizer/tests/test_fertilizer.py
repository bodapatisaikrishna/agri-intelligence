"""Tests for the fertilizer optimization rules engine."""
from fertilizer.service import get_advisor


def _plan_map(out):
    return {p["product"]: p for p in out["fertilizer_plan"]}


def test_deficit_is_requirement_minus_soil():
    a = get_advisor()
    out = a.recommend("rice", 1.0, soil_n=30, soil_p2o5=10, soil_k2o=20)
    req = out["recommended_requirement_kg_ha"]
    assert out["nutrient_deficit_kg_ha"]["N"] == req["N"] - 30
    assert out["nutrient_deficit_kg_ha"]["P2O5"] == req["P2O5"] - 10


def test_sufficient_soil_needs_no_fertilizer():
    a = get_advisor()
    out = a.recommend("chickpea", 1.0, soil_n=999, soil_p2o5=999, soil_k2o=999)
    assert out["fertilizer_plan"] == []
    assert out["total_est_cost"] == 0


def test_dap_supplies_some_nitrogen_reducing_urea():
    a = get_advisor()
    # With P deficit, DAP carries N (18%), so urea should be less than N/0.46.
    out = a.recommend("maize", 1.0, soil_n=0, soil_p2o5=0, soil_k2o=0)
    pm = _plan_map(out)
    req = out["recommended_requirement_kg_ha"]
    naive_urea = req["N"] / 0.46
    assert pm["Urea"]["dose_kg_per_ha"] < naive_urea


def test_cost_scales_with_area():
    a = get_advisor()
    one = a.recommend("wheat", 1.0, 0, 0, 0)["total_est_cost"]
    two = a.recommend("wheat", 2.0, 0, 0, 0)["total_est_cost"]
    assert round(two, 0) == round(2 * one, 0)


def test_unknown_crop_uses_default_profile():
    a = get_advisor()
    out = a.recommend("dragonfruit", 1.0, 0, 0, 0)
    assert out["recommended_requirement_kg_ha"]["N"] == 100  # default profile


def test_soil_health_card_ratings_scale_the_dose():
    a = get_advisor()
    medium = a.recommend("rice", 1.0, soil_rating={})["nutrient_deficit_kg_ha"]
    out = a.recommend("rice", 1.0, soil_rating={"N": "low", "K2O": "high"})
    assert medium["N"] == 100
    assert out["nutrient_deficit_kg_ha"] == {"N": 125.0, "P2O5": 50.0, "K2O": 37.5}
