#!/usr/bin/env python3
"""Kilmore: 14C-Datierungen mit IntCal20 kalibrieren und gegen die Neotoma-Chronologien legen.

Liest  Dingle/data/kilmore_14c.csv  (dingle_kilmore_14c.py) und kilmore_samples.csv (Chron1/Chron2, cal BP).
Kurve: Dingle/data/intcal20.14c  -- fehlt sie, wird sie von intcal.org geladen (Fallback: Download im Browser,
https://intcal.org/curves/intcal20.14c, Datei nach Dingle\\data\\ legen).
Methode: einfache Wahrscheinlichkeitskalibrierung (Normalverteilung, Fehler = Messfehler und Kurvenfehler quadratisch),
Ein-Jahres-Raster, HPD-Bereiche 68,3 % und 95,4 %. Das ist keine OxCal-Rechnung; fuer eine Publikation OxCal/rbacon nutzen.
Schreibt Dingle/data/kilmore_14c_calibrated.csv. Nur Standardbibliothek plus numpy.
"""
import argparse
import csv
import math
import urllib.request
from pathlib import Path

import numpy as np

URL = "https://intcal.org/curves/intcal20.14c"


def load_curve(path):
    if not path.exists():
        print(f"IntCal20 laden: {URL}")
        req = urllib.request.Request(URL, headers={"User-Agent": "geo-lod-dingle/0.1"})
        with urllib.request.urlopen(req, timeout=120) as r:
            path.write_bytes(r.read())
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        p = [x for x in line.replace(",", " ").split() if x]
        try:
            rows.append([float(x) for x in p[:3]])
        except ValueError:
            continue
    a = np.array(sorted(rows))
    if len(a) < 100:
        raise SystemExit(f"{path}: zu wenige Kurvenzeilen ({len(a)}); ist das die IntCal20-Datei (cal BP, 14C BP, Sigma)?")
    return a


def calibrate(curve, age, err):
    grid = np.arange(0, 8001)  # cal BP, 1-Jahres-Raster
    mu = np.interp(grid, curve[:, 0], curve[:, 1])
    cs = np.interp(grid, curve[:, 0], curve[:, 2])
    s2 = err ** 2 + cs ** 2
    p = np.exp(-((age - mu) ** 2) / (2 * s2)) / np.sqrt(s2)
    return grid, p / p.sum()


def hpd(grid, p, level):
    order = np.argsort(-p)
    cum = np.cumsum(p[order])
    keep = np.sort(grid[order[: int(np.searchsorted(cum, level)) + 1]])
    ranges, start, prev = [], keep[0], keep[0]
    for y in keep[1:]:
        if y != prev + 1:
            ranges.append((start, prev))
            start = y
        prev = y
    ranges.append((start, prev))
    return ranges


def fmt(ranges):
    return "; ".join(f"{a}-{b}" for a, b in ranges)


def _ad(y):
    return f"AD {y}" if y > 0 else f"{1 - y} BC"


def fmt_ad(ranges):
    return "; ".join(f"{_ad(1950 - b)}-{_ad(1950 - a)}" for a, b in ranges)


def chron_age(pts, depth):
    d = [x[0] for x in pts]
    if depth < d[0] or depth > d[-1]:
        return None
    return float(np.interp(depth, d, [x[1] for x in pts]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", default=str(Path(__file__).resolve().parent / "data"))
    a = ap.parse_args()
    d = Path(a.indir)
    curve = load_curve(d / "intcal20.14c")
    c14 = [r for r in csv.DictReader(open(d / "kilmore_14c.csv", encoding="utf-8")) if r.get("labnumber")]
    samples = [r for r in csv.DictReader(open(d / "kilmore_samples.csv", encoding="utf-8"))
               if r["dataset"] == "65226" and r["age"]]
    chrons = {}
    for r in samples:
        chrons.setdefault(r["chronology"], []).append((float(r["depth"]), float(r["age"])))
    for k in chrons:
        chrons[k].sort()
    out = []
    print("Kalibrierung IntCal20 (Wahrscheinlichkeitsmethode, 1-Jahres-Raster)\n")
    for r in sorted(c14, key=lambda x: float(x["depth"])):
        age, err, depth = float(r["geochronage"]), float(r["geochronerrorolder"]), float(r["depth"])
        g, p = calibrate(curve, age, err)
        r68, r95 = hpd(g, p, 0.683), hpd(g, p, 0.954)
        med = int(g[np.searchsorted(np.cumsum(p), 0.5)])
        row = {"labnumber": r["labnumber"], "depth_cm": depth, "c14_age": age, "c14_err": err,
               "cal_BP_95": fmt(r95), "cal_AD_95": fmt_ad(r95), "cal_BP_68": fmt(r68), "median_cal_BP": med}
        line = f"{r['labnumber']}  {depth:>5.0f} cm  {age:.0f} +/- {err:.0f} 14C BP  ->  95,4 %: {fmt(r95)} cal BP ({fmt_ad(r95)}), Median {med}"
        for k, pts in sorted(chrons.items()):
            ca = chron_age(pts, depth)
            if ca is None:
                row[f"chron_{k}_BP"] = ""
                row[f"chron_{k}_in_95"] = ""
                continue
            inside = any(x <= ca <= y for x, y in r95)
            row[f"chron_{k}_BP"] = round(ca)
            row[f"chron_{k}_in_95"] = inside
            line += f"\n      Chronologie {k}: {ca:.0f} cal BP an dieser Tiefe, im 95,4-%-Bereich: {'ja' if inside else 'NEIN'}"
        print(line)
        out.append(row)
    fn = d / "kilmore_14c_calibrated.csv"
    with open(fn, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"\n-> {fn}")
    print("Hinweis: Torf-Bulkdatierungen (peat bulk); Reservoir-/Altersoffset-Effekte sind nicht berücksichtigt.")


if __name__ == "__main__":
    main()
