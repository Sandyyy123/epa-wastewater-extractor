#!/usr/bin/env python3
"""
EPA Wastewater Treatment Plant (POTW) extractor.

End-to-end demo: pull permitted dischargers from EPA's public data services,
filter to wastewater treatment facilities, attach effluent limits, cross-reference
US Census demographics by county FIPS, and emit a clean analyst-ready CSV/GeoJSON.

Data sources (all public, no key required except Census, which is free):
  - Envirofacts  : https://data.epa.gov/efservice/   (ICIS-NPDES permit/facility tables)
  - ECHO         : https://echo.epa.gov/tools/web-services (facility search + effluent charts)
  - US Census ACS: https://api.census.gov/data/        (population, median income by county)

Run:
  python main.py --state CA --out out/ca_potw.csv
  python main.py --state TX --major-only --out out/tx_major.csv

This runs live against the public APIs. With --demo it uses bundled sample rows
so the pipeline is reviewable without network access.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from epa.echo import fetch_facilities
from epa.limits import attach_permit_limits
from epa.census import attach_census
from epa.clean import clean_facilities
from epa.geo import write_geojson
from epa.sample import demo_facilities


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Extract EPA wastewater treatment plants.")
    p.add_argument("--state", default="CA", help="Two-letter state code (e.g. CA, TX).")
    p.add_argument("--major-only", action="store_true",
                   help="Keep only 'Major' permit dischargers.")
    p.add_argument("--min-flow-mgd", type=float, default=None,
                   help="Keep facilities with design flow >= this many MGD.")
    p.add_argument("--out", default="out/potw.csv", help="Output CSV path.")
    p.add_argument("--geojson", action="store_true",
                   help="Also write a sibling .geojson for mapping.")
    p.add_argument("--demo", action="store_true",
                   help="Use bundled sample data instead of live APIs.")
    return p.parse_args(argv)


def run(args) -> int:
    if args.demo:
        facilities = demo_facilities(args.state)
    else:
        # SIC 4952 = sewerage systems; NAICS 22132 = sewage treatment facilities.
        facilities = fetch_facilities(
            state=args.state,
            naics_prefix="22132",
            sic="4952",
            major_only=args.major_only,
        )

    if not facilities:
        print(f"No wastewater facilities returned for {args.state}.", file=sys.stderr)
        return 2

    facilities = attach_permit_limits(facilities, demo=args.demo)
    facilities = attach_census(facilities, demo=args.demo)
    facilities = clean_facilities(
        facilities,
        major_only=args.major_only,
        min_flow_mgd=args.min_flow_mgd,
    )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    _write_csv(facilities, out)
    print(f"Wrote {len(facilities)} facilities -> {out}")

    if args.geojson:
        gj = out.with_suffix(".geojson")
        write_geojson(facilities, gj)
        print(f"Wrote GeoJSON -> {gj}")
    return 0


def _write_csv(rows, path: Path):
    import csv
    if not rows:
        path.write_text("")
        return
    cols = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)


if __name__ == "__main__":
    sys.exit(run(parse_args()))
