"""Laderblock der 16s-external-solar dichter packen und sauber neu verdrahten (einmalig).

  python3 relayout_external_solar.py      (schon angewendet; danach: gen_sch.py im Solar-Ordner, pft.py check)

Ausgang ist die von Hand umsortierte Platine (Block zwischen Kopf und Modul, Antennenfeld frei).
Das Skript
- räumt alle Bahnen/Vias vor dem Modul (x < 97,79) ab,
- setzt den Block in zwei Spalten à 3,4 mm direkt vor das Modul-Courtyard (x 85,34 … 92,14):
  oben U3 mit C9/U4/C11 links daneben, darunter C11 · Q2 · U5 und C10 · Q3 · Q4,
- C9 und C11 werden 0402 (5,6 nF C1540, 2,2 uF C12530), sonst passt die linke Spalte nicht,
- verdrahtet oben alles bis auf drei Kreuzungen, die über die Unterseite laufen:
  VBAT (Stamm zu J6), BAT_OK (U5-OUT, Q2-G, Q3-G) und +3V3 zu J4,
- hält das Antennenfeld des MINI-1 (x 92,39 … 97,79) frei: Sperrfläche ohne Kupferfüllung,
  Vias und Pads; nur GND (oben, y 12,55) und +3V3 (unten, y 25,45) kreuzen am Rand,
- legt die Kopfkante auf x = 85,2 (Platine 112,6 mm statt 119,95 mm).

Danach von Hand: GND-Kreuzung vom oberen Rand nach unten direkt über die 3V3-Bahn gelegt, BAT_OK-Via
von Q3 weg zwischen Q3-S und Q3-G, GND-Via-Zaun (x 92,1) entlang des Antennenfelds; J4 (jetzt GND, außen am Feld, 0,6 mm höher) und
J1-Pad 1 (jetzt 3V3) getauscht, 3V3 läuft unten unter J4 durch zu J1-1.
Zuletzt die Modul-Lötpads (JP1, J3, J4, J1) um 0,5 mm vom Feld weg; GND-Vias auf beiden Seiten
des Felds im 0,8-mm-Raster (x 92,1 und 98,05, y wie die GND-Pads des Moduls).

gen_solar.py erzeugt die external-solar danach nicht mehr (Handlayout), nur noch internal-solar.
"""

import os
import re

from gen_solar import fp_path
from pcbtext import NUM, Pcb, fmt, head, new_uuid, sub_blocks

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "sumpsense-16s-external-solar"
PCB = os.path.join(HERE, NAME, NAME + ".kicad_pcb")

EDGE = 85.2                  # neue Kopfkante
ANT = (92.39, 97.79)         # Antennenfeld MINI-1 (x), über die volle Breite frei
F, B = "F.Cu", "B.Cu"

# ref: (x, y, Drehung)   -- Unterseite (J5, J6) behält ihre Drehung
PLACE = {
    "U3": (89.95, 14.6, 0),
    "U4": (86.6, 14.46, -90),
    "C10": (90.225, 17.46, 0),
    "Q2": (87.04, 19.9, -90),
    "Q3": (90.44, 20.12, -90),
    "Q4": (90.44, 23.98, -90),
    "U5": (87.04, 23.89, -90),
    "J5": (86.6, 12.95, 180),
    "J6": (86.6, 19.5, 180),
}
# neu als 0402: ref, Wert, x, y, Drehung, {Pad: Netz}
NEW_0402 = [
    ("C9", "5.6nF", 86.75, 12.65, 180, {"1": "SOLAR", "2": "GND"}),
    ("C11", "2.2uF", 87.3, 17.21, 0, {"1": "GND", "2": "VREF"}),
]

# Netz, Lage, Breite, Punkte
TRACKS = [
    # SOLAR: U3-14 über der Pinreihe nach links, Via zu J5, C9
    ("SOLAR", F, 0.2, [(90.2, 13.138), (90.2, 12.45), (88.4, 12.45), (87.95, 12.9)]),
    ("SOLAR", F, 0.2, [(87.23, 12.65), (87.95, 12.9)]),
    ("SOLAR", B, 0.3, [(87.95, 12.9), (87.4, 12.9)]),
    # GND: U3-Pins aufs Pad, U3-13 über das Antennenfeld (Rand oben) zur Modul-GND
    ("GND", F, 0.2, [(88.488, 13.85), (89.3, 13.85)]),
    ("GND", F, 0.2, [(88.488, 15.35), (89.3, 15.35)]),
    ("GND", F, 0.2, [(91.412, 15.35), (90.6, 15.35)]),
    ("GND", F, 0.2, [(89.7, 16.062), (89.7, 15.3)]),
    ("GND", F, 0.2, [(90.2, 16.062), (90.2, 15.3)]),
    ("GND", F, 0.2, [(90.7, 12.55), (90.7, 13.9)]),
    ("GND", F, 0.2, [(90.7, 12.55), (91.1, 12.55)]),
    ("GND", F, 0.4, [(91.1, 12.55), (97.9, 12.55), (98.439298, 13.072621)]),
    ("GND", F, 0.2, [(86.27, 12.65), (86.275, 13.62), (85.75, 13.95)]),
    ("GND", F, 0.2, [(86.82, 17.21), (86.1, 17.5)]),
    ("GND", F, 0.2, [(86.09, 18.962), (86.1, 17.5)]),
    ("GND", F, 0.2, [(86.09, 23.1), (85.75, 23.85)]),
    ("GND", F, 0.2, [(91.0, 17.46), (91.85, 16.85)]),
    # VBAT oben: U3-10..12 außen um Pin 9 herum zu Pin 8, Pin 8/5 zu C10, C10 zu Q3-S
    ("VBAT", F, 0.2, [(91.412, 13.85), (91.412, 14.85)]),
    ("VBAT", F, 0.15, [(91.412, 14.85), (92.05, 14.85), (92.05, 15.75), (91.55, 16.25), (90.7, 16.25)]),
    ("VBAT", F, 0.15, [(90.7, 16.062), (90.7, 16.7), (89.2, 16.7)]),
    ("VBAT", F, 0.2, [(89.2, 16.062), (89.2, 16.7), (89.45, 17.2)]),
    ("VBAT", F, 0.2, [(89.2, 16.7), (88.55, 17.0)]),
    ("VBAT", F, 0.3, [(89.45, 17.46), (89.49, 19.18)]),
    ("VBAT", F, 0.2, [(86.925, 15.3), (86.925, 16.15)]),
    ("VBAT", F, 0.2, [(87.04, 22.753), (87.04, 23.85)]),
    ("VBAT", F, 0.2, [(87.04, 23.85), (89.3, 23.85), (89.49, 23.66)]),
    # VBAT unten: Stamm von den Vias zu J6
    ("VBAT", B, 0.3, [(86.925, 16.15), (88.55, 17.0), (88.05, 17.5), (88.05, 23.3), (87.04, 23.85)]),
    ("VBAT", B, 0.3, [(87.5, 19.5), (88.05, 19.5)]),
    # CHG_OFF: U4-OUT zu U3-2;  VREF: C11 zu U3-3
    ("CHG_OFF", F, 0.15, [(86.925, 13.62), (87.55, 13.62), (87.55, 14.35), (88.488, 14.35)]),
    ("VREF", F, 0.15, [(87.78, 17.21), (87.78, 15.05), (87.98, 14.85), (88.488, 14.85)]),
    # LOAD_OFF: Q2-D unter der Q-Reihe durch zu Q3-D und Q4-G
    ("LOAD_OFF", F, 0.15, [(87.04, 20.838), (87.04, 21.835), (91.39, 21.835), (91.39, 22.6)]),
    ("LOAD_OFF", F, 0.15, [(90.44, 21.058), (90.44, 21.835)]),
    # BAT_OK: Q3-G, Q2-G, U5-OUT je an ein Via, unten verbunden
    ("BAT_OK", F, 0.2, [(91.39, 18.6), (91.85, 17.9)]),
    ("BAT_OK", F, 0.2, [(87.99, 19.0), (88.7, 19.0)]),
    ("BAT_OK", F, 0.2, [(87.99, 22.75), (88.75, 22.75)]),
    ("BAT_OK", B, 0.2, [(91.85, 17.9), (88.7, 19.0), (88.75, 22.75)]),
    # +3V3: Q4-D, Via, unten am Rand über das Antennenfeld zu J4
    ("+3V3", F, 0.4, [(90.44, 24.918), (90.44, 25.1), (91.5, 25.1)]),
    ("+3V3", B, 0.4, [(91.5, 25.1), (91.85, 25.45), (97.68, 25.45), (98.68, 24.5)]),
]
VIAS = [  # Netz, x, y
    ("SOLAR", 87.95, 12.9),
    ("GND", 89.95, 14.6), ("GND", 85.75, 13.95), ("GND", 86.1, 17.5), ("GND", 85.75, 23.85), ("GND", 91.85, 16.85),
    ("VBAT", 86.925, 16.15), ("VBAT", 88.55, 17.0), ("VBAT", 87.04, 23.85),
    ("BAT_OK", 91.85, 17.9), ("BAT_OK", 88.7, 19.0), ("BAT_OK", 88.75, 22.75),
    ("+3V3", 91.5, 25.1),
]
TEXTS = {"SOLAR+": (89.9, 12.95), "AKKU+": (90.4, 20.5)}   # Unterseite


def rotate(pcb, ref, x, y, rot):
    """Footprint verschieben und drehen: Pad-/Textwinkel sind in der Datei absolut."""
    i = pcb.footprint(ref)
    ox, oy, orot = pcb.fp_at(ref)
    d = (rot - orot) % 360
    it = pcb.items[i]
    k = it.index("\n\t\t(at ")
    e = it.index(")", k) + 1
    body = it[e:]
    if d:
        def turn(blk, _):
            return re.sub(r"\(at (%s) (%s)(?: (%s))?\)" % (NUM, NUM, NUM),
                          lambda m: "(at %s %s%s)" % (m.group(1), m.group(2),
                                                      "" if (float(m.group(3) or 0) + d) % 360 == 0
                                                      else " " + fmt((float(m.group(3) or 0) + d) % 360)),
                          blk, count=1)
        body = sub_blocks(body, r'\((?:pad|property|fp_text) "([^"]*)"', turn)
    pcb.items[i] = it[:k] + "\n\t\t(at %s %s%s)" % (fmt(x), fmt(y), "" if rot % 360 == 0 else " " + fmt(rot)) + body


def xs(it):
    return [float(v) for v in re.findall(r"\((?:start|end|at) (%s) %s" % (NUM, NUM), it)]


def main():
    pcb = Pcb(PCB)

    # alte Verdrahtung vor dem Modul weg
    n = pcb.remove(lambda it: head(it) in ("segment", "via", "arc") and min(xs(it)) < ANT[1] - 0.05)
    print("entfernt:", n, "Bahnen/Vias")

    for ref, (x, y, rot) in PLACE.items():
        rotate(pcb, ref, x, y, rot)
    for ref, val, x, y, rot, nets in NEW_0402:
        pcb.remove_footprint(ref)
        pcb.place(fp_path("Capacitor_SMD:C_0402_1005Metric"), "Capacitor_SMD:C_0402_1005Metric",
                  ref, val, x, y, rot, False, nets)

    for net, layer, w, pts in TRACKS:
        pcb.segment(net, layer, pts, w)
    for net, x, y in VIAS:
        pcb.via(net, x, y, 0.45, 0.2)

    # Kopfkante
    for i, it in enumerate(pcb.items):
        if head(it) == "gr_line" and "Edge.Cuts" in it:
            pcb.items[i] = re.sub(r"\((start|end) 77\.85 ", lambda m: "(%s %s " % (m.group(1), fmt(EDGE)), it)
    # GND-Zonen: links an die neue Kante, Füllung neu
    for i, it in enumerate(pcb.items):
        if head(it) == "zone" and '(net "GND")' in it:
            it = re.sub(r"\n\t\t\(filled_polygon.*?\n\t\t\)", "", it, flags=re.S)
            pcb.items[i] = it.replace("(xy 78.15 ", "(xy %s " % fmt(EDGE + 0.3))
    # Antennenfeld: keine Füllung, Vias, Pads; Bahnen nur die zwei Randkreuzungen
    pcb.add('(zone\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(uuid "%s")\n\t\t(name "Antennenfeld")\n'
            '\t\t(hatch edge 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n\t\t(min_thickness 0.25)\n'
            '\t\t(keepout\n\t\t\t(tracks allowed)\n\t\t\t(vias not_allowed)\n\t\t\t(pads not_allowed)\n'
            '\t\t\t(copperpour not_allowed)\n\t\t\t(footprints allowed)\n\t\t)\n'
            '\t\t(placement\n\t\t\t(enabled no)\n\t\t\t(sheetname "")\n\t\t)\n'
            '\t\t(fill\n\t\t\t(thermal_gap 0.5)\n\t\t\t(thermal_bridge_width 0.5)\n\t\t)\n'
            '\t\t(polygon\n\t\t\t(pts\n\t\t\t\t(xy %s 12) (xy %s 12) (xy %s 26) (xy %s 26)\n\t\t\t)\n\t\t)\n\t)'
            % (new_uuid(), fmt(ANT[0]), fmt(ANT[1]), fmt(ANT[1]), fmt(ANT[0])))

    # Aufdruck unten neben J5/J6
    for t, (x, y) in TEXTS.items():
        for i, it in enumerate(pcb.items):
            if head(it) == "gr_text" and it.startswith('(gr_text "%s"' % t):
                pcb.items[i] = re.sub(r"\(at %s %s( %s)?\)" % (NUM, NUM, NUM), "(at %s %s 0)" % (fmt(x), fmt(y)), it, count=1)
    pcb.save()
    print("Kopfkante", EDGE, "Länge", round(197.8 - EDGE, 2), "mm")


if __name__ == "__main__":
    main()
