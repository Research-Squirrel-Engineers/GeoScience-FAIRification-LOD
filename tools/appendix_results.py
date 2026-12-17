"""Fuehrt die drei SPARQL-Queries aus Appendix B lokal aus und schreibt kurze Ergebnisausschnitte.
Aufruf (Repo-Root):  py -I tools/appendix_results.py . [out_dir]
Zweck: reproduziert die Ergebnisausschnitte B.1 bis B.3 im Appendix B des deRSE26-Papers (drei SPARQL-Queries, unveraendert).
Schreibt appendix_results.md und appendix_results.csv (je Query ein Block). Aendert nichts im Repo."""
import sys, glob, os, csv, re
import rdflib

if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")   # Windows consoles

repo = sys.argv[1] if len(sys.argv) > 1 else "."
out = sys.argv[2] if len(sys.argv) > 2 else "."
G = rdflib.Graph()
for f in sorted(glob.glob(os.path.join(repo, "*", "rdf", "*.ttl"))):
    G.parse(f)

P = """PREFIX geolod: <http://w3id.org/geo-lod/>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
"""
Q1 = P + """SELECT ?obs ?age ?raw ?savgol ?method ?window ?order ?source WHERE {
  ?obs a geolod:IceCoreObservation ;
       sosa:resultTime ?age ; sosa:hasSimpleResult ?raw ;
       geolod:smoothedValue_savgol ?savgol ;
       geolod:smoothingMethod_savgol ?method ;
       prov:wasDerivedFrom ?source .
  ?method geolod:windowSize ?window ; geolod:polyOrder ?order .
}"""
Q2 = P + """SELECT ?site ?label ?wkt ?isArch ?isUnesco ?wikidata WHERE {
  ?site a geolod:Cave ; rdfs:label ?label ;
        geo:hasGeometry / geo:asWKT ?wkt .
  BIND(EXISTS { ?site a geolod:ArchaeologicalCaveSite } AS ?isArch)
  BIND(EXISTS { ?site geolod:isUNESCOWorldHeritage true } AS ?isUnesco)
  OPTIONAL { ?site owl:sameAs ?wikidata }
}"""
Q3 = P + """SELECT ?f ?label ?wkt ?isArch
       (GROUP_CONCAT(DISTINCT ?st; SEPARATOR="|") AS ?stypes)
       (SAMPLE(?cl) AS ?certainty) WHERE {
  ?f a geolod:CIFindspot ; rdfs:label ?label ;
     geo:hasGeometry / geo:asWKT ?wkt .
  OPTIONAL { ?f geolod:hasSpatialType ?st }
  OPTIONAL { ?f geolod:hasCertaintyLevel ?cl }
  BIND(EXISTS { ?f a geolod:CIArchaeologicalSite } AS ?isArch)
} GROUP BY ?f ?label ?wkt ?isArch"""

def run(q):
    res = G.query(q)
    vs = [str(v) for v in res.vars]
    return vs, [[("" if c is None else c) for c in r] for r in res]

def short(c):
    s = str(c)
    s = s.replace("http://fuzzy-sl.squirrel.link/ontology/", "fuzzy:").replace("http://w3id.org/geo-lod/", "geolod:").replace("http://www.wikidata.org/entity/", "wd:")
    m = re.search(r"POINT\s*\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)", s)
    if m: s = "POINT(%.2f %.2f)" % (float(m.group(1)), float(m.group(2)))
    if isinstance(c, rdflib.Literal):
        try:
            v = c.toPython()
            if isinstance(v, float): s = "%.4g" % v
        except Exception: pass
    return s

blocks = []
vs, rows = run(Q1); n1 = len(rows)
rows.sort(key=lambda r: (float(r[1]), str(r[0])))
blocks.append(("B.1 lineage", n1, "first 36 by age", vs, rows[:36]))

vs, rows = run(Q2); n2 = len(rows)
key = lambda r: str(r[1])
t = lambda r, i: str(r[i]).lower() == "true"
seen = set(); unesco = []
for r in sorted([r for r in rows if t(r, 4) and str(r[5])], key=key):
    if str(r[5]) in seen: continue
    seen.add(str(r[5])); unesco.append(r)
unesco = unesco[:4]
archwd = sorted([r for r in rows if t(r, 3) and not t(r, 4) and str(r[5])], key=key)[:2]
blocks.append(("B.2 SISAL caves", n2, "4 UNESCO World Heritage caves, 2 further archaeological caves, all linked to Wikidata", vs, unesco + archwd))

vs, rows = run(Q3); n3 = len(rows)
good = lambda r: str(r[5]).endswith("high") and "UnknownCategory" not in str(r[4])
arch = sorted([r for r in rows if t(r, 3) and good(r)], key=lambda r: str(r[1]))
arch = arch[:3]
other = sorted([r for r in rows if not t(r, 3) and good(r)], key=lambda r: str(r[1]))
other = other[:3]
blocks.append(("B.3 CI findspots", n3, "3 archaeological, 3 maar sites, all high certainty", vs, arch + other))

os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "appendix_results.md"), "w", encoding="utf-8") as m, \
     open(os.path.join(out, "appendix_results.csv"), "w", encoding="utf-8", newline="") as c:
    w = csv.writer(c)
    for title, n, sel, vs, rows in blocks:
        note = "%d of %d results shown (%s)" % (len(rows), n, sel)
        m.write("## %s: %s\n\n| %s |\n|%s\n" % (title, note, " | ".join(vs), "---|" * len(vs)))
        w.writerow(["# %s: %s" % (title, note)]); w.writerow(vs)
        for r in rows:
            m.write("| " + " | ".join(short(x) for x in r) + " |\n"); w.writerow([short(x) for x in r])
        m.write("| " + " | ".join(["[...]"] * len(vs)) + " |\n\n"); w.writerow(["[...]"] * len(vs))
print(open(os.path.join(out, "appendix_results.md"), encoding="utf-8").read())
