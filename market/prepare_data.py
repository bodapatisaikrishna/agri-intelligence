"""Parse the World Bank Pink Sheet (monthly) into a tidy price table.

Input:  market/data/cmo_monthly.xlsx  (World Bank CMO Historical Data, Monthly)
Output: market/data/prices.csv        (columns: date, commodity, price)

A curated subset of agricultural commodities is kept and given clean names that
map to the platform's crops where possible.
"""
from __future__ import annotations

import os
import re

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(ROOT, "market", "data", "cmo_monthly.xlsx")
OUT = os.path.join(ROOT, "market", "data", "prices.csv")

# Map raw Pink Sheet column header -> clean commodity name we expose.
KEEP = {
    "Rice, Thai 5% ": "Rice",
    "Wheat, US HRW": "Wheat",
    "Maize": "Maize",
    "Sorghum": "Sorghum",
    "Soybeans": "Soybeans",
    "Cotton, A Index": "Cotton",
    "Sugar, world": "Sugar",
    "Coffee, Arabica": "Coffee",
    "Cocoa": "Cocoa",
    "Banana, US": "Banana",
    "Orange": "Orange",
    "Groundnuts": "Groundnuts",
    "Palm oil": "Palm oil",
    "Coconut oil": "Coconut oil",
    "Tea, avg 3 auctions": "Tea",
}


def main() -> None:
    raw = pd.read_excel(XLSX, sheet_name="Monthly Prices", header=None)
    names = raw.iloc[4].tolist()
    name_to_col = {n: i for i, n in enumerate(names) if isinstance(n, str)}

    body = raw.iloc[6:].copy()
    dates = body[0].map(
        lambda s: (lambda m: f"{m.group(1)}-{m.group(2)}-01" if m else None)(
            re.match(r"(\d{4})M(\d{2})", str(s)))
    )

    rows = []
    for raw_name, clean in KEEP.items():
        col = name_to_col.get(raw_name)
        if col is None:
            print(f"WARN: column not found: {raw_name!r}")
            continue
        series = pd.to_numeric(body[col], errors="coerce")
        for d, v in zip(dates, series):
            if d is not None and pd.notna(v):
                rows.append((d, clean, float(v)))

    out = pd.DataFrame(rows, columns=["date", "commodity", "price"])
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values(["commodity", "date"]).reset_index(drop=True)
    out.to_csv(OUT, index=False)
    print(f"Wrote {len(out)} rows, {out['commodity'].nunique()} commodities -> {OUT}")
    print(out.groupby("commodity")["price"].agg(["count", "min", "max"]).round(2).to_string())


if __name__ == "__main__":
    main()
