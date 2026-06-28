#!/usr/bin/env python3
"""
Render an interactive Folium map from a facilities CSV/GeoJSON.

  python make_map.py out/ca_demo.csv --out out/ca_map.html

Plants are color-coded by major/minor status; popups show permit ID,
design flow, and the served county population.
"""
import argparse
import csv
import sys


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default="out/map.html")
    args = ap.parse_args(argv)

    try:
        import folium
    except ImportError:
        print("folium not installed: pip install folium", file=sys.stderr)
        return 1

    rows = [r for r in load(args.csv) if r.get("latitude") and r.get("longitude")]
    if not rows:
        print("No geocoded rows to map.", file=sys.stderr)
        return 2

    lat0 = sum(float(r["latitude"]) for r in rows) / len(rows)
    lon0 = sum(float(r["longitude"]) for r in rows) / len(rows)
    m = folium.Map(location=[lat0, lon0], zoom_start=6, tiles="cartodbpositron")

    for r in rows:
        major = str(r.get("major_minor", "")).upper().startswith("M")
        color = "red" if major else "blue"
        popup = folium.Popup(
            f"<b>{r.get('facility_name')}</b><br>"
            f"NPDES: {r.get('npdes_id')}<br>"
            f"City: {r.get('city')}, {r.get('state')}<br>"
            f"Design flow: {r.get('design_flow_mgd') or 'n/a'} MGD<br>"
            f"County pop: {r.get('county_population') or 'n/a'}",
            max_width=280,
        )
        folium.CircleMarker(
            [float(r["latitude"]), float(r["longitude"])],
            radius=6, color=color, fill=True, fill_opacity=0.7, popup=popup,
        ).add_to(m)

    m.save(args.out)
    print(f"Wrote map -> {args.out} ({len(rows)} plants)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
