# Übergabe: Dingle-Strang für das ToTh-2027-Abstract

Stand: 2026-12-17. Diese Fassung ersetzt alle früheren Zwischenstände (Annahmen aus der ersten Fassung sind durch die Läufe überholt). Was belegt ist und was Annahme bleibt, steht jeweils dabei.

## 0. Kurzfassung

Station 2 ("geoscience") des Abstracts "Words that Hold the Graph Together" teilte bisher mit Station 1 (Ogham) keine Wikidata- oder OSM-Entität (Campanian Ignimbrite, Italien). Der Dingle-Strang liefert einen echten gemeinsamen **Ort-Hub**: die Baronie Corkaguiny (Wikidata Q59419929, OSM-Relation 5304974). 256 Ogham-Items aus Wikidata liegen darin, ebenso die beiden lokalen Proxys Kilmore und BALLIN. Zwei weitere Proxys liegen bewusst außerhalb und sind als regional gekennzeichnet (Crag Cave, Ballygisheen). Der Hub ist geometrisch (GeoSPARQL within), nicht über Wikidata-P131, weil dort kein Ogham-Item auf Halbinsel- oder Baronie-Ebene eingeordnet ist.

Die Abbildung `figure/dingle_geo_proxies.svg` (PNG daneben) zeigt die Kette und, je Proxy, was er aussagt und was nicht.

Zeitlich gilt: Es gibt keinen belegbaren Zeitbezug zwischen einem einzelnen Stein und einem Proxy. Das Ogham-Fenster AD 400-700 (1550-1250 BP, BP = 1950) ist eine **Arbeitsannahme des Autors**, grob, und kein epigraphischer Befund. "Überlappung" heißt nur Gleichzeitigkeit im Fenster.

## 1. Die Kette (siehe Abbildung)

- Ogham-Stein (E22, Typ Wikidata Q2016147) `P53 has former or current location` Ort (E53) `P89 falls within` Hub Corkaguiny (E53).
- Ogham-Stein `P4 has time-span` Ogham-Fenster (E52, Arbeitsannahme).
- Proxy-Aussage (E13 Attribute Assignment): `P140 assigned attribute to` Hub, `P141 assigned` Datensatz (DCAT), `P177 assigned property of type` Begriff (E55: "local proxy for", "regional proxy for", "regional time anchor for"). Dazu Distanz zu Dingle (Stadt), Begründung und Konfidenz.
- Kein Kausalsatz im Graph. Die Deutung (Klima, Landnutzung) bleibt bei den Primärautoren.

## 2. Der Hub und die Wikidata-Knoten

Verifizierte QIDs: Corkaguiny barony Q59419929 (P131 County Kerry), Dingle Peninsula Q1127558 (P131 County Kerry), Dingle town Q932302, County Kerry Q184469 (P131 Munster), Crag Cave Q1138482 (show cave, Koordinate vorhanden, **P131 fehlt**), Castleisland town Q1049626, Castleisland civil parish Q60553722, Ballinloghig townland Q65328397 (ob das der See BALLIN ist, ist nicht geprüft; der EPD-Punkt liegt 2,6 km von dessen Zentrum), Ogham stone Q2016147.

Befund Wikidata: 546 Ogham-Items mit Koordinate im Umkreis von 60 km um Dingle. Direktes P131: County Kerry 507, County Cork 8, Ratass 1, Coolmagort 1. **Kein Ogham-Item hat P131 = Dingle Peninsula oder Corkaguiny.** Über P131 ist der gemeinsame Hub daher nur County Kerry; Crag Cave ist über P131 gar nicht erreichbar.

Geometrischer Hub: OSM-Relation 5304974 (boundary=barony, 18 geschlossene Ringe, ODbL; trägt kein Wikidata-Tag, nur `logainm:ref=91`, gefunden über den Namen). Das Polygon ist als `Dingle/dingle_polygon.py` eingebettet (Export aus overpass-turbo.eu am 2026-12-16 22:32 UTC, Koordinaten auf 6 Nachkommastellen gerundet). Test: 548 Koordinatenzeilen im 60-km-Umkreis, 257 Zeilen im Polygon, 291 außerhalb. **Die 257 sind Zeilen, nicht Steine: im Polygon liegen 256 verschiedene Ogham-Items.** Ballintaggart Ogham Stones (Q28434821) hat in Wikidata zwei Koordinatenwerte, beide im Polygon. Im Graph bekommt jede Koordinate einen eigenen Ortsknoten.

Kontrollen: BALLIN innen, Kilmore innen, Crag Cave außen, Ballygisheen außen.

## 3. Die vier Proxys: was sie aussagen und was nicht

| Proxy | Lage | Im Fenster AD 400-700 | Sagt aus | Sagt nicht aus |
|---|---|---|---|---|
| **Kilmore KLM 1** (Pollen, Holzkohle, LOI, Makroreste, 14C) | innen, 10,2 km | Pollen 6-7 Proben (Abstand rund 35-40 Jahre), je nach Chronologie; Makroreste 2 | lokale Vegetation, Feuer, organischer Gehalt | Klima allein (Landnutzung mischt sich ein); Alter der Proben: Punktalter ohne Unsicherheit, Fenster beruht auf einer 14C-Datierung plus Interpolation; bei 112 cm uneinig |
| **BALLIN** (Pollen) | innen, 7,1 km | 0-1 Probe, je nach Altersmodell | langfristige lokale Vegetation | irgendetwas über AD 400-700 (Auflösung zu grob; drei Modelle mischen unkalibrierte und kalibrierte Jahre) |
| **Crag Cave CC3** (SISAL) | außen, 57,4 km | 3-7 Proben (d18O/d13C), je nach Altersmodell | regionales Hydroklima-Signal (d18O) | Bedingungen auf Dingle; schon die Probenzahl im Fenster hängt vom Altersmodell ab |
| **Ballygisheen Bog** (Tephra) | außen, 32,4 km | keine; Lagen = Hekla AD 1104 und AD 1947 | datierte Zeitanker für Kerry-Reihen des letzten Jahrtausends; könnte die KLM-1-Chronologien prüfen (nicht geschehen) | irgendetwas über AD 400-700; kein Tephra aus dem Fenster gefunden; Cryptotephra-Lagen können lückenhaft sein |

Distanzen zu Dingle (Stadt, Q932302). Das SISAL-Skript gibt 58,4 km an, weil es vom Mittelpunkt (52,1409 N, -10,2686 E) rechnet.

### Kilmore im Detail

Neotoma Site 36418 "Kilmore Townland" (52,2048 N, -10,1658 E, 140 m). Profil KLM 1: 67 Proben, Tiefe 4-222 cm, 1-3867 BP, Pollen (65226), Holzkohle (65225), LOI (65223), Makroreste (65224, 39 Proben), alle aus demselben Kern. Zwei Chronologien (Neotoma 50121 "Chron1", 50122 "Chron2"), beide kalibrierte Jahre BP, ohne Altersunsicherheit.
- Chron1: 6 Proben im Fenster (Tiefen 116-128 cm, 1308-1542 BP). Chron2: 7 Proben (112-128 cm, 1259-1538 BP).
- Bei 112 cm: Chron1 1241 BP (außerhalb), Chron2 1259 BP (innerhalb). Bei 116 cm: 1308 bzw. 1319 BP (beide innerhalb). Das ist der konkrete Beleg für "konkurrierende Aussagen bleiben nebeneinander".
- KLM 2 (Pollen 65236, Holzkohle 65235, LOI 65234) liegt tiefer (255-285 cm), älter als etwa 3900 BP, nicht im Fenster.

**14C (Dataset 65222, sechs Datierungen an Torf, unkalibrierte 14C-Jahre BP):** 39 cm 460 ± 30 (GrN-20630); 71 cm 980 ± 30 (GrN-20629); **116 cm 1370 ± 45 (GrN-20628)**; 168 cm 2470 ± 70 (GrN-20627); 197 cm 3030 ± 60 (GrN-20626); 208 cm 3300 ± 40 (GrN-20625). Drei weitere Tiefenzeilen (4, 20, 53 cm) haben weder Labornummer noch Alter. Neotoma liefert jede Datierung doppelt (18 Zeilen, 9 verschiedene).
- Die Fenstertiefen (112-128 cm) liegen zwischen den Kontrollpunkten bei 71 und 168 cm. Nur GrN-20628 liegt auf Fenstertiefe. Die Fensterproben stützen sich also auf eine einzige Datierung plus Interpolation.
- Die 14C-Werte aus Neotoma sind unkalibriert; die Kalibrierung steht unten. Nicht belegt ist, welche Datierungen Chron1 und Chron2 verwendet haben.

**Kalibrierung (IntCal20, einfache Wahrscheinlichkeitsmethode, `Dingle/dingle_kilmore_calibrate.py`, Lauf 2026-12-16; keine OxCal-Rechnung, Bulk-Torf, Offset-Effekte nicht berücksichtigt):**

| Tiefe | Lab | 14C BP | kalibriert 95,4 % (cal BP) | Median | Chron1 | Chron2 |
|---|---|---|---|---|---|---|
| 39 cm | GrN-20630 | 460 ± 30 | 479-537 | 510 | 430, außerhalb | 423, außerhalb |
| 71 cm | GrN-20629 | 980 ± 30 | 794-954 (drei Teilbereiche) | 859 | 756, außerhalb | 824, innerhalb |
| **116 cm** | GrN-20628 | 1370 ± 45 | 1177-1352 (Teilbereiche) | 1291 | 1308, innerhalb | 1319, innerhalb |
| 168 cm | GrN-20627 | 2470 ± 70 | 2360-2722 | 2551 | innerhalb | innerhalb |
| 197 cm | GrN-20626 | 3030 ± 60 | 3007-3376 | 3227 | innerhalb | innerhalb |
| 208 cm | GrN-20625 | 3300 ± 40 | 3409-3635 | 3518 | innerhalb | innerhalb |

- Die Fensterdatierung (116 cm) liegt kalibriert bei etwa AD 598-773 und überlappt das Ogham-Fenster (1250-1550 BP) nur im jüngeren Teil; sie ragt über die Fenstergrenze hinaus und kann daher nicht entscheiden, ob die Probe bei 112 cm (Chron1 1241 BP, Chron2 1259 BP) im Fenster liegt. Beide Chronologien sind mit ihr vereinbar.
- Abweichungen: Chron1 liegt bei 71 cm außerhalb der kalibrierten Spanne, Chron2 innerhalb; bei 39 cm liegen beide Chronologien jünger als die Spanne. Welche Datierungen Chron1 und Chron2 verwendet haben, ist nicht belegt; die Abweichung ist ein Befund, die Ursache nicht bekannt.
- Hekla 1104 (846 BP) fällt in die kalibrierte Spanne von 71 cm; erwartete Tiefe laut Interpolation etwa 73 cm (Chron2) bzw. 80 cm (Chron1). Passt besser zu Chron2, nur Plausibilität.

**Tephra als Prüfidee, nicht als Befund:** KLM 1 reicht bis ins letzte Jahrtausend. Eine Cryptotephra-Analyse könnte Hekla AD 1104 (846 BP) als unabhängigen Anker finden und so die Chronologien prüfen. Das Build-Skript interpoliert die erwartete Tiefe (Ausgabe beim Lauf, nur eine Rechnung). Eine solche Analyse für Kilmore wurde nicht gefunden.

### BALLIN im Detail

Neotoma Site 223, Pollen-Dataset 225, 52,2000 N, -10,3083 E. Die PANGAEA-Datei hat keine Altersspalte. Neotoma führt drei Altersmodelle: Barnosky 1988 (unkalibrierte 14C-Jahre BP), 1 Probe im Fenster; CAL BP, 1 Probe; Giesecke et al. 2014 (MADCAP), 0 Proben. EPD sagt "5,5 km NNW von Dingle", gerechnet sind es 7,1 km; die Koordinate ist nur auf einige km genau.

**BALLIN, 14C-Kontrollpunkte (PANGAEA 740183, Age determination of sediment core BALLIN, Datei von Flo am 2026-12-17 gegengelesen):** elf Datierungen, Tiefen 3,125-6,075 m, Alter 4,1-14,0 ka BP (14C-Jahre, Libby-Halbwertszeit, BP = 1950). Die jüngste liegt bei 3,125 m (UB-2698, Sedge peat, 4,10 ± 0,085 ka BP). Die Pollentabelle reicht von 1,00 bis 6,40 m. Über 3,125 m, also für alle Proben jünger als etwa 4100 BP und damit auch für das Fenster, gibt es **keine eigene Datierung**; die Fensteralter von BALLIN sind Extrapolation bzw. Modellannahme. Lizenz der Altersdatei CC-BY-NC-3.0 (Dateikopf). Laut Neotoma-API (Dataset 225) reicht der Datensatz bis hinauf zu 1312 14C BP bzw. 1393 cal BP; die jüngste Probe des BALLIN-Profils liegt damit am oberen Ende der Reihe und im Fenster (1250-1550 BP). Die einzige Fensterprobe in Q2 ist sehr wahrscheinlich diese oberste Probe (Probentiefe nicht geprüft), also 1,9 m über der nächsten Datierung. Die Neotoma-Höhe ist 66 m, PANGAEA nennt 84 m.


### Crag Cave im Detail

SISAL v3, Site 98, Entity 196 (Stalagmit CC3), 145 Proben d18O/d13C, Alter etwa -47 bis 10.100 BP in fünf Altersmodellen. Im Fenster: lin_interp 3, bchron 3, bacon 4, copra 4, oxcal 7; lin_reg und stalage keine. Im Umkreis von 200 km um Dingle liegt in SISAL genau diese eine Höhle.

## 4. Datensätze mit DOI, Kennungen und Lizenz (geprüft 2026-12-16)

Vollständig auch als `data/datasets.csv`. Wo nur die Policy belegt ist, steht das dabei.

| Datensatz | Kennungen | DOI / Zitat | Lizenz |
|---|---|---|---|
| Kilmore KLM 1 Pollen | Neotoma site 36418, dataset 65226 | https://doi.org/10.21233/5m40-5571 | CC BY 4.0 (Neotoma Data Policy v.2025, Abschn. 2; nicht aus einem Lizenzfeld des Datensatzes gelesen) |
| Kilmore KLM 1 Holzkohle | dataset 65225 | https://doi.org/10.21233/410j-zs54 | wie oben |
| Kilmore KLM 1 LOI | dataset 65223 | https://doi.org/10.21233/7fwg-vd39 | wie oben |
| Kilmore KLM 1 Makroreste | dataset 65224 | https://doi.org/10.21233/bf32-hq68 | wie oben |
| Kilmore KLM 2 Pollen / Holzkohle / LOI | datasets 65236 / 65235 / 65234 | 10.21233/ebsj-6b40 / 10.21233/nsrn-2580 / 10.21233/xw5k-zn32 | wie oben |
| Kilmore Geochronologie (14C) | dataset 65222 | **kein DOI** (Neotoma-API leer) | wie oben |
| BALLIN | Neotoma site 223, dataset 225; PANGAEA 738988 | https://doi.org/10.1594/PANGAEA.738988 (Neotoma-API-Feld doi von dataset 225: 10.21233/n30684 und 10.21233/n3d60t, zwei Werte, nicht weiter aufgeschlüsselt); Whitlock, C. L. (2010): Pollen profile BALLIN, Ballinloghig Lake, Ireland. EPD, PANGAEA; Original: Barnosky 1988, Proc. R. Ir. Acad. 88B, 23-37 | **CC BY-NC 3.0** (PANGAEA-Eintrag, geprüft); dieselben Daten in Neotoma unter der Neotoma-Policy (CC BY 4.0); im Graph steht die restriktivere. Neotoma-DOIs siehe links |
| SISALv3, Crag Cave CC3 | SISAL site 98, entity 196 | https://doi.org/10.5287/ora-2nanwp4rk (Oxford Research Archive); Kaushal et al. 2024, ESSD 16, 1933-1963, https://doi.org/10.5194/essd-16-1933-2024 | CC BY 4.0 (ORA-Eintrag, geprüft) |
| Ballygisheen Bog, Tephra | Tephrabase site 1292 | https://www.tephrabase.org/cgi-bin/tbase_euro_teph1.pl?site=1292 | **keine offene Lizenz**: laut https://www.tephrabase.org/terms.html (von Flo im Browser bestätigt) Copyright University of Edinburgh, frei für akademische und Forschungszwecke, Zitierpflicht (Tephrabase und Originalquellen), kommerziell nur mit Erlaubnis; Weitergabe nicht geregelt; Material Dritter bleibt bei den Autoren |

Begleitliteratur: O'Connell und Wolters 2025, Diversity 17(7):456, https://doi.org/10.3390/d17070456 (Kilmore, Lough Adoon, Lough Camclaun). Pilcher, Hall, McCormac 1995, The Holocene 5, https://doi.org/10.1177/095968369500500111 (Hekla 4, 2310 ± 20 BC, als Zeitanker viel zu alt für das Fenster).

## 5. Weitere Proxys (Recherche, nur belegte Befunde)

- **Tephra:** Auf Dingle und im Fenster kein Befund gefunden. Tephrabase führt Ballygisheen Bog (Kerry) mit Hekla 1947 und Hekla 1104.
- **Meeresspiegel:** Für Südwestirland und Kerry nur regionaler Kontext (stetiger relativer Anstieg mit abnehmender Rate in den letzten 2500 Jahren, Carter, Devoy, Shaw; Edwards et al. 2017, https://doi.org/10.1002/jqs.2969; Edwards und Craven 2017, https://doi.org/10.2991/978-94-6239-219-9). Kein hochaufgelöster Datensatz für Dingle im Fenster gefunden.
- **Dendrochronologie und Annalen:** Irische Eichenchronologie (Extremjahre AD 425-1650, Trinity College Dublin) und Irische Annalen ("failure of bread" 536, Annals of Ulster). Gelten für Irland insgesamt, nicht für Dingle; die Annalen sind Texte, kein Geodatensatz. Nur als überregionaler Zeitkontext.
- **Weitere Pollenreihen, nicht in den Graph genommen:** Lough Adoon und Lough Camclaun (O'Connell und Wolters 2025), Loch Beag auf der Beara (doi 10.1007/s00334-024-00998-6), Derrycunihy bei Killarney (EPD).
- **Nicht recherchiert:** marine Kerne, Dingle-Bay-Sedimente.

## 6. Der RDF-Prototyp

`Dingle/dingle_build_rdf.py` baut aus den CSVs in `out\dingle\` einen Graphen (Turtle), SHACL-Shapes und fünf Testfragen und führt SHACL und Fragen aus. Namensraum `http://w3id.org/geo-lod/dingle/`, **noch nicht an die geo-lod-Ontologie angeglichen**. Proben sind als E18 Physical Thing modelliert (ein CRMsci-Sample wäre genauer); das Ogham-Fenster ist als Arbeitsannahme markiert.
- **Letzter Lauf auf echten Daten (2026-12-16, mit Lizenzen, 14C und Tephra):** 3320 Tripel, SHACL conforms True. Warnungen: 14 Datierungen ohne Altersunsicherheit (Quelle liefert Punktalter), 1 Datensatz ohne Lizenz (Tephrabase, nicht geprüft). Q1 = 256; Q2 wie in Abschnitt 3; Q3 wie in Abschnitt 3; Q4 liefert die drei Kontrollpunkte GrN-20629, -20628, -20627; Q5 liefert Hekla 1104 und 1947, beide 32,4 km, außerhalb des Hubs.
- **Lauf auf echten Daten mit Kalibrierung und Lizenzen (2026-12-17):** 3382 Tripel, SHACL conforms True, nur noch die Warnung zur fehlenden Altersunsicherheit (14 Datierungen); Lizenz-Warnung weg (Tephrabase mit Nutzungsbedingungen erfasst). Q6: nur GrN-20628 (116 cm, kalibriert 1177-1352 cal BP, Median 1291) überlappt das Fenster; die übrigen fünf Datierungen nicht.
- **Erwartete Tiefe von Hekla 1104 (846 BP) in KLM 1, nur Interpolation:** Chron1 etwa 80 cm (zwischen 80 cm = 843 BP und 84 cm = 883 BP), Chron2 etwa 73 cm (zwischen 72 cm = 835 BP und 74 cm = 857 BP). Der Unterschied zwischen den Chronologien beträgt damit rund 7 cm; ein Cryptotephra-Fund in dieser Spanne wäre ein unabhängiger Test, welche Chronologie besser passt. Das ist eine Prüfidee, kein Befund.
- SHACL fand im Test beide absichtlich eingebauten Fehler (regionaler Proxy im Hub, fehlende Konfidenz). Das Gate prüft die Form, nicht die Bedeutung.
- Testfragen: Q1 Ogham-Steine im Hub (256), Q2 Proxy-Aussagen mit Fensterabdeckung je Altersmodell, Q3 konkurrierende Datierungen Kilmore, Q4 14C-Kontrollpunkte, Q5 Zeitanker (Tephra) und ihre Lage zum Hub, Q6 kalibrierte 14C-Spannen und Überlappung mit dem Fenster (nach dem Kalibrierungsskript; im Graph als `geolod:hasCalibratedTimeSpan`, `calibratedRangesBP`, `overlapsWindow`).

## 7. Grenzen, die im Text nicht verschwinden dürfen

1. Das Ogham-Fenster AD 400-700 ist Arbeitsannahme, grob.
2. Kein Proxy ist einem einzelnen Stein zugeordnet; die Verbindung läuft über den Ort-Hub und die Gleichzeitigkeit im Fenster.
3. Kilmore-Alter sind Punktwerte ohne Unsicherheit; die 14C-Kontrolle im Fenster besteht aus einer Datierung (kalibriert AD 598-773, ragt über die Fenstergrenze).
4. Pollen ist kein reiner Klimaproxy. Der einzige Klimaproxy im engeren Sinn (Crag Cave, d18O) liegt außerhalb des Hubs und hat 3-7 Proben, deren Zahl vom Altersmodell abhängt.
5. Die Lizenz der Kilmore-Daten ist aus der Neotoma-Policy abgeleitet, nicht aus einem Lizenzfeld des Datensatzes; die von Tephrabase ist keine offene Lizenz (Nutzungsbedingungen: akademisch frei, kommerziell nur mit Erlaubnis).
6. Wikidata ist lückenhaft: kein P131 für Crag Cave, kein Ogham-Item mit P131 auf Baronie oder Halbinsel. Das zu reparieren wäre eine Community-Leistung und ein Ausblickspunkt, keine Voraussetzung.

## 8. Für den ToTh-Chat: Optionen und Textbausteine

Die Entscheidung über die Rolle im Abstract liegt beim ToTh-Chat: Station 2 ersetzen (dann gibt es einen geteilten Ort-Hub statt "no entity is shared"), ergänzen oder nur im Ausblick. Belegte Zahlen für den Text: 256 Ogham-Items im Hub; vier Proxys, davon zwei lokal (Kilmore 6-7 Proben im Fenster, BALLIN 0-1) und zwei regional (Crag Cave 3-7, Ballygisheen keine). Der stärkste Beleg für das Thema des Abstracts ist, dass dieselbe Probe bei 112 cm je nach Altersmodell im Fenster liegt oder nicht, und dass die Probenzahl im Fenster bei Crag Cave vom Altersmodell abhängt.

Vorschlag für die Bildunterschrift (British English, passend zur Abbildung):

> Figure. Geoscience proxies around the Dingle Peninsula, attached to one place hub (the barony of Corkaguiny) through CIDOC-CRM attribute assignments. Two proxies lie inside the hub (Kilmore, BALLIN) and two outside (Crag Cave, Ballygisheen tephra). For each, the figure states what it says about the Ogham window (AD 400–700, a working assumption) and what it does not say.

## 9. Offene Punkte

- Rolle im Abstract entscheiden (ToTh-Chat), dann Text und Figure 2 anpassen.
- 14C-Kalibrierung ist gelaufen (einfache Methode); für eine Publikation mit OxCal oder rbacon wiederholen. Offen: welche Datierungen Chron1 und Chron2 nutzen; kalibrierte Spannen noch nicht im RDF-Graph.
- Tephrabase: ggf. bei Anthony Newton (Edinburgh) nachfragen, ob Weitergabe als Linked Data erlaubt ist; im Graph vorerst als Nutzungsbedingungen, nicht als CC-Lizenz führen.
- BALLIN: Tabelle von PANGAEA 740183 im Browser gegenlesen (Abschnitt 3); kalibrieren lohnt nicht, da nichts im Fenster liegt.
- Optional: Cryptotephra-Analyse in KLM 1 bei den Primärautoren anfragen (erwartete Tiefe von Hekla 1104 steht im Build-Lauf).
- Angleichung des Prototyps an die geo-lod-Ontologie (Station S4).
