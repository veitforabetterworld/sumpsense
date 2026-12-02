"""Schaltplan der Solar-Variante: Basis-Schaltplan (../sumpsense-16s-external/gen_sch.py) plus Laderblock.

  python3 gen_sch.py

Die Platine ist Handlayout (siehe ../relayout_external_solar.py). Lötpads GND und 3V3 sind gegenüber
der Basis getauscht; das biegt dieses Skript im Basis-Schaltplan um.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lader"))
import lader_sch  # noqa: E402

PROJECT = "sumpsense-16s-external-solar"

if __name__ == "__main__":
    mod = lader_sch.load_base(os.path.join(HERE, "..", "sumpsense-16s-external", "gen_sch.py"), HERE, PROJECT)
    # Hier sind die Lötpads GND und 3V3 getauscht (GND außen am Antennenfeld): J4 = GND, J1-1 = 3V3
    orig_power = mod.Sheet.power

    def power(self, name, x, y, *a, **k):
        if name == "GND" and (x, y) == (33.02, 50.8):            # J1-1
            name = "+3V3"
        elif name == "+3V3":
            try:
                if (x, y) == tuple(self.pt("J4", "1")[:2]):
                    r = orig_power(self, "GND", x, y, *a, **k)
                    orig_pflag(self, x, y)                      # GND-Flag sitzt jetzt an J4
                    return r
            except Exception:                                   # J4 noch nicht gesetzt
                pass
        return orig_power(self, name, x, y, *a, **k)

    def pflag(self, x, y, *a, **k):
        if (x, y) == (33.02, 48.26):                            # J1-1 ist jetzt 3V3, U2 speist das Netz
            return None
        return orig_pflag(self, x, y, *a, **k)
    orig_pflag = mod.Sheet.pflag
    mod.Sheet.power = power
    mod.Sheet.pflag = pflag
    rc = mod.main()
    lader_sch.write_lib(HERE)
    t = open(mod.OUT, encoding="utf-8").read()
    t = t.replace('(title "SumpSense-16s-external")', '(title "SumpSense-16s-external-solar")')
    open(mod.OUT, "w", encoding="utf-8").write(t)
    raise SystemExit(rc)
