"""Solar-Varianten der 16s-Platinen: Kopf verlängert, darauf der LiFePO4-Solarlader.

  python3 gen_solar.py [internal]     (danach: kicad-cli pcb drc --refill-zones --save-board im Zielordner,
                                       erst dann gen_sch.py (liest die von KiCad gespeicherten Pads), pft.py check)

external-solar ist seitdem von Hand gelegt (relayout_external_solar.py); `external --neu` würde
es mit dem alten Block überschreiben.

Quelle ist die fertige Basisplatine (sumpsense-16s-<x>); das Skript erzeugt daraus
sumpsense-16s-<x>-solar/ neu. Änderungen an der Basis also dort machen und hier neu erzeugen.

Lader wie xiao-charger-solar-lifepo4 (pegel-mesh), ohne Temperatursicherung:
- U3 NEH2000BY: Spannungsverdoppler mit MPPT für 1-3 Solarzellen SM141K04LV (35 uW … 2 mW),
  C11 an VREF, C10 an VBAT, C9 an VIN (Beschaltung nach Datenblatt Fig. 1/14).
- U4 S-1000C33 (CMOS-Ausgang) legt DISABLE direkt auf VBAT, sobald der Akku 3,37-3,57 V hat
  (Ladeschluss). Ohne Temperatursicherung entfallen TMP390, R1-R4 und Q4 des Originals.
- U5 S-1000C28 + Q2/Q3 (CMOS-Inverter) + Q4 (P-Kanal): trennt die Last unter 2,77-2,83 V vom Akku,
  wieder an ab 2,86-3,03 V. Q4 speist das 3V3-Netz der Platine (ein Ventil dann an 3V3).
- J5 SOLAR und J6 AKKU: Lötpads auf der Unterseite.

internal-solar übernimmt den von Hand gepackten Block der external-solar (Bauteile, Bahnen, Vias
mit x <= 92,2 dort), um COMPACT_DX nach links vor die Leiterantenne verschoben. Statt der
Randkreuzungen zum Modul hängt 3V3 unten an der 3V3-Via der Basis, GND über die Füllung der unteren
Hälfte. Um das Antennenfeld (obere Hälfte ohne Füllung) legt antenna_cage() einen gleichmäßigen
GND-Via-Käfig: links vor dem Lader, unten an der Füllkante, rechts vor Quarz/Chip. Änderungen am Block also in external-solar machen und internal neu erzeugen.

(Der alte, breite Block in PARTS/TRACKS/VIAS dient nur noch `external --neu`.)
"""

import math
import os
import re
import shutil
import sys

from pcbtext import NUM, Pcb, block_end, fmt, head

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_FP = [os.path.expanduser("~/.local/share/kicad/squashfs-root/usr/share/kicad/footprints"),
            "/usr/share/kicad/footprints"]
LADER = os.path.join(HERE, "lader", "lader.pretty")

# ---------------------------------------------------------------- Block (external-Koordinaten)
# ref, Bibliothek:Footprint, Wert, x, y, Drehung, unten, {Pad: Netz}, LCSC
PARTS = [
    ("U3", "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm", "NEH2000BY", 88.6, 15.6, 0, False,
     {"1": "GND", "2": "CHG_OFF", "3": "VREF", "4": "GND", "5": "VBAT", "6": "GND", "7": "GND", "8": "VBAT",
      "9": "GND", "10": "VBAT", "11": "VBAT", "12": "VBAT", "13": "GND", "14": "SOLAR", "17": "GND",
      "15": "unconnected-(U3-NC-Pad15)", "16": "unconnected-(U3-NC-Pad16)"}),
    ("C9", "Capacitor_SMD:C_0603_1608Metric", "5.6nF", 85.0, 12.95, 180, False, {"1": "SOLAR", "2": "GND"}),
    ("C11", "Capacitor_SMD:C_0603_1608Metric", "2.2uF", 84.3, 16.6, 0, False, {"1": "GND", "2": "VREF"}),
    ("C10", "Capacitor_SMD:C_0603_1608Metric", "2.2uF", 88.2, 18.75, 0, False, {"1": "VBAT", "2": "GND"}),
    ("U4", "lader:SNT-4A", "S-1000C33", 84.6, 14.9, 180, False, {"1": "CHG_OFF", "2": "GND", "3": "unconnected-(U4-NC-Pad3)", "4": "VBAT"}),
    ("U5", "Package_TO_SOT_SMD:SOT-23-5", "S-1000C28", 79.85, 22.6, 270, False,
     {"1": "BAT_OK", "2": "VBAT", "3": "GND", "4": "unconnected-(U5-NC-Pad4)",
      "5": "unconnected-(U5-NC-Pad5)"}),
    ("Q2", "Package_TO_SOT_SMD:SOT-23", "AO3400A", 83.4, 21.5, 90, False,
     {"1": "BAT_OK", "2": "GND", "3": "LOAD_OFF"}),
    ("Q3", "Package_TO_SOT_SMD:SOT-23", "AO3401A", 86.85, 21.5, 90, False,
     {"1": "BAT_OK", "2": "VBAT", "3": "LOAD_OFF"}),
    ("Q4", "Package_TO_SOT_SMD:SOT-23", "AO3401A", 90.3, 21.5, 90, False,
     {"1": "LOAD_OFF", "2": "VBAT", "3": "+3V3"}),
    ("J5", "lader:solder_pads_1x2", "SOLAR", 81.6, 12.95, 180, True, {"1": "SOLAR", "2": "GND"}),
    ("J6", "lader:solder_pads_1x2", "AKKU", 84.8, 17.0, 180, True, {"1": "VBAT", "2": "GND"}),
]

F, B = "F.Cu", "B.Cu"
# Netz, Lage, Breite, Punkte
TRACKS = [
    # NEH2000BY: GND-Pins an das Thermopad
    ("GND", F, 0.2, [(87.1375, 14.85), (88.0, 14.85)]),
    ("GND", F, 0.2, [(87.1375, 16.35), (88.0, 16.35)]),
    ("GND", F, 0.2, [(88.35, 17.0625), (88.35, 16.2)]),
    ("GND", F, 0.2, [(88.85, 17.0625), (88.85, 16.2)]),
    ("GND", F, 0.2, [(90.0625, 16.35), (89.2, 16.35)]),
    ("GND", F, 0.2, [(89.35, 14.1375), (89.35, 15.0)]),
    # VBAT: Pins 10-12 an die Schiene x = 90.85, Pins 5/8 an die Leiste y = 17.9
    ("VBAT", F, 0.25, [(90.0625, 14.85), (90.85, 14.85), (90.85, 17.9)]),
    ("VBAT", F, 0.25, [(90.0625, 15.35), (90.85, 15.35)]),
    ("VBAT", F, 0.25, [(90.0625, 15.85), (90.85, 15.85)]),
    ("VBAT", F, 0.25, [(87.85, 17.0625), (87.85, 17.9)]),
    ("VBAT", F, 0.25, [(89.35, 17.0625), (89.35, 17.9)]),
    ("VBAT", F, 0.3, [(79.85, 17.9), (91.6, 17.9)]),
    ("VBAT", F, 0.3, [(87.425, 18.75), (87.425, 17.9)]),                   # C10
    ("VBAT", F, 0.3, [(79.85, 15.225), (79.85, 21.4625)]),                   # Stamm links: U4, U5
    ("VBAT", F, 0.25, [(79.85, 15.225), (83.76, 15.225)]),                  # U4 VDD
    ("VBAT", F, 0.3, [(91.6, 17.9), (91.6, 23.9), (87.8, 23.9), (87.8, 22.4375)]),  # Q3/Q4 Source
    ("VBAT", F, 0.3, [(91.25, 23.9), (91.25, 22.4375)]),
    # SOLAR: Via -> C9 -> Pin 14
    ("SOLAR", F, 0.25, [(89.7, 12.8), (89.25, 12.8), (88.85, 13.2)]),
    ("SOLAR", F, 0.2, [(88.85, 14.1375), (88.85, 13.2), (85.775, 13.2)]),
    # VREF, Ladeschluss
    ("VREF", F, 0.2, [(87.1375, 15.85), (86.35, 15.85), (85.6, 16.6), (85.075, 16.6)]),
    ("CHG_OFF", F, 0.2, [(85.44, 15.225), (85.565, 15.35), (87.1375, 15.35)]),
    ("GND", F, 0.2, [(85.44, 14.575), (85.8, 14.575), (86.075, 14.85), (87.1375, 14.85)]),
    # Tiefentladeschutz
    ("BAT_OK", F, 0.25, [(80.8, 21.4625), (81.6, 21.4625), (82.45, 22.3125), (82.45, 22.4375)]),
    ("BAT_OK", F, 0.25, [(82.45, 22.4375), (82.45, 24.7), (85.9, 24.7), (85.9, 22.4375)]),
    ("LOAD_OFF", F, 0.25, [(83.4, 20.5625), (86.85, 20.5625), (88.85, 20.5625), (89.35, 21.0625), (89.35, 22.4375)]),
    ("GND", F, 0.3, [(78.9, 21.4625), (78.9, 20.3)]),
    ("GND", F, 0.3, [(84.35, 22.4375), (84.35, 24.0)]),
    ("GND", F, 0.3, [(88.975, 18.75), (88.975, 19.9)]),
    ("GND", F, 0.3, [(83.525, 16.6), (82.5, 16.6)]),
    # Unterseite: Lötpads an die Vias
    ("SOLAR", B, 0.3, [(81.6, 12.95), (81.75, 12.8), (89.7, 12.8)]),
    ("VBAT", B, 0.4, [(84.8, 17.0), (86.0, 17.0), (86.6, 17.6), (86.6, 17.9)]),
]
VIAS = [
    ("SOLAR", 89.7, 12.8), ("VBAT", 86.6, 17.9), ("GND", 88.6, 15.6), ("GND", 78.9, 20.3),
    ("GND", 84.35, 24.0), ("GND", 88.975, 19.9), ("GND", 82.5, 16.6), ("GND", 86.0, 13.9),
]
BLOCK_X = (78.35, 91.75)       # Kupfer des Blocks (min, max) in external-Koordinaten
TEXTS = [("SOLAR+", 84.9, 12.95), ("AKKU+", 87.9, 17.0)]   # Unterseite, neben den Pads

# Kompakter Block aus external-solar
EXT_SOLAR = os.path.join(HERE, "sumpsense-16s-external-solar", "sumpsense-16s-external-solar.kicad_pcb")
BLOCK_REFS = ["U3", "U4", "U5", "Q2", "Q3", "Q4", "C9", "C10", "C11", "J5", "J6"]
COMPACT_XMAX = 92.2               # alles bis hier gehört zum Block (Antennenfeld dort ab 92,39)
COMPACT_EDGE = 85.2               # Kopfkante der external-solar
COMPACT_DX = 72.0 - 92.55         # Laderkupfer (ext. bis 92,125) endet 0,2 mm vor der linken Käfigreihe


def compact_block(pcb, dx):
    """Block aus external-solar in pcb einsetzen, um dx verschoben."""
    src = Pcb(EXT_SOLAR)
    for ref in BLOCK_REFS:
        assert pcb.footprint(ref) is None, ref
        pcb.add(src.items[src.footprint(ref)])
        x, y, _ = src.fp_at(ref)
        pcb.move_footprint(ref, x + dx, y)
    for it in src.items:
        h = head(it)
        if h == "segment":
            a, b = src.seg_geom(it)
            if max(a[0], b[0]) > COMPACT_XMAX:
                continue
            w = float(re.search(r"\(width (%s)\)" % NUM, it).group(1))
            layer = re.search(r'\(layer "([^"]*)"\)', it).group(1)
            pcb.segment(src.net(it), layer, [(a[0] + dx, a[1]), (b[0] + dx, b[1])], w)
        elif h == "via":
            x, y = src.via_at(it)
            if x > COMPACT_XMAX:
                continue
            if src.net(it) == "GND" and abs(x - 92.1) < 0.01:
                continue                      # Käfig von external-solar: hier macht ihn antenna_cage()
            size = float(re.search(r"\(size (%s)\)" % NUM, it).group(1))
            drill = float(re.search(r"\(drill (%s)\)" % NUM, it).group(1))
            pcb.via(src.net(it), x + dx, y, size, drill)
        elif h == "gr_text" and '"B.SilkS"' in it and re.match(r'\(gr_text "(SOLAR\+|AKKU\+)"', it):
            m = re.search(r"\(at (%s) (%s)" % (NUM, NUM), it)
            pcb.gr_text(re.match(r'\(gr_text "([^"]*)"', it).group(1), float(m.group(1)) + dx, float(m.group(2)), 0, "B.SilkS")
    # 3V3: unten vom Block-Via an die 3V3-Via der Basis (75,3 / 23,6)
    pcb.segment("+3V3", B, [(91.85 + dx, 25.45), (72.6, 25.45), (74.45, 23.6), (75.3, 23.6)], 0.4)


# GND-Käfig um das Antennenfeld der internal (ohne Füllung: x 72,3 … 99,184, y bis 19,52)
CAGE_X0, CAGE_X1, CAGE_Y = 72.0, 99.45, 20.0      # linke, rechte, untere Reihe: Vias ganz außerhalb des Felds
CAGE_PITCH = 0.8


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    u = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - u * dx, py - ay - u * dy)


def _obstacles(pcb):
    """Kupfer, an das keine GND-Via darf: (Art, Daten). Pads/Bahnen anderer Netze, alle Vias,
    Kupferpolygone in Footprints (Antenne, Quarz), Sperrflächen."""
    obs = []
    for it in pcb.items:
        h = head(it)
        if h == "segment" and pcb.net(it) != "GND":
            a, b = pcb.seg_geom(it)
            w = float(re.search(r"\(width (%s)\)" % NUM, it).group(1))
            obs.append(("seg", (a, b, w / 2)))
        elif h == "via":
            obs.append(("via", (pcb.via_at(it), 0.6)))           # Mittenabstand zu anderen Vias
        elif h == "zone" and "(keepout" in it:
            pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy (%s) (%s)\)" % (NUM, NUM), it)]
            obs.append(("poly", pts))
        elif h == "footprint":
            ref = re.search(r'\(property "Reference" "([^"]*)"', it).group(1)
            x0, y0, r = pcb.fp_at(ref)
            c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
            tf = lambda px, py: (x0 + px * c + py * s, y0 - px * s + py * c)
            for m in re.finditer(r'\(pad "[^"]*" \w+ \w+', it):
                blk = it[m.start():block_end(it, m.start())]
                if '"F.Cu"' not in blk and '"*.Cu"' not in blk:
                    continue
                net = re.search(r'\(net "([^"]*)"\)', blk)
                if net and net.group(1) == "GND":
                    continue
                at = re.search(r"\(at (%s) (%s)(?: (%s))?\)" % (NUM, NUM, NUM), blk)
                sz = re.search(r"\(size (%s) (%s)\)" % (NUM, NUM), blk)
                cx, cy = tf(float(at.group(1)), float(at.group(2)))
                obs.append(("pad", (cx, cy, float(at.group(3) or 0), float(sz.group(1)) / 2, float(sz.group(2)) / 2)))
            for m in re.finditer(r"\(fp_poly", it):
                blk = it[m.start():block_end(it, m.start())]
                if '"F.Cu"' in blk or '"B.Cu"' in blk:
                    obs.append(("poly", [tf(float(a), float(b)) for a, b in re.findall(r"\(xy (%s) (%s)\)" % (NUM, NUM), blk)]))
    return obs


def _free(obs, x, y, r=0.225, clr=0.2):
    for kind, d in obs:
        if kind == "seg":
            (a, b, hw) = d
            if _seg_dist(x, y, a[0], a[1], b[0], b[1]) < hw + r + clr:
                return False
        elif kind == "via":
            (vx, vy), dmin = d
            if math.hypot(x - vx, y - vy) < dmin:
                return False
        elif kind == "pad":
            cx, cy, ang, hw, hh = d
            a = math.radians(ang)
            u = (x - cx) * math.cos(a) - (y - cy) * math.sin(a)
            v = (x - cx) * math.sin(a) + (y - cy) * math.cos(a)
            if math.hypot(max(abs(u) - hw, 0), max(abs(v) - hh, 0)) < r + clr:
                return False
        elif kind == "poly":
            pts = d
            inside = False
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                    inside = not inside
                if _seg_dist(x, y, ax, ay, bx, by) < r + clr:
                    return False
            if inside:
                return False
    return True


def antenna_cage(pcb):
    """GND-Vias gleichmäßig um das Antennenfeld: links, unten, rechts im 0,8-mm-Raster; wo Kupfer
    anderer Netze im Weg ist, fällt die Via weg. Die alten Stich-Vias an der Unterkante entfallen."""
    pcb.remove(lambda it: head(it) == "via" and pcb.net(it) == "GND" and CAGE_X0 - 0.5 < pcb.via_at(it)[0] < CAGE_X1 + 0.5
               and 19.6 < pcb.via_at(it)[1] < 20.4)
    obs = _obstacles(pcb)
    nx = int((CAGE_X1 - CAGE_X0) / CAGE_PITCH)
    ny = round((CAGE_Y - 12.6) / CAGE_PITCH)
    pts = [(CAGE_X0, round(12.6 + CAGE_PITCH * k, 3)) for k in range(ny)]
    pts += [(round(CAGE_X0 + CAGE_PITCH * k, 3), CAGE_Y) for k in range(nx + 1)]
    pts += [(CAGE_X1, round(12.6 + CAGE_PITCH * k, 3)) for k in range(ny)]
    n = 0
    for x, y in pts:
        if _free(obs, x, y):
            pcb.via("GND", x, y, 0.45, 0.2)
            obs.append(("via", ((x, y), 0.6)))
            n += 1
    print("Käfig: %d von %d GND-Vias" % (n, len(pts)))


VARIANTS = {
    # Basis, alte Kopfkante, Verschiebung des Blocks, neue Kopfkante
    "external": dict(edge_old=97.789, dx=0.0, zone_x_old=98.089),
    "internal": dict(edge_old=72.8, dx=71.4 - BLOCK_X[1], zone_x_old=73.104),
}


def fp_path(lib_id):
    lib, name = lib_id.split(":")
    if lib == "lader":
        return os.path.join(LADER, name + ".kicad_mod")
    for d in KICAD_FP:
        p = os.path.join(d, lib + ".pretty", name + ".kicad_mod")
        if os.path.isfile(p):
            return p
    raise SystemExit(f"Footprint {lib_id} nicht gefunden")


def build(name):
    v = VARIANTS[name]
    dx = v["dx"]
    src_dir = os.path.join(HERE, f"sumpsense-16s-{name}")
    dst_name = f"sumpsense-16s-{name}-solar"
    dst_dir = os.path.join(HERE, dst_name)
    os.makedirs(dst_dir, exist_ok=True)
    pcb = Pcb(os.path.join(src_dir, f"sumpsense-16s-{name}.kicad_pcb"))
    edge = round(BLOCK_X[0] + dx - 0.5, 3) if name == "external" else round(COMPACT_EDGE + COMPACT_DX, 3)
    zone_x = round(edge + 0.3, 3)

    # Umriss: Kopfkante nach links
    eo = fmt(v["edge_old"])
    for i, it in enumerate(pcb.items):
        if head(it) == "gr_line" and "Edge.Cuts" in it:
            pcb.items[i] = re.sub(r"\((start|end) %s " % re.escape(eo), lambda m: "(%s %s " % (m.group(1), fmt(edge)), it)
    # Zonen: alte Kopfkante -> neue; gefüllte Flächen weg (DRC füllt neu)
    zo = fmt(v["zone_x_old"])
    for i, it in enumerate(pcb.items):
        if head(it) != "zone" or '(net "GND")' not in it:
            continue
        it = re.sub(r"\n\t\t\(filled_polygon.*?\n\t\t\)", "", it, flags=re.S)
        if name == "external":
            it = it.replace("(xy %s 12.3)" % zo, "(xy %s 12.3)" % fmt(zone_x)).replace(
                "(xy %s 25.7)" % zo, "(xy %s 25.7)" % fmt(zone_x))
        else:
            # vor der Antenne nur bis 72.3 (0,8 mm Luft), darunter wie bisher an die untere Hälfte
            it = it.replace("(xy %s 19.52)" % zo, "(xy %s 12.3) (xy 72.3 12.3) (xy 72.3 19.52)" % fmt(zone_x)).replace(
                "(xy %s 25.7)" % zo, "(xy %s 25.7)" % fmt(zone_x))
        pcb.items[i] = it

    if name == "external":
        for ref, lib_id, val, x, y, rot, bottom, nets in PARTS:
            assert pcb.footprint(ref) is None, ref
            pcb.place(fp_path(lib_id), lib_id, ref, val, x + dx, y, rot, bottom, nets)
        for net, layer, w, pts in TRACKS:
            pcb.segment(net, layer, [(px + dx, py) for px, py in pts], w)
        for net, x, y in VIAS:
            pcb.via(net, x + dx, y, 0.6 if net != "GND" else 0.5, 0.3 if net != "GND" else 0.25)
        for t, x, y in TEXTS:
            pcb.gr_text(t, x + dx, y, 0, "B.SilkS")
        # Die Antennen-Sperrfläche im Modul-Footprint gilt für das MINI-1 (Leiterantenne). Die Solar-
        # Variante ist nur für das MINI-1U (U.FL) gedacht: Sperrfläche raus, sonst trennt sie den Kopf ab.
        i = pcb.footprint("U1")
        pcb.items[i] = pcb.items[i].replace('(footprint "zig:ESP32-H2-MINI-1"', '(footprint "lader:ESP32-H2-MINI-1U"', 1)
        pcb.items[i] = re.sub(r'\n\t\t\(zone\n(?:(?!\n\t\t\)).)*?\(name "Antenne"\).*?\n\t\t\)', "", pcb.items[i], flags=re.S)
        assert '(name "Antenne")' not in pcb.items[i]
        # 3V3 vom Lastschalter unten zum 3V3-Eingang J4
        pcb.via("+3V3", 90.3, 19.45)
        pcb.segment("+3V3", F, [(90.3, 20.5625), (90.3, 19.45)], 0.4)
        pcb.segment("+3V3", B, [(90.3, 19.45), (92.5, 21.65), (98.13, 21.65), (98.73, 22.25)], 0.4)
    else:
        compact_block(pcb, COMPACT_DX)
        antenna_cage(pcb)

    # 3D-Modelle der Basis
    pcb.items = [it.replace("${KIPRJMOD}/3d/", "${KIPRJMOD}/../sumpsense-16s-%s/3d/" % name) for it in pcb.items]

    # Titel
    for i, it in enumerate(pcb.items):
        if head(it) == "gr_text" and it.startswith('(gr_text "SUMPSENSE-16S'):
            pcb.items[i] = re.sub(r'^\(gr_text "([^"]*)"', lambda m: '(gr_text "%s SOLAR"' % m.group(1), it)

    pcb.save(os.path.join(dst_dir, dst_name + ".kicad_pcb"))

    # Projektdateien
    pro = open(os.path.join(src_dir, f"sumpsense-16s-{name}.kicad_pro"), encoding="utf-8").read()
    if name == "internal":   # Block aus external-solar nutzt Vias 0,45/0,2 wie external
        pro = pro.replace('"min_via_diameter": 0.5,', '"min_via_diameter": 0.45,')
    open(os.path.join(dst_dir, dst_name + ".kicad_pro"), "w", encoding="utf-8").write(
        pro.replace(f"sumpsense-16s-{name}", dst_name))
    shutil.copy(os.path.join(src_dir, f"sumpsense-16s-{name}.kicad_dru"), os.path.join(dst_dir, dst_name + ".kicad_dru"))
    open(os.path.join(dst_dir, "fp-lib-table"), "w", encoding="utf-8").write(
        '(fp_lib_table\n\t(version 7)\n'
        f'\t(lib (name "zig") (type "KiCad") (uri "${{KIPRJMOD}}/../sumpsense-16s-{name}/zig.pretty") (options "") (descr "Footprints der Basisplatine"))\n'
        '\t(lib (name "lader") (type "KiCad") (uri "${KIPRJMOD}/../lader/lader.pretty") (options "") (descr "Solarlader"))\n)\n')
    print(dst_dir, "Kopfkante", edge, "Länge", round(197.8 - edge, 2), "mm")


if __name__ == "__main__":
    # external-solar ist inzwischen von Hand gelegt (relayout_external_solar.py) und würde überschrieben
    names = sys.argv[1:] or ["internal"]
    if "external" in names and "--neu" not in names:
        raise SystemExit("external-solar ist Handlayout; nur mit --neu neu erzeugen (überschreibt es)")
    for n in names:
        if n != "--neu":
            build(n)
