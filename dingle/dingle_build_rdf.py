#!/usr/bin/env python3
"""Dingle-Strang, Schritt 7: RDF-Prototyp aus den CSVs der Probe-Skripte.

Liest Dingle/data/*.csv (und optional corkaguiny_rings.json), schreibt nach Dingle/data/rdf/:
  dingle_proto.ttl    Prototyp-Graph (CIDOC CRM, GeoSPARQL, DCAT, PROV)
  dingle_shapes.ttl   SHACL-Shapes (Gate)
  dingle_queries.rq   Testfragen ueber Orts-Hub und Zeitfenster
und fuehrt SHACL und die Testfragen aus, wenn rdflib und pyshacl installiert sind.

Prinzipien: nichts wird behauptet, was die Laeufe nicht gezeigt haben. Ob Kilmore im Hub
liegt, wird nur gesetzt, wenn das Polygon (corkaguiny_rings.json) vorliegt. Der Prototyp
liegt unter http://w3id.org/geo-lod/dingle/ und ist noch nicht an die geo-lod-Ontologie
angeglichen (S4). Pollen-Alter sind Punktwerte ohne Unsicherheit (Neotoma liefert keine).
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS as DCT, OWL, PROV, RDF, RDFS, SKOS, XSD

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dingle_hub_check as hub  # noqa: E402  (Haversine, Punkt-im-Polygon)

CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
GEO = Namespace("http://www.opengis.net/ont/geosparql#")
DCAT = Namespace("http://www.w3.org/ns/dcat#")
SH = Namespace("http://www.w3.org/ns/shacl#")
WD = Namespace("http://www.wikidata.org/entity/")
GL = Namespace("http://w3id.org/geo-lod/")
DGL = Namespace("http://w3id.org/geo-lod/dingle/")
FW = Namespace("http://w3id.org/fw_ontology/")

WIN_FROM, WIN_TO = 1550, 1250            # BP, AD 400-700 (Arbeitsfenster, grob)
DINGLE_TOWN = (52.143, -10.2768)          # Wikidata Q932302
KILMORE = (52.2048, -10.1658)             # Neotoma site 36418
BALLIN = (52.2000, -10.308333)            # EPD/PANGAEA
CRAG = (52.247, -9.445)                   # Wikidata Q1138482 = Wikipedia

# Aus dem Lauf von dingle_hub_check.py (2026-12-16, Polygon OSM 5304974): BALLIN innen, Crag Cave aussen.
HUB_RESULT = {"ballin": True, "crag": False}
# Aus der Konsole von dingle_neotoma_probe.py (2026-12-16), Fensterzaehlung BALLIN (Neotoma dataset 225).
BALLIN_COVERAGE = [("25752", "Barnosky 1988 (uncalibrated 14C yr BP)", 1),
                   ("25753", "CAL BP", 1), ("25754", "Giesecke et al. 2014 (MADCAP)", 0)]
AGE_MODELS = {"50121": "Age (Chron1)", "50122": "Age (Chron2)"}

DATASETS = [  # key, titel, art, site, bezeichner (DOI oder ID)
    ("neotoma-65226", "KLM 1 Pollen", "pollen", "kilmore", "https://doi.org/10.21233/5m40-5571"),
    ("neotoma-65225", "KLM 1 Charcoal", "charcoal", "kilmore", "https://doi.org/10.21233/410j-zs54"),
    ("neotoma-65223", "KLM 1 LOI", "loss-on-ignition", "kilmore", "https://doi.org/10.21233/7fwg-vd39"),
    ("neotoma-65224", "KLM 1 macro fossils", "plant macrofossil", "kilmore", "https://doi.org/10.21233/bf32-hq68"),
    ("neotoma-225", "Pollen profile BALLIN, Ballinloghig Lake, Ireland", "pollen", "ballin",
     "https://doi.org/10.1594/PANGAEA.738988"),
    ("sisal-v3-entity-196", "SISAL v3 entity CC3 (Crag Cave stalagmite)", "speleothem d18O/d13C", "crag-cave",
     "sisal_v3:entity_id=196"),
    ("neotoma-65222", "KLM 1 geochronology (14C dates)", "geochronology", "kilmore", "neotoma:dataset_id=65222"),
    ("tephrabase-1292", "Tephrabase: tephra layers at Ballygisheen Bog", "tephra", "ballygisheen",
     "https://www.tephrabase.org/cgi-bin/tbase_euro_teph1.pl?site=1292"),
]
CC_BY4 = "http://creativecommons.org/licenses/by/4.0/"
CC_BYNC3 = "https://creativecommons.org/licenses/by-nc/3.0/"
NEOTOMA_POLICY = ("Licence taken from the Neotoma Data Policy v.2025, section 2 (CC BY 4.0 for all data in Neotoma; "
                  "EPD adds citation wording in Appendix 2). Not read from a per-dataset licence field. Checked 2026-12-16.")
LICENSES = {  # dataset key: (Lizenz-IRI, Beleg)
    "neotoma-65222": (CC_BY4, NEOTOMA_POLICY),
    "neotoma-65226": (CC_BY4, NEOTOMA_POLICY), "neotoma-65225": (CC_BY4, NEOTOMA_POLICY),
    "neotoma-65223": (CC_BY4, NEOTOMA_POLICY), "neotoma-65224": (CC_BY4, NEOTOMA_POLICY),
    "neotoma-225": (CC_BYNC3, "Licence of the PANGAEA record 10.1594/PANGAEA.738988 (CC-BY-NC-3.0), checked 2026-12-16. "
                    "The same pollen profile in Neotoma (dataset 225) falls under the Neotoma Data Policy (CC BY 4.0); "
                    "the more restrictive PANGAEA licence is recorded here."),
    "tephrabase-1292": ("https://www.tephrabase.org/terms.html",
                        "Not a Creative Commons licence: Tephrabase terms of use (checked 2026-12-16): (c) School of GeoSciences, "
                        "University of Edinburgh; free for academic or research use, citation of Tephrabase and the original sources "
                        "required, no commercial use without permission; redistribution not addressed."),
    "sisal-v3-entity-196": (CC_BY4, "SISALv3, Oxford Research Archive, 10.5287/ora-2nanwp4rk, licence 'CC Attribution (CC BY)', "
                            "checked 2026-12-16."),
}

SITES = {  # key: (label, coord, externe Kennungen)
    "kilmore": ("Kilmore Townland (Neotoma site 36418)", KILMORE, []),
    "ballin": ("Ballinloghig Lake (Neotoma site 223)", BALLIN, []),
    "crag-cave": ("Crag Cave (SISAL site 98)", CRAG, [WD["Q1138482"]]),
    "ballygisheen": ("Ballygisheen Bog (Tephrabase site 1292)", (51.9667, -9.9), []),
}
# Tephralagen von Ballygisheen laut Tephrabase (Seitenabruf 2026-12-16): Name, lokaler Name, Tiefe in m, Eruptionsjahr AD
TEPHRA = [("Hekla 1947", "BGB-14-15", 0.14, 0.15, 1947), ("Hekla 1104", "BGB-83-84", 0.83, 0.84, 1104)]


def readcsv(p):
    p = Path(p)
    if not p.exists():
        print(f"  (fehlt: {p})")
        return []
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def year_lit(age_bp):
    y = int(round(1950 - float(age_bp)))
    return Literal(f"{y:04d}" if y >= 0 else f"-{abs(y):04d}", datatype=XSD.gYear)


def add_point_place(g, iri, label, coord):
    g.add((iri, RDF.type, CRM.E53_Place))
    g.add((iri, RDFS.label, Literal(label, lang="en")))
    geom = URIRef(str(iri).replace("/place/", "/geometry/"))
    g.add((iri, GEO.hasGeometry, geom))
    g.add((geom, RDF.type, GEO.Geometry))
    g.add((geom, GEO.asWKT, Literal(f"POINT({coord[1]} {coord[0]})", datatype=GEO.wktLiteral)))


def build(indir, rings):
    g = Graph()
    for p, ns in (("crm", CRM), ("geo", GEO), ("dcat", DCAT), ("dct", DCT), ("prov", PROV), ("skos", SKOS),
                  ("owl", OWL), ("wd", WD), ("geolod", GL), ("dgl", DGL), ("fw", FW)):
        g.bind(p, ns)

    # ---- kleine Ontologie: eigene Klassen haengen an CRM-Ankern ----
    for cls, parent, label, defn in (
        (GL.AgeModel, CRM.E29_Design_or_Procedure, "Age model",
         "A procedure that assigns ages to depths of a sediment or speleothem record."),
        (GL.WindowCoverage, CRM.E73_Information_Object, "Window coverage",
         "A statement of how many samples of a dataset fall into a time window under one age model."),
        (GL.WindowStatement, CRM.E13_Attribute_Assignment, "Window statement",
         "The statement that one sample lies inside or outside a time window under one age model; it carries a fwO doubt type."),
        (GL.ProxyAssertion, CRM.E13_Attribute_Assignment, "Proxy assertion",
         "An interpretive claim that a dataset serves as a local or regional proxy for a place."),
        (GL.DatingAssignment, CRM.E13_Attribute_Assignment, "Dating assignment",
         "The assignment of one age to one sample under one age model."),
        (GL.RadiocarbonDate, CRM.E13_Attribute_Assignment, "Radiocarbon date",
         "A laboratory radiocarbon measurement on a dated sample; age in uncalibrated radiocarbon years BP with error."),
    ):
        g.add((cls, RDF.type, OWL.Class))
        g.add((cls, RDFS.subClassOf, parent))
        g.add((cls, RDFS.label, Literal(label, lang="en")))
        g.add((cls, SKOS.definition, Literal(defn, lang="en")))
    # fwO doubt types (individuals of fw:FW_Type): the window is vague, an age may be uncertain, both together are FW
    for t, lab in (("Vagueness", "vagueness"), ("FuzzinessWobbliness", "fuzziness/wobbliness")):
        g.add((FW[t], RDF.type, FW.FW_Type))
        g.add((FW[t], RDF.type, CRM.E55_Type))
        g.add((FW[t], RDFS.label, Literal(lab, lang="en")))
    for t, lab in (("local-proxy-for", "local proxy for"), ("regional-proxy-for", "regional proxy for"),
                   ("regional-time-anchor-for", "regional time anchor for")):
        g.add((DGL["type/" + t], RDF.type, CRM.E55_Type))
        g.add((DGL["type/" + t], RDF.type, SKOS.Concept))
        g.add((DGL["type/" + t], SKOS.prefLabel, Literal(lab, lang="en")))

    # ---- Orts-Hub ----
    hubp = DGL["place/corkaguiny"]
    g.add((hubp, RDF.type, CRM.E53_Place))
    g.add((hubp, RDFS.label, Literal("Corkaguiny (barony, Dingle Peninsula)", lang="en")))
    g.add((hubp, SKOS.exactMatch, WD["Q59419929"]))
    g.add((hubp, SKOS.closeMatch, URIRef("https://www.openstreetmap.org/relation/5304974")))
    if rings:
        wkt = "MULTIPOLYGON(" + ",".join(
            "((" + ", ".join(f"{lon} {lat}" for lat, lon in r) + "))" for r in rings) + ")"
        geom = DGL["geometry/corkaguiny"]
        g.add((hubp, GEO.hasGeometry, geom))
        g.add((geom, RDF.type, GEO.Geometry))
        g.add((geom, GEO.asWKT, Literal(wkt, datatype=GEO.wktLiteral)))
        g.add((geom, PROV.wasDerivedFrom, URIRef("https://www.openstreetmap.org/relation/5304974")))

    # ---- Zeitfenster der Ogham-Nutzung ----
    win = DGL["time/ogham-window"]
    g.add((win, RDF.type, CRM["E52_Time-Span"]))
    g.add((win, RDFS.label, Literal("Working window AD 400-700 (5th-7th c.), coarse", lang="en")))
    g.add((win, CRM.P82a_begin_of_the_begin, year_lit(WIN_FROM)))
    g.add((win, CRM.P82b_end_of_the_end, year_lit(WIN_TO)))
    g.add((win, RDFS.comment, Literal("Author's working window, to be replaced by epigraphic dating.", lang="en")))

    # ---- Ogham-Steine innerhalb des Hubs (aus dem Within-Test) ----
    n_ogham = 0
    seen = set()
    seen_rows = []
    for r in readcsv(indir / "ogham_in_corkaguiny.csv"):
        if r["in_corkaguiny"] != "1":
            continue
        q = r["qid"]
        k = sum(1 for x in seen_rows if x == q)
        seen_rows.append(q)
        if k:
            print(f"  Mehrere Koordinaten in Wikidata: {q} ({r['label']}), Wert {k + 1}: {r['lat']},{r['lon']}")
        seen.add(q)
        n_ogham += 1
        stone = DGL["ogham/" + q]
        pl = DGL["place/ogham-" + q + (f"-{k + 1}" if k else "")]
        g.add((stone, RDF.type, CRM["E22_Human-Made_Object"]))
        g.add((stone, RDFS.label, Literal(r["label"] or q)))
        g.add((stone, OWL.sameAs, WD[q]))
        g.add((stone, CRM.P2_has_type, WD["Q2016147"]))
        g.add((stone, CRM.P53_has_former_or_current_location, pl))
        add_point_place(g, pl, f"Location of {r['label'] or q}", (float(r["lat"]), float(r["lon"])))
        g.add((pl, CRM.P89_falls_within, hubp))
    print(f"  Ogham-Zeilen im Hub: {n_ogham}, verschiedene QIDs: {len(seen)}")

    # ---- Fundorte, Orte, Hub-Beziehung ----
    for key, (lab, coord, ext) in SITES.items():
        s, pl = DGL["site/" + key], DGL["place/" + key]
        g.add((s, RDF.type, CRM.E27_Site))
        g.add((s, RDFS.label, Literal(lab, lang="en")))
        g.add((s, CRM.P53_has_former_or_current_location, pl))
        for e in ext:
            g.add((s, SKOS.exactMatch, e))
        add_point_place(g, pl, "Location of " + lab, coord)
        if key in ("kilmore", "ballygisheen"):
            inside = hub.in_any(coord, rings) if rings else None
        else:
            inside = HUB_RESULT.get("ballin" if key == "ballin" else "crag")
        if inside:
            g.add((pl, CRM.P89_falls_within, hubp))
        print(f"  {key}: im Hub = {inside}")

    # ---- Altersmodelle ----
    models = dict(AGE_MODELS)
    for mid, lab, _ in BALLIN_COVERAGE:
        models[mid] = lab
    for mid, lab in models.items():
        m = DGL["agemodel/neotoma-" + mid]
        g.add((m, RDF.type, GL.AgeModel))
        g.add((m, RDFS.label, Literal(lab, lang="en")))
        g.add((m, DCT.identifier, Literal(f"Neotoma chronology {mid}")))
    sisal_models = {}
    for r in readcsv(indir / "age_window_near_dingle.csv"):
        sisal_models[r["age_model"]] = r
        m = DGL["agemodel/sisal-" + r["age_model"]]
        g.add((m, RDF.type, GL.AgeModel))
        g.add((m, RDFS.label, Literal(r["age_model"], lang="en")))

    # ---- Datensaetze (DCAT) ----
    for key, title, kind, site, ident in DATASETS:
        d = DGL["dataset/" + key]
        g.add((d, RDF.type, DCAT.Dataset))
        g.add((d, RDF.type, CRM.E73_Information_Object))
        g.add((d, DCT.title, Literal(title)))
        g.add((d, DCT.type, Literal(kind)))
        g.add((d, DCT.identifier, URIRef(ident) if ident.startswith("http") else Literal(ident)))
        g.add((d, DCT.spatial, DGL["place/" + site]))
        lic = LICENSES.get(key)
        if lic:
            g.add((d, DCT.license, URIRef(lic[0])))
            g.add((d, SKOS.note, Literal(lic[1], lang="en")))

    # ---- Fensterabdeckung ----
    cov_nodes = {}

    def cov(ds, model_iri, label, n, lo=None, hi=None):
        c = DGL[f"coverage/{ds}-{model_iri.rsplit('/', 1)[-1]}"]
        g.add((c, RDF.type, GL.WindowCoverage))
        g.add((c, RDFS.label, Literal(f"{label}: {n} samples in window", lang="en")))
        g.add((c, CRM.P67_refers_to, DGL["dataset/" + ds]))
        g.add((c, CRM.P67_refers_to, model_iri))
        g.add((c, CRM["P4_has_time-span"], win))
        g.add((c, GL.samplesInWindow, Literal(int(n), datatype=XSD.integer)))
        cov_nodes.setdefault(ds, []).append((c, int(n)))

    for mid, lab, n in BALLIN_COVERAGE:
        cov("neotoma-225", DGL["agemodel/neotoma-" + mid], lab, n)
    for name, r in sisal_models.items():
        cov("sisal-v3-entity-196", DGL["agemodel/sisal-" + name], name, r["n_samples"])

    # ---- Kilmore-Pollen: Proben im Fenster mit konkurrierenden Datierungen ----
    rows = [r for r in readcsv(indir / "kilmore_samples.csv") if r["dataset"] == "65226" and r["age"]]
    in_win = {r["sample"] for r in rows if WIN_TO <= float(r["age"]) <= WIN_FROM}
    per_model = {}
    for r in rows:
        if r["sample"] in in_win:
            s = DGL["sample/neotoma-65226-" + r["sample"]]
            g.add((s, RDF.type, CRM.E18_Physical_Thing))
            g.add((s, RDFS.label, Literal(f"KLM 1 pollen sample, depth {r['depth']} cm", lang="en")))
            g.add((s, GL.depthCm, Literal(str(float(r["depth"])), datatype=XSD.decimal)))
            g.add((s, DCT.isPartOf, DGL["dataset/neotoma-65226"]))
            ts = DGL[f"time/ad-{int(round(1950 - float(r['age']))):04d}"]
            g.add((ts, RDF.type, CRM["E52_Time-Span"]))
            g.add((ts, CRM.P82a_begin_of_the_begin, year_lit(r["age"])))
            g.add((ts, CRM.P82b_end_of_the_end, year_lit(r["age"])))
            a = DGL[f"dating/65226-{r['sample']}-{r['chronology']}"]
            g.add((a, RDF.type, GL.DatingAssignment))
            g.add((a, CRM.P140_assigned_attribute_to, s))
            g.add((a, CRM.P177_assigned_property_of_type, CRM["P4_has_time-span"]))
            g.add((a, CRM.P141_assigned, ts))
            g.add((a, CRM.P33_used_specific_technique, DGL["agemodel/neotoma-" + r["chronology"]]))
            g.add((a, GL.ageBP, Literal(str(float(r["age"])), datatype=XSD.decimal)))
            per_model.setdefault(r["chronology"], set()).add(r["sample"])
    # window statements: one per sample and age model; FW where the age models disagree, vagueness (window edge) where they agree
    by_sample = {}
    for r in rows:
        if r["sample"] in in_win:
            by_sample.setdefault(r["sample"], {})[r["chronology"]] = WIN_TO <= float(r["age"]) <= WIN_FROM
    n_ws = n_flip = 0
    for smp, st in by_sample.items():
        flips = len(set(st.values())) > 1
        n_flip += flips
        for chron, inside in st.items():
            w = DGL[f"window/65226-{smp}-{chron}"]
            g.add((w, RDF.type, GL.WindowStatement))
            g.add((w, CRM.P140_assigned_attribute_to, DGL["sample/neotoma-65226-" + smp]))
            g.add((w, CRM.P141_assigned, win))
            g.add((w, CRM.P33_used_specific_technique, DGL["agemodel/neotoma-" + chron]))
            g.add((w, CRM.P15_was_influenced_by, DGL[f"dating/65226-{smp}-{chron}"]))
            g.add((w, GL.inWindow, Literal(bool(inside), datatype=XSD.boolean)))
            t = FW.FuzzinessWobbliness if flips else FW.Vagueness
            g.add((w, CRM.P2_has_type, t))
            g.add((w, FW.hasType, t))
            n_ws += 1
    print(f"  Kilmore Fensteraussagen: {n_ws}, Proben, die die Seite wechseln: {n_flip}")
    for mid, smp in per_model.items():
        cov("neotoma-65226", DGL["agemodel/neotoma-" + mid], AGE_MODELS.get(mid, mid),
            sum(1 for r in rows if r["chronology"] == mid and WIN_TO <= float(r["age"]) <= WIN_FROM))
    print(f"  Kilmore: {len(in_win)} Proben mit Alter im Fenster in mindestens einem Modell")
    for ds, items in cov_nodes.items():
        differs = len({n for _, n in items}) > 1
        for c, _ in items:
            t = FW.FuzzinessWobbliness if differs else FW.Vagueness
            g.add((c, CRM.P2_has_type, t))
            g.add((c, FW.hasType, t))

    # ---- 14C-Datierungen von Kilmore (Neotoma geochronologic 65222), unkalibriert ----
    c14 = [r for r in readcsv(indir / "kilmore_14c.csv") if r.get("labnumber")]
    for r in c14:
        d = r["depth"]
        smp = DGL[f"sample/neotoma-65222-{d}"]
        g.add((smp, RDF.type, CRM.E18_Physical_Thing))
        g.add((smp, RDFS.label, Literal(f"KLM 1 radiocarbon sample, depth {d} cm", lang="en")))
        g.add((smp, GL.depthCm, Literal(str(float(d)), datatype=XSD.decimal)))
        g.add((smp, DCT.isPartOf, DGL["dataset/neotoma-65222"]))
        c = DGL["c14/" + r["labnumber"]]
        g.add((c, RDF.type, GL.RadiocarbonDate))
        g.add((c, CRM.P140_assigned_attribute_to, smp))
        g.add((c, DCT.identifier, Literal(r["labnumber"])))
        g.add((c, GL.ageBP14C, Literal(str(float(r["geochronage"])), datatype=XSD.decimal)))
        g.add((c, GL.ageError, Literal(str(float(r["geochronerrorolder"])), datatype=XSD.decimal)))
        g.add((c, GL.materialDated, Literal(r.get("geochronmaterialdated", ""))))
        g.add((c, RDFS.comment, Literal(
            "Uncalibrated radiocarbon years BP (" + r.get("agetype", "") + "); not the same scale as cal BP in the age models.",
            lang="en")))
    print(f"  Kilmore 14C: {len(c14)} Datierungen mit Labornummer")
    # ---- kalibrierte Spannen (IntCal20, dingle_kilmore_calibrate.py), falls vorhanden ----
    calf = indir / "kilmore_14c_calibrated.csv"
    n_cal = 0
    if calf.exists():
        for r in readcsv(calf):
            c = DGL["c14/" + r["labnumber"]]
            if (c, RDF.type, GL.RadiocarbonDate) not in g:
                continue
            spans = [tuple(int(x) for x in part.strip().split("-")) for part in r["cal_BP_95"].split(";") if part.strip()]
            old, young = max(b for a, b in spans), min(a for a, b in spans)
            ts = DGL["time/c14-" + r["labnumber"] + "-cal"]
            g.add((ts, RDF.type, CRM["E52_Time-Span"]))
            g.add((ts, RDFS.label, Literal(f"{r['labnumber']} calibrated, 95.4 % outer range (IntCal20)", lang="en")))
            g.add((ts, CRM.P82a_begin_of_the_begin, year_lit(old)))
            g.add((ts, CRM.P82b_end_of_the_end, year_lit(young)))
            g.add((c, GL.hasCalibratedTimeSpan, ts))
            g.add((c, GL.calibratedRangesBP, Literal(r["cal_BP_95"])))
            g.add((c, GL.calibratedMedianBP, Literal(str(float(r["median_cal_BP"])), datatype=XSD.decimal)))
            g.add((c, GL.calibrationCurve, Literal("IntCal20")))
            g.add((c, GL.calibrationMethod, Literal(
                "Simple probability calibration on a 1-year grid, highest-posterior-density ranges; not an OxCal run.", lang="en")))
            g.add((c, GL.overlapsWindow, Literal(old >= WIN_TO and young <= WIN_FROM, datatype=XSD.boolean)))
            n_cal += 1
    print(f"  Kilmore 14C kalibriert: {n_cal} Datierungen" + ("" if n_cal else " (kilmore_14c_calibrated.csv fehlt; dingle_kilmore_calibrate.py laufen lassen)"))

    # ---- Tephra Ballygisheen: datierte Eruptionen als regionale Zeitanker (ausserhalb des Fensters) ----
    for name, local, d0, d1, year in TEPHRA:
        slug = name.lower().replace(" ", "-")
        ev, lay, ts = DGL["event/" + slug], DGL["sample/tephrabase-1292-" + local], DGL[f"time/ad-{year:04d}"]
        g.add((ev, RDF.type, CRM.E5_Event))
        g.add((ev, RDFS.label, Literal(f"Eruption of {name}", lang="en")))
        g.add((ev, CRM["P4_has_time-span"], ts))
        g.add((ts, RDF.type, CRM["E52_Time-Span"]))
        g.add((ts, CRM.P82a_begin_of_the_begin, Literal(f"{year:04d}", datatype=XSD.gYear)))
        g.add((ts, CRM.P82b_end_of_the_end, Literal(f"{year:04d}", datatype=XSD.gYear)))
        g.add((lay, RDF.type, CRM.E18_Physical_Thing))
        g.add((lay, RDFS.label, Literal(f"Tephra layer {local} ({name}), cryptotephra", lang="en")))
        g.add((lay, DCT.isPartOf, DGL["dataset/tephrabase-1292"]))
        g.add((lay, GL.depthCm, Literal(str(d0 * 100), datatype=XSD.decimal)))
        g.add((ev, CRM.P12_occurred_in_the_presence_of, lay))
        g.add((lay, RDFS.comment, Literal(
            "Layer depth range %.2f-%.2f m per Tephrabase; the correlation to the eruption is Tephrabase's, "
            "based on glass geochemistry." % (d0, d1), lang="en")))

    # ---- Proxy-Aussagen (interpretativ, mit Begruendung und Konfidenz) ----
    def assertion(key, ds, site, typ, conf, why):
        a = DGL["assertion/" + key]
        g.add((a, RDF.type, GL.ProxyAssertion))
        g.add((a, CRM.P140_assigned_attribute_to, hubp))
        g.add((a, CRM.P141_assigned, DGL["dataset/" + ds]))
        g.add((a, CRM.P177_assigned_property_of_type, DGL["type/" + typ]))
        dist = hub.haversine_km(DINGLE_TOWN, SITES[site][1])
        g.add((a, GL.distanceKm, Literal(str(round(dist, 1)), datatype=XSD.decimal)))
        g.add((a, GL.confidence, Literal(conf)))
        g.add((a, RDFS.comment, Literal(why, lang="en")))
        g.add((a, DCT.created, Literal("2026-12-16", datatype=XSD.date)))

    assertion("kilmore-pollen", "neotoma-65226", "kilmore", "local-proxy-for", "medium",
              "On the peninsula, window resolved (6-7 samples). Pollen records vegetation and land use, "
              "not climate alone; interpretation rests with the primary authors.")
    assertion("ballin-pollen", "neotoma-225", "ballin", "local-proxy-for", "low",
              "On the peninsula, but the working window holds 0-1 samples under all three age models.")
    assertion("ballygisheen-tephra", "tephrabase-1292", "ballygisheen", "regional-time-anchor-for", "medium",
              "Outside the barony, 32 km from Dingle. Two historically dated eruptions (AD 1104, AD 1947), both far younger "
              "than the Ogham window: no evidence for the window itself. Usable as an independent age check on Kerry "
              "records that reach the last millennium (KLM 1 does). Cryptotephra layers can be discontinuous.")
    assertion("crag-cave-cc3", "sisal-v3-entity-196", "crag-cave", "regional-proxy-for", "low",
              "Outside the barony; 3-7 samples in the window depending on age model. Regional climate "
              "signal only, not a local record.")
    return g


SHAPES = """@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix crm: <http://www.cidoc-crm.org/cidoc-crm/> .
@prefix geo: <http://www.opengis.net/ont/geosparql#> .
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix geolod: <http://w3id.org/geo-lod/> .
@prefix dgl: <http://w3id.org/geo-lod/dingle/> .

dgl:shapes a owl:Ontology ;
  sh:declare [ sh:prefix "crm" ; sh:namespace "http://www.cidoc-crm.org/cidoc-crm/"^^xsd:anyURI ] ,
             [ sh:prefix "dct" ; sh:namespace "http://purl.org/dc/terms/"^^xsd:anyURI ] ,
             [ sh:prefix "dgl" ; sh:namespace "http://w3id.org/geo-lod/dingle/"^^xsd:anyURI ] .

dgl:ProxyAssertionShape a sh:NodeShape ; sh:targetClass geolod:ProxyAssertion ;
  sh:property [ sh:path crm:P140_assigned_attribute_to ; sh:minCount 1 ; sh:maxCount 1 ; sh:class crm:E53_Place ] ;
  sh:property [ sh:path crm:P141_assigned ; sh:minCount 1 ; sh:class dcat:Dataset ] ;
  sh:property [ sh:path crm:P177_assigned_property_of_type ; sh:minCount 1 ; sh:class crm:E55_Type ] ;
  sh:property [ sh:path geolod:distanceKm ; sh:minCount 1 ; sh:datatype xsd:decimal ] ;
  sh:property [ sh:path geolod:confidence ; sh:minCount 1 ; sh:in ( "low" "medium" "high" ) ] ;
  sh:property [ sh:path rdfs:comment ; sh:minCount 1 ]
  .

dgl:LocalProxyShape a sh:NodeShape ; sh:targetClass geolod:ProxyAssertion ; sh:severity sh:Warning ;
  sh:sparql [ a sh:SPARQLConstraint ; sh:prefixes dgl:shapes ;
    sh:message "Local proxy assertion, but the site place is not asserted to fall within the hub place." ;
    sh:select \"\"\"SELECT $this WHERE {
      $this crm:P177_assigned_property_of_type <http://w3id.org/geo-lod/dingle/type/local-proxy-for> ; crm:P141_assigned ?ds .
      ?ds dct:spatial ?pl .
      FILTER NOT EXISTS { ?pl crm:P89_falls_within ?hub } }\"\"\" ] .

dgl:RegionalProxyShape a sh:NodeShape ; sh:targetClass geolod:ProxyAssertion ;
  sh:sparql [ a sh:SPARQLConstraint ; sh:prefixes dgl:shapes ;
    sh:message "Regional proxy assertion, but the site place is asserted to fall within the hub place." ;
    sh:select \"\"\"SELECT $this WHERE {
      $this crm:P177_assigned_property_of_type <http://w3id.org/geo-lod/dingle/type/regional-proxy-for> ; crm:P141_assigned ?ds .
      ?ds dct:spatial ?pl . ?pl crm:P89_falls_within ?hub }\"\"\" ] .

dgl:DatingAssignmentShape a sh:NodeShape ; sh:targetClass geolod:DatingAssignment ;
  sh:property [ sh:path crm:P140_assigned_attribute_to ; sh:minCount 1 ] ;
  sh:property [ sh:path crm:P141_assigned ; sh:minCount 1 ; sh:class crm:E52_Time-Span ] ;
  sh:property [ sh:path crm:P33_used_specific_technique ; sh:minCount 1 ; sh:class geolod:AgeModel ] ;
  sh:property [ sh:path geolod:ageBP ; sh:minCount 1 ; sh:datatype xsd:decimal ] ;
  sh:property [ sh:path geolod:ageUncertainty ; sh:minCount 1 ; sh:severity sh:Warning ;
                sh:message "No age uncertainty given (the source provides point ages only)." ] .

dgl:DatasetShape a sh:NodeShape ; sh:targetClass dcat:Dataset ;
  sh:property [ sh:path dct:title ; sh:minCount 1 ] ;
  sh:property [ sh:path dct:identifier ; sh:minCount 1 ] ;
  sh:property [ sh:path dct:spatial ; sh:minCount 1 ] ;
  sh:property [ sh:path dct:license ; sh:minCount 1 ; sh:severity sh:Warning ;
                sh:message "No licence recorded for this dataset." ] .

dgl:PlaceShape a sh:NodeShape ; sh:targetClass crm:E53_Place ;
  sh:property [ sh:path geo:hasGeometry ; sh:minCount 1 ; sh:severity sh:Warning ;
                sh:message "Place without geometry (hub polygon missing?)." ] .

dgl:RadiocarbonDateShape a sh:NodeShape ; sh:targetClass geolod:RadiocarbonDate ;
  sh:property [ sh:path crm:P140_assigned_attribute_to ; sh:minCount 1 ] ;
  sh:property [ sh:path dct:identifier ; sh:minCount 1 ] ;
  sh:property [ sh:path geolod:ageBP14C ; sh:minCount 1 ; sh:datatype xsd:decimal ] ;
  sh:property [ sh:path geolod:ageError ; sh:minCount 1 ; sh:datatype xsd:decimal ] .

dgl:WindowCoverageShape a sh:NodeShape ; sh:targetClass geolod:WindowCoverage ;
  sh:property [ sh:path geolod:samplesInWindow ; sh:minCount 1 ; sh:datatype xsd:integer ; sh:minInclusive 0 ] ;
  sh:property [ sh:path crm:P67_refers_to ; sh:minCount 2 ] ;
  sh:property [ sh:path crm:P2_has_type ; sh:minCount 1 ; sh:maxCount 1 ;
                sh:in ( <http://w3id.org/fw_ontology/Vagueness> <http://w3id.org/fw_ontology/Uncertainty> <http://w3id.org/fw_ontology/FuzzinessWobbliness> ) ;
                sh:message "A window coverage needs exactly one doubt type (vagueness, uncertainty or fuzziness/wobbliness)." ] .

dgl:WindowStatementShape a sh:NodeShape ; sh:targetClass geolod:WindowStatement ;
  sh:property [ sh:path crm:P140_assigned_attribute_to ; sh:minCount 1 ; sh:maxCount 1 ; sh:class crm:E18_Physical_Thing ] ;
  sh:property [ sh:path crm:P141_assigned ; sh:minCount 1 ; sh:maxCount 1 ; sh:class crm:E52_Time-Span ] ;
  sh:property [ sh:path crm:P33_used_specific_technique ; sh:minCount 1 ; sh:maxCount 1 ; sh:class geolod:AgeModel ;
                sh:message "A window statement must name its age model." ] ;
  sh:property [ sh:path crm:P15_was_influenced_by ; sh:minCount 1 ; sh:class geolod:DatingAssignment ;
                sh:message "A window statement must name the dating it rests on." ] ;
  sh:property [ sh:path geolod:inWindow ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:boolean ] ;
  sh:property [ sh:path crm:P2_has_type ; sh:minCount 1 ; sh:maxCount 1 ;
                sh:in ( <http://w3id.org/fw_ontology/Vagueness> <http://w3id.org/fw_ontology/Uncertainty> <http://w3id.org/fw_ontology/FuzzinessWobbliness> ) ;
                sh:message "A window statement needs exactly one doubt type." ] .

dgl:WindowTypeConsistencyShape a sh:NodeShape ; sh:targetClass geolod:WindowStatement ;
  sh:sparql [ a sh:SPARQLConstraint ; sh:prefixes dgl:shapes ;
    sh:message "Statement typed as vagueness, but another age model puts the same sample on the other side of the window (should be fuzziness/wobbliness)." ;
    sh:select \"\"\"SELECT $this WHERE {
      $this crm:P140_assigned_attribute_to ?s ; <http://w3id.org/geo-lod/inWindow> ?a ; crm:P2_has_type <http://w3id.org/fw_ontology/Vagueness> .
      ?o crm:P140_assigned_attribute_to ?s ; <http://w3id.org/geo-lod/inWindow> ?b . FILTER(?a != ?b) }\"\"\" ] .
"""

QUERIES = {
    "Q1 Ogham-Steine im Hub": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX dgl: <http://w3id.org/geo-lod/dingle/>
SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {
  ?s crm:P2_has_type wd:Q2016147 ; crm:P53_has_former_or_current_location ?p .
  ?p crm:P89_falls_within <http://w3id.org/geo-lod/dingle/place/corkaguiny> . }""",
    "Q2 Proxy-Aussagen und Fensterabdeckung": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX geolod: <http://w3id.org/geo-lod/>
SELECT ?title ?type ?conf ?model ?n WHERE {
  ?a a geolod:ProxyAssertion ; crm:P177_assigned_property_of_type ?t ; crm:P141_assigned ?ds ;
     geolod:confidence ?conf .
  ?t <http://www.w3.org/2004/02/skos/core#prefLabel> ?type .
  ?ds dct:title ?title .
  OPTIONAL { ?c a geolod:WindowCoverage ; crm:P67_refers_to ?ds , ?m ; geolod:samplesInWindow ?n .
             ?m a geolod:AgeModel ; rdfs:label ?model . } }
ORDER BY ?title ?model""",
    "Q3 Konkurrierende Datierungen Kilmore (Tiefen 112 und 116 cm)": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX geolod: <http://w3id.org/geo-lod/>
SELECT ?depth ?model ?ageBP (?ageBP >= 1250 && ?ageBP <= 1550 AS ?inWindow) WHERE {
  ?d a geolod:DatingAssignment ; crm:P140_assigned_attribute_to ?s ; geolod:ageBP ?ageBP ;
     crm:P33_used_specific_technique ?m .
  ?s geolod:depthCm ?depth . ?m rdfs:label ?model .
  FILTER(?depth = 112 || ?depth = 116) }
ORDER BY ?depth ?model""",
    "Q4 14C-Kontrollpunkte um das Fenster (Kilmore, Tiefe 60-180 cm)": """PREFIX geolod: <http://w3id.org/geo-lod/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
SELECT ?lab ?depth ?age14C ?err WHERE {
  ?c a geolod:RadiocarbonDate ; dct:identifier ?lab ; geolod:ageBP14C ?age14C ; geolod:ageError ?err ;
     crm:P140_assigned_attribute_to ?s . ?s geolod:depthCm ?depth .
  FILTER(?depth >= 60 && ?depth <= 180) }
ORDER BY ?depth""",
    "Q5 Regionale Zeitanker (Tephra) und ihre Lage zum Hub": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX geolod: <http://w3id.org/geo-lod/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?ev ?year ?dist ?inHub WHERE {
  ?a a geolod:ProxyAssertion ; crm:P177_assigned_property_of_type <http://w3id.org/geo-lod/dingle/type/regional-time-anchor-for> ;
     crm:P141_assigned ?ds ; geolod:distanceKm ?dist . ?ds dct:spatial ?pl .
  ?lay dct:isPartOf ?ds . ?e crm:P12_occurred_in_the_presence_of ?lay ; rdfs:label ?ev ;
     crm:P4_has_time-span ?t . ?t crm:P82a_begin_of_the_begin ?year .
  OPTIONAL { ?pl crm:P89_falls_within ?h . FILTER(?h = <http://w3id.org/geo-lod/dingle/place/corkaguiny>) }
  BIND(BOUND(?h) AS ?inHub) }
ORDER BY ?year""",
    "Q7 Fensteraussagen nach Zweifel-Typ und Altersmodell": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX geolod: <http://w3id.org/geo-lod/>
SELECT ?type ?model ?inside (COUNT(?w) AS ?n) WHERE {
  ?w a geolod:WindowStatement ; crm:P2_has_type ?t ; crm:P33_used_specific_technique ?m ; geolod:inWindow ?inside .
  ?t rdfs:label ?type . ?m rdfs:label ?model . }
GROUP BY ?type ?model ?inside ORDER BY ?type ?model ?inside""",
    "Q8 Proben, die je nach Altersmodell die Seite des Fensters wechseln": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX geolod: <http://w3id.org/geo-lod/>
SELECT DISTINCT ?label ?depth WHERE {
  ?w1 a geolod:WindowStatement ; crm:P140_assigned_attribute_to ?s ; geolod:inWindow true .
  ?w2 a geolod:WindowStatement ; crm:P140_assigned_attribute_to ?s ; geolod:inWindow false .
  ?s rdfs:label ?label ; geolod:depthCm ?depth . }
ORDER BY ?depth""",
    "Q9 Samples in Fenster je Datensatz und Altersmodell mit Zweifel-Typ": """PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX geolod: <http://w3id.org/geo-lod/>
SELECT ?title ?type (MIN(?n) AS ?lo) (MAX(?n) AS ?hi) WHERE {
  ?c a geolod:WindowCoverage ; crm:P67_refers_to ?ds ; crm:P2_has_type ?t ; geolod:samplesInWindow ?n .
  ?ds dct:title ?title . ?t rdfs:label ?type . }
GROUP BY ?title ?type ORDER BY ?title""",
    "Q6 Kalibrierte 14C-Spannen und Ueberlappung mit dem Ogham-Fenster": """PREFIX geolod: <http://w3id.org/geo-lod/>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
SELECT ?lab ?depth ?medianBP ?ranges ?overlaps WHERE {
  ?c a geolod:RadiocarbonDate ; dct:identifier ?lab ; geolod:calibratedMedianBP ?medianBP ;
     geolod:calibratedRangesBP ?ranges ; geolod:overlapsWindow ?overlaps ;
     crm:P140_assigned_attribute_to ?s . ?s geolod:depthCm ?depth . }
ORDER BY ?depth""",
}


def predict_depth(indir, age_bp=846):
    """Erwartete Tiefe einer Tephralage AD 1104 (846 BP) in KLM 1 unter den beiden Chronologien (Interpolation).
    Nur eine Pruefidee fuer spaetere Cryptotephra-Analysen, kein Befund."""
    rows = [r for r in readcsv(indir / "kilmore_samples.csv") if r["dataset"] == "65226" and r["age"]]
    for chron in sorted({r["chronology"] for r in rows}):
        pts = sorted((float(r["depth"]), float(r["age"])) for r in rows if r["chronology"] == chron)
        for (d0, a0), (d1, a1) in zip(pts, pts[1:]):
            if a0 <= age_bp <= a1 and a1 > a0:
                d = d0 + (d1 - d0) * (age_bp - a0) / (a1 - a0)
                print(f"  Chronologie {chron}: {age_bp} BP (AD {1950 - age_bp}) liegt zwischen {d0:.0f} cm ({a0:.0f} BP) "
                      f"und {d1:.0f} cm ({a1:.0f} BP), interpoliert bei etwa {d:.0f} cm")
                break
        else:
            print(f"  Chronologie {chron}: {age_bp} BP nicht von den Probenaltern umschlossen")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", default=str(Path(__file__).resolve().parent / "data"))
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "rdf"))
    a = ap.parse_args()
    indir, out = Path(a.indir), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cache = indir / "corkaguiny_rings.json"
    rings = None
    if cache.exists():
        rings = [[tuple(p) for p in r] for r in json.loads(cache.read_text(encoding="utf-8"))["rings"]]
        print(f"Polygon aus {cache}")
    else:
        try:
            import dingle_polygon
            rings = [list(r) for r in dingle_polygon.RINGS]
            print("Polygon aus dingle_polygon.py (OSM-Relation 5304974, eingebettet)")
        except ImportError:
            print("Kein Polygon (weder Cache noch dingle_polygon.py): Kilmore wird nicht dem Hub zugeordnet.")

    g = build(indir, rings)
    ttl = out / "dingle_proto.ttl"
    g.serialize(ttl, format="turtle")
    (out / "dingle_shapes.ttl").write_text(SHAPES, encoding="utf-8")
    (out / "dingle_queries.rq").write_text("\n\n".join(f"# {k}\n{v}" for k, v in QUERIES.items()), encoding="utf-8")
    print(f"  -> {ttl} ({len(g)} Tripel)")

    try:
        from pyshacl import validate
    except ImportError:
        print("pyshacl fehlt (pip install pyshacl): SHACL uebersprungen.")
        validate = None
    if validate:
        sg = Graph().parse(data=SHAPES, format="turtle")
        ok, rg, _ = validate(g, shacl_graph=sg, inference="none", advanced=True, allow_warnings=True)
        print(f"\nSHACL conforms: {ok}")
        counts = {}
        for res in rg.subjects(RDF.type, SH.ValidationResult):
            sev = str(rg.value(res, SH.resultSeverity)).rsplit("#", 1)[-1]
            msg = str(rg.value(res, SH.resultMessage))
            counts[(sev, msg)] = counts.get((sev, msg), 0) + 1
        for (sev, msg), n in sorted(counts.items()):
            print(f"  {sev:<9} x{n:<4} {msg}")

    print("\nPruefidee Tephra: erwartete Tiefe von Hekla 1104 in KLM 1 (Interpolation, kein Befund)")
    predict_depth(indir)

    print("\nTestfragen")
    for name, q in QUERIES.items():
        print(f"\n{name}")
        for row in g.query(q):
            print("  " + " | ".join(str(x) for x in row))


if __name__ == "__main__":
    main()
