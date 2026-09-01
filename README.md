> **⚠️ Proprietary — All Rights Reserved.** © 2026 Sandeep Grover. This repository is licensed to Sandeep Grover and may **not** be used, run, copied, modified, distributed, or used to train models without prior written permission. Public visibility does not grant a license. See [LICENSE](LICENSE).

---

# EPA Wastewater Treatment Plant Extractor

Pulls publicly permitted **wastewater treatment plants (POTWs)** from EPA's open
data services, attaches NPDES effluent limits, cross-references US Census
demographics by county, cleans the result, and emits an analyst-ready
**CSV + GeoJSON + interactive map**.

This is a working demo of the pipeline I'd build out for a full 50-state extract.

## Data sources (all public)

| Source | What it gives | Endpoint |
|--------|---------------|----------|
| **ECHO** (Enforcement & Compliance) | facility list, location, permit status, SIC/NAICS | `echodata.epa.gov/echo/cwa_rest_services` |
| **Envirofacts** (ICIS-NPDES) | effluent permit limits (flow, BOD, TSS, N, P, coliform) | `data.epa.gov/efservice` |
| **US Census ACS 5-yr** | county population, median household income | `api.census.gov/data` |

Wastewater plants are isolated by **NAICS 22132 / SIC 4952** (sewage treatment).

## Pipeline

```
ECHO facility search  ─┐
                       ├─> attach permit limits (Envirofacts) ─> attach Census (FIPS)
                       │                                            │
                       └────────────────────────────────────────────┘
                                          │
                          clean + dedupe + filter (clean.py)
                                          │
                        ┌─────────────────┼─────────────────┐
                       CSV            GeoJSON          Folium map
```

## Quick start

```bash
pip install -r requirements.txt

# Offline demo (bundled sample rows, no network):
python main.py --state CA --demo --geojson --out out/ca.csv
python make_map.py out/ca.csv --out out/ca_map.html

# Live extract:
python main.py --state TX --major-only --geojson --out out/tx_major.csv
```

### Filtering / criteria lists

```bash
python main.py --state CA --major-only            # only Major dischargers
python main.py --state CA --min-flow-mgd 10       # design flow >= 10 MGD
```

## Output schema

`npdes_id, facility_name, city, state, zip, county, county_fips, latitude,
longitude, permit_status, major_minor, naics, sic, design_flow_mgd, bod_mg_l,
tss_mg_l, fecal_coliform, total_n_mg_l, total_p_mg_l, county_population,
median_hh_income`

## Cleaning steps (`epa/clean.py`)

- title-case names/cities, normalize state to 2-letter, truncate ZIP to 5
- coerce numerics; drop coordinates outside the US bounding box
- **deduplicate on NPDES permit ID**, keeping the most complete record
- apply criteria filters (major-only, minimum design flow)

## Notes

- A free `CENSUS_API_KEY` env var raises Census rate limits (optional).
- Live endpoints are rate-limited; the client uses exponential backoff + paging.

Built by Dr. Sandeep Grover.
