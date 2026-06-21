"""Carbon footprint & sustainability engine (Module 11).

Computes a farm's seasonal greenhouse-gas footprint from its inputs (fertiliser
N/P/K, diesel, irrigation electricity, pesticides) using published emission
factors, plus a water footprint, a 0-100 sustainability index, and the carbon-
credit potential of regenerative practices the farmer adopts.

Fully itemized and rule-traceable — factors live in factors.json. Reuses the
same input categories produced by the fertilizer and irrigation modules.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_PATH = os.path.join(ROOT, "carbon", "factors.json")


class SustainabilityEngine:
    def __init__(self) -> None:
        with open(KB_PATH) as fh:
            self.kb = json.load(fh)
        self.ef = self.kb["emission_factors"]
        self.credit = self.kb["credit"]

    def assess(
        self,
        area_ha: float,
        yield_t_ha: float,
        nitrogen_kg: float = 0.0,
        phosphate_kg: float = 0.0,
        potash_kg: float = 0.0,
        diesel_litre: float = 0.0,
        electricity_kwh: float = 0.0,
        pesticide_kg: float = 0.0,
        irrigation_m3: float = 0.0,
        practices: Optional[List[str]] = None,
    ) -> dict:
        inputs = {
            "nitrogen_kg": nitrogen_kg, "phosphate_kg": phosphate_kg,
            "potash_kg": potash_kg, "diesel_litre": diesel_litre,
            "electricity_kwh": electricity_kwh, "pesticide_kg": pesticide_kg,
        }
        breakdown, total = [], 0.0
        for key, qty in inputs.items():
            if qty <= 0:
                continue
            f = self.ef[key]["factor"]
            kg = qty * f
            total += kg
            breakdown.append({"source": key, "quantity": qty,
                              "factor_kg_co2e": f, "emissions_kg_co2e": round(kg, 1)})

        production_t = max(yield_t_ha * area_ha, 1e-9)
        intensity = total / production_t            # kg CO2e per tonne produce
        per_ha = total / max(area_ha, 1e-9)
        water_fp = (irrigation_m3 / production_t) if irrigation_m3 > 0 else None

        # Sustainability index (0-100): 0.5 carbon + 0.3 water (each 0-100, lower
        # footprint scores higher) + up to 20 bonus for regenerative practices.
        carbon_score = max(0.0, 100 - intensity / 5.0)      # 0 kg/t -> 100; 500 -> 0
        water_score = 100.0 if water_fp is None else max(0.0, 100 - water_fp / 5.0)
        practices = practices or []
        practice_bonus = min(20.0, 4.0 * len(practices))
        index = round(min(100.0, max(0.0,
                      0.5 * carbon_score + 0.3 * water_score + practice_bonus)), 1)

        # Carbon-credit potential from adopted practices.
        credit_items, credit_tco2e = [], 0.0
        for p in practices:
            spec = self.credit["practices"].get(p)
            if not spec:
                continue
            t = spec["tco2e_per_ha_per_year"] * area_ha
            credit_tco2e += t
            credit_items.append({"practice": p, "tco2e_per_year": round(t, 2),
                                  "description": spec["desc"]})
        credit_value = round(credit_tco2e * self.credit["price_per_tco2e_usd"], 2)

        # Recommendations: not-yet-adopted practices, highest impact first.
        recs = sorted(
            ({"practice": k, "potential_tco2e_per_ha_year": v["tco2e_per_ha_per_year"],
              "description": v["desc"]}
             for k, v in self.credit["practices"].items() if k not in practices),
            key=lambda d: d["potential_tco2e_per_ha_year"], reverse=True)

        rating = ("excellent" if index >= 75 else "good" if index >= 55
                  else "moderate" if index >= 35 else "needs improvement")

        return {
            "area_ha": area_ha, "yield_t_ha": yield_t_ha,
            "total_emissions_kg_co2e": round(total, 1),
            "emissions_per_ha_kg_co2e": round(per_ha, 1),
            "carbon_intensity_kg_co2e_per_tonne": round(intensity, 1),
            "emission_breakdown": sorted(breakdown,
                                         key=lambda d: d["emissions_kg_co2e"], reverse=True),
            "water_footprint_m3_per_tonne": round(water_fp, 1) if water_fp else None,
            "sustainability_index": index,
            "rating": rating,
            "carbon_credit": {
                "adopted_practices": credit_items,
                "potential_tco2e_per_year": round(credit_tco2e, 2),
                "indicative_value_usd_per_year": credit_value,
                "price_per_tco2e_usd": self.credit["price_per_tco2e_usd"],
            },
            "recommendations": recs[:3],
            "disclaimer": self.kb["_meta"]["note"],
        }


@lru_cache(maxsize=1)
def get_engine() -> SustainabilityEngine:
    return SustainabilityEngine()
