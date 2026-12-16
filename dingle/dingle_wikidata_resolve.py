#!/usr/bin/env python3
"""Dingle-Strang, Schritt 2: Wikidata-Knoten finden, ueber die Ogham und Geoscience zusammenlaufen.

Fragt (nur lesend) die Wikidata-API und den SPARQL-Endpoint ab:
  1. Kandidaten-QIDs fuer Orte/Objekte        (--skip-search ueberspringt das)
  2. Ogham-Steine (Q2016147 inkl. Unterklassen) im Umkreis, mit direkten P131-Werten
  3. Gemeinsame Verwaltungs-Vorfahren: leichte Abfragen, Aggregation in Python
  4. Wikidata-Objekte mit Koordinaten in der Naehe von Crag Cave
Schreibt CSVs nach --out. Nur Standardbibliothek. 5xx/429 werden wiederholt.
"""
import argparse
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

UA = "geo-lod-dingle-probe/0.2 (Research Squirrel Engineers; florian.thiery@leiza.de)"
API = "https://www.wikidata.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"

TERMS = [
    "Dingle Peninsula", "Corca Dhuibhne", "Corkaguiny", "Dingle", "An Daingean",
    "County Kerry", "Castleisland", "Crag Cave", "Ballinloghig", "Ballintaggart",
    "Ogham stone", "Dingle Bay", "Mount Brandon", "Lough Adoon", "Kilmore", "Kerry",
]


def get(url, params, tries=4):
    full = url + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        req = urllib.request.Request(full, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                wait = 5 * (i + 1)
                print(f"    HTTP {e.code}, neuer Versuch in {wait} s ...")
                time.sleep(wait)
                continue
            raise
    return {}


def search(term):
    d = get(API, {"action": "wbsearchentities", "search": term, "language": "en",
                  "limit": 6, "format": "json", "type": "item"})
    return [(x["id"], x.get("label", ""), x.get("description", "")) for x in d.get("search", [])]


def sparql(q):
    d = get(SPARQL, {"query": q, "format": "json"})
    vars_ = d["head"]["vars"]
    rows = [[b.get(v, {}).get("value", "") for v in vars_] for b in d["results"]["bindings"]]
    return vars_, rows


def qid(uri):
    return uri.rsplit("/", 1)[-1]


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {path} ({len(rows)} Zeilen)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, default=52.1409)
    ap.add_argument("--lon", type=float, default=-10.2686)
    ap.add_argument("--radius", type=float, default=60.0, help="km fuer Ogham-Suche")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    ap.add_argument("--skip-search", action="store_true", help="Schritt 1 ueberspringen")
    a = ap.parse_args()
    out = Path(a.out)
    center = f'"Point({a.lon} {a.lat})"^^geo:wktLiteral'

    if not a.skip_search:
        print("1) QID-Kandidaten")
        rows = []
        for t in TERMS:
            for q_, lab, desc in search(t):
                rows.append([t, q_, lab, desc])
                print(f"  {t:<18} {q_:<12} {lab} - {desc}")
            time.sleep(0.5)
        write_csv(out / "wikidata_candidates.csv", ["term", "qid", "label", "description"], rows)

    print("\n2) Ogham-Steine im Umkreis")
    q = f"""
SELECT ?item ?itemLabel ?coord ?admin ?adminLabel WHERE {{
  SERVICE wikibase:around {{
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:center {center} .
    bd:serviceParam wikibase:radius "{a.radius}" .
  }}
  ?item wdt:P31/wdt:P279* wd:Q2016147 .
  OPTIONAL {{ ?item wdt:P131 ?admin . }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,ga". }}
}} ORDER BY ?itemLabel"""
    v, r = sparql(q)
    items = {x[0] for x in r}
    print(f"  {len(items)} Ogham-Items (mit P625) im Umkreis von {a.radius:.0f} km")
    write_csv(out / "wikidata_ogham_near_dingle.csv", v, r)

    print("\n3) Gemeinsame P131-Vorfahren (Aggregation in Python)")
    admin_items = defaultdict(set)          # direkte P131-Werte -> Items
    label = {}
    for it, _, _, adm, adm_l in r:
        if adm:
            admin_items[adm].add(it)
            label[adm] = adm_l
    items_of = defaultdict(set)             # Vorfahr (inkl. direkter Wert) -> Items
    for adm, its in admin_items.items():
        items_of[adm] |= its
    admins = sorted(admin_items)
    for i in range(0, len(admins), 60):
        chunk = admins[i:i + 60]
        vals = " ".join(f"<{u}>" for u in chunk)
        qa = f"""
SELECT ?a ?anc ?ancLabel WHERE {{
  VALUES ?a {{ {vals} }}
  ?a wdt:P131+ ?anc .
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,ga". }}
}}"""
        try:
            _, ra = sparql(qa)
        except urllib.error.HTTPError as e:
            print(f"    Chunk {i // 60 + 1} uebersprungen (HTTP {e.code})")
            continue
        for a_, anc, anc_l in ra:
            items_of[anc] |= admin_items[a_]
            label[anc] = anc_l
        time.sleep(1)
    ranked = sorted(items_of.items(), key=lambda kv: -len(kv[1]))
    rows3 = [[u, label.get(u, ""), len(its)] for u, its in ranked]
    for u, lab, n in rows3[:15]:
        print(f"  {qid(u):<12} {lab:<32} n={n}")
    write_csv(out / "wikidata_ogham_ancestors.csv", ["ancestor", "label", "n_ogham_items"], rows3)

    print("\n4) Wikidata-Objekte mit Koordinaten um Crag Cave (5 km)")
    q = """
SELECT ?item ?itemLabel ?itemDescription ?coord WHERE {
  SERVICE wikibase:around {
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:center "Point(-9.445 52.247)"^^geo:wktLiteral .
    bd:serviceParam wikibase:radius "5" .
  }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,ga". }
  FILTER(CONTAINS(LCASE(?itemLabel), "crag") || CONTAINS(LCASE(?itemLabel), "castleisland"))
}"""
    v, r4 = sparql(q)
    for x in r4:
        print(f"  {qid(x[0]):<12} {x[1]} - {x[2]}")
    write_csv(out / "wikidata_near_crag_cave.csv", v, r4)


if __name__ == "__main__":
    main()
