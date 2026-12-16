#!/usr/bin/env python3
"""Abbildung: Wie die geowissenschaftlichen Proxys am Ort-Hub Corkaguiny haengen, was sie aussagen und was nicht.

Deterministisch (keine Daten, feste Reihenfolge). Stil: Research-Squirrel-Engineers visuals (Fira Sans, flache Farben,
Eigenschaften als gelbe Chips auf der Kantenmitte, Beschriftung nur Englisch, keine Kopf- oder Fusszeile).
Ausgabe: Dingle/figure/dingle_geo_proxies.svg und .png (resvg, Fira Sans aus visuals/fonts). Braucht resvg-py und pillow.
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "visuals" / "fonts"  # Fira Sans, as shipped with the visuals
FILES = {400: "FiraSans-Regular.ttf", 500: "FiraSans-Medium.ttf", 600: "FiraSans-Medium.ttf"}  # no SemiBold in the repo
INK, MUTED, RIM, ACCENT = "#1f1f1d", "#55544f", "#d8d6ce", "#9a3412"
INSTANCE, REAL, CLASS, TERM, CHIP = "#e2e8f0", "#166534", "#9a3412", "#4c1d95", "#fbbf24"
W = 1750
_fc = {}


def font(size, weight=400):
    k = (size, weight)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(str(FONTS / FILES[weight]), size, layout_engine=ImageFont.Layout.BASIC)
    return _fc[k]


def tw(s, size, weight=400):
    return font(size, weight).getlength(s)


def wrap(s, size, weight, maxw):
    lines, cur = [], ""
    for word in s.split():
        if tw(word, size, weight) > maxw:
            raise ValueError(f"Wort zu breit: {word!r}")
        t = (cur + " " + word).strip()
        if tw(t, size, weight) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


out = []


def add(s):
    out.append(s)


def text(x, y, s, size, weight=400, fill=INK, anchor="start", maxw=None):
    if maxw is not None and tw(s, size, weight) > maxw + 0.5:
        raise ValueError(f"Text ueberlaeuft ({tw(s, size, weight):.0f} > {maxw}): {s!r}")
    add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}">{escape(s)}</text>')


def pill(x, y, s, size, fill, color="#ffffff", weight=500, h=None, padx=9):
    w = tw(s, size, weight) + 2 * padx
    h = h or size + 8
    add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{fill}" stroke="#000" stroke-width="1"/>')
    text(x + w / 2, y + h / 2 + size * 0.35, s, size, weight, color, "middle")
    return w


def chip(cx, cy, s):
    size = 14
    w, h = tw(s, size, 500) + 16, 24
    add(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="6" fill="{CHIP}" stroke="#000" stroke-width="1"/>')
    text(cx, cy + 5, s, size, 500, "#000", "middle")
    return w


def boundary(n, tx, ty):
    cx, cy = n["cx"], n["cy"]
    dx, dy = tx - cx, ty - cy
    if n["kind"] == "ellipse":
        t = 1 / math.sqrt((dx / n["rx"]) ** 2 + (dy / n["ry"]) ** 2)
    else:
        t = min(n["rx"] / abs(dx) if dx else 1e9, n["ry"] / abs(dy) if dy else 1e9)
    return cx + dx * t, cy + dy * t


def arrow(a, b, label):
    x1, y1 = boundary(a, b["cx"], b["cy"])
    x2, y2 = boundary(b, a["cx"], a["cy"])
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#000" stroke-width="1.8" marker-end="url(#ah)"/>')
    return (x1 + x2) / 2, (y1 + y2) / 2, label


def node(kind, cx, cy, rx, ry, fill, cls, title, sub, tcolor="#000", mcolor=MUTED):
    n = dict(kind=kind, cx=cx, cy=cy, rx=rx, ry=ry)
    if kind == "ellipse":
        add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="#000" stroke-width="1.8"/>')
    else:
        add(f'<rect x="{cx - rx}" y="{cy - ry}" width="{2 * rx}" height="{2 * ry}" rx="16" fill="{fill}" stroke="#000" stroke-width="1.8"/>')
    inner = 2 * rx * (0.82 if kind == "ellipse" else 0.92)
    pw = tw(cls, 13, 500) + 18
    pill(cx - pw / 2, cy - ry * 0.62 - 2, cls, 13, CLASS, h=20)
    text(cx, cy + 10, title, 19, 600, tcolor, "middle", inner)
    text(cx, cy + 32, sub, 14, 400, mcolor, "middle", inner)
    return n


# ---------------------------------------------------------------- Inhalt
CARDS = [
    dict(title="Kilmore, KLM 1 (Kilmore Townland)",
         ids="Neotoma site 36418 · pollen 65226 · charcoal 65225 · LOI 65223 · macrofossils 65224 · 14C 65222",
         term="local proxy for", meta="inside hub · 10.2 km · medium",
         rows=[("In window", "6–7 pollen samples (one per 35–40 years), depending on the chronology."),
               ("14C controls", "6 peat dates; at window depth only 116 cm: 1370 ± 45 14C BP = AD 598–773."),
               ("Says", "Local vegetation, fire and organic content during the window."),
               ("Does not say", "Climate alone: land use mixes in. Sample ages: points without uncertainty, one 14C date. At 112 cm Chron2 (1259 BP) is inside, Chron1 (1241 BP) outside; the 14C date straddles the edge.")]),
    dict(title="BALLIN, Ballinloghig Lake",
         ids="Neotoma site 223 · pollen 225 · PANGAEA 10.1594/PANGAEA.738988",
         term="local proxy for", meta="inside hub · 7.1 km · low",
         rows=[("In window", "0–1 samples, depending on the age model."),
               ("Says", "Long-term local vegetation history."),
               ("Does not say", "Anything about AD 400–700: no 14C date is younger than 4.1 ka BP.")]),
    dict(title="Crag Cave, stalagmite CC3",
         ids="SISAL v3 site 98 · entity 196 · DOI 10.5287/ora-2nanwp4rk",
         term="regional proxy for", meta="outside hub · 57.4 km · low",
         rows=[("In window", "3–7 δ18O/δ13C samples, depending on the age model."),
               ("Says", "Regional hydroclimate signal (δ18O)."),
               ("Does not say", "Conditions on Dingle: the cave is outside the hub.")]),
    dict(title="Ballygisheen Bog, tephra layers",
         ids="Tephrabase site 1292 · Co. Kerry · layers BGB-14-15 and BGB-83-84",
         term="regional time anchor for", meta="outside hub · 32.4 km · medium",
         rows=[("In window", "None: the layers are Hekla AD 1104 and AD 1947."),
               ("Says", "Dated anchors for Kerry records of the last millennium; could test the KLM 1 chronologies (not yet done)."),
               ("Does not say", "Anything about AD 400–700.")]),
]
CX, CW, PAD, LBL, GAP, TOP = 960, 750, 18, 128, 14, 18
LS, LH = 16, 21


def card_height(c):
    h = 32 + 8
    h += 18 * len(wrap(c["ids"], 14, 400, CW - 2 * PAD))
    h += 14 + 28 + 12
    for lab, t in c["rows"]:
        h += LH * len(wrap(t, LS, 400, CW - 2 * PAD - LBL)) + 8
    return h + 8


def draw_card(c, y):
    h = card_height(c)
    add(f'<rect x="{CX}" y="{y}" width="{CW}" height="{h}" rx="12" fill="#fff" stroke="#000" stroke-width="1.8"/>')
    yy = y + 32
    text(CX + PAD, yy, c["title"], 21, 600, INK, maxw=CW - 2 * PAD)
    yy += 8
    for ln in wrap(c["ids"], 14, 400, CW - 2 * PAD):
        yy += 18
        text(CX + PAD, yy, ln, 14, 400, MUTED)
    yy += 14
    cw = chip(CX + PAD + 0, yy + 12, "P177 assigned property of type")  # Mitte-x unten korrigiert
    return h, yy


# Layout
heights = [card_height(c) for c in CARDS]
ys, y = [], TOP
for h in heights:
    ys.append(y)
    y += h + GAP
bottom = y - GAP + TOP
H = int(max(1000, bottom))
mid = (ys[0] + ys[-1] + heights[-1]) / 2

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Fira Sans, sans-serif">')
add('<defs><marker id="ah" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto">'
    '<path d="M0,0 L12,6 L0,12 z" fill="#000"/></marker></defs>')
add(f'<rect width="{W}" height="{H}" fill="#f6f6f3"/>')

# linke Kette
n_win = node("ellipse", 190, 80, 150, 52, INSTANCE, "E52 Time-Span", "Ogham window AD 400–700", "working assumption, coarse")
n_st = node("rect", 190, 255, 150, 52, REAL, "E22 Human-Made Object", "Ogham stones", "256 inside the hub · Q2016147", "#fff", "#e5e7eb")
n_loc = node("ellipse", 190, 430, 150, 52, INSTANCE, "E53 Place", "Stone locations", "257 coordinates, one stone has two")
n_hub = node("ellipse", 190, 605, 150, 56, INSTANCE, "E53 Place", "Corkaguiny barony", "Wikidata Q59419929 · OSM 5304974")
n_e13 = node("ellipse", 700, mid, 120, 56, INSTANCE, "E13 Attribute Assignment", "Proxy assertion", "source · distance · confidence")

chips = []
chips.append(arrow(n_st, n_win, "P4 has time-span"))
chips.append(arrow(n_st, n_loc, "P53 has former or current location"))
chips.append(arrow(n_loc, n_hub, "P89 falls within"))
chips.append(arrow(n_e13, n_hub, "P140 assigned attribute to"))

# Karten
cards_ys = []
for c, y0 in zip(CARDS, ys):
    h = card_height(c)
    cards_ys.append((y0, h))
    add(f'<rect x="{CX}" y="{y0}" width="{CW}" height="{h}" rx="12" fill="#fff" stroke="#000" stroke-width="1.8"/>')
    yy = y0 + 32
    text(CX + PAD, yy, c["title"], 21, 600, INK, maxw=CW - 2 * PAD)
    yy += 8
    for ln in wrap(c["ids"], 14, 400, CW - 2 * PAD):
        yy += 18
        text(CX + PAD, yy, ln, 14, 400, MUTED)
    yy += 14
    xx = CX + PAD
    cwid = chip(xx + (tw("P177 assigned property of type", 14, 500) + 16) / 2, yy + 14, "P177 assigned property of type")
    ax1, ax2 = xx + cwid, xx + cwid + 26
    add(f'<line x1="{ax1:.1f}" y1="{yy + 14}" x2="{ax2:.1f}" y2="{yy + 14}" stroke="#000" stroke-width="1.8" marker-end="url(#ah)"/>')
    pw = pill(ax2, yy + 3, c["term"], 15, TERM, h=22)
    text(ax2 + pw + 14, yy + 19, c["meta"], 15, 400, MUTED, maxw=CW - PAD - (ax2 + pw + 14 - CX))
    yy += 28 + 12
    for lab, t in c["rows"]:
        lines = wrap(t, LS, 400, CW - 2 * PAD - LBL)
        text(CX + PAD, yy + 16, lab, LS, 600, ACCENT if lab == "Does not say" else INK)
        for i, ln in enumerate(lines):
            text(CX + PAD + LBL, yy + 16 + i * LH, ln, LS, 400, INK)
        yy += LH * len(lines) + 8
    # Kante E13 -> Karte (P141)
    tgt = dict(kind="rect", cx=CX, cy=y0 + h / 2, rx=0.01, ry=0.01)
    chips.append(arrow(n_e13, tgt, "P141 assigned"))

# Chips zuletzt, damit sie die Kanten ueberdecken
for cx, cy, lab in chips:
    chip(cx, cy, lab)

# Legende
lx, ly = 48, 740
add(f'<ellipse cx="{lx + 30}" cy="{ly}" rx="30" ry="14" fill="{INSTANCE}" stroke="#000" stroke-width="1.5"/>')
text(lx + 76, ly + 5, "instance", 15, 400, MUTED)
add(f'<rect x="{lx}" y="{ly + 30}" width="60" height="28" rx="8" fill="{REAL}" stroke="#000" stroke-width="1.5"/>')
text(lx + 76, ly + 50, "real-world object", 15, 400, MUTED)
pill(lx, ly + 76, "E53 Place", 13, CLASS, h=22)
text(lx + 106, ly + 93, "CIDOC class", 15, 400, MUTED)
pill(lx, ly + 112, "local proxy for", 13, TERM, h=22)
text(lx + 126, ly + 129, "term (value of P177)", 15, 400, MUTED)
chip(lx + 56, ly + 160, "P89 falls within")
text(lx + 132, ly + 165, "CIDOC property", 15, 400, MUTED)
text(lx, ly + 200, "km: distance from Dingle town", 15, 400, MUTED)
text(lx, ly + 222, "low / medium: confidence of the assertion", 15, 400, MUTED)

add("</svg>")
svg = "\n".join(out)
(HERE / "dingle_geo_proxies.svg").write_text(svg, encoding="utf-8")

import resvg_py  # noqa: E402

png = resvg_py.svg_to_bytes(svg_string=svg, skip_system_fonts=True,
                            font_files=[str(FONTS / f) for f in sorted(set(FILES.values()))], zoom=1.0)
(HERE / "dingle_geo_proxies.png").write_bytes(bytes(png))
print("ok", W, H, "Kartenhoehen", heights)
