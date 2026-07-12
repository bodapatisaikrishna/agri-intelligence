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
    d = resp.json().get("daily") or {}
    cols = ["time", "temperature_2m_max", "temperature_2m_min",
            "precipitation_sum", "et0_fao_evapotranspiration", "shortwave_radiation_sum"]
    if not all(c in d for c in cols) or not d["time"]:
        raise ValueError(
            "No historical weather returned for this location/date window. "
            "Use a past season (the archive lags a few days).")
    keys = ["dates", "tmax", "tmin", "rain", "et0", "radiation"]
    out: dict = {k: [] for k in keys}
    # Keep only days where every variable is present (recent days can be null).
    for row in zip(*(d[c] for c in cols)):
        if any(v is None for v in row):
            continue
        for k, v in zip(keys, row):
            out[k].append(v)
    if not out["dates"]:
        raise ValueError("Historical weather for this window is incomplete (all days null).")
    return out
