"""Zwei Eingänge statt Lötbrücke: 5V oder 3V3 anschließen, kein JP2 mehr.

  python3 eingang_3v3.py internal|external

- JP2 (Lötbrücke 5V-3V3) entfällt.
- J4 "3V3": eigener Eingang für 3,0-3,6 V (LiFePO4, 3,3-V-Netzteil). Zum Flashen darf USB
  (5 V) zusätzlich dran sein: U2 hält 3V3 dann nur gegen die Quelle.
- D2 B5819W (3V3 -> 5V): speist bei Betrieb mit 3,3 V das 5V-Netz und damit das Ventil
  (rund 3,0 V am Ventil). Bei 5 V sperrt D2. Der Freilauf über D1 bleibt im Ventilkreis.

Einmal pro Platine laufen lassen (bricht ab, wenn JP2 schon fehlt). Danach gen_sch.py und
`python3 tools/kicad/pft.py check`.
"""

import os
import sys

from pcbtext import Pcb, head

HERE = os.path.dirname(os.path.abspath(__file__))


def near(p, x, y, tol=0.02):
    return abs(p[0] - x) < tol and abs(p[1] - y) < tol


def seg_at(pcb, net, layer, x, y):
    """Prädikat: Bahn im Netz/Lage, die bei (x, y) beginnt oder endet."""
    def pred(it):
        if head(it) != "segment" or pcb.net(it) != net or ('(layer "%s")' % layer) not in it:
            return False
        a, b = pcb.seg_geom(it)
        return near(a, x, y) or near(b, x, y)
    return pred


def via_at(pcb, x, y):
    return lambda it: head(it) == "via" and near(pcb.via_at(it), x, y)


def load(name):
    d = os.path.join(HERE, f"sumpsense-16s-{name}")
    pcb = Pcb(os.path.join(d, f"sumpsense-16s-{name}.kicad_pcb"))
    if pcb.footprint("JP2") is None:
        raise SystemExit(f"{name}: JP2 fehlt schon, nichts zu tun")
    pcb.remove_footprint("JP2")
    return d, pcb


def external():
    d, pcb = load("external")
    lib = os.path.join(d, "zig.pretty")
    # PAIR wandert in die Ecke oben links (neben D+/D-), sein Platz in der Lötpad-Reihe wird 3V3
    pcb.move_footprint("JP1", 98.65, 13.45)
    for x, y in ((98.73, 19.386677), (98.73, 24.5), (98.721129, 24.508871)):
        pcb.remove(seg_at(pcb, "/IO9", "B.Cu", x, y))
    pcb.segment("/IO9", "B.Cu", [(99.866677, 18.25), (98.73, 17.386677), (98.73, 14.4)], 0.2)
    # GND-Via unter dem neuen PAIR-Pad: Ersatz auf Modulpin 42 (GND)
    assert pcb.remove(via_at(pcb, 98.739, 14.001)) == 1
    pcb.via("GND", 98.49, 19.02, 0.45, 0.2)
    # J4 3V3 auf dem alten PAIR-Platz, an die 3V3-Via (99.48, 21.5)
    pcb.place(os.path.join(lib, "solder_pad.kicad_mod"), "zig:solder_pad", "J4", "3V3",
              98.68, 24.5, 90, True, {"1": "+3V3"})
    pcb.segment("+3V3", "B.Cu", [(99.48, 21.5), (98.73, 22.25), (98.73, 24.0)], 0.4)
    # D2 auf dem alten JP2-Platz: Kathode (1) +5V rechts, Anode (2) +3V3 links
    pcb.place(os.path.join(lib, "D_SOD-123.kicad_mod"), "zig:D_SOD-123", "D2", "B5819W",
              101.13, 20.25, 180, True, {"1": "+5V", "2": "+3V3"})
    assert pcb.remove(seg_at(pcb, "+5V", "B.Cu", 100.78, 20.25)) == 1
    pcb.segment("+5V", "B.Cu", [(102.78, 20.25), (102.77, 22.24)], 0.4)
    # Aufdruck
    pcb.remove(lambda it: head(it) == "gr_text" and it.startswith('(gr_text "3.3V"'))
    pcb.remove(lambda it: head(it) == "gr_text" and it.startswith('(gr_text "PAIR"'))
    pcb.gr_text("PAIR", 98.65, 15.6, 90, "B.SilkS")
    pcb.items = [it.replace("(at 104.3 16.8 0)", "(at 104.3 17.4 0)") if it.startswith('(gr_text "SUMPSENSE') else it
                 for it in pcb.items]
    pcb.gr_text("3V3", 98.68, 22.25, 90, "B.SilkS")
    pcb.save()


def internal():
    d, pcb = load("internal")
    lib = os.path.join(d, "zig.pretty")
    # alte JP2-Stiche zu den Vias (+5V 84.45/23.35, +3V3 83.15/22.8)
    assert pcb.remove(seg_at(pcb, "+5V", "B.Cu", 84.45, 24.35)) == 1
    assert pcb.remove(seg_at(pcb, "+3V3", "B.Cu", 83.15, 24.35)) == 1
    # J4 3V3: Lötloch zwischen U2 und C3 (Aufdruck unten), oben über R22 an die 3V3-Schiene
    pcb.place(os.path.join(lib, "hole_1x1.kicad_mod"), "zig:hole_1x1", "J4", "3V3",
              80.3, 24.9, 0, False, {"1": "+3V3"})
    pcb.segment("+3V3", "F.Cu", [(80.3, 24.9), (79.9, 25.3), (76.2, 25.3), (75.82, 24.92), (75.82, 24.6)], 0.3)
    # D2 unten links daneben: Anode (2) an die 3V3-Via (75.3, 23.6), Kathode (1) an die alte
    # 5V-Bahn zum J1-5V-Loch (Ende bei 84.45/23.35), zwischen 3V3-Bahn und J4 durch
    pcb.place(os.path.join(lib, "D_SOD-123.kicad_mod"), "zig:D_SOD-123", "D2", "B5819W",
              77.0, 24.85, 180, True, {"1": "+5V", "2": "+3V3"})
    pcb.segment("+3V3", "B.Cu", [(75.35, 24.85), (75.35, 23.65)], 0.4)
    pcb.segment("+5V", "B.Cu", [(78.65, 24.85), (78.65, 23.55), (84.25, 23.55), (84.45, 23.35)], 0.3)
    pcb.remove(lambda it: head(it) == "gr_text" and it.startswith('(gr_text "3.3V"'))
    pcb.save()


if __name__ == "__main__":
    {"internal": internal, "external": external}[sys.argv[1]]()
