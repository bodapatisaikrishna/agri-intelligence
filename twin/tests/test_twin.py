"""Tests for the digital twin crop-growth model.

Uses synthetic weather (no network) so results are deterministic. Verifies the
model responds correctly to management: more N and more water -> higher yield,
and that physical invariants hold.
"""
import pytest

from twin import service, weather as twin_weather
from twin.model import simulate


def _weather(days=130, tmax=33, tmin=22, rain=0.0, et0=6.0, rad=22.0):
    return {
        "dates": [f"d{i}" for i in range(days)],
        "tmax": [tmax] * days, "tmin": [tmin] * days,
        "rain": [rain] * days, "et0": [et0] * days, "radiation": [rad] * days,
    }


def test_yield_is_positive_and_bounded():
    out = simulate("maize", _weather(rain=8), fertilizer_n_kg_ha=120,
                   irrigation_strategy="full")
    assert 0 < out["predicted_yield_t_ha"] < 25
    assert out["final_biomass_t_ha"] >= out["predicted_yield_t_ha"]  # HI < 1


def test_nitrogen_increases_yield():
    base = simulate("maize", _weather(rain=8), fertilizer_n_kg_ha=0)["predicted_yield_t_ha"]
    fed = simulate("maize", _weather(rain=8), fertilizer_n_kg_ha=120)["predicted_yield_t_ha"]
    assert fed > base


def test_irrigation_helps_under_water_deficit():
    dry = _weather(rain=0, et0=8)
    rainfed = simulate("maize", dry, fertilizer_n_kg_ha=120,
                       irrigation_strategy="rainfed")
    full = simulate("maize", dry, fertilizer_n_kg_ha=120,
                    irrigation_strategy="full")
    assert full["predicted_yield_t_ha"] > rainfed["predicted_yield_t_ha"]
    assert full["total_irrigation_mm"] > 0
    assert rainfed["water_stress_days"] >= full["water_stress_days"]


def test_water_stress_reduces_growth():
    wet = simulate("maize", _weather(rain=10, et0=5), fertilizer_n_kg_ha=120)
    dry = simulate("maize", _weather(rain=0, et0=9), fertilizer_n_kg_ha=120,
                   irrigation_strategy="rainfed")
    assert dry["predicted_yield_t_ha"] < wet["predicted_yield_t_ha"]


def test_compare_runs_on_same_weather_and_ranks():
    fake = _weather(rain=3)
    out = service.compare_scenarios(
        "maize", 0, 0, "2023-06-15", _weather=lambda *a, **k: fake)
    ys = [s["predicted_yield_t_ha"] for s in out["scenarios"]]
    assert ys == sorted(ys, reverse=True)
    assert out["best"] == out["scenarios"][0]["label"]


def test_run_scenario_injectable_weather():
    out = service.run_scenario(
        "wheat", 0, 0, "2023-11-15", _weather=lambda *a, **k: _weather(tmax=22, tmin=8))
    assert out["crop"] == "wheat"
    assert "trajectory" in out and len(out["trajectory"]) > 0


def test_invalid_sowing_date_raises():
    with pytest.raises(ValueError):
        service.run_scenario("maize", 0, 0, "15-06-2023", _weather=lambda *a, **k: _weather())


def test_future_season_raises():
    with pytest.raises(ValueError):
        service.run_scenario("maize", 0, 0, "2099-06-15", _weather=lambda *a, **k: _weather())


def test_season_days_bounds_raise():
    with pytest.raises(ValueError):
        service.run_scenario("maize", 0, 0, "2023-06-15", season_days=5,
                             _weather=lambda *a, **k: _weather())


def test_fetch_season_filters_null_days(monkeypatch):
    class FakeResp:
        def raise_for_status(self): pass
        def json(self):
            return {"daily": {
                "time": ["2023-06-15", "2023-06-16", "2023-06-17"],
                "temperature_2m_max": [33, None, 34],
                "temperature_2m_min": [22, 21, 23],
                "precipitation_sum": [0, 0, 1],
                "et0_fao_evapotranspiration": [6, 6, 6],
                "shortwave_radiation_sum": [22, 22, 22]}}
    monkeypatch.setattr(twin_weather.httpx, "get", lambda *a, **k: FakeResp())
    out = twin_weather.fetch_season(0, 0, "2023-06-15", "2023-06-17")
    assert len(out["dates"]) == 2          # the null day is dropped
    assert None not in out["tmax"]
