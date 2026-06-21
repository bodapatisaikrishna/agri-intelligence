"""Tests for the profit & financial analytics engine."""
from profit.service import DEFAULT_COSTS_PER_HA, analyze


def test_revenue_and_profit_math():
    out = analyze(area_ha=2.0, price_per_ton=20000, expected_yield_t_ha=3.0)
    assert out["revenue"] == 3.0 * 2.0 * 20000              # 120000
    expected_cost = sum(DEFAULT_COSTS_PER_HA.values()) * 2.0
    assert out["total_cost"] == expected_cost
    assert out["net_profit"] == out["revenue"] - out["total_cost"]


def test_roi_and_margin():
    out = analyze(area_ha=1.0, price_per_ton=10000, expected_yield_t_ha=10.0)
    assert out["roi_percent"] == round(out["net_profit"] / out["total_cost"] * 100, 1)
    assert out["profit_margin_percent"] == round(
        out["net_profit"] / out["revenue"] * 100, 1)


def test_break_even_yield_gives_zero_profit():
    out = analyze(area_ha=2.0, price_per_ton=15000, expected_yield_t_ha=4.0)
    be = out["break_even_yield_t_ha"]
    check = analyze(area_ha=2.0, price_per_ton=15000, expected_yield_t_ha=be)
    assert abs(check["net_profit"]) < 5.0  # ~zero within rounding


def test_custom_costs_override_defaults():
    out = analyze(area_ha=1.0, price_per_ton=10000, expected_yield_t_ha=5.0,
                  costs_per_ha={"labor": 0, "seed": 0, "fertilizer": 0,
                                "machinery": 0, "irrigation": 0, "transport": 0})
    assert out["total_cost"] == 0
    assert out["roi_percent"] == 0  # guarded division


def test_scenarios_present_when_band_given():
    out = analyze(area_ha=1.0, price_per_ton=20000, expected_yield_t_ha=3.0,
                  best_case_yield_t_ha=4.0, worst_case_yield_t_ha=2.0)
    assert out["scenarios"]["best_case"]["net_profit"] > out["net_profit"]
    assert out["scenarios"]["worst_case"]["net_profit"] < out["net_profit"]
