"""Live mandi (wholesale market) prices from the Government of India's Agmarknet.

Request shape adapted from the MIT-licensed Below-MSP project (see SOURCES.md).
Prices are modal prices in INR per quintal, as reported by each mandi. Nothing is
estimated: if no mandi reported, the result is empty and says so.
"""
from __future__ import annotations

import difflib
import math
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Optional

import httpx

from india import datagov
from india.reference import get_crop, msp, places, today_ist

URL = "https://api.agmarknet.gov.in/v1/dashboard-data/"
SOURCE = "Agmarknet, Ministry of Agriculture & Farmers Welfare"
# The same mandi reports republished on data.gov.in, for today only. Needs a key.
BACKUP_RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"
BACKUP_SOURCE = SOURCE + ", via data.gov.in"
BACKUP_PAGE = 500
# After a failure, go straight to the backup for a while instead of waiting again.
RETRY_SECONDS = 300
LOOKBACK_DAYS = 7
ENOUGH_MARKETS = 5
MAX_PAGES = 10
CACHE_SECONDS = 3600

_STATE_ALIASES = {
    "chattisgarh": "chhattisgarh", "keralam": "kerala", "orissa": "odisha",
    "nctofdelhi": "delhi", "pondicherry": "puducherry", "uttaranchal": "uttarakhand",
    "andamanandnicobar": "andamanandnicobarislands",
}
# Agmarknet district names that spelling similarity alone cannot resolve.
_DISTRICT_ALIASES = {
    ("andhrapradesh", "spsrnellore"): "sripottisriramulunellore",
    ("assam", "karimganj"): "sribhumi",
    ("bihar", "chhapra"): "saran",
    ("bihar", "eastchamparanmotihari"): "purbichamparan",
    ("bihar", "luckeesarai"): "lakhisarai",
    ("bihar", "munghair"): "munger",
    ("chhattisgarh", "balodabazar"): "balodabazarbhatapara",
    ("chhattisgarh", "koriya"): "korea",
    ("gujarat", "vadodarabaroda"): "vadodara",
    ("haryana", "gurgaon"): "gurugram",
    ("haryana", "mewat"): "nuh",
    ("karnataka", "bellary"): "ballari",
    ("karnataka", "bengaluru"): "bengaluruurban",
    ("maharashtra", "aurangabad"): "chhatrapatisambhajinagar",
    ("odisha", "khurda"): "khordha",
    ("odisha", "sonepur"): "subarnapur",
    ("punjab", "mohali"): "sasnagar",
    ("punjab", "nawanshahr"): "shahidbhagatsinghnagar",
    ("punjab", "roparrupnagar"): "rupnagar",
    ("tripura", "westdistrict"): "westtripura",
    ("uttarakhand", "garhwalpauri"): "paurigarhwal",
    ("uttarpradesh", "kanpur"): "kanpurnagar",
    ("uttarpradesh", "lakhimpur"): "kheri",
    ("uttarpradesh", "khirilakhimpur"): "kheri",
    ("uttarpradesh", "maumaunathbhanjan"): "mau",
    ("gujarat", "dohad"): "dahod",
    ("karnataka", "bangalorerural"): "bengalururural",
    ("karnataka", "belgaum"): "belagavi",
    ("karnataka", "bijapur"): "vijayapura",
    ("karnataka", "gulbarga"): "kalaburagi",
    ("karnataka", "mysore"): "mysuru",
    ("karnataka", "ramanagara"): "bengalurusouth",
    ("madhyapradesh", "hoshangabad"): "narmadapuram",
    ("maharashtra", "ahmednagar"): "ahilyanagar",
    ("maharashtra", "osmanabad"): "dharashiv",
    ("odisha", "baleshwar"): "balasore",
    ("sikkim", "eastdistrict"): "gangtok",
    ("sikkim", "northdistrict"): "mangan",
    ("sikkim", "southdistrict"): "namchi",
    ("sikkim", "westdistrict"): "gyalshing",
    ("tamilnadu", "tuticorin"): "thoothukkudi",
    ("uttarpradesh", "allahabad"): "prayagraj",
    ("uttarpradesh", "faizabad"): "ayodhya",
    ("uttarpradesh", "santravidasnagar"): "bhadohi",
    ("westbengal", "paraganasnorth"): "northparganas",
    ("westbengal", "paraganassouth"): "southparganas",
    ("westbengal", "dinajpurdakshin"): "dakshindinajpur",
    ("westbengal", "dinajpuruttar"): "uttardinajpur",
    ("westbengal", "medinipureast"): "purbamedinipur",
    ("westbengal", "medinipurwest"): "paschimmedinipur",
    ("westbengal", "medinipure"): "purbamedinipur",
    ("westbengal", "medinipurw"): "paschimmedinipur",
}
# States that data.gov.in spells differently from us.
_BACKUP_STATES = {"Chhattisgarh": "Chattisgarh", "Delhi": "NCT of Delhi", "Kerala": "Keralam"}
_cache: dict = {}
_backup_cache: dict = {}
_down_until = 0.0


class MandiUnavailable(RuntimeError):
    """The government price service could not be reached or changed its format."""


def _key(name: Optional[str]) -> str:
    key = re.sub(r"[^a-z]", "", (name or "").lower().replace("&", "and"))
    return _STATE_ALIASES.get(key, key)


@lru_cache(maxsize=1)
def _district_keys() -> dict:
    return {_key(s): [_key(d["name"]) for d in ds] for s, ds in places().items()}


@lru_cache(maxsize=4096)
def _district(state: str, district: str) -> str:
    """Map Agmarknet's district spelling to ours; unmatched names stay as they are."""
    state_key, key = _key(state), _key(district)
    known = _district_keys().get(state_key, [])
    if key in known:
        return key
    if (state_key, key) in _DISTRICT_ALIASES:
        return _DISTRICT_ALIASES[state_key, key]
    contained = [k for k in known if min(len(k), len(key)) >= 5 and (k in key or key in k)]
    if len(contained) == 1:
        return contained[0]
    close = difflib.get_close_matches(key, known, n=1, cutoff=0.8)
    return close[0] if close else key


def _number(raw) -> Optional[float]:
    try:
        value = float(str(raw).replace(",", ""))
    except ValueError:
        return None
    return value if math.isfinite(value) and value > 0 else None


def _fetch_day(commodity_id: int, day: date) -> list[dict]:
    quotes, page, pages = [], 1, 1
    while page <= min(pages, MAX_PAGES):
        try:
            res = httpx.post(
                URL, timeout=20, headers={"User-Agent": "AgriIntelligence/1.0"},
                json={"dashboard": "market_details_sp", "commodity": [commodity_id],
                      "date": day.isoformat(), "page": page, "limit": 500,
                      "format": "json"})
            res.raise_for_status()
            body = res.json()
            pages = int(body["pagination"]["total_pages"])
            for row in body["data"]["records"]:
                price = _number(row["modal_price_wt"])
                if (row["status"] != "Reported Markets" or price is None
                        or row["unit_name_price"] != "Rs./Quintal"):
                    continue
                quotes.append({"market": row["mkt_name"], "district": row["district_name"],
                               "state": row["state_name"], "variety": row["cmdt_name"],
                               "price": round(price), "arrival_tonnes": _number(row["arrival_qty"]),
                               "date": day.isoformat()})
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise MandiUnavailable(
                f"Agmarknet is not responding ({type(exc).__name__}). Try again later.") from exc
        page += 1
    return quotes


def _day_quotes(commodity_id: int, day: date) -> list[dict]:
    key = (commodity_id, day)
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    quotes = _fetch_day(commodity_id, day)
    for old in [k for k in list(_cache) if k[1] < day - timedelta(days=2 * LOOKBACK_DAYS)]:
        _cache.pop(old, None)
    _cache[key] = (time.monotonic(), quotes)
    return quotes


def _backup_quotes(crop: dict, state: str, today: date) -> list[dict]:
    """Today's quotes for a crop in one state, from data.gov.in."""
    key = (crop["id"], _key(state), today)
    hit = _backup_cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    quotes = []
    for name in crop["agmarknet_names"]:
        offset, total = 0, 1
        while offset < min(total, MAX_PAGES * BACKUP_PAGE):
            body = datagov.page(BACKUP_RESOURCE, BACKUP_PAGE, offset, **{
                "state.keyword": _BACKUP_STATES.get(state, state), "commodity": name})
            total, offset = body["total"], offset + BACKUP_PAGE
            for row in body["records"]:
                price = _number(row.get("modal_price"))
                try:
                    day = datetime.strptime(row["arrival_date"], "%d/%m/%Y").date()
                    quote = {"market": row["market"], "district": row["district"],
                             "state": row["state"],
                             "variety": name if row["variety"] == "Other" else row["variety"]}
                except (KeyError, TypeError, ValueError):
                    continue
                # The site matches any word of the name (moong finds urad), so check again.
                if (price and row.get("commodity") == name and _key(row["state"]) == _key(state)
                        and 0 <= (today - day).days < LOOKBACK_DAYS):
                    quotes.append({**quote, "price": round(price), "arrival_tonnes": None,
                                   "date": day.isoformat()})
    if len(_backup_cache) > 500:
        _backup_cache.clear()
    _backup_cache[key] = (time.monotonic(), quotes)
    return quotes


def _agmarknet_quotes(crop: dict, state: str, today: date) -> list[dict]:
    """A state's quotes over the past week, newest first."""
    state_key, found = _key(state), []
    days = [today - timedelta(days=back) for back in range(LOOKBACK_DAYS)]
    # Most states report daily, so try two days before asking for the whole week.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for batch in (days[:2], days[2:]):
            jobs = [(cid, day) for day in batch for cid in crop["agmarknet_ids"]]
            for quotes in pool.map(lambda job: _day_quotes(*job), jobs):
                found += [q for q in quotes if _key(q["state"]) == state_key]
            if len({(q["district"], q["market"]) for q in found}) >= ENOUGH_MARKETS:
                break
    return found


def _quotes(crop: dict, state: str, today: date) -> tuple[list[dict], str]:
    """Quotes and their source; data.gov.in only when Agmarknet fails."""
    global _down_until
    has_backup = bool(datagov.api_key())
    if not has_backup or time.monotonic() >= _down_until:
        try:
            return _agmarknet_quotes(crop, state, today), SOURCE
        except MandiUnavailable:
            if not has_backup:
                raise
            _down_until = time.monotonic() + RETRY_SECONDS
    try:
        return _backup_quotes(crop, state, today), BACKUP_SOURCE
    except datagov.DataGovUnavailable as exc:
        _down_until = 0.0
        raise MandiUnavailable(
            "Agmarknet and data.gov.in are not responding. Try again later.") from exc


def prices(crop_name: str, state: str, district: Optional[str] = None,
           today: Optional[date] = None) -> dict:
    """Latest quote per mandi in a state over the past week, own district first."""
    crop, today = get_crop(crop_name), today or today_ist()
    district_key = _key(district)
    quotes, source = _quotes(crop, state, today)
    latest: dict = {}
    for q in quotes:
        latest.setdefault((q["district"], q["market"], q["variety"]), q)

    support = msp(crop["id"], today)
    floor = support["current"]["price"] if support["current"] else None
    markets = []
    for q in latest.values():
        markets.append({**q, "market": q["market"].strip(),
                        "in_your_district": bool(district_key) and
                        _district(q["state"], q["district"]) == district_key,
                        "below_msp": floor is not None and q["price"] < floor})
    markets.sort(key=lambda m: (not m["in_your_district"], -m["price"]))
    local = [m for m in markets if m["in_your_district"]]
    basis = local or markets
    return {
        "crop": crop["id"], "state": state, "district": district,
        "unit": "INR per quintal",
        "typical_price": round(statistics.median(m["price"] for m in basis)) if basis else None,
        "typical_price_area": ("district" if local else "state") if basis else None,
        "latest_date": max((m["date"] for m in markets), default=None),
        "markets": markets, "msp": support, "source": source,
        "backup": source == BACKUP_SOURCE,
        "note": "Modal prices reported by mandis; your price depends on quality and "
                "variety. Confirm with the mandi before travelling.",
    }
