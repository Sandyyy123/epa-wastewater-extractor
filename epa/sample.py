"""Bundled sample rows so the pipeline runs without network access (--demo)."""
from __future__ import annotations


_SAMPLE = [
    {
        "npdes_id": "CA0079111", "facility_name": "SAN JOSE-SANTA CLARA WPCP",
        "city": "san jose", "state": "CA", "zip": "95134", "county": "santa clara",
        "county_fips": "06085", "latitude": 37.4583, "longitude": -121.9636,
        "permit_status": "Effective", "major_minor": "Major",
        "naics": "221320", "sic": "4952",
    },
    {
        "npdes_id": "CA0037681", "facility_name": "SOUTHEAST WATER POLLUTION CONTROL",
        "city": "san francisco", "state": "CA", "zip": "94124", "county": "san francisco",
        "county_fips": "06075", "latitude": 37.7314, "longitude": -122.3796,
        "permit_status": "Effective", "major_minor": "Major",
        "naics": "221320", "sic": "4952",
    },
    {
        "npdes_id": "TX0047384", "facility_name": "DALLAS CENTRAL WWTP",
        "city": "dallas", "state": "TX", "zip": "75217", "county": "dallas",
        "county_fips": "48113", "latitude": 32.7050, "longitude": -96.6850,
        "permit_status": "Effective", "major_minor": "Major",
        "naics": "221320", "sic": "4952",
    },
]


def demo_facilities(state: str) -> list[dict]:
    st = state.upper()
    rows = [dict(r) for r in _SAMPLE if r["state"] == st]
    return rows or [dict(r) for r in _SAMPLE]
