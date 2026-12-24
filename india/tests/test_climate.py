import httpx
import pytest

from india import climate

MONTHS = list(climate._DAYS)


def _reply(monkeypatch, rain=2.0):
    body = {"properties": {"parameter": {
        "T2M": dict.fromkeys(MONTHS, 25.0), "RH2M": dict.fromkeys(MONTHS, 60.0),
        "PRECTOTCORR": dict.fromkeys(MONTHS, rain)}}}
    monkeypatch.setattr(climate.httpx, "get", lambda url, **kw: httpx.Response(
        200, json=body, request=httpx.Request("GET", url)))
    climate._seasons.cache_clear()


def test_daily_rain_becomes_monthly(monkeypatch):
    _reply(monkeypatch)
    out = climate.normals(17.97, 79.59)["seasons"]
    assert set(out) == {"kharif", "rabi", "zaid"}
    assert out["zaid"] == {"temperature_c": 25.0, "humidity_pct": 60, "rain_mm_per_month": 61}


def test_missing_data_is_an_error_not_a_number(monkeypatch):
    _reply(monkeypatch, rain=-999.0)
    with pytest.raises(climate.ClimateUnavailable):
        climate.normals(17.97, 79.59)
