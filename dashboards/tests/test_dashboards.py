"""Tests for the role dashboards.

farm_overview is exercised with weather/irrigation monkeypatched to avoid live
network; market/schemes use the real local models. region_stats uses real data.
"""
import pytest

from dashboards import service


@pytest.fixture
def no_network(monkeypatch):
    fake_wx = {"overall_risk": "moderate",
               "alerts": [{"type": "heat_stress", "level": "high", "detail": "x",
                           "recommendation": "y"}]}
    monkeypatch.setattr("weather.service.summarize", lambda *a, **k: fake_wx)

    # Stub irrigation advisor's schedule via a fake weather fetcher is complex;
    # instead patch the advisor method.
    class FakeIrr:
        def schedule(self, *a, **k):
            return {"irrigation_events": 2, "total_irrigation_mm": 30.0,
                    "total_irrigation_liters": 600000, "water_saved_vs_naive_pct": 40.0}
    monkeypatch.setattr("irrigation.service.get_advisor", lambda: FakeIrr())
    return monkeypatch


def test_farm_overview_aggregates_kpis(no_network):
    out = service.farm_overview(17.38, 78.48, "rice", area_ha=2, landholding_ha=0.8)
    k = out["kpis"]
    assert k["weather_risk"] == "moderate"
    assert k["irrigation_mm_7d"] == 30.0
    assert k["eligible_schemes"] >= 1            # real schemes engine
    assert "Rice" == out["sections"]["market"]["commodity"]  # real market model


def test_high_severity_weather_becomes_alert(no_network):
    out = service.farm_overview(17.38, 78.48, "rice")
    assert any("heat stress" in a for a in out["priority_alerts"])


def test_unknown_crop_has_no_market_series(no_network):
    out = service.farm_overview(17.38, 78.48, "dragonfruit")
    assert "note" in out["sections"]["market"]


def test_region_stats_from_real_data():
    s = service.region_stats()
    assert s["n_countries"] == 101
    crops = [r["crop"] for r in s["avg_yield_by_crop_t_ha"]]
    assert "Potatoes" in crops
    # yields sorted descending
    ys = [r["avg_yield_t_ha"] for r in s["avg_yield_by_crop_t_ha"]]
    assert ys == sorted(ys, reverse=True)
