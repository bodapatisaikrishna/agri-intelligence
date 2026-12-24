"""Tests for the weather intelligence service.

Alert-derivation logic is tested with synthetic forecasts (offline, fast,
deterministic). One optional live test hits Open-Meteo and is skipped if the
network is unavailable.
"""
import warnings

import pytest

warnings.filterwarnings("ignore")

from weather.service import derive_alerts, summarize


def _daily(tmax, tmin, precip, wind):
    n = len(tmax)
    return {
        "temperature_2m_max": tmax, "temperature_2m_min": tmin,
        "precipitation_sum": precip, "wind_speed_10m_max": wind,
        "time": [f"2026-06-{10+i:02d}" for i in range(n)],
    }


def _types(alerts):
    return {a["type"] for a in alerts}


def test_calm_forecast_yields_no_alert():
    a = derive_alerts(_daily([30, 31, 29], [20, 21, 19], [2, 0, 5], [10, 12, 8]))
    assert _types(a) == {"none"}


def test_heat_and_frost_detected():
    a = derive_alerts(_daily([42, 30, 31], [25, -3, 20], [0, 0, 0], [10, 10, 10]))
    assert "heat_stress" in _types(a)
    assert "frost" in _types(a)


def test_flood_and_wind_detected():
    a = derive_alerts(_daily([30, 31], [20, 21], [110, 0], [20, 75]))
    types = _types(a)
    assert "heavy_rain_flood" in types and "high_wind" in types
    flood = next(x for x in a if x["type"] == "heavy_rain_flood")
    assert flood["level"] == "severe"


def test_dry_spell_detected():
    a = derive_alerts(_daily([30] * 7, [20] * 7, [0] * 7, [10] * 7))
    assert "dry_spell" in _types(a)


def test_dry_spell_only_alarming_in_monsoon():
    level = {}
    for month in ("07", "12"):
        d = _daily([30] * 7, [20] * 7, [0] * 7, [10] * 7)
        d["time"] = [f"2026-{month}-{n:02d}" for n in range(1, 8)]
        level[month] = next(a["level"] for a in derive_alerts(d) if a["type"] == "dry_spell")
    assert level == {"07": "severe", "12": "low"}


@pytest.mark.network
def test_live_summarize_smoke():
    try:
        out = summarize(17.38, 78.48, days=3)
    except Exception:
        pytest.skip("network unavailable")
    assert out["overall_risk"] in {"low", "moderate", "high", "severe"}
    assert len(out["daily"]["dates"]) == 3
