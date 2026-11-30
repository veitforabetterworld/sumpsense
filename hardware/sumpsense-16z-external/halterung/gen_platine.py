#!/usr/bin/env python3
"""Erzeugt platine_16z_external.scad aus ../sumpsense-16z-external.kicad_pcb.

Koordinaten im SCAD-Modell:
  x = Längsachse, 0 = Platinenkante am Modul (Antennenende), +x Richtung E16
  y = quer, 0 = Platinenmitte (KiCad y = 19), +y = KiCad -y (rechtshändig)
  z = 0 Platinenunterseite, +z Bestückungsseite (oben)

Bauteilhüllen = Bounding Box der KiCad-10-STEP-Modelle (inkl. Anschlüsse),
Modul nach ../3d/ESP32-H2-MINI-1.wrl (Modulplatine + Schirmblech).
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "sumpsense-16z-external.kicad_pcb")
OUT = os.path.join(HERE, "platine_16z_external.scad")

# Bounding Boxes der KiCad-10-STEP-Modelle (x, y, Höhe) in Footprint-Koordinaten,
# ausgelesen aus Capacitor_SMD/Resistor_SMD/Package_TO_SOT_SMD/Diode_SMD.3dshapes
BODY = {
    "R_0402_1005Metric": (1.0, 0.5, 0.35),
    "C_0402_1005Metric": (1.0, 0.5, 0.5),
    "C_0603_1608Metric": (1.6, 0.8, 0.8),
    "SOT-23": (2.5, 3.0, 1.2),
    "SOT-23-3": (2.5, 3.0, 1.2),
    "D_SOD-123": (3.8, 1.6, 1.26),
}
X0, Y0 = None, 19.0  # Ursprung: linke Platinenkante (aus Edge.Cuts), Mitte


def blocks(s, head):
    for m in re.finditer(r"\n\t\(" + head + r"\s", s):
        d, j = 0, m.start() + 1
        while True:
            c = s[j]
            if c == "(":
                d += 1
            elif c == ")":
                d -= 1
                if d == 0:
                    break
            j += 1
        yield s[m.start() + 1 : j + 1]


def main():
    s = open(PCB).read()
    thick = float(re.search(r"\(general\s+\(thickness ([\d.]+)\)", s).group(1))
    # Umriss aus Edge.Cuts (nur gr_line)
    pts = []
    for b in blocks(s, "gr_line"):
        if '"Edge.Cuts"' in b:
            a = tuple(map(float, re.search(r"\(start ([^)]+)\)", b).group(1).split()))
            e = tuple(map(float, re.search(r"\(end ([^)]+)\)", b).group(1).split()))
            pts.append((a, e))
    x0 = min(min(a[0], e[0]) for a, e in pts)
    # Segmente zu Polygon verketten
    segs = pts[:]
    poly = [segs[0][0], segs[0][1]]
    segs.pop(0)
    while segs:
        for i, (a, e) in enumerate(segs):
            if math.dist(a, poly[-1]) < 1e-3:
                poly.append(e)
            elif math.dist(e, poly[-1]) < 1e-3:
                poly.append(a)
            else:
                continue
            segs.pop(i)
            break
        else:
            raise SystemExit("Edge.Cuts nicht geschlossen")
    poly = poly[:-1]
    T = lambda x, y: (round(x - x0, 4), round(-(y - Y0), 4))
    outline = [T(*p) for p in poly]

    tops, pads, holes = [], [], []
    for b in blocks(s, "footprint"):
        name = re.search(r'footprint\s+"([^"]+)"', b).group(1).split(":")[-1]
        layer = re.search(r'\(layer "([^"]+)"', b).group(1)
        at = re.search(r"\(at ([^)]+)\)", b).group(1).split()
        fx, fy = float(at[0]), float(at[1])
        rot = float(at[2]) if len(at) > 2 else 0.0
        ref = re.search(r'"Reference" "([^"]+)"', b).group(1)
        cx, cy = T(fx, fy)
        if name in BODY:
            tops.append((ref, cx, cy, rot, *BODY[name]))
        if name.startswith("MountingHole"):
            d = float(re.search(r"\(drill ([\d.]+)", b).group(1))
            holes.append((ref, cx, cy, d))
        if layer == "B.Cu" and name.startswith("solder_pad"):
            for p in re.finditer(r'\(pad "[^"]*" smd \w+\s*\(at ([^)]+)\)\s*\(size ([^)]+)\)', b):
                pa = p.group(1).split()
                px, py = float(pa[0]), float(pa[1])
                prot = float(pa[2]) if len(pa) > 2 else rot  # Pad-Winkel steht absolut in der Datei
                w, h = map(float, p.group(2).split())
                r = math.radians(rot)
                # KiCad: Footprint-Drehung gegen den Uhrzeigersinn bei y nach unten
                # (B.Cu-Footprints stehen gespiegelt in der Datei, Pad-Koordinaten passen so)
                gx = fx + px * math.cos(r) + py * math.sin(r)
                gy = fy - px * math.sin(r) + py * math.cos(r)
                qx, qy = T(gx, gy)
                pads.append((ref, qx, qy, prot, w, h))
        if name == "ESP32-H2-MINI-1":
            u1 = (cx, cy, rot)

    L = max(p[0] for p in outline)
    W = max(p[1] for p in outline) - min(p[1] for p in outline)
    with open(OUT, "w") as f:
        f.write("// Automatisch erzeugt von gen_platine.py aus sumpsense-16z-external.kicad_pcb, nicht von Hand ändern\n")
        f.write(f"pcb_thick = {thick};\npcb_len = {L};\npcb_w = {W};\n")
        f.write(f"pcb_outline = {[list(p) for p in outline]};\n")
        f.write(f"pcb_holes = {[[h[1], h[2], h[3]] for h in holes]};   // {[h[0] for h in holes]}\n")
        f.write("// [ref, x, y, rot, dx, dy, h]  Hülle über der Oberseite\n")
        f.write("pcb_top_parts = [\n" + ",\n".join(f'  ["{t[0]}", {t[1]}, {t[2]}, {t[3]}, {t[4]}, {t[5]}, {t[6]}]' for t in tops) + "\n];\n")
        f.write("// [ref, x, y, rot, dx, dy]  Lötpads Unterseite\n")
        f.write("pcb_bottom_pads = [\n" + ",\n".join(f'  ["{p[0]}", {round(p[1],4)}, {round(p[2],4)}, {p[3]}, {p[4]}, {p[5]}]' for p in pads) + "\n];\n")
        f.write(f"u1_pos = [{u1[0]}, {u1[1]}, {u1[2]}];\n")
    print(f"{OUT}: {L} x {W} x {thick} mm, {len(tops)} Bauteile, {len(pads)} Pads, {len(holes)} Löcher")


if __name__ == "__main__":
    main()
