"""Download a balanced subset of the PlantVillage dataset.

Source: github.com/spMohanty/PlantVillage-Dataset (raw/color).
Strategy: one GitHub API call per class to list files (well under the
unauthenticated 60/hr limit), then download raw images directly from
raw.githubusercontent.com (which is not API-rate-limited).
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "vision", "data")
API = "https://api.github.com/repos/spMohanty/PlantVillage-Dataset/contents/raw/color/{}"

PER_CLASS = 120

CLASSES = [
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___healthy",
    "Grape___Black_rot",
    "Grape___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___healthy",
]


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "crop-rec-builder"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main() -> None:
    total = 0
    for cls in CLASSES:
        listing = json.loads(_get(API.format(urllib.parse.quote(cls))))
        urls = [
            f["download_url"]
            for f in listing
            if f["type"] == "file" and f["name"].lower().endswith((".jpg", ".jpeg", ".png"))
        ][:PER_CLASS]

        dest = os.path.join(OUT, cls)
        os.makedirs(dest, exist_ok=True)
        got = 0
        for u in urls:
            fname = os.path.join(dest, os.path.basename(u))
            if os.path.exists(fname):
                got += 1
                continue
            try:
                data = _get(u)
                with open(fname, "wb") as fh:
                    fh.write(data)
                got += 1
            except Exception as e:  # skip transient failures, keep going
                print(f"  skip {os.path.basename(u)}: {e}")
        total += got
        print(f"{cls:45s} {got} images")
        time.sleep(0.3)  # be polite to the API
    print(f"\nDone. {total} images across {len(CLASSES)} classes -> {OUT}")


if __name__ == "__main__":
    main()
