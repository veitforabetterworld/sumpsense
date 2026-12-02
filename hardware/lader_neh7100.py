"""Solarlader der 16s-external-solar auf Nexperia NEH7100 umbauen (einmalig).

  python3 lader_neh7100.py      (danach: kicad-cli pcb drc --refill-zones --save-board, gen_sch.py,
                                 gen_solar.py internal, pft.py check)

Vorher: NEH2000BY (35 uW … 2 mW) + S-1000C33/S-1000C28 + Q2-Q4 als Lade-/Tiefentladeschutz.
Jetzt:  NEH7100 (15 uW … 50 mW, Kaltstart ab 270 mV / 12 uW, ohne Spule) mit eingebautem
        Überspannungs- und Unterspannungsschutz und Lastschalter. Datenblatt Rev. 1, Fig. 21.

Konfiguration per Pins (Table 19), HC4..HC0 = 1 1 0 1 0:
  OVP 3,5 V (Ladeschluss LiFePO4), LVD 2,5 V (Last aus, wieder an ab 2,65 V), LDO im Bypass:
  VLDO folgt VBAT und speist das 3V3-Netz. LDOEN hängt an VBATOK (wie Fig. 21).
  "1" = CSTORE, "0" = GND. SDA/SCL, DISABLE, USB, TESTMODE(23) an GND, TESTMODE(8) offen.
Verstärkung nur x2 und x4 (Table 22): C3/C4 des Datenblatts entfallen, VIN an CFLY2A,
CFLY1A/1B/2B offen. Passt zu SM141K04LV (VMPP 2,23 V; Bereich x2/x4: 0,63 … 3 V).
C9 des Datenblatts (47 uF am VLDO) entfällt im Bypass, das 3V3-Netz hat eigene Kondensatoren.

Bauteile: U3 NEH7100, C9 100n VIN, C10 47u CSTORE, C11 470n CFLY3, C12 100n CFLY4,
C13 100n CDC, C14 100n CMPPT, C15 47u VBAT; J5/J6 Lötpads unten wie bisher.
"""

import os
import re

from gen_solar import fp_path
from pcbtext import NUM, Pcb, fmt, head

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "sumpsense-16s-external-solar", "sumpsense-16s-external-solar.kicad_pcb")
F, B = "F.Cu", "B.Cu"
EDGE_OLD, EDGE = 85.2, 86.35
QFN = "Package_DFN_QFN:QFN-28-1EP_4x4mm_P0.4mm_EP2.4x2.4mm"
C0402, C0603 = "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric"
X0, Y0 = 89.5, 17.65          # U3, gedreht -90°: Kondensator-Pins (1-7) oben, Power (8-14) links


def nc(pin, name):
    return "unconnected-(U3-%s-Pad%s)" % (name, pin)


U3_NETS = {
    "1": "CFLY3B", "2": "CFLY3A", "3": "CDC", "4": "GND", "5": "CFLY4B", "6": "CFLY4A", "7": "CMPPT",
    "8": nc(8, "TESTMODE"), "9": "BATOK", "10": "GND", "11": "GND", "12": "BATOK", "13": "+3V3", "14": "VBAT",
    "15": "GND", "16": "GND", "17": "CSTORE", "18": "CSTORE", "19": "GND", "20": "CSTORE", "21": "GND",
    "22": "CSTORE", "23": "GND", "24": "SOLAR", "25": nc(25, "CFLY1B"), "26": nc(26, "CFLY1A"),
    "27": nc(27, "CFLY2B"), "28": "SOLAR", "29": "GND",
}
# ref, Footprint, Wert, x, y, Drehung, {Pad: Netz}
CAPS = [
    ("C9", C0402, "100nF", 91.3, 13.1, 90, {"1": "SOLAR", "2": "GND"}),
    ("C10", C0603, "47uF", 90.6, 21.15, 0, {"1": "GND", "2": "CSTORE"}),
    ("C11", C0402, "470nF", 90.75, 14.55, 0, {"1": "CFLY3A", "2": "CFLY3B"}),
    ("C12", C0402, "100nF", 88.75, 14.55, 0, {"1": "CFLY4A", "2": "CFLY4B"}),
    ("C13", C0402, "100nF", 89.75, 13.1, 90, {"1": "CDC", "2": "GND"}),
    ("C14", C0402, "100nF", 87.3, 14.45, 90, {"1": "CMPPT", "2": "GND"}),
    ("C15", C0603, "47uF", 88.4, 22.65, 0, {"1": "VBAT", "2": "GND"}),
]
MOVE = {"J5": (88.9, 13.0), "J6": (88.85, 21.0)}      # Unterseite, Drehung bleibt

# Pin-Mitten von U3 (Drehung -90): oben y0-1.9375 (7..1 von links), links x0-1.9375 (8..14 von oben),
# unten y0+1.9375 (15..21 von links), rechts x0+1.9375 (28..22 von oben)
T, L, U, R = Y0 - 1.9375, X0 - 1.9375, Y0 + 1.9375, X0 + 1.9375


def px(i):          # x der Pins oben (1..7) und unten (15..21)
    return X0 + 1.2 - 0.4 * (i - 1) if i <= 7 else X0 - 1.2 + 0.4 * (i - 15)


def py(i):          # y der Pins links (8..14) und rechts (22..28)
    return Y0 - 1.2 + 0.4 * (i - 8) if i <= 14 else Y0 + 1.2 - 0.4 * (i - 22)


TRACKS = [
    # Kondensatoren oben
    ("CMPPT", F, 0.15, [(px(7), T), (px(7), 15.3), (87.45, 14.95)]),
    ("CFLY4A", F, 0.15, [(px(6), T), (px(6), 15.0), (88.4, 14.8)]),
    ("CFLY4B", F, 0.15, [(px(5), T), (px(5), 15.0), (89.2, 14.8)]),
    ("CDC", F, 0.15, [(px(3), T), (px(3), 15.1), (89.75, 14.95), (89.75, 13.58)]),
    ("CFLY3A", F, 0.15, [(px(2), T), (px(2), 14.8)]),
    ("CFLY3B", F, 0.15, [(px(1), T), (px(1), 15.0), (91.0, 14.8)]),
    # SOLAR: Pin 28 und 24 außen verbunden, hoch zu C9 und zur Via an J5
    ("SOLAR", F, 0.15, [(R, py(28)), (92.1, py(28)), (92.1, py(24)), (R, py(24))]),
    ("SOLAR", F, 0.15, [(92.1, py(28)), (92.1, 13.1)]),
    ("SOLAR", F, 0.2, [(92.1, 13.58), (91.3, 13.58)]),
    ("SOLAR", B, 0.3, [(92.1, 13.1), (91.9, 13.3), (89.9, 13.3)]),
    # BATOK: VBATOK (9) an LDOEN (12) außen links
    ("BATOK", F, 0.15, [(L, py(9)), (86.9, py(9)), (86.9, py(12)), (L, py(12))]),
    # +3V3 (VLDO, Bypass) links runter zur Via, unten zur Randkreuzung
    ("+3V3", F, 0.2, [(L, py(13)), (87.0, py(13))]),
    ("+3V3", F, 0.3, [(87.0, py(13)), (86.85, 18.6), (86.85, 23.9), (86.9, 24.2)]),
    ("+3V3", B, 0.4, [(86.9, 24.2), (86.9, 25.1), (87.25, 25.45), (91.85, 25.45)]),
    # VBAT links runter zu C15, Via zu J6
    ("VBAT", F, 0.2, [(L, py(14)), (87.45, 18.96)]),
    ("VBAT", F, 0.3, [(87.45, 18.96), (87.45, 22.65)]),
    ("VBAT", B, 0.3, [(87.45, 21.0), (88.0, 21.0)]),
    # CSTORE: HC4, HC3, HC1 nach unten auf die Schiene, rechts hoch zu Pin 22, C10
    ("CSTORE", F, 0.15, [(px(17), U), (px(17), 20.25)]),
    ("CSTORE", F, 0.15, [(px(18), U), (px(18), 20.25)]),
    ("CSTORE", F, 0.15, [(px(20), U), (px(20), 20.25)]),
    ("CSTORE", F, 0.15, [(px(17), 20.25), (91.5, 20.25), (91.5, py(22))]),
    ("CSTORE", F, 0.2, [(91.375, 20.25), (91.375, 20.7)]),
    # GND-Pins nach innen aufs Pad
    ("GND", F, 0.15, [(px(4), T), (px(4), Y0 - 1.0)]),
    ("GND", F, 0.15, [(L, py(10)), (X0 - 1.0, py(10))]),
    ("GND", F, 0.15, [(L, py(11)), (X0 - 1.0, py(11))]),
    ("GND", F, 0.15, [(px(15), U), (px(15), Y0 + 1.0)]),
    ("GND", F, 0.15, [(px(16), U), (px(16), Y0 + 1.0)]),
    ("GND", F, 0.15, [(px(19), U), (px(19), Y0 + 1.0)]),
    ("GND", F, 0.15, [(px(21), U), (px(21), Y0 + 1.0)]),
    ("GND", F, 0.15, [(R, py(23)), (X0 + 1.0, py(23))]),
    ("GND", F, 0.2, [(R, py(23)), (92.15, py(23))]),           # an die Füllung außen
    # GND der Kondensatoren
    ("GND", F, 0.2, [(89.75, 12.62), (91.3, 12.62)]),
    ("GND", F, 0.2, [(87.3, 13.97), (87.3, 13.2)]),
    ("GND", F, 0.2, [(89.825, 21.15), (89.825, 22.0), (89.175, 22.65)]),
]
VIAS = [("SOLAR", 92.1, 13.1), ("VBAT", 87.45, 21.0), ("+3V3", 86.9, 24.2),
        ("GND", X0, Y0), ("GND", 90.52, 12.62), ("GND", 87.3, 13.2), ("GND", 89.825, 22.0), ("GND", 91.5, 24.575)]
KEEP_FENCE_Y = 22.0          # Käfig-Vias (x 92,1) oberhalb davon kollidieren mit VIN/CSTORE: weg
TEXTS = {"SOLAR+": (90.55, 13.95), "AKKU+": (91.2, 21.0)}


def main():
    pcb = Pcb(PCB)
    for ref in ["U3", "U4", "U5", "Q2", "Q3", "Q4", "C9", "C10", "C11"]:
        pcb.remove_footprint(ref)

    def xs(it):
        return [float(v) for v in re.findall(r"\((?:start|end|at) (%s) %s" % (NUM, NUM), it)]

    def inside(it):
        if head(it) not in ("segment", "via"):
            return False
        v = xs(it)
        if head(it) == "via" and pcb.net(it) == "GND" and abs(v[0] - 92.1) < 0.01:
            return pcb.via_at(it)[1] < KEEP_FENCE_Y
        return max(v) < 92.2
    print("entfernt:", pcb.remove(inside), "Bahnen/Vias des alten Blocks")

    pcb.place(fp_path(QFN), QFN, "U3", "NEH7100BUHP", X0, Y0, 270, False, U3_NETS)
    for ref, fp, val, x, y, rot, nets in CAPS:
        pcb.place(fp_path(fp), fp, ref, val, x, y, rot, False, nets)
    for ref, (x, y) in MOVE.items():
        pcb.move_footprint(ref, x, y)
    for net, layer, w, pts in TRACKS:
        pcb.segment(net, layer, pts, w)
    for net, x, y in VIAS:
        pcb.via(net, x, y, 0.45, 0.2)

    for i, it in enumerate(pcb.items):
        if head(it) == "gr_line" and "Edge.Cuts" in it:
            pcb.items[i] = re.sub(r"\((start|end) %s " % re.escape(fmt(EDGE_OLD)), lambda m: "(%s %s " % (m.group(1), fmt(EDGE)), it)
        elif head(it) == "zone" and '(net "GND")' in it:
            it = re.sub(r"\n\t\t\(filled_polygon.*?\n\t\t\)", "", it, flags=re.S)
            pcb.items[i] = it.replace("(xy %s " % fmt(EDGE_OLD + 0.3), "(xy %s " % fmt(EDGE + 0.3))
        elif head(it) == "gr_text":
            m = re.match(r'\(gr_text "([^"]*)"', it)
            if m and m.group(1) in TEXTS:
                x, y = TEXTS[m.group(1)]
                rot = 90 if m.group(1) == "SOLAR+" else 0          # hochkant zwischen J5 und Antennenfeld
                pcb.items[i] = re.sub(r"\(at %s %s( %s)?\)" % (NUM, NUM, NUM), "(at %s %s %d)" % (fmt(x), fmt(y), rot), it, count=1)
    pcb.save()
    print("Kopfkante", EDGE, "Länge", round(197.8 - EDGE, 2), "mm")


if __name__ == "__main__":
    main()
