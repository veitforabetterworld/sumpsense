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


P, NC = "passive", "no_connect"
SYMBOLS = {
    "lader:NEH2000BY": ic_symbol(
        "lader:NEH2000BY", "NEH2000BY", "Nexperia NEH2000BY, Energy Harvester mit MPPT, HWQFN16 3x3",
        [("14", "VIN", P), ("2", "DISABLE", P), ("3", "VREF", P), None, ("1", "NC/GND", P),
         ("15", "NC", NC), ("16", "NC", NC)],
        [("5", "VBAT", P), ("8", "VBAT", P), ("10", "VBAT", P), ("11", "VBAT", P), ("12", "VBAT", P), None,
         ("4", "GND", P), ("6", "GND", P), ("7", "GND", P), ("9", "GND", P), ("13", "GND", P), ("17", "EP", P)],
        w=12.7),
    "lader:S-1000C_SNT4A": ic_symbol(
        "lader:S-1000C_SNT4A", "S-1000C", "ABLIC S-1000C, Spannungsdetektor CMOS-Ausgang, SNT-4A",
        [("4", "VDD", P), ("2", "VSS", P)], [("1", "OUT", P), ("3", "NC", NC)]),
    "lader:S-1000C_SOT235": ic_symbol(
        "lader:S-1000C_SOT235", "S-1000C", "ABLIC S-1000C, Spannungsdetektor CMOS-Ausgang, SOT-23-5",
        [("2", "VDD", P), ("3", "VSS", P)], [("1", "OUT", P), ("4", "NC", NC), ("5", "NC", NC)]),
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
    sh.text("Solarlader LiFePO4 (wie xiao-charger-solar-lifepo4, ohne Temperatursicherung)", x0, y0 - 10.16, 1.5)
    placed = [
        ("J5", "Connector_Generic:Conn_01x02", x0, y0 + 10.16, 0),
        ("C9", "Device:C", x0 + 15.24, y0 + 12.7, 0),
        ("U3", "lader:NEH2000BY", x0 + 45.72, y0 + 15.24, 0),
        ("C11", "Device:C", x0 + 25.4, y0 + 30.48, 0),
        ("C10", "Device:C", x0 + 76.2, y0 + 12.7, 0),
        ("J6", "Connector_Generic:Conn_01x02", x0 + 91.44, y0 + 10.16, 0),
        ("U4", "lader:S-1000C_SNT4A", x0 + 20.32, y0 + 55.88, 0),
        ("U5", "lader:S-1000C_SOT235", x0 + 20.32, y0 + 81.28, 0),
        ("Q3", "Transistor_FET:Q_PMOS_GSD", x0 + 50.8, y0 + 73.66, 0),
        ("Q2", "Transistor_FET:Q_NMOS_GSD", x0 + 50.8, y0 + 91.44, 0),
        ("Q4", "Transistor_FET:Q_PMOS_GSD", x0 + 76.2, y0 + 81.28, 0),
    ]
    for ref, lib_id, x, y, rot in placed:
        conn = sh.place(ref, lib_id, x, y, rot, ref_off=(2.54, -5.08), val_off=(2.54, -3.3))
        for pin in conn:
            if not sh.net_of(ref, pin).startswith("unconnected-"):   # NC-Pins bleiben offen
                sh.tie(ref, pin, length=2.54)
    notes = [
        "U3 NEH2000BY: lädt den LiFePO4-Akku (J6) aus 1-3 Solarzellen SM141K04LV parallel (J5, Leerlauf <= 2,76 V). Erst Akku anlöten, dann Zellen.",
        "U4 S-1000C33 legt DISABLE auf VBAT ab 3,37-3,57 V (Ladeschluss), lädt wieder unter 3,27-3,33 V.",
        "U5 S-1000C28 + Q2/Q3 (Inverter) + Q4: Last (3V3-Netz, über D2 auch das Ventil) aus unter 2,77-2,83 V, wieder an ab 2,86-3,03 V.",
        "ESP32-H2 braucht laut Datenblatt mindestens 3,0 V: zwischen 2,8 und 3,0 V Akku läuft er außerhalb der Spezifikation.",
    ]
    for i, n in enumerate(notes):
        sh.text(n, x0, y0 + 110 + i * 3.81, 1.27, False)
