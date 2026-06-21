"""Profit & financial analytics — a transparent farm-economics calculator.

Combines an expected yield (supplied, or pulled from the Module 7 yield model)
with a market price and an itemized cost structure to compute revenue, total
cost, net profit, ROI, profit margin and break-even points.

Deterministic and fully auditable — no hidden model. When a yield band (best/
worst) is provided, it also returns optimistic/pessimistic profit scenarios.
"""
from __future__ import annotations

from typing import Dict, List, Optional

# Default per-hectare cost components (INR/ha) — editable by the caller. These
# are indicative all-India figures; real costs vary widely by region and crop.
DEFAULT_COSTS_PER_HA: Dict[str, float] = {
    "seed": 4000,
    "fertilizer": 8000,
    "labor": 15000,
    "machinery": 7000,
    "irrigation": 5000,
    "transport": 3000,
}


def _profit_at_yield(yield_t_ha: float, area_ha: float, price_per_ton: float,
                     total_cost: float) -> Dict[str, float]:
    revenue = yield_t_ha * area_ha * price_per_ton
    net = revenue - total_cost
    roi = (net / total_cost * 100) if total_cost > 0 else 0.0
    return {
        "revenue": round(revenue, 0),
        "net_profit": round(net, 0),
        "roi_percent": round(roi, 1),
    }


def analyze(
    area_ha: float,
    price_per_ton: float,
    expected_yield_t_ha: float,
    costs_per_ha: Optional[Dict[str, float]] = None,
    best_case_yield_t_ha: Optional[float] = None,
    worst_case_yield_t_ha: Optional[float] = None,
) -> dict:
    """Full profitability analysis for a crop plan."""
    costs_per_ha = {**DEFAULT_COSTS_PER_HA, **(costs_per_ha or {})}
    cost_items: List[dict] = [
        {"item": k, "cost_per_ha": round(v, 0), "total_cost": round(v * area_ha, 0)}
        for k, v in costs_per_ha.items()
    ]
    total_cost = round(sum(c["total_cost"] for c in cost_items), 0)

    expected = _profit_at_yield(expected_yield_t_ha, area_ha, price_per_ton, total_cost)

    # Break-even: yield (t/ha) and price (per ton) at which net profit = 0.
    breakeven_yield = (total_cost / (area_ha * price_per_ton)
                       if area_ha > 0 and price_per_ton > 0 else None)
    breakeven_price = (total_cost / (area_ha * expected_yield_t_ha)
                       if area_ha > 0 and expected_yield_t_ha > 0 else None)
    margin = (expected["net_profit"] / expected["revenue"] * 100
              if expected["revenue"] > 0 else 0.0)

    result = {
        "area_ha": area_ha,
        "price_per_ton": price_per_ton,
        "expected_yield_t_ha": expected_yield_t_ha,
        "cost_breakdown": cost_items,
        "total_cost": total_cost,
        "currency": "INR",
        "revenue": expected["revenue"],
        "net_profit": expected["net_profit"],
        "roi_percent": expected["roi_percent"],
        "profit_margin_percent": round(margin, 1),
        "break_even_yield_t_ha": round(breakeven_yield, 3) if breakeven_yield else None,
        "break_even_price_per_ton": round(breakeven_price, 0) if breakeven_price else None,
        "profitable": expected["net_profit"] > 0,
    }

    scenarios = {}
    if worst_case_yield_t_ha is not None:
        scenarios["worst_case"] = _profit_at_yield(
            worst_case_yield_t_ha, area_ha, price_per_ton, total_cost)
    if best_case_yield_t_ha is not None:
        scenarios["best_case"] = _profit_at_yield(
            best_case_yield_t_ha, area_ha, price_per_ton, total_cost)
    if scenarios:
        result["scenarios"] = scenarios

    result["disclaimer"] = (
        "Indicative economics from supplied/estimated yield, price and costs. "
        "Default per-hectare costs are rough all-India figures — override with "
        "your actual costs for an accurate result."
    )
    return result
