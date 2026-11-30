# SumpSense

Kapazitive Füllstandssensoren als schmaler Stab für **14,5-mm-Rohr**, Stufen im 5-mm-Raster. Inspiriert vom [Seeed Grove Water Level Sensor](https://wiki.seeedstudio.com/Grove-Water-Level-Sensor/).

## Platinen

Alle Platinen sind 14 mm breit, 1,6 mm dick und passen längs ins Rohr (Ø 14,5 mm innen).

| Platine | mm | Stufen | Bus | Versorgung |
|---|---|---|---|---|
| <img src="hardware/sumpsense-24i/preview/3d.png" width="240"><br>[`sumpsense-24i`](hardware/sumpsense-24i/) | 14 × 141 | 24 | I²C | 3,3–5 V |
| <img src="hardware/sumpsense-16z-internal/preview/3d.png" width="213"><br>[`sumpsense-16z-internal`](hardware/sumpsense-16z-internal/)<br>Antenne auf der Platine | 14 × 125 | 16 | Zigbee + Ventil | 5 V oder 3,3 V |
| <img src="hardware/sumpsense-16z-external/preview/3d.png" width="179"><br>[`sumpsense-16z-external`](hardware/sumpsense-16z-external/)<br>externe Antenne | 14 × 100 | 16 | Zigbee + Ventil | 5 V oder 3,3 V |

`16z-internal` und `16z-external` haben dieselbe Firmware und dieselben Funktionen. `16z-internal` trägt den nackten ESP32-H2 mit Quarz und Leiterantenne auf der Platine. `16z-external` ist kürzer und nutzt ein Funkmodul für eine externe Antenne (Quarz und Funkzulassung im Modul).

## Anschluss

**`sumpsense-24i`** (J1)

| Anschluss | Was dran kommt |
|---|---|
| GND, VCC | 3,3–5 V |
| SCL, SDA | I²C, Pull-ups auf der Platine; Adressen **0x77** (Spitze) und **0x78** (Kopf) |
| UPDI U1, UPDI U2 | nur zum Flashen der beiden ATtiny |

**`sumpsense-16z-internal`** (J1, J3, JP1) und **`sumpsense-16z-external`** (Lötpads auf der Unterseite unter dem Modul)

| Anschluss | Was dran kommt |
|---|---|
| GND, 5V | 5-V-Versorgung, mit geschlossener Lötbrücke **3.3V** stattdessen 3,0–3,6 V |
| 5V, VLV | Magnetventil für die Versorgungsspannung, also 5 V bzw. 3,3 V (Freilaufdiode auf der Platine) |
| D+, D− | USB, nur zum Flashen (dazu GND und 5V) |
| PAIR | mit GND brücken: Bedienung, siehe [Pairing](#pairing-und-bedienung) |

**3,3-V-Betrieb (`16z-internal`, `16z-external`):** Die Lötbrücke **3.3V** auf der Unterseite verbindet 5V direkt mit 3V3. Geschlossen versorgt eine 3,3-V-Quelle (z. B. LiFePO4-Zelle) die Platine über das 5V-Pad, Regler U2 darf bestückt bleiben. Dann ein 3,3-V-Ventil verwenden und **nie 5 V anlegen**, auch nicht über USB beim Flashen: Das zerstört den ESP32-H2.

## Bestellen (JLCPCB)

Gerber-ZIP, BOM und CPL erzeugen (siehe [Fertigungsdaten](#fertigungsdaten-erzeugen)) und zusammen als PCBA hochladen. PAIR, Lötpads und Elektroden sind nur Kupfer und werden nicht bestückt.

## Firmware

| Platine | Ordner | Toolchain |
|---|---|---|
| `sumpsense-24i` | [`firmware/sumpsense-24i/`](firmware/sumpsense-24i/) | [megaTinyCore](https://github.com/SpenceKonde/megaTinyCore) 2.6.x |
| `sumpsense-16z-internal`, `-16z-external` | [`firmware/sumpsense-16z/`](firmware/sumpsense-16z/) | [arduino-esp32](https://github.com/espressif/arduino-esp32) 3.3.x, Zigbee oder Matter über Thread |

**`sumpsense-24i`:** I²C wie der Seeed-Sensor, je 12 Bytes von 0x77 und 0x78 (0 = trocken, 0xFF = nass). Nasse Stufen am Stück × 5 mm ergeben den Füllstand. Rohwerte ab Register 0x10, Trocken-Kalibrierung: 0x7F = `0xCA` (Details in `ss_protocol.h`).

```bash
cd firmware
arduino-cli compile -b megaTinyCore:megaavr:atxy6:chip=1616,clock=10internal --output-dir sumpsense-24i/build sumpsense-24i
```

```bash
UPDI_PORT=/dev/ttyACM0 ./flash.sh u1 && UPDI_PORT=/dev/ttyACM0 ./flash.sh u2
```

**`sumpsense-16z-internal`, `-16z-external`:** eine Firmware für beide Platinen mit Wasserstand, Ventil, Gieß-Automatik, unterer und oberer Schwelle und Störungsmeldung. Platine, Funk und Betriebsart wählt das Build-Skript:

| Funk, Betriebsart | Versorgung | Verhalten |
|---|---|---|
| `zigbee router` | Netzteil 5 V oder 3,3 V | Zigbee-Router, misst jede Sekunde, OTA (Image-Typ 0x1011 internal / 0x1012 external) |
| `zigbee schlaf` | Akku 3,3 V | schlafendes Endgerät: misst alle 5 min im Tiefschlaf, regelt selbst, funkt nur bei Änderung oder stündlich, beim Gießen wach bis das Ventil zu ist; kein OTA |
| `thread router` | Netzteil 5 V oder 3,3 V | Matter über Thread: Wasserstand als Feuchte in % (100 % = 80 mm), Ventil als Water Valve, Automatik als Steckdose, Störung als Kontaktsensor (offen = Störung); Schwellen nur über USB; kein OTA |

```bash
cd firmware
./build-16z.sh external zigbee schlaf
```

Ergebnis in `sumpsense-16z/build/<platine>-<funk>-<betriebsart>/`. Im Betrieb `schlaf` kommen Befehle aus dem Netz (Ventil, Automatik, Schwellen) nur an, solange der Sensor wach ist: PAIR kurz brücken hält ihn 2 min wach, ebenso das Einschalten.

Erstes Flashen: PAIR mit GND brücken, Versorgung anlegen, PAIR öffnen, USB an D+/D−, dann hochladen. Danach über USB oder bei `zigbee router` auch OTA (Zigbee2MQTT).

```bash
./build-16z.sh external thread router upload /dev/ttyACM0
```

**USB-Konsole** (115200 Bd, alle Varianten): `unten <mm>`, `oben <mm>`, `laufzeit <s>`, `auto 0|1`, `status`. Die Werte bleiben gespeichert.

### Pairing und Bedienung

| PAIR mit GND brücken | Wirkung |
|---|---|
| kurz | Messwerte senden |
| 3 s | Trocken-Kalibrierung (Stab trocken) |
| 6 s | neu pairen |
| 12 s | Werksreset |
| beim Einschalten | Download-Modus (nur bei leerem Flash) |

Neues Gerät, Zigbee: am Koordinator *Permit join*, dann Sensor einschalten. Thread: in der Home-Assistant-App *Matter-Gerät hinzufügen* mit dem Matter-Code, den der Sensor beim Start und bei PAIR kurz auf der USB-Konsole ausgibt (braucht einen Thread-Border-Router).

### Smart Home

<img src="firmware/assets/ha-dashboard.png" alt="Home Assistant: Wasserstand, Ventil, Automatik, Schwellen" width="560">

- **Home Assistant (ZHA):** direkt, mit Stand, Ventil, Automatik und Schwellen.
- **Home Assistant (Matter, Thread-Variante):** über die Matter-Integration, Schwellen nur per USB-Konsole.
- **Zigbee2MQTT:** Konverter [`firmware/sumpsense-16z/z2m/sumpsense-16z.mjs`](firmware/sumpsense-16z/z2m/sumpsense-16z.mjs) nach `data/external_converters/` legen.

## Halterung (16z-external)

[`hardware/sumpsense-16z-external/halterung/`](hardware/sumpsense-16z-external/halterung/) hält die bestückte `16z-external` mittig im Rohr Ø 14,5 / 16 mm. Die Platine passt längs ins Rohr: Der Querschnitt braucht Ø 14,15 mm, es bleiben 0,175 mm Luft rundum.

<img src="hardware/sumpsense-16z-external/halterung/verl-zusammenbau.png" width="200"> <img src="hardware/sumpsense-16z-external/halterung/sw-zusammenbau.png" width="380">

| Teil | Was es macht |
|---|---|
| Rohrverlängerung | verlängert das Rohr um 57 mm, Hülse mit 8 Pressrippen über das Rohr, je Seite zwei Führungsleisten für die Platine, unten 8 Schlitze à 1,5 mm (Wasser ja, Wurzeln nein) |
| Sandwich | zwei Halbzylinder an MH1, Senkkopfschraube **M2 × 12** in einen Gewindeeinsatz M2 (Ø 3,6 × 4 mm), drei Knubbel gegen Verrutschen |

**Montage:** Gewindeeinsatz in den unteren Halbzylinder einschmelzen, Platine einlegen, Schraube von oben eindrehen. Platine mit dem Elektrodenende voran bis zum Boden in die Verlängerung schieben, dann die Verlängerung mit dem Modul voran aufs Rohr stecken.

**Druck:** alle Teile ohne Stützen; Verlängerung stehend auf dem Boden, Halbzylinder auf der flachen bzw. der Taschenseite. Passung am Drucker über `press_uebermass`, `huelse_spiel` und `nut_spiel` in den SCAD-Dateien nachstellen.

## Abhängigkeiten

- **KiCad 10** mit `kicad-cli`, KiCad-Python (`pcbnew`) und den 3D-Modellen
- **Python 3.11+**
- Submodul [pcb-fab-tools](https://github.com/veitforabetterworld/pcb-fab-tools) (`tools/kicad`)
- für die Firmware: **arduino-cli** mit megaTinyCore bzw. arduino-esp32
- nur für die Halterung: **OpenSCAD** (2024+ Nightly, Manifold-Backend)

```bash
git clone --recurse-submodules https://github.com/veitforabetterworld/sumpsense.git
```

Commit-Hook einrichten (prüft geänderte Platinen bei jedem Commit), einmal pro Klon:

```bash
python3 tools/kicad/pft.py hook
```

KiCad an ungewöhnlichem Ort: `KICAD_CLI`, `KICAD_PYTHON` bzw. `KICAD_APPDIR` setzen.

## Fertigungsdaten erzeugen

Die `.kicad_pcb` sind die Originale und werden in KiCad bearbeitet, die Schaltpläne erzeugt `gen_sch.py` aus der Platine. Platinen und Druckteile stehen in [`platinen.toml`](platinen.toml). Alles Erzeugte landet in `build/` und nicht in Git.

Prüfen (DRC mit Schaltplan-Parität und ERC), ohne Namen für alle Platinen:

```bash
python3 tools/kicad/pft.py check sumpsense-16z-external
```

Gerber-ZIP, BOM und CPL für JLCPCB, Handbestückungsliste, Bestückungsplan und STEP nach `build/<platine>/`:

```bash
python3 tools/kicad/pft.py export sumpsense-16z-external
```

Halterung als STL nach `build/stl/`:

```bash
python3 tools/kicad/pft.py stl
```

README-Bild einer Platine neu rendern:

```bash
python3 tools/kicad/pft.py render sumpsense-16z-external
```
