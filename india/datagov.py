"""Client for data.gov.in, the Government of India's open data site.

Needs a free key in DATA_GOV_IN_API_KEY, set in the environment or in a
git-ignored .env file at the project root. The site takes the key in the URL, so
errors raised here never carry the URL.
"""
from __future__ import annotations

import httpx

from india.env import secret

URL = "https://api.data.gov.in/resource/"
ENV = "DATA_GOV_IN_API_KEY"


class DataGovUnavailable(RuntimeError):
    """No key is set, or data.gov.in did not give a usable answer."""


def api_key() -> str:
    return secret(ENV)


def page(resource: str, limit: int, offset: int = 0, timeout: float = 20, **filters) -> dict:
    """One page of a data set: {"total": int, "records": [...]}."""
    key = api_key()
    if not key:
        raise DataGovUnavailable(f"Set {ENV} to use data.gov.in.")
    params = {"api-key": key, "format": "json", "limit": limit, "offset": offset,
              **{f"filters[{name}]": value for name, value in filters.items()}}
    try:
        res = httpx.get(URL + resource, params=params, timeout=timeout,
                        headers={"User-Agent": "AgriIntelligence/1.0"})
        res.raise_for_status()
        body = res.json()
        return {"total": int(body["total"]), "records": list(body["records"])}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        reason = type(exc).__name__
    raise DataGovUnavailable(f"data.gov.in is not responding ({reason}).")
