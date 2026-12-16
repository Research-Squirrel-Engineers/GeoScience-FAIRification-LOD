#!/usr/bin/env python3
"""Dingle-Strang, Schritt 4: geometrischer Orts-Hub, Koordinaten-Check, BALLIN-Altersmodell.

Nur Standardbibliothek, nur lesend. Drei Teile:
  A) Baronie Corkaguiny (Wikidata Q59419929) als Polygon aus OpenStreetMap (Overpass,
     Tag wikidata=Q59419929). Zaehlt, wie viele Ogham-Items aus Wikidata im Polygon liegen.
  B) Koordinaten-Check: Crag Cave (Wikidata vs. SISAL/Wikipedia), Ballinloghig vs. BALLIN,
     Lage von Crag Cave und BALLIN gegen das Polygon.
  C) PANGAEA/EPD-Profil BALLIN (doi 10.1594/PANGAEA.738988): Spalten, Altersangaben,
     Proben im Fenster AD 400-700.
"""
import argparse
import csv
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "geo-lod-dingle-probe/0.4 (Research Squirrel Engineers; florian.thiery@leiza.de)"
SPARQL = "https://query.wikidata.org/sparql"
OVERPASS = "https://overpass-api.de/api/interpreter"
PANGAEA = "https://doi.pangaea.de/10.1594/PANGAEA.738988?format=textfile"
BARONY_QID = "Q59419929"
BALLIN = (52.2000, -10.308333)       # lat, lon laut PANGAEA/EPD
CRAG_SISAL = (52.247, -9.445)        # Wikipedia, 52 deg 14' 49" N 9 deg 26' 42" W


def fetch(url, data=None, accept="application/json", tries=4, timeout=180):
    for i in range(tries):
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": accept})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(6 * (i + 1))
                continue
            raise
    return ""


def sparql(q):
    url = SPARQL + "?" + urllib.parse.urlencode({"query": q, "format": "json"})
    d = json.loads(fetch(url))
    v = d["head"]["vars"]
    return [{x: b.get(x, {}).get("value", "") for x in v} for b in d["results"]["bindings"]]


def parse_point(wkt):
    m = re.match(r"Point\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s*\)", wkt or "")
    return (float(m.group(2)), float(m.group(1))) if m else None   # (lat, lon)


def haversine_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def stitch(ways):
    """Setzt Wege (Listen von (lat, lon)) zu geschlossenen Ringen zusammen."""
    pool = [list(w) for w in ways if len(w) > 1]
    rings = []
    while pool:
        ring = pool.pop(0)
        progress = True
        while progress and ring[0] != ring[-1]:
            progress = False
            for i, w in enumerate(pool):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[::-1][1:]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[::-1][:-1] + ring
                else:
                    continue
                pool.pop(i)
                progress = True
                break
        rings.append(ring)
    return rings


def inside(pt, ring):
    """Ray casting; pt und ring als (lat, lon)."""
    y, x = pt
    c = False
    n = len(ring)
    for i in range(n):
        y1, x1 = ring[i]
        y2, x2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            if x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
    return c


def in_any(pt, rings):
    return any(inside(pt, r) for r in rings)


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {path} ({len(rows)} Zeilen)")


OVERPASS_MIRRORS = [OVERPASS, "https://overpass.kumi.systems/api/interpreter",
                    "https://overpass.private.coffee/api/interpreter"]


def overpass(q):
    last = None
    for url in OVERPASS_MIRRORS:
        try:
            return json.loads(fetch(url, data=urllib.parse.urlencode({"data": q}).encode(), tries=2))
        except (urllib.error.URLError, ValueError) as e:
            last = e
            print(f"    Overpass {url.split('/')[2]} fehlgeschlagen: {e}")
    raise RuntimeError(f"Alle Overpass-Server fehlgeschlagen: {last}")


def barony_rings(cache=None):
    """Polygon der Baronie; mit cache (Pfad) wird es nach dem ersten Erfolg lokal gespeichert."""
    if cache and Path(cache).exists():
        c = json.loads(Path(cache).read_text(encoding="utf-8"))
        print(f"  Polygon aus Cache: {cache}")
        return c["rel"], [[tuple(p) for p in r] for r in c["rings"]]
    try:
        import dingle_polygon
        print("  Polygon aus dingle_polygon.py (eingebettet, OSM 5304974)")
        return dingle_polygon.REL, [list(r) for r in dingle_polygon.RINGS]
    except ImportError:
        pass
    bbox = "51.7,-11.0,52.6,-9.6"
    attempts = [
        (f"wikidata {BARONY_QID}", f'rel["wikidata"="{BARONY_QID}"];'),
        ("Name Corkaguiny / Corca Dhuibhne",
         f'rel["boundary"]["name"~"^(Corkaguiny|Corcaguiny|Corca Dhuibhne)$"]({bbox});'),
        ("name:en/name:ga",
         f'rel["boundary"]["name:en"~"Corkaguiny|Corca Dhuibhne"]({bbox});'
         f'rel["boundary"]["name:ga"~"Corca Dhuibhne"]({bbox});'),
        ("wikidata Q1127558 (Halbinsel)", 'rel["wikidata"="Q1127558"];'),
    ]
    for label, sel in attempts:
        q = f"[out:json][timeout:120];({sel});out geom;"
        d = overpass(q)
        rels = d.get("elements", [])
        print(f"  Versuch '{label}': {len(rels)} Relation(en)")
        for rel in rels:
            tags = rel.get("tags", {})
            outer = [[(p["lat"], p["lon"]) for p in m["geometry"]]
                     for m in rel.get("members", [])
                     if m.get("type") == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
            rings = stitch(outer)
            print(f"    rel {rel['id']} name={tags.get('name')} admin_level={tags.get('admin_level')} "
                  f"boundary={tags.get('boundary')} Ringe={len(rings)}")
            if rings:
                if cache:
                    Path(cache).parent.mkdir(parents=True, exist_ok=True)
                    Path(cache).write_text(json.dumps(
                        {"rel": {"id": rel["id"], "tags": rel.get("tags", {})}, "rings": rings}),
                        encoding="utf-8")
                    print(f"    Polygon gespeichert: {cache}")
                return rel, rings
        time.sleep(3)
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, default=52.1409)
    ap.add_argument("--lon", type=float, default=-10.2686)
    ap.add_argument("--radius", type=float, default=60.0)
    ap.add_argument("--win-from", type=float, default=1550.0)
    ap.add_argument("--win-to", type=float, default=1250.0)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    a = ap.parse_args()
    out = Path(a.out)

    # ---------- A) Polygon und Ogham-Test ----------
    print("A) Baronie Corkaguiny als Polygon (OSM, Overpass)")
    rel, rings = barony_rings(out / "corkaguiny_rings.json")
    if not rel:
        print(f"  Keine OSM-Relation mit wikidata={BARONY_QID} gefunden. Teil A uebersprungen.")
        rings = None
    else:
        tags = rel.get("tags", {})
        closed = sum(1 for r in rings if r[0] == r[-1])
        print(f"  OSM-Relation {rel['id']}  name={tags.get('name')}  admin_level={tags.get('admin_level')}")
        print(f"  Ringe: {len(rings)} (davon geschlossen: {closed})")
        if closed < len(rings):
            print("  WARNUNG: nicht alle Ringe geschlossen, Ergebnis mit Vorsicht lesen.")
        center = f'"Point({a.lon} {a.lat})"^^geo:wktLiteral'
        rows = sparql(f"""
SELECT DISTINCT ?item ?itemLabel ?coord WHERE {{
  SERVICE wikibase:around {{
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:center {center} .
    bd:serviceParam wikibase:radius "{a.radius}" .
  }}
  ?item wdt:P31/wdt:P279* wd:Q2016147 .
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,ga". }}
}}""")
        res = []
        for r in rows:
            pt = parse_point(r["coord"])
            if pt:
                res.append([r["item"].rsplit("/", 1)[-1], r["itemLabel"], pt[0], pt[1], int(in_any(pt, rings))])
        n_in = sum(x[4] for x in res)
        print(f"  Ogham-Items im Umkreis: {len(res)}; davon im Polygon Corkaguiny: {n_in}; ausserhalb: {len(res) - n_in}")
        write_csv(out / "ogham_in_corkaguiny.csv", ["qid", "label", "lat", "lon", "in_corkaguiny"], res)

    # ---------- B) Koordinaten-Check ----------
    print("\nB) Koordinaten-Check")
    wd = {r["item"].rsplit("/", 1)[-1]: parse_point(r["coord"]) for r in sparql("""
SELECT ?item ?coord WHERE { VALUES ?item { wd:Q1138482 wd:Q65328397 wd:Q1127558 wd:Q932302 wd:Q59419929 }
  ?item wdt:P625 ?coord . }""")}
    for q_, lab in (("Q1138482", "Crag Cave"), ("Q65328397", "Ballinloghig (townland)"),
                    ("Q1127558", "Dingle Peninsula"), ("Q932302", "Dingle (town)"),
                    ("Q59419929", "Corkaguiny")):
        print(f"  Wikidata {q_:<10} {lab:<24} {wd.get(q_)}")
    if wd.get("Q1138482"):
        print(f"  Crag Cave: Wikidata vs. Wikipedia/SISAL-Naehe: {haversine_km(wd['Q1138482'], CRAG_SISAL):.2f} km Abstand")
    if wd.get("Q65328397"):
        print(f"  Ballinloghig (townland) vs. BALLIN (EPD-Koordinate): {haversine_km(wd['Q65328397'], BALLIN):.2f} km Abstand")
    if rings:
        print(f"  BALLIN im Polygon Corkaguiny:  {in_any(BALLIN, rings)}")
        print(f"  Crag Cave im Polygon Corkaguiny: {in_any(CRAG_SISAL, rings)}")
    print(f"  Distanz Dingle (Stadt) -> BALLIN: {haversine_km((a.lat, a.lon), BALLIN):.1f} km; "
          f"-> Crag Cave: {haversine_km((a.lat, a.lon), CRAG_SISAL):.1f} km")

    # ---------- C) BALLIN-Altersmodell ----------
    print("\nC) PANGAEA/EPD BALLIN")
    txt = fetch(PANGAEA, accept="text/plain")
    raw = out / "pangaea_738988_BALLIN.txt"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text(txt, encoding="utf-8")
    print(f"  -> {raw} ({len(txt)} Zeichen)")
    if "*/" in txt:
        head, body = txt.split("*/", 1)
    else:
        head, body = "", txt
    for line in head.splitlines():
        if re.match(r"\s*(Comment|Event|Coverage|Parameter|Size|Citation|Reference)", line, re.I):
            print("  | " + line.strip()[:200])
    lines = [l for l in body.splitlines() if l.strip()]
    if not lines:
        print("  Kein Datenteil gefunden. Rohdatei oben ansehen.")
        return
    cols = lines[0].split("\t")
    print(f"  Spalten: {len(cols)}; Datenzeilen: {len(lines) - 1}")
    print("  Erste Spalten: " + " | ".join(cols[:8]))
    age_idx = [i for i, c in enumerate(cols) if re.search(r"\bage\b", c, re.I)]
    if not age_idx:
        print("  Keine Spalte mit 'Age' im Namen. Rohdatei pruefen (Tiefen statt Alter?).")
        return
    i = age_idx[0]
    unit = cols[i]
    scale = 1000.0 if re.search(r"ka\s*BP", unit, re.I) else 1.0
    ages = []
    for l in lines[1:]:
        f = l.split("\t")
        try:
            ages.append(float(f[i]) * scale)
        except (ValueError, IndexError):
            pass
    ages = sorted(set(ages))
    print(f"  Altersspalte: '{unit}' -> {len(ages)} verschiedene Alterswerte, "
          f"{min(ages):.0f} .. {max(ages):.0f} BP (falls Einheit ka BP erkannt, sonst unveraendert)")
    win = [x for x in ages if a.win_to <= x <= a.win_from]
    print(f"  Proben im Fenster {a.win_from:.0f}-{a.win_to:.0f} BP: {len(win)}"
          + (f" ({min(win):.0f} .. {max(win):.0f})" if win else ""))


if __name__ == "__main__":
    main()
