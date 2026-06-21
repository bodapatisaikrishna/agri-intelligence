"""Historical daily weather for the digital twin (Open-Meteo archive API)."""
from __future__ import annotations

from typing import List, Tuple

import httpx

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
DAILY = ["temperature_2m_max", "temperature_2m_min",
         "precipitation_sum", "et0_fao_evapotranspiration", "shortwave_radiation_sum"]


def fetch_season(lat: float, lon: float, start_date: str, end_date: str,
                 timeout: float = 30.0) -> dict:
    """Return daily arrays {dates, tmax, tmin, rain, et0, radiation} for the window."""
    params = {"latitude": lat, "longitude": lon, "start_date": start_date,
              "end_date": end_date, "daily": ",".join(DAILY), "timezone": "auto"}
    resp = httpx.get(ARCHIVE, params=params, timeout=timeout)
    resp.raise_for_status()
    d = resp.json()["daily"]
    return {
        "dates": d["time"],
        "tmax": d["temperature_2m_max"],
        "tmin": d["temperature_2m_min"],
        "rain": d["precipitation_sum"],
        "et0": d["et0_fao_evapotranspiration"],
        "radiation": d["shortwave_radiation_sum"],
    }
