# Dingle strand

A place hub for the Ogham stones of the Dingle Peninsula and the geoscience proxies around it.
The hub is the barony of Corkaguiny (Wikidata Q59419929, OSM relation 5304974). Four proxy datasets are attached to it
through CIDOC-CRM attribute assignments (E13), each with a role term (`local proxy for`, `regional proxy for`,
`regional time anchor for`), a distance, a confidence, and an explicit statement of what it says and does not say.

Documents (German, written as hand-over for the abstract chat): `HANDOVER-DINGLE-ToTh.md` (facts, DOIs, licences,
limits), `TEXTBAUSTEINE-ToTh.md` (English text blocks for the abstract). Figure: `figure/dingle_geo_proxies.svg`.

This strand is not part of `main.py`. All commands run from the repository root on **one** line (Windows, `py`).

## Layout

| Path | What |
|---|---|
| `dingle_*.py` | probes, build and calibration scripts (below) |
| `data/` | input tables (CSV) read by the build; `datasets.csv` is hand-curated (identifiers, DOIs, licences with their basis) |
| `rdf/` | written by `dingle_build_rdf.py`: `dingle_proto.ttl`, `dingle_shapes.ttl`, `dingle_queries.rq` |
| `figure/dingle_proxy_figure.py` | draws the figure (SVG and PNG, deterministic, Fira Sans from `visuals/fonts`) |

## Scripts, in the order they were used

| Script | Reads | Writes to `data/` |
|---|---|---|
| `dingle_wikidata_resolve.py`, `dingle_wikidata_check.py` | Wikidata | candidate tables, hub item check |
| `dingle_hub_check.py` | Wikidata, `dingle_polygon.py` | `ogham_in_corkaguiny.csv` |
| `dingle_sisal_probe.py` | local `sisal_v3` (Postgres, `PGPASSWORD`) | `*_near_dingle.csv`, `age_window_near_dingle.csv` |
| `dingle_neotoma_probe.py`, `dingle_kilmore_probe.py` | Neotoma API | `neotoma_*.json`, `kilmore_samples.csv` |
| `dingle_kilmore_14c.py` | `neotoma_dataset_65222.json` | `kilmore_14c.csv` |
| `dingle_kilmore_calibrate.py` | `kilmore_14c.csv`, IntCal20 curve (downloaded once to `data/intcal20.14c`) | `kilmore_14c_calibrated.csv` |
| `dingle_build_rdf.py` | the CSVs above, `dingle_polygon.py` | `rdf/*` |

`dingle_polygon.py` embeds the polygon of the barony (OSM relation 5304974, ODbL, (c) OpenStreetMap contributors;
overpass-turbo export of 2026-12-16), so the build needs no network. `dingle_import_overpass.py` refreshes it.

## Rebuild

Graph, shapes and test queries from the tables in `data/` (needs `rdflib`, `pyshacl`):

    py Dingle\dingle_kilmore_14c.py && py Dingle\dingle_kilmore_calibrate.py && py Dingle\dingle_build_rdf.py

Figure (needs `resvg-py`, `pillow`; see `visuals/requirements.txt`):

    py Dingle\figure\dingle_proxy_figure.py

## Known limits

- The Ogham window AD 400-700 is a coarse working assumption, not an epigraphic result.
- The calibration is a simple probability calibration on a 1-year grid, not an OxCal run.
- `dingle_wikidata_resolve.py` has an unfixed label-filter bug in its step 4.
- The prototype namespace `http://w3id.org/geo-lod/dingle/` is not yet aligned with the geo-lod ontology (step S4 of the PRIMER).
