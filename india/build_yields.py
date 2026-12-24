"""Rebuild india/data/yields.json from data.gov.in (needs a free key).

    python -m india.build_yields            # fetch from data.gov.in
    python -m india.build_yields raw.json   # reuse records saved earlier

Source: "District-wise, season-wise crop production statistics from 1997",
Ministry of Agriculture & Farmers Welfare. Yield is production / area over the
last five years on record, converted to what a farmer sells (see TO_FARM_TONNES).
"""
from __future__ import annotations

import json
import os
import statistics
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from india import datagov, mandi
from india.reference import DATA, places

RESOURCE = "35be999b-0208-4354-b557-f6ca9a5355de"
PAGE = 10000
YEARS, MIN_YEARS, OLDEST = 5, 3, 2005
MIN_AREA_HA = 100
# A yearly yield this far from the national median is a typing error, not a harvest.
PLAUSIBLE = (0.1, 5)
# The same goes for a year this many times above or below the district's own median.
SWING = 4

CROPS = {
    "Rice": "paddy", "Wheat": "wheat", "Maize": "maize", "Jowar": "jowar", "Bajra": "bajra",
    "Ragi": "ragi", "Barley": "barley", "Gram": "gram", "Arhar/Tur": "tur",
    "Moong(Green Gram)": "moong", "Urad": "urad", "Masoor": "lentil",
    "Groundnut": "groundnut", "Soyabean": "soybean", "Rapeseed &Mustard": "mustard",
    "Sunflower": "sunflower", "Sesamum": "sesame", "Safflower": "safflower",
    "Cotton(lint)": "cotton", "Jute": "jute", "Onion": "onion", "Potato": "potato",
    "Tomato": "tomato", "Turmeric": "turmeric", "Banana": "banana",
}
# Autumn and winter rice (eastern India) are both sown in the kharif months.
SEASONS = {"Kharif": "kharif", "Autumn": "kharif", "Winter": "kharif", "Rabi": "rabi",
           "Summer": "zaid", "Whole Year": "all_year"}
# Rice is recorded as milled rice (2/3 of paddy); cotton as 170 kg bales of lint
# (about 34% of raw cotton); jute as 180 kg bales. Everything else is in tonnes.
TO_FARM_TONNES = {"paddy": 1.5, "cotton": 0.170 / 0.34, "jute": 0.180}


def fetch() -> list[dict]:
    def get(offset):
        for attempt in range(5):
            try:
                return datagov.page(RESOURCE, PAGE, offset, timeout=90)["records"]
            except datagov.DataGovUnavailable:
                if attempt == 4:
                    raise
    total = datagov.page(RESOURCE, 1, timeout=90)["total"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = [r for part in pool.map(get, range(0, total, PAGE)) for r in part]
    if len(rows) != total:
        raise SystemExit(f"Expected {total} records, got {len(rows)}.")
    return rows


def build(rows: list[dict]) -> dict:
    names = {mandi._key(s): (s, {mandi._key(d["name"]): d["name"] for d in ds})
             for s, ds in places().items()}
    # (state, district, crop, season) -> year -> [area, production]
    totals: dict = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    for r in rows:
        crop, season = CROPS.get(r["crop"].strip()), SEASONS.get(r["season"].strip())
        state = names.get(mandi._key(r["state_name"]))
        area, made = mandi._number(r["area_"]), mandi._number(r["production_"])
        if not (crop and season and state and area and made):
            continue
        district = state[1].get(mandi._district(r["state_name"], r["district_name"]))
        # Unmatched districts still count towards their state's average.
        key = (state[0], district or "?" + r["district_name"], crop, season)
        cell = totals[key][int(r["crop_year"])]
        cell[0] += area
        cell[1] += made * TO_FARM_TONNES.get(crop, 1)

    by_crop = defaultdict(list)
    for (_, _, crop, _), years in totals.items():
        by_crop[crop] += [made / area for area, made in years.values()]
    usual = {crop: statistics.median(v) for crop, v in by_crop.items()}

    state_totals: dict = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    kept = {}
    for (state, district, crop, season), years in totals.items():
        good = {y: c for y, c in years.items()
                if PLAUSIBLE[0] <= c[1] / c[0] / usual[crop] <= PLAUSIBLE[1]}
        if good:
            own = statistics.median(made / area for area, made in good.values())
            good = {y: c for y, c in good.items() if 1 / SWING <= c[1] / c[0] / own <= SWING}
        kept[state, district, crop, season] = good
        for y, (area, made) in good.items():
            state_totals[state, crop, season][y][0] += area
            state_totals[state, crop, season][y][1] += made

    def summary(years):
        recent = sorted(y for y in years if y >= OLDEST)[-YEARS:]
        cells = [years[y] for y in recent]
        if len(recent) < MIN_YEARS or sum(c[0] for c in cells) / len(cells) < MIN_AREA_HA:
            return None
        each = [made / area for area, made in cells]
        average = sum(c[1] for c in cells) / sum(c[0] for c in cells)
        return [round(average, 2), round(min(each), 2), round(max(each), 2), recent[0], recent[-1]]

    out: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    for (state, crop, season), years in state_totals.items():
        if s := summary(years):
            out[state][""][crop][season] = s
    for (state, district, crop, season), years in kept.items():
        if not district.startswith("?") and (s := summary(years)):
            out[state][district][crop][season] = s
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as fh:
            records = json.load(fh)
    else:
        records = fetch()
    result = build(records)
    with open(os.path.join(DATA, "yields.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
        fh.write("\n")
    print(f"{len(records)} records -> {len(result)} states, "
          f"{sum(len(d) - 1 for d in result.values())} districts")
