"""Schaltplan der Solar-Variante: Basis-Schaltplan (../sumpsense-16s-internal/gen_sch.py) plus Laderblock.

  python3 gen_sch.py

Platine erzeugt ../gen_solar.py internal aus der Basisplatine.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lader"))
import lader_sch  # noqa: E402

PROJECT = "sumpsense-16s-internal-solar"

if __name__ == "__main__":
    mod = lader_sch.load_base(os.path.join(HERE, "..", "sumpsense-16s-internal", "gen_sch.py"), HERE, PROJECT)
    rc = mod.main()
    lader_sch.write_lib(HERE)
    t = open(mod.OUT, encoding="utf-8").read()
    t = t.replace('(title "SumpSense-16s-internal")', '(title "SumpSense-16s-internal-solar")')
    open(mod.OUT, "w", encoding="utf-8").write(t)
    raise SystemExit(rc)
