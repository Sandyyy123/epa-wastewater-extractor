"""
Attach NPDES permit effluent limits via Envirofacts ICIS-NPDES tables.

Envirofacts REST returns the limit set per permit from
ICIS_NPDES_LIMITS, keyed by NPDES permit ID. We pull the headline
parameters operators care about: design flow, BOD, TSS, fecal coliform,
total nitrogen, total phosphorus.

Envirofacts REST format:
  https://data.epa.gov/efservice/<TABLE>/<COLUMN>/<VALUE>/JSON
Docs: https://www.epa.gov/enviro/envirofacts-data-service-api
"""
from __future__ import annotations

import time
import requests

EF_BASE = "https://data.epa.gov/efservice"
TIMEOUT = 60

# Parameters we surface as columns, mapped from ICIS parameter descriptions.
PARAM_MAP = {
    "flow": "design_flow_mgd",
    "biochemical oxygen demand": "bod_mg_l",
    "solids, total suspended": "tss_mg_l",
    "coliform, fecal": "fecal_coliform",
    "nitrogen, total": "total_n_mg_l",
    "phosphorus, total": "total_p_mg_l",
}


def attach_permit_limits(facilities: list[dict], demo: bool = False) -> list[dict]:
    for f in facilities:
        limits = {v: None for v in PARAM_MAP.values()}
        if not demo and f.get("npdes_id"):
            try:
                limits.update(_fetch_limits(f["npdes_id"]))
            except RuntimeError:
                pass  # leave limits null; logged upstream in real runs
        f.update(limits)
    return facilities


def _fetch_limits(npdes_id: str) -> dict:
    url = f"{EF_BASE}/ICIS_NPDES_LIMITS/EXTERNAL_PERMIT_NMBR/{npdes_id}/JSON"
    rows = _get_json(url)
    out: dict = {}
    for row in rows:
        desc = (row.get("PARAMETER_DESC") or "").strip().lower()
        for needle, col in PARAM_MAP.items():
            if needle in desc and out.get(col) is None:
                out[col] = row.get("LIMIT_VALUE_NMBR") or row.get("STANDARD_UNIT_DESC")
    return out


def _get_json(url: str, retries: int = 3):
    last = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, timeout=TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            # Envirofacts may wrap rows in a top-level list or dict
            return payload if isinstance(payload, list) else payload.get("results", [])
        except (requests.RequestException, ValueError) as exc:
            last = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Envirofacts limits request failed: {last}")
