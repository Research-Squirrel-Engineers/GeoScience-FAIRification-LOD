#!/usr/bin/env python3
"""Overpass-Turbo-Export der Baronie Corkaguiny -> Polygon-Cache (Dingle/data/corkaguiny_rings.json).

Eingabe: Rohdaten-JSON aus overpass-turbo.eu (Abfrage: rel(5304974); out geom;) oder GeoJSON.
Danach liest dingle_hub_check.py und dingle_build_rdf.py den Cache wie nach einem Online-Lauf.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dingle_hub_check as hub  # noqa: E402


def from_overpass(d):
    rels = [e for e in d.get("elements", []) if e.get("type") == "relation"]
    if not rels:
        raise SystemExit("Keine Relation im Export. Abfrage mit 'out geom;' (nicht 'out body;') verwenden.")
    rel = rels[0]
    outer = [[(p["lat"], p["lon"]) for p in m["geometry"]]
             for m in rel.get("members", [])
             if m.get("type") == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
    if not outer:
        raise SystemExit("Relation ohne Geometrie der Mitglieder. Export muss 'out geom;' enthalten.")
    return {"id": rel["id"], "tags": rel.get("tags", {})}, hub.stitch(outer)


def from_geojson(d):
    rings = []
    for f in d.get("features", []):
        g = f.get("geometry") or {}
        polys = [g["coordinates"]] if g.get("type") == "Polygon" else \
                g["coordinates"] if g.get("type") == "MultiPolygon" else []
        for poly in polys:
            rings.append([(lat, lon) for lon, lat in poly[0]])   # nur Aussenring
    rid = (d.get("features") or [{}])[0].get("id", "relation/5304974")
    return {"id": rid, "tags": {}}, rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infile", default=str(Path(__file__).resolve().parent / "data" / "corkaguiny_overpass.json"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data" / "corkaguiny_rings.json"))
    a = ap.parse_args()
    d = json.loads(Path(a.infile).read_text(encoding="utf-8"))
    rel, rings = from_geojson(d) if "features" in d else from_overpass(d)
    closed = sum(1 for r in rings if len(r) > 3 and r[0] == r[-1])
    print(f"Relation {rel['id']}: {len(rings)} Ringe, davon geschlossen: {closed}")
    if not rings or closed != len(rings):
        raise SystemExit("Ringe unvollstaendig oder offen, Cache nicht geschrieben.")
    for pt, name in ((hub.BALLIN, "BALLIN (erwartet: innen)"), (hub.CRAG_SISAL, "Crag Cave (erwartet: aussen)")):
        print(f"  Kontrolle {name}: {hub.in_any(pt, rings)}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"rel": rel, "rings": rings}), encoding="utf-8")
    print(f"  -> {a.out}")


if __name__ == "__main__":
    main()
