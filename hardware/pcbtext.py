"""Kleine Bearbeitungen an .kicad_pcb direkt im Text (S-Ausdrücke), ohne pcbnew.

Die pcbnew-Bindung stürzt hier bei Remove/Add ab (SWIG-Typen gehen verloren), deshalb
arbeiten die Skripte (eingang_3v3.py, gen_solar.py) auf dem Dateitext. Danach einmal
`pft.py check` laufen lassen: DRC füllt die Zonen neu.
"""

import math
import re
import uuid

NUM = r"-?\d+(?:\.\d+)?"


def block_end(s, start):
    d, instr = 0, False
    for k in range(start, len(s)):
        c = s[k]
        if instr:
            if c == '"' and s[k - 1] != "\\":
                instr = False
            continue
        if c == '"':
            instr = True
        elif c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                return k + 1
    raise ValueError("unbalanciert")


def children(s):
    """Direkte Kinder eines Blocks "(name ...)" als Liste (start, ende)."""
    out, k = [], s.index("(") + 1
    while True:
        i = s.find("(", k)
        if i < 0:
            return out
        # nur Kinder der ersten Ebene: zwischen k und i darf keine schließende Klammer der Hülle liegen
        e = block_end(s, i)
        out.append((i, e))
        k = e
        if s.find("(", k) < 0 or s.rfind(")") <= k:
            return out


def head(b):
    m = re.match(r"\(\s*([\w.]+)", b)
    return m.group(1) if m else ""


def fmt(v):
    v = round(v, 6)
    return ("%.6f" % v).rstrip("0").rstrip(".") if v != int(v) else str(int(v))


def new_uuid():
    return str(uuid.uuid4())


class Pcb:
    def __init__(self, path):
        self.path = path
        self.text = open(path, encoding="utf-8").read()
        self.prefix = self.text[:self.text.index("(kicad_pcb") + len("(kicad_pcb")]
        self.items = [self.text[a:b] for a, b in self._top()]

    def _top(self):
        s = self.text
        out, k = [], s.index("(kicad_pcb") + len("(kicad_pcb")
        end = block_end(s, s.index("(kicad_pcb"))
        while True:
            i = s.find("(", k)
            if i < 0 or i >= end - 1:
                return out
            e = block_end(s, i)
            out.append((i, e))
            k = e

    def save(self, path=None):
        out = self.prefix + "".join("\n\t" + it for it in self.items) + "\n)\n"
        open(path or self.path, "w", encoding="utf-8").write(out)

    # ------------------------------------------------------------ Abfragen
    def footprint(self, ref):
        for i, it in enumerate(self.items):
            if head(it) == "footprint" and re.search(r'\(property "Reference" "%s"' % re.escape(ref), it):
                return i
        return None

    def fp_at(self, ref):
        it = self.items[self.footprint(ref)]
        m = re.search(r"\n\t\t\(at (%s) (%s)(?: (%s))?\)" % (NUM, NUM, NUM), it)
        return float(m.group(1)), float(m.group(2)), float(m.group(3) or 0)

    @staticmethod
    def seg_geom(it):
        a = re.search(r"\(start (%s) (%s)\)" % (NUM, NUM), it)
        b = re.search(r"\(end (%s) (%s)\)" % (NUM, NUM), it)
        return (float(a.group(1)), float(a.group(2))), (float(b.group(1)), float(b.group(2)))

    @staticmethod
    def via_at(it):
        a = re.search(r"\(at (%s) (%s)\)" % (NUM, NUM), it)
        return float(a.group(1)), float(a.group(2))

    @staticmethod
    def net(it):
        m = re.search(r'\(net "([^"]*)"\)', it)
        return m.group(1) if m else ""

    # ------------------------------------------------------------ Ändern
    def remove(self, pred):
        n = len(self.items)
        self.items = [it for it in self.items if not pred(it)]
        return n - len(self.items)

    def remove_footprint(self, ref):
        i = self.footprint(ref)
        assert i is not None, ref
        del self.items[i]

    def move_footprint(self, ref, x, y, rot=None):
        """Verschiebt (ohne Drehung zu ändern, wenn rot None) samt absoluter Pad-/Textwinkel."""
        i = self.footprint(ref)
        it = self.items[i]
        ox, oy, orot = self.fp_at(ref)
        rot = orot if rot is None else rot
        it = re.sub(r"\n\t\t\(at %s %s(?: %s)?\)" % (NUM, NUM, NUM),
                    "\n\t\t(at %s %s%s)" % (fmt(x), fmt(y), "" if rot == 0 else " " + fmt(rot)), it, count=1)
        self.items[i] = it

    def add(self, text):
        # vor den Zonen einsortieren ist nicht nötig, KiCad sortiert beim Speichern
        self.items.append(text.strip())

    def segment(self, net, layer, pts, w):
        for a, b in zip(pts, pts[1:]):
            self.add('(segment\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(width %s)\n\t\t(layer "%s")\n'
                     '\t\t(net "%s")\n\t\t(uuid "%s")\n\t)' % (fmt(a[0]), fmt(a[1]), fmt(b[0]), fmt(b[1]), fmt(w),
                                                            layer, net, new_uuid()))

    def via(self, net, x, y, size=0.6, drill=0.3):
        self.add('(via\n\t\t(at %s %s)\n\t\t(size %s)\n\t\t(drill %s)\n\t\t(layers "F.Cu" "B.Cu")\n'
                 '\t\t(net "%s")\n\t\t(uuid "%s")\n\t)' % (fmt(x), fmt(y), fmt(size), fmt(drill), net, new_uuid()))

    def gr_text(self, txt, x, y, rot, layer, size=0.5, thick=0.1):
        mirror = "\n\t\t\t(justify mirror)" if layer.startswith("B.") else ""
        self.add('(gr_text "%s"\n\t\t(at %s %s %s)\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t\t(effects\n'
                 '\t\t\t(font\n\t\t\t\t(size %s %s)\n\t\t\t\t(thickness %s)\n\t\t\t)%s\n\t\t)\n\t)'
                 % (txt, fmt(x), fmt(y), fmt(rot), layer, new_uuid(), fmt(size), fmt(size), fmt(thick), mirror))

    def set_gr_text(self, old, new):
        n = 0
        for i, it in enumerate(self.items):
            if head(it) == "gr_text" and it.startswith('(gr_text "%s"' % old):
                self.items[i] = it.replace('(gr_text "%s"' % old, '(gr_text "%s"' % new, 1)
                n += 1
        return n

    def place(self, mod_path, lib_name, ref, value, x, y, rot, bottom, nets, fields=None):
        """Footprint aus einer .kicad_mod einsetzen. nets: Padnummer -> Netz (fehlend = ohne Netz)."""
        t = open(mod_path, encoding="utf-8").read().strip()
        t = re.sub(r'^\(footprint "[^"]*"', '(footprint "%s"' % lib_name, t)
        t = re.sub(r"\n\s*\((version|generator|generator_version) [^\n]*\)", "", t)
        t = re.sub(r'\n\s*\(layer "[FB]\.Cu"\)', "", t, count=1)
        t = t.replace('(property "Reference" "REF**"', '(property "Reference" "%s"' % ref, 1)
        # Referenz nicht drucken (wie die übrigen Teile dieser Platinen)
        t = sub_blocks(t, r'\(property "(Reference)"', lambda b, n: b if "(hide yes)" in b else
                       re.sub(r'(\(layer "[^"]*"\))', r'\1\n\t\t(hide yes)', b, count=1))
        t = re.sub(r'\(property "Value" "[^"]*"', '(property "Value" "%s"' % value, t, count=1)
        t = re.sub(r'\(uuid "[^"]*"\)', lambda m: '(uuid "%s")' % new_uuid(), t)
        if bottom:
            t = flip(t)

        def fix(blk, num):
            if rot:
                blk = re.sub(r"\(at (%s) (%s)(?: (%s))?\)" % (NUM, NUM, NUM),
                             lambda m: "(at %s %s %s)" % (m.group(1), m.group(2), fmt((float(m.group(3) or 0) + rot) % 360)),
                             blk, count=1)
            if num is not None and nets.get(num):
                k = blk.rstrip().rfind(")")
                blk = blk[:k].rstrip() + '\n\t\t(net "%s")\n\t)' % nets[num]
            return blk
        t = sub_blocks(t, r'\(pad "([^"]*)"', lambda b, n: fix(b, n))
        t = sub_blocks(t, r'\((?:property|fp_text) "?([^" ]*)"?', lambda b, n: fix(b, None))
        extra = "".join('\n\t(property "%s" "%s"\n\t\t(at 0 0 0)\n\t\t(layer "%s")\n\t\t(hide yes)\n'
                        '\t\t(uuid "%s")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n'
                        '\t\t\t)\n\t\t)\n\t)' % (k, v, "B.Fab" if bottom else "F.Fab", new_uuid())
                        for k, v in (fields or {}).items())
        nl = t.index("\n")
        t = (t[:nl] + '\n\t(layer "%s")\n\t(uuid "%s")\n\t(at %s %s%s)' %
             ("B.Cu" if bottom else "F.Cu", new_uuid(), fmt(x), fmt(y), "" if not rot else " " + fmt(rot)) + extra + t[nl:])
        t = "\n".join(("\t" + ln if i else ln) for i, ln in enumerate(t.split("\n")))
        self.add(t)


def sub_blocks(t, pattern, fn):
    """fn(blocktext, gruppe1) für jeden Block, dessen Anfang auf pattern passt."""
    out, k = [], 0
    for m in re.finditer(pattern, t):
        if m.start() < k:
            continue
        e = block_end(t, m.start())
        out.append(t[k:m.start()])
        out.append(fn(t[m.start():e], m.group(1)))
        k = e
    out.append(t[k:])
    return "".join(out)


def flip(t):
    """Footprint (Bibliothekstext) auf die Unterseite: Lagen tauschen, y spiegeln, Texte spiegeln."""
    t = re.sub(r'"F\.', '"B_TMP.', t)
    t = re.sub(r'"B\.(?!_)', '"F.', t)
    t = t.replace('"B_TMP.', '"B.')
    t = re.sub(r'"\*\.Cu"', '"*.Cu"', t)

    def neg(m):
        return "(%s %s %s" % (m.group(1), m.group(2), fmt(-float(m.group(3))))
    t = re.sub(r"\((at|start|end|mid|center|xy) (%s) (%s)" % (NUM, NUM), neg, t)
    # Winkel von Pads/Texten spiegeln: (at x y a) -> (at x y -a)
    t = re.sub(r"\(at (%s) (%s) (%s)\)" % (NUM, NUM, NUM),
               lambda m: "(at %s %s %s)" % (m.group(1), m.group(2), fmt((-float(m.group(3))) % 360)), t)
    # Texte spiegeln
    t = re.sub(r"(\(effects\s*\(font(?:[^()]|\([^()]*\))*\))(\s*\))", r"\1\n\t\t\t(justify mirror)\2", t)
    return t
