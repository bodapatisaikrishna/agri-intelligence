"""Hyperlocal weather intelligence via the free Open-Meteo API (no key required).

Fetches a daily forecast for a lat/lon and derives agricultural risk alerts
(heat, frost, heavy rain/flood, dry spell/drought, high wind) with severity
levels and plain-language farming recommendations.

The risk thresholds below are transparent agronomic rules of thumb, documented
inline, not a learned model — so the advice is auditable.
"""
from __future__ import annotations

from typing import Dict, List

import httpx

OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
DAILY_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "precipitation_probability_max",
]


def fetch_forecast(lat: float, lon: float, days: int = 7, timeout: float = 20.0) -> dict:
    """Return the raw Open-Meteo daily forecast for the location."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": ",".join(DAILY_VARS),
        "forecast_days": days,
        "timezone": "auto",
    }
    resp = httpx.get(OPEN_METEO, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _level(value: float, thresholds: List[float]) -> str:
    """Map a value to low/moderate/high/severe by ascending thresholds."""
    names = ["low", "moderate", "high", "severe"]
    level = "low"
    for name, thr in zip(names[1:], thresholds):
        if value >= thr:
            level = name
    return level


def derive_alerts(daily: dict) -> List[dict]:
    """Derive agronomic risk alerts from the daily forecast arrays."""
    tmax = daily["temperature_2m_max"]
    tmin = daily["temperature_2m_min"]
    precip = daily["precipitation_sum"]
    wind = daily["wind_speed_10m_max"]
    days = daily["time"]
    alerts: List[dict] = []

    # Heat stress: any day above 38 C (severe >=44).
    hot = max(tmax)
    if hot >= 38:
        alerts.append({
            "type": "heat_stress", "level": _level(hot, [38, 41, 44]),
            "detail": f"Peak {hot:.0f}°C on {days[tmax.index(hot)]}.",
            "recommendation": "Irrigate early morning/evening; mulch to retain "
            "moisture; avoid midday spraying; provide shade for sensitive crops.",
        })

    # Frost: any min below 2 C (severe <= -2).
    cold = min(tmin)
    if cold <= 2:
        alerts.append({
            "type": "frost", "level": _level(-cold, [-2, 0, 2]),
            "detail": f"Low {cold:.0f}°C on {days[tmin.index(cold)]}.",
            "recommendation": "Irrigate before frost nights; use row covers/smoke; "
            "delay sowing of tender seedlings.",
        })

    # Heavy rain / flood: max single-day precipitation (severe >=100mm).
    wettest = max(precip)
    if wettest >= 35:
        alerts.append({
            "type": "heavy_rain_flood", "level": _level(wettest, [35, 65, 100]),
            "detail": f"{wettest:.0f} mm forecast on {days[precip.index(wettest)]}.",
            "recommendation": "Clear drainage channels; hold off fertilizer/pesticide "
            "application; harvest mature produce early if possible.",
        })

    # Dry spell: consecutive near-zero rainfall days over the window.
    dry_run = max_dry = 0
    for p in precip:
        dry_run = dry_run + 1 if p < 1 else 0
        max_dry = max(max_dry, dry_run)
    if max_dry >= 5:
        # A dry week is only alarming in the monsoon; in rabi and summer it is normal.
        monsoon = 6 <= int(days[0][5:7]) <= 10
        alerts.append({
            "type": "dry_spell",
            "level": _level(max_dry, [5, 7, len(precip)]) if monsoon else "low",
            "detail": f"{max_dry} consecutive near-dry days forecast.",
            "recommendation": "Prioritise irrigation scheduling; apply mulch; "
            "consider drought-tolerant management for the period.",
        })

    # High wind: max gust over window (severe >=70 km/h).
    gust = max(wind)
    if gust >= 40:
        alerts.append({
            "type": "high_wind", "level": _level(gust, [40, 55, 70]),
            "detail": f"Winds up to {gust:.0f} km/h on {days[wind.index(gust)]}.",
            "recommendation": "Stake tall crops; secure structures and covers; "
            "postpone spraying to avoid drift.",
        })

    if not alerts:
        alerts.append({
            "type": "none", "level": "low",
            "detail": "No significant weather risks in the forecast window.",
            "recommendation": "Conditions favourable; proceed with normal operations.",
        })
    return alerts


def summarize(lat: float, lon: float, days: int = 7) -> Dict:
    """Full weather-intelligence payload: forecast summary + risk alerts."""
    data = fetch_forecast(lat, lon, days)
    daily = data["daily"]
    alerts = derive_alerts(daily)
    severity_rank = {"low": 0, "moderate": 1, "high": 2, "severe": 3}
    overall = max(alerts, key=lambda a: severity_rank[a["level"]])["level"]
    return {
        "location": {"latitude": data["latitude"], "longitude": data["longitude"],
                     "elevation_m": data.get("elevation"), "timezone": data.get("timezone")},
        "forecast_days": days,
        "overall_risk": overall,
        "daily": {
            "dates": daily["time"],
            "temp_max_c": daily["temperature_2m_max"],
            "temp_min_c": daily["temperature_2m_min"],
            "precip_mm": daily["precipitation_sum"],
            "wind_max_kmh": daily["wind_speed_10m_max"],
        },
        "alerts": alerts,
        "source": "Open-Meteo (open-meteo.com), free, no API key",
    }
