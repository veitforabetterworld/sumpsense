"""Ventilausgang ohne Bezug zur Platinenversorgung: SMF15A statt Freilaufdiode, D2 entfällt.

  python3 ventil_tvs.py internal|external|external-solar     (einmalig je Platine)

- D1 war eine B5819W von VLV (DRAIN) nach 5V. Hängt das Ventil an einer eigenen, höheren Spannung,
  hätte sie diese ins 5V-Netz geleitet. Jetzt klemmt eine TVS SMF15A (SOD-123F, Kathode an DRAIN,
  Anode an GND) die Abschaltspitze bei rund 17-24 V; Q1 (AO3400A) hält 30 V. Das Ventil hängt
  zwischen seiner Versorgung (bis 15 V, z. B. 5V-Pin oder 3V3) und VLV.
- D2 (B5819W 3V3 -> 5V, Ventilstrom bei Betrieb an 3V3) entfällt damit samt Bahnen.
- internal-solar entsteht danach neu mit gen_solar.py aus internal.
Danach gen_sch.py im jeweiligen Ordner und `python3 tools/kicad/pft.py check`.
"""

import os
import sys

from gen_solar import fp_path
from pcbtext import Pcb, head

HERE = os.path.dirname(os.path.abspath(__file__))
F, B = "F.Cu", "B.Cu"
TVS = "Diode_SMD:D_SOD-123F"


def near(a, b, t=0.01):
    return abs(a[0] - b[0]) < t and abs(a[1] - b[1]) < t


class Board:
    def __init__(self, name):
        self.pcb = Pcb(os.path.join(HERE, f"sumpsense-16s-{name}", f"sumpsense-16s-{name}.kicad_pcb"))
        assert self.pcb.footprint("D2") is not None, f"{name}: D2 fehlt schon, nichts zu tun"

    def rm(self, net, layer, p, q):
        pcb = self.pcb

        def f(it):
            if head(it) != "segment" or pcb.net(it) != net or '(layer "%s")' % layer not in it:
                return False
            a, b = pcb.seg_geom(it)
            return (near(a, p) and near(b, q)) or (near(a, q) and near(b, p))
        assert pcb.remove(f) == 1, (net, layer, p, q)

    def tvs(self, x, y, rot):
        self.pcb.remove_footprint("D1")
        self.pcb.remove_footprint("D2")
        self.pcb.place(fp_path(TVS), TVS, "D1", "SMF15A", x, y, rot, False, {"1": "/DRAIN", "2": "GND"})


def internal():
    b = Board("internal")
    pcb = b.pcb
    # D1 0,1 mm höher (Bestückungsdruck frei von den J1-Löchern), gedreht: Kathode (1) rechts an DRAIN,
    # Anode (2) links an GND
    b.tvs(90.1, 22.55, 180)
    # 5V von U2/C3 lief über das alte D1-Pad zum J1-5V-Loch: jetzt per Via auf die alte D2-Bahn unten
    b.rm("+5V", F, (88.45, 22.6), (88.45, 24.25))
    b.rm("+5V", F, (88.45, 24.25), (88.7, 24.5))
    b.rm("+5V", F, (80.0375, 22.6), (88.45, 22.6))
    pcb.segment("+5V", F, [(80.0375, 22.6), (83.6, 22.6), (83.6, 23.55)], 0.6)
    pcb.via("+5V", 83.6, 23.55, 0.6, 0.3)
    b.rm("+5V", B, (78.65, 24.85), (78.65, 23.55))
    b.rm("+5V", B, (78.65, 23.55), (84.25, 23.55))
    pcb.segment("+5V", B, [(83.6, 23.55), (84.25, 23.55)], 0.3)
    # Anode an das J1-GND-Loch
    pcb.segment("GND", F, [(88.7, 22.55), (87.2, 22.55), (86.16, 23.59), (86.16, 24.5)], 0.5)
    # D2-Stich zur 3V3-Via
    b.rm("+3V3", B, (75.35, 24.85), (75.35, 23.65))
    pcb.save()


def external(name="external"):
    b = Board(name)
    pcb = b.pcb
    # D1 0,25 mm tiefer, gedreht: Anode (2) oben an GND, Kathode (1) unten an DRAIN
    b.tvs(112.46, 18.85, 90)
    # 5V-Knoten (U2-Eingang, C3, Via nach unten) saß auf dem alten D1-Pad: links um die TVS herum
    b.rm("+5V", F, (112.46, 15.862), (112.46, 16.945))
    b.rm("+5V", F, (112.46, 16.945), (110.579, 16.945))
    b.rm("+5V", F, (110.579, 16.945), (110.519, 16.885))
    b.rm("+5V", F, (112.46, 19.0), (112.46, 16.945))
    pcb.segment("+5V", F, [(110.519, 16.885), (110.519, 16.35), (112.46, 16.35), (112.46, 15.862)], 0.5)
    pcb.segment("+5V", F, [(111.5, 16.35), (111.5, 19.0), (112.46, 19.0)], 0.4)
    # GND-Bahn unter D1: jetzt gerade zwischen 5V-Via und DRAIN-Pad durch; Anode an die GND-Bahn rechts
    b.rm("GND", F, (110.519, 18.435), (111.594, 19.51))
    b.rm("GND", F, (111.594, 19.51), (113.355, 19.51))
    pcb.segment("GND", F, [(110.519, 19.4625), (113.355, 19.4625)], 0.15)
    pcb.segment("GND", F, [(112.46, 17.45), (113.355, 17.45)], 0.3)
    # D2-Stiche
    b.rm("+5V", B, (102.78, 20.25), (102.77, 22.24))
    b.rm("+3V3", B, (99.48, 20.25), (99.48, 21.5))
    pcb.save()


if __name__ == "__main__":
    {"internal": internal, "external": external,
     "external-solar": lambda: external("external-solar")}[sys.argv[1]]()
