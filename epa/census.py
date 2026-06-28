"""
Cross-reference facilities with US Census ACS demographics by county FIPS.

Uses the Census ACS 5-year API (free; an API key raises rate limits but is
optional for light use). We attach county population and median household
income so plants can be ranked against the population they serve.

API: https://api.census.gov/data/2022/acs/acs5
Docs: https://www.census.gov/data/developers/data-sets/acs-5year.html
"""
from __future__ import annotations

import os
import time
import requests

ACS_BASE = "https://api.census.gov/data/2022/acs/acs5"
TIMEOUT = 60

# B01003_001E = total population; B19013_001E = median household income.
VARS = "NAME,B01003_001E,B19013_001E"


def attach_census(facilities: list[dict], demo: bool = False) -> list[dict]:
    if demo:
        for f in facilities:
            f.setdefault("county_population", None)
            f.setdefault("median_hh_income", None)
        return facilities

    cache: dict[tuple[str, str], dict] = {}
    for f in facilities:
        fips = (f.get("county_fips") or "")
        state_fips, county_fips = _split_fips(fips)
        f["county_population"] = None
        f["median_hh_income"] = None
        if not (state_fips and county_fips):
            continue
        key = (state_fips, county_fips)
        if key not in cache:
            cache[key] = _fetch_county(state_fips, county_fips)
        f.update(cache[key])
    return facilities


def _split_fips(fips: str) -> tuple[str, str]:
    """A county FIPS is 5 digits: 2 state + 3 county."""
    digits = "".join(ch for ch in fips if ch.isdigit())
    if len(digits) >= 5:
        return digits[:2], digits[2:5]
    return "", ""


def _fetch_county(state_fips: str, county_fips: str) -> dict:
    params = {
        "get": VARS,
        "for": f"county:{county_fips}",
        "in": f"state:{state_fips}",
    }
    key = os.environ.get("CENSUS_API_KEY")
    if key:
        params["key"] = key
    try:
        rows = _get_json(params)
    except RuntimeError:
        return {"county_population": None, "median_hh_income": None}
    if len(rows) < 2:
        return {"county_population": None, "median_hh_income": None}
    header, values = rows[0], rows[1]
    rec = dict(zip(header, values))
    return {
        "county_population": _to_int(rec.get("B01003_001E")),
        "median_hh_income": _to_int(rec.get("B19013_001E")),
    }


def _to_int(v):
    try:
        n = int(v)
        return n if n > -666666666 else None  # Census null sentinel
    except (TypeError, ValueError):
        return None


def _get_json(params: dict, retries: int = 3):
    last = None
    for attempt in range(retries):
        try:
            resp = requests.get(ACS_BASE, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            last = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Census request failed: {last}")
