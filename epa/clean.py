"""
Data cleaning / standardization for the extracted facility set.

The cleaning steps mirror the ones described in the proposal:
  - strip + title-case names and cities
  - normalize state codes to upper 2-letter
  - coerce numeric columns; drop impossible coordinates
  - deduplicate on NPDES permit ID (keep the most complete record)
  - apply user filters (major-only, minimum design flow)
"""
from __future__ import annotations

US_BBOX = (-179.0, 17.0, -64.0, 72.0)  # lon/lat bounds incl. AK/HI/PR


def clean_facilities(rows, major_only=False, min_flow_mgd=None) -> list[dict]:
    cleaned = [_clean_row(r) for r in rows]
    cleaned = [r for r in cleaned if _valid_coords(r)]
    cleaned = _dedupe(cleaned)

    if major_only:
        cleaned = [r for r in cleaned if str(r.get("major_minor", "")).upper().startswith("M")]
    if min_flow_mgd is not None:
        cleaned = [r for r in cleaned if _flow(r) is not None and _flow(r) >= min_flow_mgd]
    return cleaned


def _clean_row(r: dict) -> dict:
    r = dict(r)
    r["facility_name"] = _title(r.get("facility_name"))
    r["city"] = _title(r.get("city"))
    r["county"] = _title(r.get("county"))
    r["state"] = (r.get("state") or "").strip().upper()[:2]
    r["zip"] = (r.get("zip") or "").strip()[:5]
    return r


def _title(v):
    return (v or "").strip().title() or None


def _valid_coords(r: dict) -> bool:
    lat, lon = r.get("latitude"), r.get("longitude")
    if lat is None or lon is None:
        return True  # keep; geocode later, don't drop the record
    lon_min, lat_min, lon_max, lat_max = US_BBOX
    return lon_min <= lon <= lon_max and lat_min <= lat <= lat_max


def _dedupe(rows):
    best: dict[str, dict] = {}
    for r in rows:
        key = r.get("npdes_id") or f"{r.get('facility_name')}|{r.get('city')}"
        if key not in best or _completeness(r) > _completeness(best[key]):
            best[key] = r
    return list(best.values())


def _completeness(r: dict) -> int:
    return sum(1 for v in r.values() if v not in (None, ""))


def _flow(r):
    try:
        return float(r.get("design_flow_mgd"))
    except (TypeError, ValueError):
        return None
