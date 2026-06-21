"""Role dashboards (Module 20).

Two honest aggregations over what the platform actually has — no fabricated farm
database:

- farm_overview(): server-side orchestration of the real modules (weather,
  irrigation, market, schemes, sustainability) into one consolidated snapshot
  with headline KPIs + alerts for a single farm. This is the Farmer/Agronomist
  view.

- region_stats(): aggregate analytics computed from the real datasets — average
  yields per crop (FAO yield_df) and current price + 6-month outlook per
  commodity (World Bank prices via the market model). This is the
  Government/Research view.
"""
from __future__ import annotations

import os
from functools import lru_cache

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YIELD_CSV = os.path.join(ROOT, "yield_pred", "data", "yield_df.csv")

# Map our crop names to market commodity series where one exists.
CROP_TO_COMMODITY = {
    "rice": "Rice", "wheat": "Wheat", "maize": "Maize", "cotton": "Cotton",
    "coffee": "Coffee", "banana": "Banana", "orange": "Orange",
    "soybeans": "Soybeans", "sorghum": "Sorghum",
}


def farm_overview(lat: float, lon: float, crop: str, area_ha: float = 1.0,
                  soil_type: str = "loamy", landholding_ha: float | None = None,
                  stage: str = "mid") -> dict:
    """Consolidated single-farm snapshot across the real modules."""
    landholding_ha = landholding_ha if landholding_ha is not None else area_ha
    sections, kpis, alerts = {}, {}, []

    # --- Weather + risk ---
    try:
        from weather.service import summarize
        wx = summarize(lat, lon, days=7)
        sections["weather"] = {"overall_risk": wx["overall_risk"],
                               "alerts": wx["alerts"][:3]}
        kpis["weather_risk"] = wx["overall_risk"]
        for a in wx["alerts"]:
            if a["level"] in ("high", "severe"):
                alerts.append(f"Weather: {a['type'].replace('_',' ')} ({a['level']})")
    except Exception as exc:
        sections["weather"] = {"error": str(exc)}

    # --- Irrigation need ---
    try:
        from irrigation.service import get_advisor as irr_advisor
        irr = irr_advisor().schedule(crop, lat, lon, area_ha=area_ha,
                                     stage=stage, soil_type=soil_type, days=7)
        sections["irrigation"] = {
            "events_next_7d": irr["irrigation_events"],
            "total_mm": irr["total_irrigation_mm"],
            "total_liters": irr["total_irrigation_liters"],
            "water_saved_vs_naive_pct": irr["water_saved_vs_naive_pct"],
        }
        kpis["irrigation_mm_7d"] = irr["total_irrigation_mm"]
    except Exception as exc:
        sections["irrigation"] = {"error": str(exc)}

    # --- Market: price + sell/store for this crop's commodity ---
    commodity = CROP_TO_COMMODITY.get(crop.lower())
    if commodity:
        try:
            from market.pipeline import get_forecaster
            mk = get_forecaster().forecast(commodity, months=6)
            sections["market"] = {
                "commodity": commodity, "current_price": mk["current_price"],
                "best_selling_month": mk["best_selling_month"],
                "expected_change_pct": mk["expected_change_pct_over_horizon"],
                "decision": mk["decision"]["action"],
            }
            kpis["price_decision"] = mk["decision"]["action"]
        except Exception as exc:
            sections["market"] = {"error": str(exc)}
    else:
        sections["market"] = {"note": f"No market series for '{crop}'."}

    # --- Eligible schemes ---
    try:
        from schemes.service import get_advisor as scheme_advisor
        sc = scheme_advisor().eligible(landholding_ha=landholding_ha, crop=crop)
        sections["schemes"] = {"eligible_count": sc["eligible_count"],
                               "top": [s["name"] for s in sc["eligible_schemes"][:3]]}
        kpis["eligible_schemes"] = sc["eligible_count"]
    except Exception as exc:
        sections["schemes"] = {"error": str(exc)}

    return {
        "farm": {"lat": lat, "lon": lon, "crop": crop, "area_ha": area_ha,
                 "soil_type": soil_type, "landholding_ha": landholding_ha},
        "kpis": kpis,
        "priority_alerts": alerts or ["No high-severity alerts."],
        "sections": sections,
    }


@lru_cache(maxsize=1)
def _yield_df() -> pd.DataFrame:
    return pd.read_csv(YIELD_CSV)


def region_stats() -> dict:
    """Aggregate analytics from the real yield + price datasets."""
    df = _yield_df()
    latest = df[df["Year"] == df["Year"].max()]
    by_crop = (latest.groupby("Item")["hg/ha_yield"].mean() / 10000).round(2)
    yield_table = [{"crop": k, "avg_yield_t_ha": float(v)}
                   for k, v in by_crop.sort_values(ascending=False).items()]

    prices = []
    try:
        from market.pipeline import get_forecaster
        fc = get_forecaster()
        for c in fc.commodities:
            f = fc.forecast(c, months=6)
            prices.append({"commodity": c, "current_price": f["current_price"],
                           "outlook_6m_pct": f["expected_change_pct_over_horizon"],
                           "signal": f["decision"]["action"]})
    except Exception as exc:
        prices = [{"error": str(exc)}]

    return {
        "yield_year": int(df["Year"].max()),
        "avg_yield_by_crop_t_ha": yield_table,
        "n_countries": int(df["Area"].nunique()),
        "price_outlook": prices,
        "note": "Yields: FAO yield_df (country-year averages). Prices: World Bank "
        "reference series via the market model. Aggregates of real data, not live farm feeds.",
    }
