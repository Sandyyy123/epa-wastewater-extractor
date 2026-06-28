"""Write facilities to GeoJSON for mapping (Folium / kepler.gl / QGIS)."""
from __future__ import annotations

import json
from pathlib import Path


def write_geojson(rows, path: Path):
    features = []
    for r in rows:
        lat, lon = r.get("latitude"), r.get("longitude")
        if lat is None or lon is None:
            continue
        props = {k: v for k, v in r.items() if k not in ("latitude", "longitude")}
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": props,
        })
    fc = {"type": "FeatureCollection", "features": features}
    Path(path).write_text(json.dumps(fc, indent=2), encoding="utf-8")
