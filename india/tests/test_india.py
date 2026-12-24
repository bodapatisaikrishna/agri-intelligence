"""Tests for Indian reference data and mandi prices. No live network calls."""
from datetime import date

import httpx
import pytest

from india import build_yields, datagov, mandi, reference, yields


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    # A developer's own key must not send tests to the live service.
    monkeypatch.setattr(datagov, "api_key", lambda: "")
    monkeypatch.setattr(mandi, "_down_until", 0.0)
    mandi._cache.clear()
    mandi._backup_cache.clear()
    yield
    mandi._cache.clear()
    mandi._backup_cache.clear()


def _row(market, district, price, state="Andhra Pradesh", **over):
    return {"mkt_name": market, "district_name": district, "state_name": state,
            "cmdt_name": "Wheat", "status": "Reported Markets", "modal_price_wt": str(price),
            "unit_name_price": "Rs./Quintal", "arrival_qty": "4.0", **over}


def _serve(monkeypatch, by_day):
    def post(url, json, **kw):
        body = {"pagination": {"total_pages": 1},
                "data": {"records": by_day.get(json["date"], [])}}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))
    monkeypatch.setattr(mandi.httpx, "post", post)


def test_every_district_has_a_location_in_india():
    places = reference.places()
    assert len(places) == 36
    for districts in places.values():
        names = [d["name"] for d in districts]
        assert names and len(names) == len(set(names))
        for d in districts:
            assert 6 <= d["lat"] <= 37.5 and 68 <= d["lon"] <= 97.5


def test_district_aliases_point_to_real_districts():
    known = mandi._district_keys()
    for (state, _), target in mandi._DISTRICT_ALIASES.items():
        assert target in known[state]


def test_msp_changes_on_the_marketing_season_date():
    before = reference.msp("wheat", date(2027, 3, 31))
    assert before["current"]["price"] == 2585
    assert before["next"]["price"] == 2610
    assert reference.msp("wheat", date(2027, 4, 1))["current"]["price"] == 2610


def test_unannounced_msp_is_not_shown():
    assert reference.msp("wheat", date(2026, 9, 29))["next"] is None


def test_paddy_uses_common_grade_and_lists_grade_a():
    out = reference.msp("rice", date(2026, 12, 24))
    assert out["crop"] == "paddy"
    assert out["current"]["price"] == 2441
    assert [g["price"] for g in out["other_grades"]] == [2461]


def test_every_msp_crop_has_a_price_today():
    for crop in reference.crops():
        out = reference.msp(crop["id"], date(2026, 12, 24))
        assert bool(out["current"]) == bool(crop["msp"])


@pytest.mark.parametrize("month,season", [(6, "kharif"), (10, "kharif"), (11, "rabi"),
                                          (3, "rabi"), (4, "zaid"), (5, "zaid")])
def test_seasons(month, season):
    assert reference.current_season(date(2026, month, 15)) == season


def test_prices_put_own_district_first_and_flag_below_msp(monkeypatch):
    _serve(monkeypatch, {"2026-12-24": [
        _row("Far", "Krishna", 2900), _row("Near", "Guntur", 2500),
        _row("Other state", "Raipur", 9999, state="Chattisgarh")]})
    out = mandi.prices("wheat", "Andhra Pradesh", "Guntur", today=date(2026, 12, 24))
    assert [m["market"] for m in out["markets"]] == ["Near", "Far"]
    assert out["typical_price"] == 2500 and out["typical_price_area"] == "district"
    assert out["markets"][0]["below_msp"] is True
    assert out["markets"][1]["below_msp"] is False


def test_newest_quote_wins_and_bad_rows_are_dropped(monkeypatch):
    _serve(monkeypatch, {
        "2026-12-24": [_row("A", "Guntur", 2600), _row("B", "Guntur", 0),
                       _row("C", "Guntur", 50, unit_name_price="Rs./Bundle"),
                       _row("D", "Guntur", 2700, status="Not Reported")],
        "2026-12-23": [_row("A", "Guntur", 2400)]})
    out = mandi.prices("wheat", "Andhra Pradesh", today=date(2026, 12, 24))
    assert [(m["market"], m["price"], m["date"]) for m in out["markets"]] == [
        ("A", 2600, "2026-12-24")]


def test_no_reports_returns_empty_not_a_guess(monkeypatch):
    _serve(monkeypatch, {})
    out = mandi.prices("wheat", "Sikkim", today=date(2026, 12, 24))
    assert out["markets"] == [] and out["typical_price"] is None


def test_state_and_district_spellings_match(monkeypatch):
    _serve(monkeypatch, {"2026-12-24": [_row("X", "Bellary", 2600, state="Karnataka")]})
    out = mandi.prices("wheat", "Karnataka", "Ballari", today=date(2026, 12, 24))
    assert out["markets"][0]["in_your_district"] is True
    assert mandi._key("Keralam") == mandi._key("Kerala")


def test_service_failure_is_reported(monkeypatch):
    def post(url, **kw):
        return httpx.Response(403, request=httpx.Request("POST", url))
    monkeypatch.setattr(mandi.httpx, "post", post)
    with pytest.raises(mandi.MandiUnavailable):
        mandi.prices("wheat", "Punjab", today=date(2026, 12, 24))


def test_unknown_crop_rejected():
    with pytest.raises(ValueError):
        reference.msp("dragonfruit")


def _agmarknet_down(monkeypatch):
    calls = []

    def post(url, **kw):
        calls.append(url)
        return httpx.Response(503, request=httpx.Request("POST", url))
    monkeypatch.setattr(mandi.httpx, "post", post)
    monkeypatch.setattr(datagov, "api_key", lambda: "secret-key")
    return calls


def _backup_row(market, price, **over):
    return {"state": "Keralam", "district": "Palakkad", "market": market, "commodity": "Wheat",
            "variety": "Other", "arrival_date": "24/12/2026", "modal_price": price, **over}


def test_backup_prices_are_used_when_agmarknet_is_down(monkeypatch):
    calls = _agmarknet_down(monkeypatch)
    asked = []

    def page(resource, limit, offset=0, **filters):
        asked.append(filters)
        return {"total": 4, "records": [
            _backup_row("A", 2500), _backup_row("Old", 2400, arrival_date="01/12/2026"),
            _backup_row("Else", 9999, state="Punjab"), _backup_row("Zero", 0)]}
    monkeypatch.setattr(datagov, "page", page)
    out = mandi.prices("wheat", "Kerala", "Palakkad", today=date(2026, 12, 24))
    assert [(m["market"], m["price"], m["variety"]) for m in out["markets"]] == [("A", 2500, "Wheat")]
    assert out["backup"] is True and out["typical_price_area"] == "district"
    assert asked == [{"state.keyword": "Keralam", "commodity": "Wheat"}]
    # The next request goes straight to the backup, and its answer is remembered.
    before = len(calls)
    mandi.prices("wheat", "Kerala", today=date(2026, 12, 24))
    assert len(calls) == before and len(asked) == 1


def test_key_never_appears_in_errors(monkeypatch):
    _agmarknet_down(monkeypatch)
    monkeypatch.setattr(datagov.httpx, "get", lambda url, params, **kw: httpx.Response(
        500, request=httpx.Request("GET", url, params=params)))
    with pytest.raises(mandi.MandiUnavailable) as err:
        mandi.prices("wheat", "Punjab", today=date(2026, 12, 24))
    seen = err.value
    while seen:
        assert "secret-key" not in str(seen)
        seen = seen.__cause__ or seen.__context__


def test_old_district_names_go_to_the_right_place():
    assert mandi._district("Uttar Pradesh", "FAIZABAD") == "ayodhya"
    assert mandi._district("Uttar Pradesh", "FIROZABAD") == "firozabad"


def _record(year, area, made, **over):
    return {"state_name": "Telangana", "district_name": "WARANGAL", "crop_year": year,
            "season": "Kharif", "crop": "Rice", "area_": area, "production_": made, **over}


def test_build_converts_units_and_drops_typing_errors():
    rows = [_record(y, 1000, 2000) for y in (2010, 2011, 2012)]
    rows += [_record(2013, 1000, 90000), _record(2014, 1000, "NA")]
    rows += [_record(y, 1000, 3000, crop="Cotton(lint)") for y in (2010, 2011, 2012)]
    rows += [_record(y, 10, 20, district_name="KHAMMAM") for y in (2010, 2011, 2012)]
    out = build_yields.build(rows)["Telangana"]
    assert out["Warangal"]["paddy"]["kharif"] == [3.0, 3.0, 3.0, 2010, 2012]
    assert out["Warangal"]["cotton"]["kharif"][0] == 1.5
    assert "Khammam" not in out  # too little land to trust


def test_yield_uses_the_district_then_the_state():
    own = yields.average("paddy", "Telangana", "Warangal")
    assert own["area"] == "district"
    assert all(3.5 < s["yield_t_ha"] < 5.5 for s in own["seasons"])
    # Mulugu was made after the records end.
    assert yields.average("paddy", "Telangana", "Mulugu")["area"] == "state"


def test_yield_without_records_says_so():
    out = yields.average("green_chilli", "Telangana", "Warangal")
    assert out["area"] is None and out["seasons"] == []


def test_yield_table_is_sane():
    places = {s: {d["name"] for d in ds} for s, ds in reference.places().items()}
    for state, districts in yields._table().items():
        assert set(districts) - {""} <= places[state]
        for by_crop in districts.values():
            for by_season in by_crop.values():
                for average, low, high, first, last in by_season.values():
                    assert 0 < low <= average <= high and 2005 <= first < last <= 2015
