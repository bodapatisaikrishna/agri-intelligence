"""Normal weather for a place in each cropping season, from NASA POWER.

These are 25-year averages, not a forecast. No API key is needed.
"""
from __future__ import annotations

from functools import lru_cache

import httpx

URL = "https://power.larc.nasa.gov/api/temporal/climatology/point"
SOURCE = "NASA POWER climatology"
SEASONS = {"kharif": ("JUN", "JUL", "AUG", "SEP", "OCT"),
           "rabi": ("NOV", "DEC", "JAN", "FEB", "MAR"),
           "zaid": ("APR", "MAY")}
_DAYS = {"JAN": 31, "FEB": 28, "MAR": 31, "APR": 30, "MAY": 31, "JUN": 30,
         "JUL": 31, "AUG": 31, "SEP": 30, "OCT": 31, "NOV": 30, "DEC": 31}


class ClimateUnavailable(RuntimeError):
    """NASA POWER could not be reached or has no data for this place."""


@lru_cache(maxsize=1024)
def _seasons(lat: float, lon: float) -> dict:
    try:
        res = httpx.get(URL, timeout=20, params={
            "parameters": "T2M,RH2M,PRECTOTCORR", "community": "AG",
            "latitude": lat, "longitude": lon, "format": "JSON"})
        res.raise_for_status()
        p = res.json()["properties"]["parameter"]
        out = {}
        for season, months in SEASONS.items():
            values = [p[k][m] for k in ("T2M", "RH2M", "PRECTOTCORR") for m in months]
            if min(values) <= -900:  # NASA's fill value is -999
                raise ClimateUnavailable("No climate data for this place.")
            out[season] = {
                "temperature_c": round(sum(p["T2M"][m] for m in months) / len(months), 1),
                "humidity_pct": round(sum(p["RH2M"][m] for m in months) / len(months)),
                # NASA gives mm per day; farmers and the crop data use mm per month.
                "rain_mm_per_month": round(
                    sum(p["PRECTOTCORR"][m] * _DAYS[m] for m in months) / len(months)),
            }
        return out
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise ClimateUnavailable(
            f"NASA POWER is not responding ({type(exc).__name__}). Try again later.") from exc


def normals(lat: float, lon: float) -> dict:
    """Average temperature, humidity and monthly rain per season."""
    # NASA's grid is about 50 km wide, so nearby points can share one lookup.
    return {"seasons": _seasons(round(lat, 1), round(lon, 1)), "source": SOURCE}
