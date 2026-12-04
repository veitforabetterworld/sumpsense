#!/usr/bin/env python3
"""Vektorisiert vorlage.png (Klammer aus einem Stück) zu klemme_vorlage.scad.

  python3 hardware/klemme/vektorisiere.py      (braucht potrace und ImageMagick)

Die lila Form wird freigestellt (Blau deutlich über Grün), mit potrace als Polygon nachgezogen und
in Bildpunkten mit y nach oben (potrace) ausgegeben. Dazu die Bezugspunkte, aus denen klemme.scad
Maßstab und Lage der Backen ableitet:
  vorlage_gelenk   Mitte der Gelenkkugel
  vorlage_backe    Mitte zwischen den beiden Spitzen (dort sitzt die Platine)
  vorlage_schnitt  oberhalb davon werden die Zahnspitzen durch die Backen ersetzt
"""

import json
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "vorlage.png")
OUT = os.path.join(HERE, "klemme_vorlage.scad")


def main():
    im = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    form = (b - g > 35) & (r - g > 10)
    h = form.shape[0]

    # Gelenkkugel: Sehnen oben/unten und linker Rand (Bildkoordinaten, y nach unten)
    ys = [y for y in range(190, 280) if form[y, 180:260].any()]
    def seg(y):
        xs = np.nonzero(form[y, 185:262])[0] + 185
        out, s, p = [], xs[0], xs[0]
        for x in xs[1:]:
            if x != p + 1:
                out.append((s, p))
                s = x
            p = x
        out.append((s, p))
        return out
    # Kugelmitte aus zwei waagrechten Sehnen ohne Steg (obere und untere Kappe) und dem linken Rand
    y1, y2 = 199, 263
    a1 = [s for s in seg(y1) if s[0] > 205][0]
    a2 = [s for s in seg(y2) if s[0] > 203][0]
    h1, h2 = (a1[1] - a1[0]) / 2, (a2[1] - a2[0]) / 2
    yc = (h2 ** 2 - h1 ** 2 + y2 ** 2 - y1 ** 2) / (2 * (y2 - y1))
    xc = (a1[0] + a1[1] + a2[0] + a2[1]) / 4
    rk = (h1 ** 2 + (yc - y1) ** 2) ** 0.5

    # Spitzen: oberhalb der ersten Zeile, in der die Arme schmal und getrennt sind
    schnitt = next(y for y in range(100, 200) if (lambda s: len(s) == 2 and s[0][1] - s[0][0] < 40)(
        [t for t in _segs(form[y]) if t[1] - t[0] > 5]))
    oben = [y for y in range(h) if form[y].any()][0]
    li = max(t[1] for y in range(oben, schnitt) for t in _segs(form[y]) if t[1] < xc)
    re_ = min(t[0] for y in range(oben, schnitt) for t in _segs(form[y]) if t[0] > xc - 30)
    backe = ((li + re_) / 2, (oben + schnitt) / 2)

    with tempfile.TemporaryDirectory() as tmp:
        pbm = os.path.join(tmp, "form.pbm")
        Image.fromarray(((~form) * 255).astype(np.uint8)).convert("1").save(pbm)
        js = os.path.join(tmp, "form.json")
        subprocess.run(["potrace", pbm, "-b", "geojson", "-t", "10", "-a", "1.0", "-O", "0.2", "-o", js], check=True)
        feats = json.load(open(js))["features"]
    rings = []
    for f in feats:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for p in polys:
            rings.append(p)
    assert len(rings) == 1 and len(rings[0]) == 1, "erwartet eine Form ohne Löcher"
    pts = rings[0][0][:-1]

    def up(x, y):          # Bild (y unten) -> potrace (y oben)
        return [round(float(x), 2), round(float(h - y), 2)]
    with open(OUT, "w", encoding="utf-8") as fo:
        fo.write("// erzeugt von vektorisiere.py aus vorlage.png, nicht von Hand ändern (Bildpunkte, y nach oben)\n")
        fo.write("vorlage_gelenk = %s;   // Kugel Ø %.1f px\n" % (up(xc, yc), 2 * rk))
        fo.write("vorlage_kugel_r = %.2f;\n" % rk)
        fo.write("vorlage_backe = %s;\n" % up(*backe))
        fo.write("vorlage_schnitt = %.1f;\n" % (h - schnitt))
        fo.write("vorlage = [\n" + ",\n".join("  [%.2f, %.2f]" % (x, y) for x, y in pts) + "\n];\n")
    print("Kugel", up(xc, yc), "r %.1f px | Backe" % rk, up(*backe), "| Schnitt bei Bildzeile", schnitt,
          "|", len(pts), "Punkte")


def _segs(row):
    xs = np.nonzero(row)[0]
    if not len(xs):
        return []
    out, s, p = [], xs[0], xs[0]
    for x in xs[1:]:
        if x != p + 1:
            out.append((int(s), int(p)))
            s = x
        p = x
    out.append((int(s), int(p)))
    return out


if __name__ == "__main__":
    main()
