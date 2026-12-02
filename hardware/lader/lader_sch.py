"""Schaltplan der Solar-Varianten: Basis-gen_sch.py plus Laderblock.

Aufruf aus sumpsense-16s-<x>-solar/gen_sch.py. Netze kommen wie bei der Basis aus der Platine,
jeder Pin bekommt einen Stummel mit Netzname bzw. Versorgungssymbol (Sheet.tie).
"""

import importlib.util
import os

LADER = os.path.dirname(os.path.abspath(__file__))


def _pin(num, name, x, y, ang, etype):
    return (f'\t\t\t(pin {etype} line (at {x:.2f} {y:.2f} {ang}) (length 2.54)\n'
            f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
            f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27))))\n\t\t\t)')


def ic_symbol(lib_id, value, descr, left, right, w=10.16):
    """Rechteck-Symbol; left/right: Listen (Pin, Name, Typ) von oben nach unten, None = Lücke."""
    name = lib_id.split(":")[1]
    rows = max(len(left), len(right))
    top = (rows - 1) / 2 * 2.54
    pins = []
    for i, e in enumerate(left):
        if e:
            pins.append(_pin(e[0], e[1], -w / 2 - 2.54, top - i * 2.54, 0, e[2]))
    for i, e in enumerate(right):
        if e:
            pins.append(_pin(e[0], e[1], w / 2 + 2.54, top - i * 2.54, 180, e[2]))
    body = (f'\t\t\t(rectangle (start {-w / 2:.2f} {top + 2.54:.2f}) (end {w / 2:.2f} {-top - 2.54:.2f})\n'
            '\t\t\t\t(stroke (width 0.254) (type default)) (fill (type background)))')
    return (f'\t\t(symbol "{lib_id}"\n'
            '\t\t\t(pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'\t\t\t(property "Reference" "U" (at {-w / 2:.2f} {top + 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
            f'\t\t\t(property "Value" "{value}" (at {w / 2:.2f} {top + 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify right)))\n'
            '\t\t\t(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            '\t\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t\t(property "Description" "{descr}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t\t(symbol "{name}_0_1"\n' + body + '\n\t\t\t)\n'
            f'\t\t\t(symbol "{name}_1_1"\n' + "\n".join(pins) + '\n\t\t\t)\n'
            '\t\t\t(embedded_fonts no)\n\t\t)')


P, NC, PI, PO = "passive", "no_connect", "power_in", "power_out"
SYMBOLS = {
    "lader:NEH7100": ic_symbol(
        "lader:NEH7100", "NEH7100", "Nexperia NEH7100, Energy Harvester ohne Spule mit MPPT, OVP/LVD, LDO, HVQFN28 4x4",
        [("24", "VIN", P), ("28", "CFLY2A", P), ("22", "CSTORE", P), ("11", "USB", P), ("10", "DISABLE", P),
         ("15", "SDA", P), ("16", "SCL", P), ("17", "HC4", P), ("18", "HC3", P), ("19", "HC2", P), ("20", "HC1", P),
         ("21", "HC0", P), ("8", "TESTMODE", NC), ("23", "TESTMODE", P)],
        [("14", "VBAT", P), ("13", "VLDO", P), ("12", "LDOEN", P), ("9", "VBATOK", P), ("2", "CFLY3A", P),
         ("1", "CFLY3B", P), ("6", "CFLY4A", P), ("5", "CFLY4B", P), ("3", "CDC", P), ("7", "CMPPT", P),
         ("26", "CFLY1A", NC), ("25", "CFLY1B", NC), ("27", "CFLY2B", NC), ("4", "GND", P), ("29", "EP", P)],
        w=15.24),
}


def write_lib(here):
    """lader.kicad_sym und sym-lib-table (zig + lader) für den Solar-Ordner."""
    syms = "\n".join(t.replace('(symbol "lader:', '(symbol "').replace("\n\t\t", "\n\t")[1:] for t in SYMBOLS.values())
    open(os.path.join(LADER, "lader.kicad_sym"), "w", encoding="utf-8").write(
        '(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "lader_sch")\n\t(generator_version "10.0")\n'
        + syms + "\n)\n")
    open(os.path.join(here, "sym-lib-table"), "w", encoding="utf-8").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "zig") (type "KiCad") '
        '(uri "${KIPRJMOD}/zig.kicad_sym") (options "") (descr "Eigene Symbole"))\n'
        '\t(lib (name "lader") (type "KiCad") (uri "${KIPRJMOD}/../lader/lader.kicad_sym") (options "") (descr "Solarlader"))\n)\n')


def load_base(base_gen_sch, here, project):
    """Basis-gen_sch.py als Modul laden und auf den Solar-Ordner umbiegen."""
    spec = importlib.util.spec_from_file_location("base_sch", base_gen_sch)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.HERE = here
    mod.PROJECT = project
    mod.PCB = os.path.join(here, project + ".kicad_pcb")
    mod.OUT = os.path.join(here, project + ".kicad_sch")
    orig_lib = mod.Sheet.lib

    def lib(self, lib_id):
        if lib_id in SYMBOLS and lib_id not in self.libs:
            self.libs[lib_id] = SYMBOLS[lib_id]
            self.pins[lib_id] = mod.pins_of(SYMBOLS[lib_id])
        return orig_lib(self, lib_id)
    mod.Sheet.lib = lib
    orig_build = mod.build

    def build(sh):
        orig_build(sh)
        lader(sh)
    mod.build = build
    return mod


def lader(sh, x0=299.72, y0=30.48):
    """Laderblock rechts neben dem Basis-Schaltplan."""
    sh.text("Solarlader LiFePO4: NEH7100 (Energy Harvester mit Lade- und Tiefentladeschutz)", x0, y0 - 10.16, 1.5)
    placed = [
        ("J5", "Connector_Generic:Conn_01x02", x0, y0 + 10.16, 0),
        ("C9", "Device:C", x0 + 12.7, y0 + 12.7, 0),
        ("C10", "Device:C", x0 + 12.7, y0 + 30.48, 0),
        ("U3", "lader:NEH7100", x0 + 40.64, y0 + 25.4, 0),
        ("C11", "Device:C", x0 + 71.12, y0 + 12.7, 0),
        ("C12", "Device:C", x0 + 81.28, y0 + 12.7, 0),
        ("C13", "Device:C", x0 + 71.12, y0 + 33.02, 0),
        ("C14", "Device:C", x0 + 81.28, y0 + 33.02, 0),
        ("C15", "Device:C", x0 + 91.44, y0 + 12.7, 0),
        ("J6", "Connector_Generic:Conn_01x02", x0 + 101.6, y0 + 10.16, 0),
    ]
    for ref, lib_id, x, y, rot in placed:
        conn = sh.place(ref, lib_id, x, y, rot, ref_off=(2.54, -5.08), val_off=(2.54, -3.3))
        for pin in conn:
            net = sh.net_of(ref, pin)
            if net.startswith("unconnected-"):                        # NC-Pins bleiben offen
                continue
            # Versorgungssymbole knicken um 2,54 ab: bei U3 längerer Stummel, sonst träfe der Knick den Nachbarpin
            sh.tie(ref, pin, length=5.08 if ref == "U3" and net in ("GND", "+3V3", "+5V") else 2.54)
    notes = [
        "U3 NEH7100: lädt den LiFePO4-Akku (J6) aus 1-2 Solarzellen SM141K04LV parallel (J5), 15 uW bis 50 mW, Kaltstart ab 270 mV / 12 uW.",
        "Konfiguration per Pins HC4..HC0 = 1 1 0 1 0 (1 = CSTORE): Ladeschluss 3,5 V, Last aus unter 2,5 V (an ab 2,65 V), LDO als Schalter.",
        "VLDO folgt dann VBAT und speist das 3V3-Netz; LDOEN an VBATOK. Verstärkung nur x2/x4: VIN an CFLY2A, CFLY1A/1B/2B offen.",
        "ESP32-H2 laut Datenblatt ab 3,0 V: zwischen 2,5 und 3,0 V Akku außerhalb der Spezifikation (Firmware schläft dann).",
    ]
    for i, n in enumerate(notes):
        sh.text(n, x0, y0 + 110 + i * 3.81, 1.27, False)
