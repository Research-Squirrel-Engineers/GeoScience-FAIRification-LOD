#!/usr/bin/env python3
"""Dingle-Strang, Schritt 3: Hub-Items pruefen.

Beantwortet drei Fragen, nur lesend, nur Standardbibliothek:
  A) Was steht an den Hub-Kandidaten (P31, P131, P625, P17)?
  B) Auf welche direkten P131-Werte verteilen sich die Ogham-Items im Umkreis?
  C) Wie viele Ogham-Items haben P131 = Dingle Peninsula / Corkaguiny (direkt)?
"""
import argparse
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "geo-lod-dingle-probe/0.3 (Research Squirrel Engineers; florian.thiery@leiza.de)"
SPARQL = "https://query.wikidata.org/sparql"
HUBS = {
    "Q1127558": "Dingle Peninsula", "Q59419929": "Corkaguiny (barony)",
    "Q932302": "Dingle (town)", "Q184469": "County Kerry",
    "Q1138482": "Crag Cave", "Q1049626": "Castleisland (town)",
    "Q60553722": "Castleisland (civil parish)", "Q33281263": "Lough Adoon",
    "Q65328397": "Ballinloghig (townland)",
}


def sparql(q, tries=4):
    url = SPARQL + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    for i in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read().decode("utf-8"))
            v = d["head"]["vars"]
            return v, [[b.get(x, {}).get("value", "") for x in v] for b in d["results"]["bindings"]]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            raise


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
    ap.add_argument("--radius", type=float, default=60.0)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    a = ap.parse_args()
    out = Path(a.out)
    center = f'"Point({a.lon} {a.lat})"^^geo:wktLiteral'

    print("A) Hub-Kandidaten")
    vals = " ".join(f"wd:{q}" for q in HUBS)
    v, r = sparql(f"""
SELECT ?item ?itemLabel ?p31Label ?p131Label ?coord ?p17Label WHERE {{
  VALUES ?item {{ {vals} }}
  OPTIONAL {{ ?item wdt:P31 ?p31 . }}
  OPTIONAL {{ ?item wdt:P131 ?p131 . }}
  OPTIONAL {{ ?item wdt:P625 ?coord . }}
  OPTIONAL {{ ?item wdt:P17 ?p17 . }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}} ORDER BY ?item""")
    seen = {}
    for it, lab, p31, p131, coord, p17 in r:
        d = seen.setdefault(it.rsplit("/", 1)[-1], {"lab": lab, "p31": set(), "p131": set(), "coord": coord, "p17": set()})
        d["p31"].add(p31); d["p131"].add(p131); d["p17"].add(p17)
        d["coord"] = d["coord"] or coord
    for q, d in seen.items():
        print(f"  {q:<11} {d['lab']:<28} P31={sorted(x for x in d['p31'] if x)} "
              f"P131={sorted(x for x in d['p131'] if x)} P625={'ja' if d['coord'] else 'NEIN'}")
    write_csv(out / "wikidata_hubs.csv", v, r)

    print("\nB) Direkte P131-Werte der Ogham-Items im Umkreis (Top 20)")
    v, r = sparql(f"""
SELECT ?admin ?adminLabel (COUNT(DISTINCT ?item) AS ?n) WHERE {{
  SERVICE wikibase:around {{
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:center {center} .
    bd:serviceParam wikibase:radius "{a.radius}" .
  }}
  ?item wdt:P31/wdt:P279* wd:Q2016147 .
  ?item wdt:P131 ?admin .
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}} GROUP BY ?admin ?adminLabel ORDER BY DESC(?n) LIMIT 200""")
    for adm, lab, n in r[:20]:
        print(f"  {adm.rsplit('/', 1)[-1]:<12} {lab:<32} n={n}")
    write_csv(out / "wikidata_ogham_direct_admins.csv", v, r)

    print("\nC) Ogham-Items mit direktem P131 = Dingle Peninsula oder Corkaguiny")
    v, r = sparql(f"""
SELECT ?admin (COUNT(DISTINCT ?item) AS ?n) WHERE {{
  VALUES ?admin {{ wd:Q1127558 wd:Q59419929 }}
  ?item wdt:P31/wdt:P279* wd:Q2016147 .
  ?item wdt:P131 ?admin .
}} GROUP BY ?admin""")
    print("  " + (", ".join(f"{x[0].rsplit('/', 1)[-1]}: {x[1]}" for x in r) or "keine"))
    write_csv(out / "wikidata_ogham_peninsula_direct.csv", v, r)


if __name__ == "__main__":
    main()
