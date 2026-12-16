#!/usr/bin/env python3
"""Probe: Welche SISAL-v3-Hoehlen/Entities liegen im Umkreis der Dingle-Halbinsel?

Schritt 1 des Dingle-Strangs. Liest nur (SELECT), schreibt CSVs nach --out.
Altersabdeckung je Entity und je Altersmodell (lin_interp, lin_reg, bchron,
bacon, oxcal, copra, stalage), dazu Anzahl d18O-/d13C-Messwerte.
"""
import argparse
import csv
import os
import sys
from pathlib import Path

import psycopg2


def haversine_sql(lat_col, lon_col):
    return (
        f"2*6371.0088*asin(sqrt(power(sin(radians({lat_col}-%(lat)s)/2),2)"
        f"+cos(radians(%(lat)s))*cos(radians({lat_col}))"
        f"*power(sin(radians({lon_col}-%(lon)s)/2),2)))"
    )


def columns(cur, table):
    cur.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema='public' AND lower(table_name)=lower(%s) ORDER BY ordinal_position",
        (table,),
    )
    return [r[0] for r in cur.fetchall()]


def pick(cols, *candidates):
    low = {c.lower(): c for c in cols}
    for cand in candidates:
        if cand.lower() in low:
            return low[cand.lower()]
    return None


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {path} ({len(rows)} Zeilen)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=5435)
    ap.add_argument("--dbname", default="sisal_v3")
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--lat", type=float, default=52.1409, help="Dingle (Stadt)")
    ap.add_argument("--lon", type=float, default=-10.2686)
    ap.add_argument("--radius", type=float, default=200.0, help="km")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "data"))
    ap.add_argument("--win-from", type=float, default=1550.0, help="Fenster Beginn, Jahre BP (AD 400)")
    ap.add_argument("--win-to", type=float, default=1250.0, help="Fenster Ende, Jahre BP (AD 700)")
    a = ap.parse_args()

    conn = psycopg2.connect(
        host=a.host, port=a.port, dbname=a.dbname, user=a.user,
        password=os.environ.get("PGPASSWORD"),
    )
    conn.set_session(readonly=True)
    cur = conn.cursor()
    out = Path(a.out)

    site_cols = columns(cur, "site")
    ent_cols = columns(cur, "entity")
    if not site_cols or not ent_cols:
        sys.exit("Tabellen site/entity nicht gefunden - falsche Datenbank?")
    lat, lon = pick(site_cols, "latitude"), pick(site_cols, "longitude")
    s_id, s_name = pick(site_cols, "site_id"), pick(site_cols, "site_name")
    s_geo = pick(site_cols, "geology")
    e_id, e_name = pick(ent_cols, "entity_id"), pick(ent_cols, "entity_name")
    e_site = pick(ent_cols, "site_id")
    e_o = pick(ent_cols, "d18O_measurements")
    e_c = pick(ent_cols, "d13C_measurements")
    e_type = pick(ent_cols, "speleothem_type")

    params = {"lat": a.lat, "lon": a.lon, "r": a.radius}
    dist = haversine_sql(f"s.{lat}", f"s.{lon}")

    # 1) Hoehlen im Umkreis
    sel_geo = f", s.{s_geo}" if s_geo else ""
    cur.execute(
        f"SELECT s.{s_id}, s.{s_name}, s.{lat}, s.{lon}, round(({dist})::numeric,1) AS dist_km"
        f"{sel_geo} FROM site s WHERE {dist} <= %(r)s ORDER BY dist_km, s.{s_id}",
        params,
    )
    sites = cur.fetchall()
    print(f"\nHoehlen im Umkreis von {a.radius:.0f} km um ({a.lat}, {a.lon}): {len(sites)}")
    for r in sites:
        print(f"  site {r[0]:>4}  {r[1]:<30} {r[4]:>7} km")
    write_csv(out / "sites_near_dingle.csv",
              ["site_id", "site_name", "latitude", "longitude", "dist_km"]
              + ([s_geo] if s_geo else []), sites)
    if not sites:
        print("Nichts gefunden: --radius erhoehen.")
        return

    ids = tuple(r[0] for r in sites)

    # 2) Entities je Hoehle
    extra = "".join(f", e.{c}" for c in (e_type, e_o, e_c) if c)
    cur.execute(
        f"SELECT e.{e_site}, e.{e_id}, e.{e_name}{extra} FROM entity e "
        f"WHERE e.{e_site} IN %s ORDER BY e.{e_site}, e.{e_id}", (ids,))
    ents = cur.fetchall()
    print(f"\nEntities: {len(ents)}")
    for e in ents:
        print("  " + " | ".join(str(x) for x in e))
    write_csv(out / "entities_near_dingle.csv",
              ["site_id", "entity_id", "entity_name"]
              + [c for c in (e_type, e_o, e_c) if c], ents)
    ent_ids = tuple(e[1] for e in ents)
    names = {e[1]: e[2] for e in ents}

    sc_cols, sm_cols = columns(cur, "sisal_chronology"), columns(cur, "sample")
    sm_sample, sm_ent = pick(sm_cols, "sample_id"), pick(sm_cols, "entity_id")
    sc_sample = pick(sc_cols, "sample_id")

    # 3) Altersabdeckung je Entity und je Altersmodell (Spalten *_age)
    age_cols = [c for c in sc_cols if c.lower().endswith("_age")]
    if age_cols and sc_sample and sm_sample and sm_ent:
        print("\nAltersabdeckung je Altersmodell (Jahre BP, n = Proben mit Alter):")
        rows = []
        for col in age_cols:
            cur.execute(
                f"SELECT sm.{sm_ent}, count(sc.{col}), min(sc.{col}), max(sc.{col}) "
                f"FROM sample sm JOIN sisal_chronology sc ON sc.{sc_sample}=sm.{sm_sample} "
                f"WHERE sm.{sm_ent} IN %s AND sc.{col} IS NOT NULL "
                f"GROUP BY sm.{sm_ent} ORDER BY sm.{sm_ent}", (ent_ids,))
            for ent, n, lo, hi in cur.fetchall():
                rows.append([ent, col, n, lo, hi])
                print(f"  entity {ent:>4} {str(names.get(ent))[:20]:<20} {col:<16} n={n:>5}  "
                      f"{float(lo):>8.0f} .. {float(hi):>8.0f}")
        write_csv(out / "age_coverage_near_dingle.csv",
                  ["entity_id", "age_model", "n_ages", "age_min_BP", "age_max_BP"], rows)
    else:
        print("\nAltersspalten nicht gefunden:", sc_cols)

    # 4) Messwerte je Entity
    for tab, label in (("d18o", "d18O"), ("d13c", "d13C")):
        tc = columns(cur, tab)
        t_sample = pick(tc, "sample_id")
        if tc and t_sample and sm_sample and sm_ent:
            cur.execute(
                f"SELECT sm.{sm_ent}, count(*) FROM sample sm JOIN {tab} t "
                f"ON t.{t_sample}=sm.{sm_sample} WHERE sm.{sm_ent} IN %s "
                f"GROUP BY sm.{sm_ent} ORDER BY sm.{sm_ent}", (ent_ids,))
            res = cur.fetchall()
            print(f"\n{label}-Messwerte je Entity: " + ", ".join(f"{e}: {n}" for e, n in res))
            write_csv(out / f"{label}_counts_near_dingle.csv", ["entity_id", "n"], res)

    # 5) Zeitfenster der Ogham-Nutzung (Standard: 1550-1250 BP = AD 400-700)
    if age_cols and sc_sample and sm_sample and sm_ent:
        print(f"\nProben im Fenster {a.win_from:.0f}-{a.win_to:.0f} BP "
              f"(AD {1950 - a.win_from:.0f}-{1950 - a.win_to:.0f}):")
        rows = []
        for col in age_cols:
            cur.execute(
                f"SELECT sm.{sm_ent}, count(*), min(sc.{col}), max(sc.{col}) "
                f"FROM sample sm JOIN sisal_chronology sc ON sc.{sc_sample}=sm.{sm_sample} "
                f"WHERE sm.{sm_ent} IN %s AND sc.{col} BETWEEN %s AND %s "
                f"GROUP BY sm.{sm_ent} ORDER BY sm.{sm_ent}",
                (ent_ids, a.win_to, a.win_from))
            res = cur.fetchall()
            if not res:
                print(f"  {col:<16} keine Proben im Fenster")
            for ent, n, lo, hi in res:
                rows.append([ent, col, n, lo, hi])
                print(f"  entity {ent:>4} {col:<16} n={n:>3}  {float(lo):>6.0f} .. {float(hi):>6.0f} BP")
        write_csv(out / "age_window_near_dingle.csv",
                  ["entity_id", "age_model", "n_samples", "age_min_BP", "age_max_BP"], rows)

    conn.close()


if __name__ == "__main__":
    main()
