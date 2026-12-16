#!/usr/bin/env python3
"""Kilmore: 14C-Datierungen aus Neotoma (geochronologic dataset 65222) auslesen.

Nimmt zuerst Dingle/data/neotoma_dataset_65222.json (schreibt dingle_kilmore_probe.py), sonst Abruf der API.
Schreibt Dingle/data/kilmore_14c.csv (alle gefundenen Datierungen) und gibt die Struktur aus, falls nichts
gefunden wird, damit das Skript angepasst werden kann. Nur Standardbibliothek.
"""
import argparse
import csv
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.neotomadb.org/v2.0"
UA = "geo-lod-dingle/0.1 (research; florian.thiery@leiza.de)"
URLS = ["/data/downloads/{d}", "/data/geochronologies/{d}", "/data/geochronologies?datasetid={d}",
        "/data/datasets/{d}/geochronologies"]
LAB_KEYS = ("labnumber", "lab_number", "labid", "lab")
AGE_KEYS = ("age", "agevalue", "geochronage", "radiocarbonage")
ERR_KEYS = ("errorolder", "erroryounger", "error", "uncertainty", "ageolder", "ageyounger")


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(5 * (i + 1))
                continue
            print(f"    HTTP {e.code} fuer {url}")
            return None
        except (urllib.error.URLError, ValueError) as e:
            print(f"    Fehler {e} fuer {url}")
            return None


def walk(o, path=""):
    """Alle Dicts mit einem Labornummer-Schluessel; erbt Tiefe und Material vom Eltern-Dict."""
    out = []

    def rec(x, ctx):
        if isinstance(x, dict):
            low = {k.lower(): v for k, v in x.items()}
            c = dict(ctx)
            for k in ("depth", "thickness", "samplename", "sampleid", "material", "materialdated", "taxon"):
                if k in low and not isinstance(low[k], (dict, list)):
                    c[k] = low[k]
            if any(k in low for k in LAB_KEYS):
                row = dict(c)
                for k, v in low.items():
                    if not isinstance(v, (dict, list)):
                        row[k] = v
                out.append(row)
            for v in x.values():
                rec(v, c)
        elif isinstance(x, list):
            for v in x:
                rec(v, ctx)

    rec(o, {})
    return out


def shape(o, depth=0, maxd=4):
    pad = "  " * depth
    if isinstance(o, dict) and depth < maxd:
        for k, v in list(o.items())[:12]:
            print(f"{pad}{k}: {type(v).__name__}" + (f" ({len(v)})" if hasattr(v, '__len__') and not isinstance(v, str) else ""))
            shape(v, depth + 1, maxd)
    elif isinstance(o, list) and o and depth < maxd:
        print(f"{pad}[0] von {len(o)}:")
        shape(o[0], depth + 1, maxd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", type=int, default=65222)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    a = ap.parse_args()
    out = Path(a.out)
    local = out / f"neotoma_dataset_{a.dataset}.json"
    rows, src = [], None
    if local.exists():
        d = json.loads(local.read_text(encoding="utf-8"))
        rows, src = walk(d), str(local)
        print(f"Lokal gelesen: {local} -> {len(rows)} Datierungen")
        if not rows:
            print("Struktur der lokalen Datei:")
            shape(d)
    if not rows:
        for u in URLS:
            url = API + u.format(d=a.dataset)
            print("Abruf", url)
            d = get(url)
            if d is None:
                continue
            (out / f"neotoma_geochron_{a.dataset}.json").write_text(json.dumps(d), encoding="utf-8")
            rows, src = walk(d), url
            print(f"  -> {len(rows)} Datierungen")
            if rows:
                break
            shape(d)
    if not rows:
        print("\nKeine Datierungen mit Labornummer gefunden. Bitte die obige Struktur einfuegen.")
        return
    seen, uniq = set(), []
    for r in rows:
        key = tuple(sorted((k, str(v)) for k, v in r.items()))
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    if len(uniq) != len(rows):
        print(f"  {len(rows) - len(uniq)} identische Doppelzeilen entfernt")
    rows = uniq
    keys = sorted({k for r in rows for k in r})
    first = [k for k in ("labnumber", "depth", "thickness", "material", "materialdated", "age", "errorolder",
                         "erroryounger", "ageolder", "ageyounger") if k in keys]
    keys = first + [k for k in keys if k not in first]
    path = out / "kilmore_14c.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"  -> {path} ({len(rows)} Zeilen, Quelle {src})")
    print("\nAlle Felder je Datierung (leere ausgelassen):")
    for r in sorted(rows, key=lambda r: float(r.get("depth") or 0)):
        print("  ", {k: v for k, v in r.items() if v not in (None, "")})


if __name__ == "__main__":
    main()
