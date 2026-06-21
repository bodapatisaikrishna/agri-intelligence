"""Process-based daily crop-growth simulation — the digital twin core.

A simplified but mechanistic model (the family of DSSAT/APSIM/AquaCrop, not a
calibrated replacement). Daily loop:

  1. Thermal time:   GDD = max(0, mean_temp - T_base), accumulated.
  2. Canopy cover:   grows with GDD toward max_canopy (logistic-ish), drives
                     light interception:  fI = cover * (1 - exp(-k*1)).
  3. Water balance:  ETc = Kc*ET0; soil depletion updated with rain + irrigation;
                     water stress Ks from depletion vs readily-available water.
  4. Nitrogen:       cumulative available N (soil + fertiliser to date) vs crop
                     N demand to date -> nitrogen stress.
  5. Temperature:    simple heat/cold stress factor around an optimum band.
  6. Biomass:        dB = RUE * radiation * fI * min(stresses); yield = B * HI.

All stresses are in [0,1]; the binding (minimum) stress limits daily growth, so
the twin responds realistically to irrigation/fertiliser/sowing-date scenarios.
"""
from __future__ import annotations

import json
import math
import os
from typing import Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB = os.path.join(ROOT, "twin", "crops.json")

with open(KB) as _fh:
    _DATA = json.load(_fh)
_META = _DATA["_meta"]
_CROPS = _DATA["crops"]


def _temp_stress(tmean: float) -> float:
    """1.0 in the 18-32C optimum band, declining linearly to 0 at 5C / 45C."""
    if 18 <= tmean <= 32:
        return 1.0
    if tmean < 18:
        return max(0.0, (tmean - 5) / (18 - 5))
    return max(0.0, (45 - tmean) / (45 - 32))


def simulate(
    crop: str,
    weather: Dict[str, list],
    soil_type: str = "loamy",
    soil_n_kg_ha: float = 40.0,
    fertilizer_n_kg_ha: float = 0.0,
    irrigation_strategy: str = "rainfed",   # 'rainfed' | 'full' | 'deficit'
    initial_soil_water_frac: float = 0.7,
) -> dict:
    """Run a season simulation; return outcomes + daily trajectory."""
    p = _CROPS.get(crop.lower(), _CROPS["default"])
    k = _META["extinction_coeff_k"]
    awc = _META["soil_available_water_mm_per_m"].get(soil_type, 140)
    taw = awc * p["root_depth_m"]                 # total available water (mm)
    raw = p["mad"] * taw                          # readily available water (mm)

    depletion = (1 - initial_soil_water_frac) * taw
    # Fertiliser split: assume half basal, half mid-season (around full canopy).
    n_available = soil_n_kg_ha + fertilizer_n_kg_ha * 0.5
    n_topdress_remaining = fertilizer_n_kg_ha * 0.5

    gdd = 0.0
    biomass = 0.0           # g/m2
    n_uptake = 0.0          # kg/ha
    days = len(weather["dates"])
    traj, total_irrig_mm, water_stress_days = [], 0.0, 0

    for i in range(days):
        tmean = (weather["tmax"][i] + weather["tmin"][i]) / 2
        gdd_today = max(0.0, tmean - p["t_base"])
        gdd += gdd_today
        if gdd >= p["gdd_maturity"]:
            break

        # Mid-season N top-dress when canopy ~established.
        if n_topdress_remaining > 0 and gdd >= 0.5 * p["gdd_canopy_full"]:
            n_available += n_topdress_remaining
            n_topdress_remaining = 0.0

        # Canopy cover & light interception.
        cover = p["max_canopy"] * min(1.0, gdd / p["gdd_canopy_full"])
        f_int = cover * (1 - math.exp(-k))

        # Water balance.
        etc = p["kc_mid"] * weather["et0"][i] * (cover / p["max_canopy"] + 0.2)
        irrig = 0.0
        if irrigation_strategy == "full" and depletion >= raw:
            irrig = depletion
        elif irrigation_strategy == "deficit" and depletion >= 1.3 * raw:
            irrig = depletion * 0.7
        depletion = max(0.0, depletion - weather["rain"][i] - irrig)
        total_irrig_mm += irrig
        depletion = depletion + etc
        depletion = min(depletion, taw)
        # Water stress Ks.
        if depletion <= raw:
            ks = 1.0
        else:
            ks = max(0.0, (taw - depletion) / (taw - raw))
            water_stress_days += 1

        # Potential growth & demand, then nitrogen stress.
        pot_dB = p["rue_g_per_mj"] * weather["radiation"][i] * f_int  # g/m2
        # N demand for potential growth (g/m2 -> t/ha: *0.01).
        pot_yield_inc = pot_dB * 0.01 * p["harvest_index"]
        n_demand_inc = pot_yield_inc * p["n_demand_kg_per_t"]
        n_remaining = max(0.0, n_available - n_uptake)
        kn = 1.0 if n_demand_inc <= 0 else min(1.0, n_remaining / max(n_demand_inc, 1e-6))

        kt = _temp_stress(tmean)
        stress = min(ks, kn, kt)
        dB = pot_dB * stress
        biomass += dB
        n_uptake += pot_yield_inc * stress * p["n_demand_kg_per_t"]

        traj.append({
            "day": i + 1, "gdd": round(gdd, 0),
            "canopy": round(cover, 2),
            "biomass_t_ha": round(biomass * 0.01, 3),
            "water_stress": round(ks, 2), "n_stress": round(kn, 2),
            "soil_depletion_mm": round(depletion, 1),
        })

    yield_t_ha = round(biomass * 0.01 * p["harvest_index"], 2)
    return {
        "crop": crop, "soil_type": soil_type,
        "irrigation_strategy": irrigation_strategy,
        "fertilizer_n_kg_ha": fertilizer_n_kg_ha,
        "season_days_simulated": len(traj),
        "final_biomass_t_ha": round(biomass * 0.01, 2),
        "predicted_yield_t_ha": yield_t_ha,
        "total_irrigation_mm": round(total_irrig_mm, 1),
        "water_stress_days": water_stress_days,
        "maturity_reached": gdd >= p["gdd_maturity"],
        "trajectory": traj,
        "method": "Process-based daily crop model (thermal time + RUE biomass + "
        "water/N/temperature stress). Simplified decision-support twin.",
    }


def available_crops() -> List[str]:
    return [c for c in _CROPS if c != "default"]
