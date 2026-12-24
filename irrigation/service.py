"""Smart irrigation optimization (Module 5) — FAO-56 soil-water-balance engine.

Daily crop water demand is ETc = Kc(stage) x ET0, where ET0 (reference
evapotranspiration) and rainfall are pulled live from Open-Meteo. A running soil
water-balance tracks depletion against the readily available water (RAW) buffer;
irrigation is scheduled only when depletion reaches RAW, and the recommended
depth refills the root zone. Water saved vs a naive fixed-interval schedule is
reported.

Transparent and rule-traceable — the agronomic constants live in water.json.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Optional

import httpx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_PATH = os.path.join(ROOT, "irrigation", "water.json")
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"


def fetch_et0_rain(lat: float, lon: float, days: int = 7, past_days: int = 0,
                   timeout: float = 20.0):
    """Return (dates, et0_mm[], rain_mm[]) from Open-Meteo, oldest day first."""
    resp = httpx.get(OPEN_METEO, params={
        "latitude": lat, "longitude": lon,
        "daily": "et0_fao_evapotranspiration,precipitation_sum",
        "forecast_days": days, "past_days": past_days, "timezone": "auto"}, timeout=timeout)
    resp.raise_for_status()
    d = resp.json()["daily"]
    return d["time"], d["et0_fao_evapotranspiration"], d["precipitation_sum"]


class IrrigationAdvisor:
    def __init__(self) -> None:
        with open(KB_PATH) as fh:
            self.kb = json.load(fh)
        self.meta = self.kb["_meta"]

    def schedule(
        self,
        crop: str,
        lat: float,
        lon: float,
        area_ha: float = 1.0,
        stage: str = "mid",
        soil_type: str = "loamy",
        days: int = 7,
        initial_depletion_mm: float = 0.0,
        days_since_watering: int = 0,
        _weather=fetch_et0_rain,
    ) -> dict:
        prof = self.kb["crops"].get(crop.lower(), self.kb["crops"]["default"])
        kc = prof["kc"].get(stage, prof["kc"]["mid"])
        awc = self.meta["soil_available_water_mm_per_m"].get(soil_type, 140)
        eff_factor = self.meta["effective_rainfall_factor"]

        taw = awc * prof["root_depth_m"]      # total available water (mm)
        raw = prof["mad"] * taw               # readily available water (mm) = trigger

        dates, et0, rain = _weather(lat, lon, days, days_since_watering)

        # Water used since the field was last wet, from the weather on those days.
        depletion = float(initial_depletion_mm)
        for past_et0, past_rain in zip(et0[:days_since_watering], rain[:days_since_watering]):
            depletion = min(taw, max(0.0, depletion + kc * past_et0 - past_rain * eff_factor))
        start_depletion = depletion
        dates, et0, rain = (x[days_since_watering:] for x in (dates, et0, rain))
        plan, total_irrig_mm, total_etc, total_eff_rain = [], 0.0, 0.0, 0.0
        for i, day in enumerate(dates):
            etc = kc * et0[i]
            eff_rain = min(rain[i] * eff_factor, etc + raw)  # cap absurd credit
            depletion = max(0.0, depletion + etc - eff_rain)
            total_etc += etc
            total_eff_rain += eff_rain
            event = {"date": day, "etc_mm": round(etc, 1),
                     "eff_rain_mm": round(eff_rain, 1), "irrigate": False,
                     "irrigation_mm": 0.0, "depletion_mm": round(depletion, 1)}
            if depletion >= raw:
                event["irrigate"] = True
                event["irrigation_mm"] = round(depletion, 1)
                total_irrig_mm += depletion
                depletion = 0.0
            plan.append(event)

        # Naive baseline: irrigate full ETc every day, ignoring rain (common over-watering).
        naive_mm = total_etc
        savings_pct = round((naive_mm - total_irrig_mm) / naive_mm * 100, 1) if naive_mm else 0.0
        liters = round(total_irrig_mm * area_ha * 10000, 0)  # 1 mm over 1 ha = 10,000 L

        return {
            "crop": crop, "stage": stage, "soil_type": soil_type,
            "area_ha": area_ha, "forecast_days": days,
            "uses_general_crop_values": crop.lower() not in self.kb["crops"],
            "parameters": {"kc": kc, "root_depth_m": prof["root_depth_m"],
                           "mad": prof["mad"], "taw_mm": round(taw, 1),
                           "raw_trigger_mm": round(raw, 1)},
            "days_since_watering": days_since_watering,
            "start_depletion_mm": round(start_depletion, 1),
            "daily_plan": plan,
            "irrigation_events": sum(1 for e in plan if e["irrigate"]),
            "total_irrigation_mm": round(total_irrig_mm, 1),
            "total_irrigation_liters": liters,
            "total_crop_demand_mm": round(total_etc, 1),
            "effective_rain_mm": round(total_eff_rain, 1),
            "water_saved_vs_naive_pct": savings_pct,
            "explanation": {
                "method": "FAO-56 soil water balance: ETc = Kc x ET0 (Open-Meteo), "
                "irrigate when depletion >= RAW = MAD x TAW.",
            },
            "disclaimer": self.meta["note"],
        }


@lru_cache(maxsize=1)
def get_advisor() -> IrrigationAdvisor:
    return IrrigationAdvisor()
