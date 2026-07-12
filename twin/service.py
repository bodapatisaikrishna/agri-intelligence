"""Digital twin service: run a scenario over a real season, or compare scenarios."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from twin.model import available_crops, simulate
from twin.weather import fetch_season


def _season_window(sowing_date: str, season_days: int):
    """Validate inputs and return (start, end) ISO dates for a PAST season."""
    try:
        start = date.fromisoformat(sowing_date)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid sowing_date '{sowing_date}'; use ISO format YYYY-MM-DD.")
    if not (20 <= season_days <= 365):
        raise ValueError("season_days must be between 20 and 365.")
    end = start + timedelta(days=season_days)
    # The archive lags ~5 days, so the whole season must be safely in the past.
    if end >= date.today() - timedelta(days=6):
        raise ValueError(
            "The digital twin replays a completed past season. Choose a "
            "sowing_date such that sowing_date + season_days ended at least a "
            "week ago.")
    return start.isoformat(), end.isoformat()


def run_scenario(
    crop: str, lat: float, lon: float, sowing_date: str,
    season_days: int = 130, soil_type: str = "loamy",
    soil_n_kg_ha: float = 40.0, fertilizer_n_kg_ha: float = 0.0,
    irrigation_strategy: str = "rainfed",
    _weather=fetch_season,
) -> dict:
    """Fetch the real season's weather and simulate one management scenario."""
    start, end = _season_window(sowing_date, season_days)
    wx = _weather(lat, lon, start, end)
    result = simulate(
        crop, wx, soil_type=soil_type, soil_n_kg_ha=soil_n_kg_ha,
        fertilizer_n_kg_ha=fertilizer_n_kg_ha,
        irrigation_strategy=irrigation_strategy)
    result["location"] = {"lat": lat, "lon": lon}
    result["season"] = {"sowing_date": sowing_date, "start": start, "end": end}
    return result


def compare_scenarios(
    crop: str, lat: float, lon: float, sowing_date: str,
    season_days: int = 130, soil_type: str = "loamy",
    soil_n_kg_ha: float = 40.0, scenarios: Optional[list[dict]] = None,
    _weather=fetch_season,
) -> dict:
    """Run several management scenarios on the SAME weather and rank by yield."""
    start, end = _season_window(sowing_date, season_days)
    wx = _weather(lat, lon, start, end)  # fetch once, reuse for all scenarios
    scenarios = scenarios or [
        {"label": "Rainfed, no N", "irrigation_strategy": "rainfed", "fertilizer_n_kg_ha": 0},
        {"label": "Rainfed + 100N", "irrigation_strategy": "rainfed", "fertilizer_n_kg_ha": 100},
        {"label": "Deficit irrig + 100N", "irrigation_strategy": "deficit", "fertilizer_n_kg_ha": 100},
        {"label": "Full irrig + 120N", "irrigation_strategy": "full", "fertilizer_n_kg_ha": 120},
    ]
    results = []
    for sc in scenarios:
        r = simulate(crop, wx, soil_type=soil_type, soil_n_kg_ha=soil_n_kg_ha,
                     fertilizer_n_kg_ha=sc.get("fertilizer_n_kg_ha", 0),
                     irrigation_strategy=sc.get("irrigation_strategy", "rainfed"))
        results.append({
            "label": sc["label"],
            "predicted_yield_t_ha": r["predicted_yield_t_ha"],
            "total_irrigation_mm": r["total_irrigation_mm"],
            "water_stress_days": r["water_stress_days"],
            "fertilizer_n_kg_ha": r["fertilizer_n_kg_ha"],
        })
    results.sort(key=lambda d: d["predicted_yield_t_ha"], reverse=True)
    return {
        "crop": crop, "location": {"lat": lat, "lon": lon},
        "season": {"sowing_date": sowing_date, "start": start, "end": end},
        "scenarios": results,
        "best": results[0]["label"],
        "note": "All scenarios run on identical real weather; differences are due "
        "to management only. Simplified decision-support twin.",
    }
