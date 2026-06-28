"""
ECHO (Enforcement and Compliance History Online) facility search.

ECHO's get_facilities web service returns NPDES-permitted dischargers with
location, permit status, and SIC/NAICS codes. We filter to wastewater
treatment plants (POTWs) by NAICS 22132 / SIC 4952.

API docs: https://echo.epa.gov/tools/web-services/facility-search-water
Endpoint : https://echodata.epa.gov/echo/cwa_rest_services.get_facilities
"""
from __future__ import annotations

import time
from typing import Optional

import requests

ECHO_BASE = "https://echodata.epa.gov/echo/cwa_rest_services"
TIMEOUT = 60


def fetch_facilities(
    state: str,
    naics_prefix: str = "22132",
    sic: str = "4952",
    major_only: bool = False,
    retries: int = 3,
) -> list[dict]:
    """Return a list of wastewater facility dicts for a state."""
    params = {
        "output": "JSON",
        "p_st": state.upper(),
        "p_sic": sic,
        "p_act": "Y",  # active permits only
    }
    if major_only:
        params["p_mjmaj"] = "Y"  # major dischargers

    data = _get_json(f"{ECHO_BASE}.get_facilities", params, retries)
    qid = (data.get("Results") or {}).get("QueryID")
    if not qid:
        return []

    rows = _download_all(qid, retries)
    return [_normalize(r, state) for r in rows]


def _download_all(query_id: str, retries: int) -> list[dict]:
    """Page through the result set via get_download."""
    out: list[dict] = []
    page = 1
    while True:
        params = {"output": "JSON", "qid": query_id, "qcolumns": "", "pageno": page}
        data = _get_json(f"{ECHO_BASE}.get_download", params, retries)
        results = (data.get("Results") or {})
        batch = results.get("Facilities") or results.get("rows") or []
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:  # last page
            break
        page += 1
    return out


def _normalize(r: dict, state: str) -> dict:
    """Map raw ECHO columns to our canonical schema."""
    def g(*keys, default=""):
        for k in keys:
            if r.get(k) not in (None, ""):
                return r[k]
        return default

    return {
        "npdes_id": g("SourceID", "CWPName_NPDES_ID", "RegistryID"),
        "facility_name": g("CWPName", "FacName"),
        "city": g("CWPCity", "FacCity"),
        "state": g("CWPState", default=state.upper()),
        "zip": g("CWPZip", "FacZip"),
        "county": g("CWPCounty", "FacCounty"),
        "county_fips": g("FacDerivedCB2010", "FIPSCode"),
        "latitude": _to_float(g("FacLat", "CWPLatitude83")),
        "longitude": _to_float(g("FacLong", "CWPLongitude83")),
        "permit_status": g("CWPPermitStatusDesc", "StatusDesc"),
        "major_minor": g("CWPMajorMinorStatusFlag", "FacFEAFlag"),
        "naics": g("FacNAICSCodes"),
        "sic": g("FacSICCodes"),
    }


def _to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _get_json(url: str, params: dict, retries: int) -> dict:
    last = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            last = exc
            time.sleep(2 ** attempt)  # exponential backoff
    raise RuntimeError(f"ECHO request failed after {retries} tries: {last}")
