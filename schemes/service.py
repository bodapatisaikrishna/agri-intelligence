"""Government scheme eligibility engine — transparent rules over a curated KB.

Given a farmer's profile (landholding, category, crop, intentions, tax status),
it returns the central schemes they likely qualify for, each with the benefit, a
plain-language eligibility reason, how to apply and the official link. Every
match is rule-traceable; nothing is inferred by a black box.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_PATH = os.path.join(ROOT, "schemes", "schemes.json")


def categorize(landholding_ha: float) -> str:
    if landholding_ha <= 1:
        return "marginal"
    if landholding_ha <= 2:
        return "small"
    if landholding_ha <= 4:
        return "semi_medium"
    if landholding_ha <= 10:
        return "medium"
    return "large"


class SchemeAdvisor:
    def __init__(self) -> None:
        with open(KB_PATH) as fh:
            self.kb = json.load(fh)
        self.schemes = self.kb["schemes"]

    def eligible(
        self,
        landholding_ha: float,
        crop: Optional[str] = None,
        is_income_tax_payer: bool = False,
        has_kcc: bool = False,
        wants_insurance: bool = False,
        wants_irrigation: bool = False,
        wants_organic: bool = False,
        state: Optional[str] = None,
    ) -> dict:
        category = categorize(landholding_ha)
        has_land = landholding_ha > 0
        matched, not_matched = [], []

        for s in self.schemes:
            e = s["eligibility"]
            reasons, ok = [], True

            if e.get("landholding_required") and not has_land:
                ok = False
            elif e.get("landholding_required"):
                reasons.append("owns/cultivates land")

            if e.get("excludes_income_tax_payers") and is_income_tax_payer:
                ok = False

            if "state" in e:
                if state == e["state"]:
                    reasons.append(f"farming in {state}")
                else:
                    ok = False

            if e.get("needs_crop"):
                if not crop:
                    ok = False
                else:
                    reasons.append(f"growing {crop}")

            if e.get("wants_insurance") and not wants_insurance:
                ok = False
            elif e.get("wants_insurance"):
                reasons.append("seeking crop insurance")

            if e.get("wants_irrigation") and not wants_irrigation:
                ok = False
            elif e.get("wants_irrigation"):
                reasons.append("planning irrigation investment")

            if e.get("wants_organic") and not wants_organic:
                ok = False
            elif e.get("wants_organic"):
                reasons.append("interested in organic farming")

            if "category_in" in e:
                if category in e["category_in"]:
                    reasons.append(f"{category} farmer")
                else:
                    ok = False

            if e.get("useful_if_no_kcc") and has_kcc:
                ok = False  # already has a KCC; still listed as not-matched
            elif e.get("useful_if_no_kcc"):
                reasons.append("does not yet have a KCC")

            entry = {
                "id": s["id"], "name": s["name"], "benefit": s["benefit"],
                "type": s["type"], "how_to_apply": s["how_to_apply"], "url": s["url"],
            }
            if ok:
                entry["why_eligible"] = "; ".join(reasons) or "general eligibility"
                matched.append(entry)
            else:
                not_matched.append({"id": s["id"], "name": s["name"]})

        return {
            "profile": {
                "landholding_ha": landholding_ha, "category": category,
                "crop": crop, "state": state,
            },
            "eligible_schemes": matched,
            "eligible_count": len(matched),
            "not_currently_matched": not_matched,
            "disclaimer": self.kb["_meta"]["note"],
        }


@lru_cache(maxsize=1)
def get_advisor() -> SchemeAdvisor:
    return SchemeAdvisor()
