"""Indian reference data: places, crops, seasons and Minimum Support Prices.

Everything here is read from versioned files in india/data (see SOURCES.md), so
it works offline.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Optional

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
IST = timezone(timedelta(hours=5, minutes=30))

# The grade most farmers sell, where the government sets more than one MSP.
DEFAULT_VARIANT = {"paddy": "common", "jowar": "hybrid", "cotton": "medium_staple"}


def today_ist() -> date:
    return datetime.now(IST).date()


@lru_cache(maxsize=1)
def places() -> dict:
    with open(os.path.join(DATA, "districts.json"), encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def crops() -> list[dict]:
    with open(os.path.join(DATA, "crops.json"), encoding="utf-8") as fh:
        return json.load(fh)


def get_crop(name: str) -> dict:
    """Look a crop up by id, display name or the name other modules use."""
    key = (name or "").strip().lower()
    for crop in crops():
        if key in (crop["id"], crop["name"].lower(), crop["module_crop"]):
            return crop
    raise ValueError(f"Unknown crop '{name}'. Known: {[c['id'] for c in crops()]}")


def current_season(day: Optional[date] = None) -> str:
    """Cropping season by sowing-to-harvest month; exact dates vary by state."""
    month = (day or today_ist()).month
    if 6 <= month <= 10:
        return "kharif"
    if month >= 11 or month <= 3:
        return "rabi"
    return "zaid"


@lru_cache(maxsize=1)
def _msp_rows() -> list[dict]:
    with open(os.path.join(DATA, "msp.csv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def msp(crop_name: str, day: Optional[date] = None) -> dict:
    """MSP in force on a day (INR per quintal), plus the next announced one."""
    crop, day = get_crop(crop_name), day or today_ist()
    result = {"crop": crop["id"], "unit": "INR per quintal", "has_msp": bool(crop["msp"]),
              "current": None, "next": None, "other_grades": []}
    if not crop["msp"]:
        return result
    iso = day.isoformat()
    rows = [r for r in _msp_rows() if r["commodity"] == crop["msp"]]
    preferred = DEFAULT_VARIANT.get(crop["msp"])

    def entry(row):
        return {"price": int(row["msp_inr_qtl"]), "grade": row["msp_variant"],
                "marketing_season": row["season"], "from": row["starts_on"],
                "source_url": row["source_url"]}

    in_force = [r for r in rows if r["starts_on"] <= iso < r["ends_before"]]
    for row in in_force:
        if preferred in (None, row["msp_variant"]):
            result["current"] = entry(row)
        else:
            result["other_grades"].append(entry(row))
    upcoming = sorted((r for r in rows if r["starts_on"] > iso and r["published_on"] <= iso
                       and preferred in (None, r["msp_variant"])),
                      key=lambda r: r["starts_on"])
    if upcoming:
        result["next"] = entry(upcoming[0])
    return result
