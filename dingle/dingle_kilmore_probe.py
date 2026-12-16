#!/usr/bin/env python3
"""Dingle-Strang, Schritt 6: Kilmore (Neotoma site 36418) genau pruefen.

Nur Standardbibliothek, nur lesend. Fuer die Datensaetze von Kilmore Townland:
  - Site-Koordinaten und Lage im Polygon der Baronie Corkaguiny (OSM, wie dingle_hub_check.py)
  - je Datensatz: Typ, DOI/Notizen, Anzahl Proben, Tiefenbereich
  - je Chronologie: Name, Altersmodell, Typ, Default-Markierung, Altersbereich
  - Proben im Fenster (Standard 1550-1250 BP, AD 400-700) mit Tiefe und Alter
  - Warum Dataset 65236 keine Alter liefert
Schreibt kilmore_samples.csv (Dataset, Probe, Tiefe, Chronologie, Alter, Unsicherheit).
Braucht dingle_hub_check.py im selben Ordner (nur fuer das Polygon).
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dingle_hub_check as hub  # noqa: E402

UA = "geo-lod-dingle-probe/0.6 (Research Squirrel Engineers; florian.thiery@leiza.de)"
API = "https://api.neotomadb.org/v2.0"
SITE = 36418
DATASETS = {
    65226: "pollen", 65236: "pollen", 65224: "plant macrofossil",
    65225: "charcoal", 65235: "charcoal", 65223: "loss-on-ignition",
    65234: "loss-on-ignition", 65222: "geochronologic",
}


def get(path, tries=3):
    url = API + path
    for i in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            print(f"    HTTP {e.code} fuer {url}")
            return {}
    return {}


def find_key(obj, key):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                found.append(v)
            found += find_key(v, key)
    elif isinstance(obj, list):
        for v in obj:
            found += find_key(v, key)
    return found


def first_coord(geo):
    """(lat, lon) aus GeoJSON-String/-Dict (Point oder Polygon-Schwerpunkt der Ecken)."""
    if isinstance(geo, str):
        try:
            geo = json.loads(geo)
        except ValueError:
            return None
    if not isinstance(geo, dict):
        return None
    c = geo.get("coordinates")
    pts = []

    def walk(x):
        if isinstance(x, list) and len(x) == 2 and all(isinstance(v, (int, float)) for v in x):
            pts.append(x)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(c)
    if not pts:
        return None
    return (sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    ap.add_argument("--win-from", type=float, default=1550.0)
    ap.add_argument("--win-to", type=float, default=1250.0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    print(f"1) Site {SITE}")
    s = get(f"/data/sites/{SITE}")
    (out / "neotoma_site_36418.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    geos = find_key(s, "geography") or find_key(s, "geom")
    coord = first_coord(geos[0]) if geos else None
    print(f"  Name: {(find_key(s, 'sitename') or ['?'])[0]}; Hoehe: {(find_key(s, 'altitude') or ['?'])[0]} m")
    print(f"  Koordinate (lat, lon): {coord}")
    if coord:
        print(f"  Abstand zu Dingle (Stadt, Wikidata 52.143/-10.2768): {hub.haversine_km(coord, (52.143, -10.2768)):.1f} km")
        print("\n  Polygon Corkaguiny (OSM) ...")
        try:
            rel, rings = hub.barony_rings(out / "corkaguiny_rings.json")
        except Exception as e:  # Overpass faellt oft aus; der Rest soll trotzdem laufen
            print(f"  Polygon nicht verfuegbar ({e}); Polygon-Test uebersprungen.")
            rings = None
        if rings:
            print(f"  Kilmore im Polygon Corkaguiny: {hub.in_any(coord, rings)}")
    else:
        print("  Keine Koordinate lesbar, siehe neotoma_site_36418.json")

    rows = []
    print(f"\n2) Datensaetze, Fenster {a.win_from:.0f}-{a.win_to:.0f} BP")
    for did, dtype in DATASETS.items():
        print(f"\n  --- dataset {did} ({dtype}) ---")
        r = get(f"/data/downloads/{did}")
        (out / f"neotoma_dataset_{did}.json").write_text(json.dumps(r), encoding="utf-8")
        if not r.get("data"):
            print("    keine Daten, Antwort-Schluessel:", list(r.keys()))
            continue
        ds_meta = find_key(r, "dataset")
        if ds_meta and isinstance(ds_meta[0], dict):
            d0 = ds_meta[0]
            for k in ("datasetname", "doi", "datasetnotes", "database"):
                if d0.get(k):
                    print(f"    {k}: {str(d0[k])[:160]}")
        chrons = []
        for lst in find_key(r, "chronologies"):
            chrons += lst if isinstance(lst, list) else []
        for c in chrons:
            if isinstance(c, dict):
                print(f"    Chronologie {c.get('chronologyid')}: name={c.get('chronologyname')} "
                      f"agemodel={c.get('agemodel')} agetype={c.get('agetype')} "
                      f"default={c.get('isdefault')} range={c.get('ageboundyounger')}..{c.get('ageboundolder')}")
        samples = []
        for lst in find_key(r, "samples"):
            samples += lst if isinstance(lst, list) else []
        print(f"    Proben: {len(samples)}")
        if not samples:
            continue
        depths = [x.get("depth") for x in samples if isinstance(x, dict) and x.get("depth") is not None]
        if depths:
            print(f"    Tiefe: {min(depths)} .. {max(depths)} {(find_key(samples[0], 'units') or [''])[0] if False else ''}")
        with_ages = [x for x in samples if isinstance(x, dict) and x.get("ages")]
        print(f"    Proben mit Alterseintraegen: {len(with_ages)}")
        if not with_ages:
            print("    Schluessel einer Probe:", sorted(samples[0].keys()))
            continue
        by_chron = {}
        for smp in with_ages:
            for ag in smp["ages"]:
                if not isinstance(ag, dict) or ag.get("age") is None:
                    continue
                key = ag.get("chronologyid")
                by_chron.setdefault(key, []).append(
                    (smp.get("sampleid"), smp.get("depth"), float(ag["age"]), ag.get("ageolder"), ag.get("ageyounger")))
                rows.append([did, dtype, smp.get("sampleid"), smp.get("depth"), key,
                             ag.get("agetype"), ag["age"], ag.get("ageolder"), ag.get("ageyounger")])
        for key, vals in by_chron.items():
            win = [v for v in vals if a.win_to <= v[2] <= a.win_from]
            print(f"    Chronologie {key}: {len(vals)} Proben, {min(v[2] for v in vals):.0f} .. "
                  f"{max(v[2] for v in vals):.0f}; im Fenster: {len(win)}")
            for v in sorted(win, key=lambda t: t[2]):
                print(f"       Tiefe {v[1]}  Alter {v[2]:.0f}  (+/- {v[3]} / {v[4]})")
        time.sleep(1)

    path = out / "kilmore_samples.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["dataset", "type", "sample", "depth", "chronology", "agetype", "age", "ageolder", "ageyounger"])
        w.writerows(rows)
    print(f"\n  -> {path} ({len(rows)} Zeilen)")


if __name__ == "__main__":
    main()
