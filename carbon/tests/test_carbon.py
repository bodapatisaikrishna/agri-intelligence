"""Tests for the carbon & sustainability engine."""
from carbon.service import get_engine


def test_emissions_sum_matches_breakdown():
    e = get_engine()
    out = e.assess(area_ha=1, yield_t_ha=4, nitrogen_kg=100, diesel_litre=50)
    assert round(sum(b["emissions_kg_co2e"] for b in out["emission_breakdown"]), 1) == \
        out["total_emissions_kg_co2e"]


def test_nitrogen_factor_applied():
    e = get_engine()
    out = e.assess(area_ha=1, yield_t_ha=1, nitrogen_kg=10)
    # 10 kg N * 5.0 = 50 kg CO2e
    assert out["total_emissions_kg_co2e"] == 50.0


def test_carbon_intensity_is_per_tonne():
    e = get_engine()
    out = e.assess(area_ha=2, yield_t_ha=5, nitrogen_kg=100)  # 500 kg / 10 t
    assert out["carbon_intensity_kg_co2e_per_tonne"] == 50.0


def test_index_in_range_and_rating_consistent():
    e = get_engine()
    out = e.assess(area_ha=1, yield_t_ha=4, nitrogen_kg=80, irrigation_m3=2000)
    assert 0 <= out["sustainability_index"] <= 100
    assert out["rating"] in {"excellent", "good", "moderate", "needs improvement"}


def test_practices_generate_credit_and_value():
    e = get_engine()
    out = e.assess(area_ha=4, yield_t_ha=3,
                   practices=["agroforestry", "cover_cropping"])
    cc = out["carbon_credit"]
    assert cc["potential_tco2e_per_year"] > 0
    assert cc["indicative_value_usd_per_year"] == \
        round(cc["potential_tco2e_per_year"] * cc["price_per_tco2e_usd"], 2)


def test_recommendations_exclude_adopted():
    e = get_engine()
    out = e.assess(area_ha=1, yield_t_ha=4, practices=["agroforestry"])
    assert all(r["practice"] != "agroforestry" for r in out["recommendations"])


def test_practice_bonus_raises_index():
    e = get_engine()
    base = e.assess(area_ha=1, yield_t_ha=4, nitrogen_kg=80)["sustainability_index"]
    better = e.assess(area_ha=1, yield_t_ha=4, nitrogen_kg=80,
                      practices=["reduced_tillage", "cover_cropping"])["sustainability_index"]
    assert better > base
