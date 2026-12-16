# Licences in `dingle/`

Code is MIT, as in the rest of the repository (see `../LICENSE`). The data are not ours to license: every source keeps its
own terms, listed here by the folder or file they affect. Identifiers, DOIs and the basis of each statement are in
`data/datasets.csv`. This is a record of what the sources say, not legal advice.

## Overview

| What | Where | Licence | Source and basis |
|---|---|---|---|
| Scripts, figure script | `dingle_*.py`, `figure/dingle_proxy_figure.py` | MIT | Repository licence |
| Hand-over, text blocks, README, `datasets.csv`, figure | `*.md`, `data/datasets.csv`, `figure/dingle_geo_proxies.*` | MIT (own text and drawing) | The figure contains no third-party data values beyond counts and identifiers |
| Wikidata tables | `data/wikidata_*.csv`, `data/ogham_in_corkaguiny.csv` | CC0 1.0 | Wikidata structured data is CC0 |
| Barony polygon | `dingle_polygon.py` | **ODbL 1.0**, (c) OpenStreetMap contributors | OSM relation 5304974, overpass-turbo export 2026-12-16; attribution required, share-alike applies to the database |
| Kilmore (KLM 1) samples, ages, 14C dates | `data/kilmore_samples.csv`, `data/kilmore_14c.csv` | CC BY 4.0 | Neotoma Data Policy v.2025, section 2; no licence field in the dataset records themselves |
| Kilmore calibrated 14C ranges | `data/kilmore_14c_calibrated.csv` | CC BY 4.0 (derived from the row above) | Calibrated with IntCal20 (Reimer et al. 2020, Radiocarbon 62, https://doi.org/10.1017/RDC.2020.41); the curve itself is not shipped |
| SISAL v3 tables (Crag Cave) | `data/sites_near_dingle.csv`, `entities_near_dingle.csv`, `age_*_near_dingle.csv`, `d13C_*`, `d18O_*` | CC BY 4.0 | SISALv3, Oxford Research Archive, https://doi.org/10.5287/ora-2nanwp4rk; Kaushal et al. 2024, https://doi.org/10.5194/essd-16-1933-2024 |
| **BALLIN pollen profile** | `data/pangaea_738988_BALLIN.txt` | **CC BY-NC 3.0** | PANGAEA, https://doi.org/10.1594/PANGAEA.738988 (Whitlock 2010, EPD); the age table PANGAEA 740183 carries the same licence. Attribution required, **no commercial use** |
| Tephra layers (Ballygisheen Bog) | values in `dingle_build_rdf.py` | Tephrabase terms of use, no open licence | https://www.tephrabase.org/terms.html: free for academic or research use, citation of Tephrabase and the original sources required, no commercial use without permission; redistribution not addressed |
| Graph, shapes, queries | `rdf/` | see below | Derived from all of the above |

## The graph in `rdf/`

`rdf/dingle_proto.ttl` combines statements derived from every source above. Each dataset node carries its own licence
(`dct:license`) and a note on the basis, so the terms stay attached to the parts they apply to. Treat the graph as a whole
under the most restrictive of its sources:

- it contains BALLIN-derived statements (CC BY-NC 3.0): not for commercial use;
- it contains Tephrabase-derived statements (terms of use): not for commercial use without permission;
- the within-hub flags depend on the OSM polygon (ODbL).

Reusing only the Kilmore, SISAL or Wikidata parts keeps their own, more permissive terms. `rdf/dingle_shapes.ttl` and
`rdf/dingle_queries.rq` contain no third-party data.

## Open points

- Whether the Tephrabase layer values may be redistributed as Linked Data is not addressed by their terms; ask the contact
  named on the terms page (Anthony Newton, University of Edinburgh) before publishing the graph.
- The Kilmore licence rests on the Neotoma policy, not on a licence field of the dataset records.
- If the repository is ever released as a whole under a single open licence, the BALLIN file and the Tephrabase-derived
  statements need to be taken out or kept in a clearly separate part.

## Citation of the sources

- Kilmore: Neotoma Paleoecology Database, site 36418, datasets 65222-65226 and 65234-65236, DOIs in `data/datasets.csv`;
  O'Connell and Wolters 2025, Diversity 17(7):456, https://doi.org/10.3390/d17070456.
- BALLIN: Whitlock, C. L. (2010), PANGAEA, https://doi.org/10.1594/PANGAEA.738988; original: Barnosky 1988, Proc. R. Ir.
  Acad. 88B, 23-37.
- Crag Cave: SISAL v3, see above.
- Tephra: Tephrabase, University of Edinburgh, and the original authors of the cited sites.
