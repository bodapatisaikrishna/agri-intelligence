"""Average crop yields by district, from government records (works offline)."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Optional

from india.reference import DATA, current_season, get_crop

SOURCE = "Ministry of Agriculture & Farmers Welfare, via data.gov.in"


@lru_cache(maxsize=1)
def _table() -> dict:
    with open(os.path.join(DATA, "yields.json"), encoding="utf-8") as fh:
        return json.load(fh)


def average(crop_name: str, state: str, district: Optional[str] = None) -> dict:
    """Yield per season (t/ha): the district's own record, else its state's.

    Paddy is unmilled, cotton is raw cotton (kapas) and jute is fibre.
    """
    crop, table = get_crop(crop_name), _table().get(state, {})
    own = table.get(district or "", {}).get(crop["id"], {}) if district else {}
    wide = table.get("", {}).get(crop["id"], {})
    # A district's own seasons decide what is grown there.
    area, rows = ("district", own) if own else ("state", wide)
    now = current_season()
    seasons = [{"season": s, "yield_t_ha": v[0], "lowest_year_t_ha": v[1],
                "highest_year_t_ha": v[2], "from_year": v[3], "to_year": v[4]}
               for s, v in rows.items()]
    seasons.sort(key=lambda r: (r["season"] != now, r["season"]))
    return {"crop": crop["id"], "state": state, "district": district,
            "area": area if seasons else None, "seasons": seasons, "source": SOURCE,
            "note": "Past average, not a forecast. Yields have generally risen since."}
