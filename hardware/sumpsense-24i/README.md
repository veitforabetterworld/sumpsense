# SumpSense-24i

24 kapazitive Stufen, **2× ATtiny1616**, **I²C** (Seeed-kompatibel **0x78** / **0x77**). **14 × 141 mm**, Rohr **14,5 mm**, Stufen **5 mm** (120 mm Messbereich).

<img src="preview/3d.png" alt="SumpSense-24i" width="280">

## Platine bestellen (JLCPCB)

1. Gerber-ZIP, BOM, CPL erzeugen: `python tools/kicad/pft.py export sumpsense-24i` (im Repo-Wurzelverzeichnis) → `build/sumpsense-24i/`
3. **PCBA:** Gerber, BOM und CPL zusammen hochladen.

## Anschluss

**J1** (2,54 mm): GND, VCC (3,3–5 V), SCL, SDA, UPDI U1, UPDI U2. Pull-ups auf der Platine. Füllstand: nasse Stufen am Stück ab **0x77** Byte 0, dann **0x78** Byte 0, × 5 mm.

## Firmware & Nutzen

Bauen, Flashen (UPDI U1 + U2), I²C-Nutzung: **[Firmware-README](../../firmware/README.md#sumpsense-24i)**.
