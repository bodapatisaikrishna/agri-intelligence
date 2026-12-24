"""Fertilizer optimization — a transparent, agronomy-rule-based recommender.

Given a crop, field size and a soil test (already-available N / P2O5 / K2O in
kg/ha), it computes the nutrient deficit against the crop's recommended
requirement and converts that into concrete fertilizer product dosages (Urea,
DAP, MOP), application timing splits, an organic alternative and a cost estimate.

This is a deterministic rules engine grounded in the reference table in
nutrients.json — not a black-box model — so every number is traceable.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Dict, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_PATH = os.path.join(ROOT, "fertilizer", "nutrients.json")

# Soil Health Card ratings scale the general dose. Published practice varies from
# 25% to 50% either way; the smaller step is used here.
RATING_FACTOR = {"low": 1.25, "medium": 1.0, "high": 0.75}


class FertilizerAdvisor:
    def __init__(self) -> None:
        with open(KB_PATH) as fh:
            self.kb: Dict = json.load(fh)
        self.meta = self.kb["_meta"]
        self.products = self.meta["products"]

    @property
    def crops(self):
        return [k for k in self.kb if not k.startswith("_")]

    def recommend(self, crop: str, area_ha: float,
                  soil_n: float = 0.0, soil_p2o5: float = 0.0,
                  soil_k2o: float = 0.0,
                  soil_rating: Optional[Dict[str, str]] = None) -> dict:
        """Return fertilizer plan.

        soil_rating is the low/medium/high rating per nutrient printed on an Indian
        Soil Health Card; missing nutrients count as medium. soil_* are kg/ha the
        crop can actually take up, NOT the card's "available" kg/ha, which is far
        larger and would wrongly cancel the whole dose.
        """
        req = self.kb.get(crop.lower(), self.meta["default"])
        if soil_rating is not None:
            req = {**req, **{k: req[k] * RATING_FACTOR[soil_rating.get(k, "medium")]
                             for k in ("N", "P2O5", "K2O")}}
        # Net nutrient deficit to be supplied by fertilizer (never negative).
        deficit = {
            "N": max(0.0, req["N"] - soil_n),
            "P2O5": max(0.0, req["P2O5"] - soil_p2o5),
            "K2O": max(0.0, req["K2O"] - soil_k2o),
        }

        # Convert to products. Apply P via DAP first (it also carries N), then
        # top up remaining N with Urea, and K with MOP.
        dap = self.products["DAP"]
        urea = self.products["Urea"]
        mop = self.products["MOP"]

        dap_kg_ha = deficit["P2O5"] / dap["fraction"] if deficit["P2O5"] > 0 else 0.0
        n_from_dap = dap_kg_ha * dap["n_fraction"]
        remaining_n = max(0.0, deficit["N"] - n_from_dap)
        urea_kg_ha = remaining_n / urea["fraction"] if remaining_n > 0 else 0.0
        mop_kg_ha = deficit["K2O"] / mop["fraction"] if deficit["K2O"] > 0 else 0.0

        def line(name, kg_ha, cost_per_kg):
            total_kg = kg_ha * area_ha
            return {
                "product": name,
                "dose_kg_per_ha": round(kg_ha, 1),
                "total_kg": round(total_kg, 1),
                "est_cost": round(total_kg * cost_per_kg, 0),
            }

        plan = [
            line("DAP", dap_kg_ha, dap["cost_per_kg"]),
            line("Urea", urea_kg_ha, urea["cost_per_kg"]),
            line("MOP", mop_kg_ha, mop["cost_per_kg"]),
        ]
        plan = [p for p in plan if p["dose_kg_per_ha"] > 0]
        total_cost = round(sum(p["est_cost"] for p in plan), 0)

        return {
            "crop": crop,
            "area_ha": area_ha,
            "recommended_requirement_kg_ha": {k: req[k] for k in ("N", "P2O5", "K2O")},
            "soil_test_kg_ha": {"N": soil_n, "P2O5": soil_p2o5, "K2O": soil_k2o},
            "nutrient_deficit_kg_ha": {k: round(v, 1) for k, v in deficit.items()},
            "fertilizer_plan": plan,
            "total_est_cost": total_cost,
            "currency": "INR",
            "application_timing": req.get("splits", ["Apply as per local extension advice"]),
            "organic_alternative": self.meta["organic"],
            "disclaimer": self.meta["note"],
        }


@lru_cache(maxsize=1)
def get_advisor() -> FertilizerAdvisor:
    return FertilizerAdvisor()
