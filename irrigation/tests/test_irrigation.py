"""Tests for the smart-irrigation FAO-56 engine.

Weather (ET0/rain) is injected as a deterministic stub so the soil-water-balance
logic is tested offline. One optional live test hits Open-Meteo.
"""
import pytest

from irrigation.service import get_advisor


def _stub(et0_val=8.0, rain_val=0.0, days=7):
    def _w(lat, lon, d=7, timeout=20.0):
        dates = [f"2026-06-{10+i:02d}" for i in range(days)]
        return dates, [et0_val] * days, [rain_val] * days
    return _w


def test_triggers_when_depletion_exceeds_raw():
    a = get_advisor()
    # Sandy + shallow root (rice) -> small RAW -> frequent irrigation.
    out = a.schedule("rice", 17.4, 78.5, soil_type="sandy", days=7,
                     _weather=_stub(et0_val=8.0, rain_val=0.0))
    assert out["irrigation_events"] >= 2
    for e in out["daily_plan"]:
        if e["irrigate"]:
            assert e["irrigation_mm"] > 0


def test_no_irrigation_when_rain_covers_demand():
    a = get_advisor()
    out = a.schedule("maize", 17.4, 78.5, soil_type="clay", days=7,
                     _weather=_stub(et0_val=4.0, rain_val=20.0))
    assert out["irrigation_events"] == 0
    assert out["total_irrigation_mm"] == 0


def test_liters_conversion_mm_times_area():
    a = get_advisor()
    out = a.schedule("rice", 17.4, 78.5, area_ha=2.0, soil_type="sandy", days=7,
                     _weather=_stub(et0_val=8.0))
    # 1 mm over 1 ha = 10,000 L
    assert out["total_irrigation_liters"] == round(out["total_irrigation_mm"] * 2.0 * 10000, 0)


def test_unknown_crop_uses_default_profile():
    a = get_advisor()
    out = a.schedule("dragonfruit", 17.4, 78.5, _weather=_stub())
    assert out["parameters"]["kc"] == 1.10  # default mid Kc


def test_savings_vs_naive_is_fraction():
    a = get_advisor()
    out = a.schedule("wheat", 17.4, 78.5, _weather=_stub(et0_val=6.0, rain_val=2.0))
    assert 0 <= out["water_saved_vs_naive_pct"] <= 100


def test_days_since_watering_uses_past_weather():
    a = get_advisor()

    def weather(lat, lon, days, past_days=0):
        n = days + past_days
        return [f"d{i}" for i in range(n)], [5.0] * n, [0.0] * n

    wet = a.schedule("wheat", 17.4, 78.5, days=3, _weather=weather)
    dry = a.schedule("wheat", 17.4, 78.5, days=3, days_since_watering=20, _weather=weather)
    assert wet["start_depletion_mm"] == 0 and not wet["daily_plan"][0]["irrigate"]
    assert dry["daily_plan"][0]["irrigate"]
    assert dry["start_depletion_mm"] <= dry["parameters"]["taw_mm"]
    assert [e["date"] for e in dry["daily_plan"]] == ["d20", "d21", "d22"]


@pytest.mark.network
def test_live_open_meteo_smoke():
    try:
        out = get_advisor().schedule("rice", 17.38, 78.48, days=3)
    except Exception:
        pytest.skip("network unavailable")
    assert len(out["daily_plan"]) == 3
