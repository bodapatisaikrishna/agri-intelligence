#!/usr/bin/env python3
"""End-to-end smoke test for the Agri-Intelligence API.

Hits every module endpoint with a representative payload and asserts the
response status, then prints a pass/fail table and exits non-zero on any
failure. This is the artifact that *proves* the whole platform runs.

Usage:
    python scripts/smoke_test.py [--base-url URL] [--skip-external] [--skip-llm]

Tiers:
    local         pure local compute — always asserted (expect 200)
    model+upload  image-upload endpoint — expect 200 (needs vision model)
    external      hits Open-Meteo — expect 200; skip with --skip-external
    llm           hits the external LLM — accept 200 OR 503; skip with --skip-llm
"""
from __future__ import annotations

import argparse
import io
import sys
import time

import requests

# --- representative payloads, drawn from the endpoints' Pydantic examples ---
SOIL = {"N": 90, "P": 42, "K": 43, "temperature": 20.9, "humidity": 82,
        "ph": 6.5, "rainfall": 202.9}
YIELD_Q = {"Area": "India", "Item": "Wheat", "Year": 2013,
           "average_rain_fall_mm_per_year": 1100, "pesticides_tonnes": 75000,
           "avg_temp": 25}
TWIN = {"crop": "maize", "lat": 17.38, "lon": 78.48, "sowing_date": "2023-06-15"}

# (method, path, tier, json_body, params)  — expected 200 unless noted in tier
CHECKS = [
    ("GET",  "/health",              "local", None, None),
    ("GET",  "/features",            "local", None, None),
    ("POST", "/predict",             "local", SOIL, {"top_k": 3}),
    ("GET",  "/yield-options",       "local", None, None),
    ("POST", "/predict-yield",       "local", YIELD_Q, None),
    ("POST", "/recommend-fertilizer","local",
        {"crop": "rice", "area_ha": 2, "soil_n": 30, "soil_p2o5": 15, "soil_k2o": 20}, None),
    ("GET",  "/fertilizer-crops",    "local", None, None),
    ("POST", "/analyze-profit",      "local",
        {"area_ha": 2, "price_per_ton": 22000, "expected_yield_t_ha": 3.16}, None),
    ("GET",  "/market-commodities",  "local", None, None),
    ("GET",  "/forecast-price",      "local", None, {"commodity": "Wheat", "months": 6}),
    ("POST", "/eligible-schemes",    "local",
        {"landholding_ha": 0.8, "crop": "rice", "wants_insurance": True}, None),
    ("POST", "/sustainability",      "local",
        {"area_ha": 2, "yield_t_ha": 4, "nitrogen_kg": 200, "irrigation_m3": 9000,
         "practices": ["reduced_tillage"]}, None),
    ("GET",  "/twin/crops",          "local", None, None),
    ("GET",  "/dashboard/region-stats", "local", None, None),

    ("GET",  "/india/reference",     "local", None, None),
    ("GET",  "/india/msp",           "local", None, {"crop": "wheat"}),
    ("GET",  "/india/yield",         "local", None,
        {"crop": "paddy", "state": "Telangana", "district": "Warangal"}),
    ("GET",  "/india/climate",       "external", None, {"lat": 17.97, "lon": 79.59}),

    ("POST", "/predict-disease",     "model+upload", None, {"top_k": 3}),

    ("GET",  "/weather",             "external", None, {"lat": 17.38, "lon": 78.48, "days": 5}),
    ("GET",  "/irrigation-schedule", "external", None,
        {"crop": "rice", "lat": 17.38, "lon": 78.48, "days": 7}),
    ("POST", "/dashboard/farm",      "external",
        {"lat": 17.38, "lon": 78.48, "crop": "rice", "area_ha": 2}, None),
    ("GET",  "/india/mandi-prices",  "external", None, {"crop": "wheat", "state": "Punjab"}),
    ("POST", "/twin/simulate",       "external", TWIN, None),
    ("POST", "/twin/compare",        "external", TWIN, None),

    ("POST", "/assistant",           "llm", {"message": "How do I treat leaf blight?"}, None),
]


def _png_bytes() -> bytes:
    """A small in-memory RGB PNG for the disease-upload endpoint."""
    from PIL import Image
    import numpy as np
    arr = (np.random.rand(224, 224, 3) * 255).astype("uint8")
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


def run(base_url: str, skip_external: bool, skip_llm: bool) -> int:
    results, failures = [], 0
    for method, path, tier, body, params in CHECKS:
        if tier == "external" and skip_external:
            results.append((path, tier, "SKIP", "—")); continue
        if tier == "llm" and skip_llm:
            results.append((path, tier, "SKIP", "—")); continue

        url = base_url.rstrip("/") + path
        try:
            if path == "/predict-disease":
                r = requests.post(url, params=params,
                                  files={"file": ("leaf.png", _png_bytes(), "image/png")},
                                  timeout=120)
            elif method == "GET":
                r = requests.get(url, params=params, timeout=120)
            else:
                r = requests.post(url, json=body, params=params, timeout=120)
            code = r.status_code
            ok = code == 200 or (tier == "llm" and code == 503)
            results.append((path, tier, "PASS" if ok else "FAIL", str(code)))
            if not ok:
                failures += 1
        except Exception as exc:
            results.append((path, tier, "FAIL", type(exc).__name__))
            failures += 1

    width = max(len(p) for p, *_ in results)
    print(f"\n{'ENDPOINT':<{width}}  {'TIER':<13} {'RESULT':<6} STATUS")
    print("-" * (width + 30))
    for path, tier, res, detail in results:
        mark = {"PASS": "✓", "FAIL": "✗", "SKIP": "·"}[res]
        print(f"{path:<{width}}  {tier:<13} {mark} {res:<4} {detail}")
    total = len(results)
    skipped = sum(1 for _, _, r, _ in results if r == "SKIP")
    print(f"\n{total - failures - skipped}/{total - skipped} passed, "
          f"{skipped} skipped, {failures} failed")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Agri-Intelligence API smoke test")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--skip-external", action="store_true",
                    help="skip endpoints that call Open-Meteo")
    ap.add_argument("--skip-llm", action="store_true",
                    help="skip the LLM-backed /assistant endpoint")
    ap.add_argument("--wait", type=int, default=0,
                    help="seconds to poll /health before starting")
    args = ap.parse_args()

    if args.wait:
        deadline = time.time() + args.wait
        while time.time() < deadline:
            try:
                if requests.get(args.base_url.rstrip("/") + "/health", timeout=5).ok:
                    break
            except Exception:
                pass
            time.sleep(2)

    return run(args.base_url, args.skip_external, args.skip_llm)


if __name__ == "__main__":
    sys.exit(main())
