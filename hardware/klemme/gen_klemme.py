#!/usr/bin/env python3
"""Schreibt klemme_daten.scad: Kontaktpunkte und Fanglöcher der Flash-Klemmen aus den .kicad_pcb.

  python3 hardware/klemme/gen_klemme.py

Klemmen-Koordinaten (siehe klemme.scad):
  X = Klemmrichtung (Schienenbacke -X, Pogo-Backe +X), Platinenmitte bei X = 0
  Y = quer zur Platine (Platinenbreite), 0 = Platinenmitte
  Z = Druckhöhe = Längsachse der Platine, Z = KiCad-x - z0

Blick von der Pogo-Backe (+X) auf die Platine: Z läuft nach links. Liegt die Unterseite zur
Pogo-Backe, sieht man sie wie in KiCads gespiegelter Ansicht (x links, y unten): Y = -(y - ym).
Liegt die Oberseite zur Pogo-Backe, ist es die um 180° gedrehte Draufsicht (x links, y oben):
Y = +(y - ym).
"""

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
sys.path.insert(0, HW)
from pcbtext import Pcb, block_end, head  # noqa: E402

# Platine: Seite zur Pogo-Backe ("B"/"F"), Abstand Schienenbacke - Platine (Auflage), Stifte (Name, Ref, Pad)
# B: Unterseite flach zu den Stiften, Schienenbacke liegt oben auf dem Modulschirm (2,4 mm)
# F: Oberseite mit Bauteilen zu den Stiften (Türmchen um die Stifte), Schienenbacke flach unten
BOARDS = {
    "sumpsense-16s-external": ("B", 2.4, [("GND", "J1", "1"), ("5V", "J1", "2"), ("D+", "J3", "1"),
                                           ("D-", "J3", "2"), ("PAIR", "JP1", "1")]),
    "sumpsense-16s-external-solar": ("B", 2.4, [("GND", "J4", "1"), ("5V", "J1", "2"), ("D+", "J3", "1"),
                                                 ("D-", "J3", "2"), ("PAIR", "JP1", "1")]),
    "sumpsense-16s-internal": ("F", 0.0, [("GND", "J1", "1"), ("5V", "J1", "2"), ("D+", "J3", "1"),
                                          ("D-", "J3", "2"), ("PAIR", "JP1", "1")]),
    "sumpsense-16s-internal-solar": ("F", 0.0, [("GND", "J1", "1"), ("5V", "J1", "2"), ("D+", "J3", "1"),
                                                ("D-", "J3", "2"), ("PAIR", "JP1", "1")]),
    "sumpsense-24i": ("F", 0.0, [("GND", "J1", "1"), ("VCC", "J1", "2"), ("UPDI1", "J1", "5"),
                                 ("UPDI2", "J1", "6")]),
}
# B-Platinen: Die Schienenbacke liegt auf dem Modul (2,4 mm). Dahinter kommt sie mit einem Absatz näher
# an die Platine (über D1/U2/Q1, ~1,1 mm hoch), damit die Halbkugel ohne Sockel ins MH1-Loch reicht.
ABSATZ = {"B": (109.15, 1.4)}   # KiCad-x, ab dem die Backe näher ist (Modulende 108,99), Abstand dort
RAND = 2.0          # Klemme reicht so weit über den äußersten Stift / das Fangloch hinaus (Z)
TURM = {"F": 0.9, "B": 0.0}   # Pogo-Fläche über der Platine (bei F stehen die Stifte in Türmchen)
LUFT_H = 0.2        # Bauteile, die näher als das an eine Backenfläche reichen, bekommen eine Tasche
# Bauteilhöhe über der Platine (größter Wert laut Datenblatt bzw. KiCad-3D-Modell, etwas aufgerundet).
# 0 = nur Kupfer (Pads, Löcher, Elektroden, Leiterantenne). Unbekannte Gehäuse brechen ab.
HOEHE = {
    "R_0402_1005Metric": 0.40, "C_0402_1005Metric": 0.55, "C_0603_1608Metric": 0.95, "C_0805_2012Metric": 1.45,
    "SOT-23": 1.15, "SOT-23-3": 1.15, "SOT-23-5": 1.15, "D_SOD-123F": 1.15, "D_SOD-123": 1.35,
    "Crystal_SMD_3225-4Pin_3.2x2.5mm": 1.0, "QFN-32-1EP_4x4mm_P0.4mm_EP2.65x2.65mm": 1.0,
    "QFN-28-1EP_4x4mm_P0.4mm_EP2.4x2.4mm": 1.0, "QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm": 1.0,
    "VQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm": 1.0, "SNT-4A": 0.55,
    "ESP32-H2-MINI-1": 2.4, "ESP32-H2-MINI-1U": 2.4,      # Modul: Auflage der Schienenbacke (B)
    "MountingHole_2.7mm_M2.5": 0, "electrode": 0, "IFA_DN007": 0, "holes_1x2": 0, "holes_1x3": 0,
    "holes_6": 0, "hole_1x1": 0, "pair_pads": 0, "solder_pad": 0, "solder_pads_1x2": 0, "solder_pads_1x3": 0,
}
MODUL = ("ESP32-H2-MINI-1", "ESP32-H2-MINI-1U")
W_MIN = 14.0        # Mindest-Druckhöhe der Klemme
# Funkmodul auf der Schienenseite (B-Platinen): Aussparung zwischen den Schienen bis hinter das Modul.
# Courtyard = Gehäuse + 0,25 mm; dazu MODUL_LUFT für Gehäusetoleranz (Datenblatt ±0,2 mm) und Bestückung.
MODUL_LUFT = 0.5


def pads(p, ref):
    it = p.items[p.footprint(ref)]
    x0, y0, r = p.fp_at(ref)
    import math
    c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
    out = {}
    for m in re.finditer(r'\(pad "([^"]*)" (\w+) (\w+)', it):
        b = it[m.start():block_end(it, m.start())]
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", b)
        sz = re.search(r"\(size ([\d.]+) ([\d.]+)", b)
        drill = re.search(r"\(drill ([\d.]+)", b)
        px, py = float(at.group(1)), float(at.group(2))
        out[m.group(1)] = (x0 + px * c + py * s, y0 - px * s + py * c, m.group(2),
                           float(sz.group(1)), float(sz.group(2)), float(drill.group(1)) if drill else 0.0)
    return out


def courtyard(it, x0, y0, r):
    """Bounding Box des Courtyards (F/B.CrtYd) in Platinenkoordinaten."""
    c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
    pts = []
    for m in re.finditer(r"\(fp_(?:line|rect|poly|circle|arc)", it):
        b = it[m.start():block_end(it, m.start())]
        if "CrtYd" not in b:
            continue
        loc = [(float(a), float(d)) for a, d in re.findall(r"\((?:start|end|mid|center|xy) ([-\d.]+) ([-\d.]+)\)", b)]
        if b.startswith("(fp_circle"):
            (cx, cy), (ex, ey) = loc[0], loc[1]
            rr = math.hypot(ex - cx, ey - cy)
            loc = [(cx - rr, cy - rr), (cx + rr, cy + rr), (cx - rr, cy + rr), (cx + rr, cy - rr)]
        pts += [(x0 + px * c + py * s, y0 - px * s + py * c) for px, py in loc]
    if not pts:
        return None
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def bauteile(p, name):
    """[(Ref, Lage F/B, Footprint, Höhe, x0, x1, y0, y1)] aller Bauteile mit Höhe > 0."""
    out = []
    for it in p.items:
        if head(it) != "footprint":
            continue
        ref = re.search(r'\(property "Reference" "([^"]*)"', it).group(1)
        fp = re.match(r'\(footprint "([^"]*)"', it).group(1).split(":")[-1]
        if fp not in HOEHE:
            raise SystemExit(f"{name}: Höhe für Footprint {fp} ({ref}) unbekannt, in HOEHE eintragen")
        if not HOEHE[fp]:
            continue
        lage = re.search(r'\n\t\t\(layer "([^"]*)"\)', it).group(1)[0]
        bb = courtyard(it, *p.fp_at(ref))
        if bb is None:
            raise SystemExit(f"{name}: {ref} ohne Courtyard")
        out.append((ref, lage, fp, HOEHE[fp], *bb))
    return out


def board(name):
    side, s_r, pins = BOARDS[name]
    path = os.path.join(HW, name, name + ".kicad_pcb")
    p = Pcb(path)
    ys = [float(v) for it in p.items if head(it).startswith("gr_") and "Edge.Cuts" in it
          for v in re.findall(r"\((?:start|end) [-\d.]+ ([-\d.]+)\)", it)]
    ym = (min(ys) + max(ys)) / 2
    breite = max(ys) - min(ys)
    thick = float(re.search(r"\(thickness ([\d.]+)\)", p.text).group(1))
    mh = pads(p, "MH1")
    mhx, mhy, _, mhd, _, _ = list(mh.values())[0] if mh else (None,) * 6
    if not mh:   # MountingHole ohne Pad: Bohrung steht im Footprint als np_thru_hole
        raise SystemExit(f"{name}: MH1 ohne Pad")
    sgn = -1 if side == "B" else 1
    stifte = []
    for label, ref, pad in pins:
        x, y, typ, w, h, drill = pads(p, ref)[pad]
        stifte.append((label, x, sgn * (y - ym), typ == "thru_hole", min(w, h)))
    xs = [s[1] for s in stifte] + [mhx]
    z0 = min(xs) - RAND
    z1 = max(xs) + RAND + mhd / 2
    if z1 - z0 < W_MIN:
        z0 -= (W_MIN - (z1 - z0)) / 2
        z1 = z0 + W_MIN
    ax, s_r2 = ABSATZ.get(side, (z1, s_r))
    assert side not in ABSATZ or ax < mhx, f"{name}: MH1 liegt vor dem Absatz"

    # Bauteile im Klemmbereich: auf der Stiftseite Taschen, auf der Schienenseite nur prüfen
    s_p = TURM[side]
    taschen = []
    modul = (0, 0, 0, 0, 0)
    for ref, lage, fp, h, bx0, bx1, by0, by1 in bauteile(p, name):
        if bx1 < z0 or bx0 > z1:
            continue
        if lage == side:            # Stiftseite
            if h > s_p - LUFT_H:
                ya, yb = sorted((sgn * (by0 - ym), sgn * (by1 - ym)))
                taschen.append((ref, ya, yb, bx0 - z0, bx1 - z0, h))
            for l, sx, sy, tht, d in stifte:   # Türmchen (F) dürfen kein Bauteil berühren
                rt = (1.5 if tht else 1.0) / 2 if s_p else 0
                if rt and bx0 + 0.2 - rt < sx < bx1 - 0.2 + rt and by0 + 0.2 - rt < sy * sgn + ym < by1 - 0.2 + rt:
                    raise SystemExit(f"{name}: Türmchen {l} trifft {ref}")
        else:                       # Schienenseite: Auflage ist s_r bzw. hinter dem Absatz s_r2
            if fp in MODUL:
                ya, yb = sorted((sgn * (by0 - ym), sgn * (by1 - ym)))
                modul = (bx0 - z0 - MODUL_LUFT, bx1 - z0 + MODUL_LUFT, ya - MODUL_LUFT, yb + MODUL_LUFT, h)
                continue
            frei = s_r if bx0 < ax else s_r2
            if bx1 > ax and bx0 < ax:
                frei = min(s_r, s_r2)
            if h > frei - LUFT_H:
                raise SystemExit(f"{name}: {ref} ({h} mm) stößt an die Schienenbacke ({frei} mm)")
    # Absatz erst bei modul[1] (> ax), dort ist mehr Platz als oben geprüft
    assert not modul[4] or modul[1] < mhx - z0 - mhd / 2 - 1.0, f"{name}: Modulaussparung reicht bis MH1"
    return dict(name=name, side=side, modul=modul, s_r=s_r, s_p=s_p, taschen=taschen, absatz=(ax - z0, s_r2), thick=thick, breite=breite, z0=z0, w=z1 - z0,
                mh=(sgn * (mhy - ym), mhx - z0, mhd), stifte=[(l, yy, x - z0, tht, d) for l, x, yy, tht, d in stifte])


def scad(b):
    st = ", ".join('["%s", %.3f, %.3f, %s, %.2f]' % (l, y, z, "true" if t else "false", d) for l, y, z, t, d in b["stifte"])
    ta = ", ".join('[%.3f, %.3f, %.3f, %.3f, %.2f]' % (ya, yb, za, zb, h) for _, ya, yb, za, zb, h in b["taschen"])
    return ('    ["%s", ["%s", %.2f, %.2f, %.2f, %.3f, [%.3f, %.3f, %.2f], [%s], [%.3f, %.2f], %.2f, [%s], [%.3f, %.3f, %.3f, %.3f, %.2f]]]'
            % (b["name"], b["side"], b["s_r"], b["thick"], b["breite"], b["w"], *b["mh"], st, *b["absatz"], b["s_p"], ta, *b["modul"]))


def main():
    rows = [board(n) for n in BOARDS]
    out = os.path.join(HERE, "klemme_daten.scad")
    with open(out, "w", encoding="utf-8") as f:
        f.write("// erzeugt von gen_klemme.py aus den .kicad_pcb, nicht von Hand ändern\n")
        f.write("// [Platine, [Seite zu den Stiften, Auflage Schienenbacke, Dicke, Breite, Druckhöhe W,\n")
        f.write("//   [MH1 Y, MH1 Z, MH1 Ø], [[Name, Y, Z, Lötloch?, Padbreite], …], [Absatz ab Z, Abstand dort],\n")
        f.write("//   Pogo-Fläche über der Platine, [[Tasche Y0, Y1, Z0, Z1, Bauteilhöhe], …],\n")
        f.write("//   [Modul auf der Schienenseite Z0, Z1, Y0, Y1 inkl. MODUL_LUFT, Höhe] (0 = keins)]]\n")
        f.write("klemmen = [\n" + ",\n".join(scad(b) for b in rows) + "\n];\n")
    for b in rows:
        print("%-30s %s  W %.1f mm  MH1 Y %.2f Z %.2f  Stifte %s" % (
            b["name"], b["side"], b["w"], b["mh"][0], b["mh"][1],
            " ".join("%s(%.2f/%.2f)" % (l, y, z) for l, y, z, _, _ in b["stifte"])))
        print("    Taschen: %s" % (" ".join("%s(%.2f)" % (r, h) for r, _, _, _, _, h in b["taschen"]) or "-"))


if __name__ == "__main__":
    main()
