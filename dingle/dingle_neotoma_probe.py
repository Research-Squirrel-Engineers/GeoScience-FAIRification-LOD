#!/usr/bin/env python3
"""Dingle-Strang, Schritt 5: Neotoma (hostet die EPD-Daten) nach Dingle-Pollenprofilen und Altersmodellen fragen.

Nur Standardbibliothek, nur lesend. Drei Teile:
  1. Alle Neotoma-Sites in einer Box um die Dingle-Halbinsel, mit Datensatztypen
  2. Sites mit Namen Ballinloghig / Kilmore / Adoon / Camclaun
  3. Fuer jeden gefundenen Pollen-Datensatz: Download, Altersmodelle, Proben im Fenster AD 400-700
Speichert Roh-JSON nach --out. Antwortstruktur wird defensiv gelesen und bei Abweichung angezeigt.
"""
import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "geo-lod-dingle-probe/0.5 (Research Squirrel Engineers; florian.thiery@leiza.de)"
API = "https://api.neotomadb.org/v2.0"
# minLon, minLat, maxLon, maxLat um die Halbinsel
BBOX = "-10.80,52.05,-9.85,52.40"
NAMES = ["Ballinloghig", "Kilmore", "Adoon", "Camclaun", "Dingle"]


def get(path, params=None, tries=3):
    url = API + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    for i in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            print(f"    HTTP {e.code} fuer {url}")
            return {}
    return {}


def find_key(obj, key):
    """Alle Werte zu 'key' in verschachtelten Dicts/Listen."""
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


def site_rows(resp):
    rows = []
    for s in resp.get("data", []) if isinstance(resp, dict) else []:
        rows.append((s.get("siteid"), s.get("sitename"), s.get("geography", "")[:60] if isinstance(s.get("geography"), str) else "",
                     [(c.get("datasetid"), c.get("datasettype")) for c in find_key(s, "collectionunits") for c in (c if isinstance(c, list) else [c])
                      for c in (c.get("datasets", []) if isinstance(c, dict) else [])]))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    ap.add_argument("--win-from", type=float, default=1550.0)
    ap.add_argument("--win-to", type=float, default=1250.0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    sites = {}
    print(f"1) Neotoma-Sites in Box {BBOX} (minLon,minLat,maxLon,maxLat)")
    resp = get("/data/sites", {"loc": BBOX, "limit": 200})
    (out / "neotoma_sites_bbox.json").write_text(json.dumps(resp, indent=1), encoding="utf-8")
    if not resp.get("data"):
        print("  keine Treffer oder Fehler, Antwort-Schluessel:", list(resp.keys()))
    for s in resp.get("data", []):
        sites[s.get("siteid")] = s.get("sitename")
        print(f"  site {s.get('siteid')}: {s.get('sitename')}")

    print("\n2) Suche nach Namen")
    for n in NAMES:
        r = get("/data/sites", {"sitename": n + "%", "limit": 50})
        for s in r.get("data", []):
            sites.setdefault(s.get("siteid"), s.get("sitename"))
            print(f"  '{n}': site {s.get('siteid')}  {s.get('sitename')}")
        time.sleep(0.5)

    print("\n3) Datensaetze je Site")
    ds_ids = []
    for sid, name in sorted(sites.items(), key=lambda kv: str(kv[1])):
        r = get(f"/data/sites/{sid}/datasets")
        for d in r.get("data", []):
            for ds in d.get("site", {}).get("datasets", []) if isinstance(d.get("site"), dict) else []:
                print(f"  site {sid} {name}: dataset {ds.get('datasetid')} ({ds.get('datasettype')})")
                if ds.get("datasettype") in ("pollen", "pollen surface sample") and ds.get("datasettype") == "pollen":
                    ds_ids.append((sid, name, ds.get("datasetid")))
        time.sleep(0.5)

    print(f"\n4) Download der {len(ds_ids)} Pollen-Datensaetze, Alter im Fenster {a.win_from:.0f}-{a.win_to:.0f} BP")
    for sid, name, did in ds_ids:
        r = get(f"/data/downloads/{did}")
        (out / f"neotoma_dataset_{did}.json").write_text(json.dumps(r), encoding="utf-8")
        ages = find_key(r, "ages")
        n_samples = sum(len(x) for x in ages if isinstance(x, list))
        chron = {}
        for lst in ages:
            for ag in lst if isinstance(lst, list) else []:
                if isinstance(ag, dict) and ag.get("age") is not None:
                    chron.setdefault((ag.get("chronologyid"), ag.get("chronologyname"), ag.get("agetype")), []).append(float(ag["age"]))
        print(f"  {name} (dataset {did}): Altersmodelle: {len(chron)}")
        if not chron:
            print("    keine Altersangaben gefunden; Roh-JSON ansehen:", out / f"neotoma_dataset_{did}.json")
        for (cid, cname, atype), vals in chron.items():
            win = [v for v in vals if a.win_to <= v <= a.win_from]
            print(f"    Modell {cid} {cname} [{atype}]: {len(vals)} Proben, {min(vals):.0f} .. {max(vals):.0f}; "
                  f"im Fenster: {len(win)}")
        time.sleep(1)


if __name__ == "__main__":
    main()
