# SumpSense

Kapazitive Füllstandssensoren als schmaler Stab für **14,5-mm-Rohr**, Stufen im 5-mm-Raster. Inspiriert vom [Seeed Grove Water Level Sensor](https://wiki.seeedstudio.com/Grove-Water-Level-Sensor/).

## Platinen

Alle Platinen sind 14 mm breit, 1,6 mm dick und passen längs ins Rohr (Ø 14,5 mm innen).

| Platine | mm | Stufen | Bus | Versorgung |
|---|---|---|---|---|
| <img src="hardware/sumpsense-24i/preview/3d.png" width="240"><br>[`sumpsense-24i`](hardware/sumpsense-24i/) | 14 × 141 | 24 | I²C | 3,3–5 V |
| <img src="hardware/sumpsense-16s-internal/preview/3d.png" width="213"><br>[`sumpsense-16s-internal`](hardware/sumpsense-16s-internal/)<br>Antenne auf der Platine | 14 × 125 | 16 | Zigbee oder Thread + Ventil | 5 V oder 3,3 V |
| <img src="hardware/sumpsense-16s-external/preview/3d.png" width="179"><br>[`sumpsense-16s-external`](hardware/sumpsense-16s-external/)<br>externe Antenne | 14 × 100 | 16 | Zigbee oder Thread + Ventil | 5 V oder 3,3 V |
| <img src="hardware/sumpsense-16s-internal-solar/preview/3d.png" width="239"><br>[`sumpsense-16s-internal-solar`](hardware/sumpsense-16s-internal-solar/)<br>wie internal, mit Solarlader | 14 × 132,2 | 16 | Zigbee oder Thread + Ventil | Solarzellen + LiFePO4, oder 5 V / 3,3 V |
| <img src="hardware/sumpsense-16s-external-solar/preview/3d.png" width="204"><br>[`sumpsense-16s-external-solar`](hardware/sumpsense-16s-external-solar/)<br>wie external, mit Solarlader | 14 × 111,5 | 16 | Zigbee oder Thread + Ventil | Solarzellen + LiFePO4, oder 5 V / 3,3 V |

Die 16s-Platinen ("s" für smart) haben dieselbe Firmware und dieselben Funktionen. `16s-internal` trägt den nackten ESP32-H2 mit Quarz und Leiterantenne auf der Platine. `16s-external` ist kürzer und nutzt ein Funkmodul für eine externe Antenne (Quarz und Funkzulassung im Modul). Die `-solar`-Varianten sind am Kopf länger und tragen zusätzlich einen Solarlader für eine LiFePO4-Zelle, siehe [Solarlader](#solarlader-16s--solar).

## Anschluss

**`sumpsense-24i`** (J1)

| Anschluss | Was dran kommt |
|---|---|
| GND, VCC | 3,3–5 V |
| SCL, SDA | I²C, Pull-ups auf der Platine; Adressen **0x77** (Spitze) und **0x78** (Kopf) |
| UPDI U1, UPDI U2 | nur zum Flashen der beiden ATtiny |

**`sumpsense-16s-internal`** (Lötlöcher J1, J3, J4, Pads JP1) und **`sumpsense-16s-external`** (Lötpads auf der Unterseite unter dem Modul; PAIR sitzt in der Ecke neben D+/D−; bei `16s-external-solar` sind die Pads GND und 3V3 vertauscht, damit GND außen am Antennenfeld liegt)

| Anschluss | Was dran kommt |
|---|---|
| GND, 5V | 5-V-Versorgung **oder** |
| GND, 3V3 | 3,0–3,6 V (z. B. LiFePO4-Zelle, 3,3-V-Netzteil); 5V dann offen lassen |
| VLV | Magnetventil-Minus; Ventil-Plus an eine beliebige Gleichspannung bis 15 V (z. B. 5V-Pad, 3V3-Pad oder eigenes Netzteil), deren Minus an GND. Q1 schaltet nach GND, die TVS-Diode D1 (SMF15A) fängt die Abschaltspitze ab |
| D+, D− | USB, nur zum Flashen (dazu GND und 5V) |
| PAIR | mit GND brücken: Bedienung, siehe [Pairing](#pairing-und-bedienung) |

**5 V oder 3,3 V:** Es gibt keine Lötbrücke mehr, nur zwei Eingänge. An **5V** erzeugt U2 die 3,3 V. An **3V3** geht die Spannung direkt an den ESP32-H2; das 5V-Netz bleibt dann leer, ein Ventil also an 3V3 oder eine eigene Versorgung hängen. Zum Flashen darf USB-5V zusätzlich an einer 3,3-V-Quelle hängen: U2 regelt dann gegen die Quelle und schaltet bei vollem Akku (über 3,3 V) ab; ein Akku unter 3,3 V wird dabei von U2 nachgeladen. Nie zwei Netzteile gleichzeitig dauerhaft anschließen.

## Bestellen (JLCPCB)

Gerber-ZIP, BOM und CPL erzeugen (siehe [Fertigungsdaten](#fertigungsdaten-erzeugen)) und zusammen als PCBA hochladen. PAIR, Lötpads und Elektroden sind nur Kupfer und werden nicht bestückt.

Alle Bauteile sitzen oben, einseitige Bestückung genügt. D1 (SMF15A) ist ein Extended-Teil.

## Solarlader (`16s-*-solar`)

Ein Nexperia **NEH7100** lädt eine LiFePO4-Zelle aus kleinen Solarzellen: Spannungswandler ohne Spule mit MPPT, Kaltstart ab 270 mV / 12 µW, nutzbar von 15 µW bis 50 mW (der frühere NEH2000BY schaffte nur bis 2 mW). Lade- und Tiefentladeschutz und der Lastschalter stecken im Chip. Der Lader sitzt am Kopf, die Platine ist dort länger (external +11,5 mm, internal +7,2 mm; beide mit demselben, von Hand gepackten Block).

| Teil | Aufgabe |
|---|---|
| U3 NEH7100 | MPPT-Lader, Ladeschluss 3,5 V, Last aus unter 2,5 V (wieder an ab 2,65 V), Lastschalter VLDO → 3V3-Netz |
| C9 … C15 | Eingang, CSTORE, Pumpkondensatoren (nur Stufen x2/x4), VBAT |

Konfiguration über die Pins HC4…HC0 = 1 1 0 1 0 (Datenblatt Table 19); per I²C (Adresse 0x3C) ließen sich Ladeschluss und Abschaltschwelle feiner setzen, SDA/SCL liegen hier aber an GND.

| Lötpad (Unterseite) | Was dran kommt |
|---|---|
| J5 SOLAR+ / GND | 1–2 Solarzellen ANYSOLAR SM141K04LV parallel (Leerlauf 2,76 V; empfohlen bis 3,75 V, nie 5-V-Zellen; zusammen höchstens 140 mA Kurzschlussstrom) |
| J6 AKKU+ / GND | LiFePO4-Zelle 3,2 V |

**Passende Solarzellen:** Der NEH7100 (Stufen x2/x4) will eine Arbeitspunktspannung (VMPP) von 0,63 bis 3 V, am besten etwa die halbe Akkuspannung (1,6–1,8 V), einen Leerlauf bis etwa 3,75 V und zusammen höchstens 140 mA Kurzschlussstrom; mehr als rund 50 mW setzt er nicht um. Bei wenig Licht zählt vor allem die Zellfläche.

| Zelle | Größe | VMPP | IMPP | Leistung (1 Sonne) | Leerlauf | Passt? |
|---|---|---|---|---|---|---|
| ANYSOLAR SM141K04LV (4 Teilzellen) | 45 × 15 mm | 2,23 V | 55 mA | 123 mW | 2,76 V | **ja, empfohlen**: 1 Zelle, für wenig Licht 2 parallel (117 mA Kurzschluss), nicht 3 |
| ANYSOLAR/IXOLAR KXOB25-05X3F (3 Teilzellen) | 23 × 8 mm | 1,67 V | 18 mA | 31 mW | 2,07 V | ja, wenn kleine Streifen besser passen; 4 Stück ≈ 1 SM141K04LV, bis 7 parallel |
| ANYSOLAR SM141K06L (6 Teilzellen) | – | 3,36 V | 55 mA | 185 mW | 4,14 V | nein, Spannung zu hoch |
| Amorphe Innenraumzellen | – | – | – | – | ≈ 5 V | nein, Spannung zu hoch |

- Bei wenig Licht sinkt die VMPP der SM141K04LV Richtung 2 V und damit näher an den Idealwert; die etwas zu hohe Spannung bei voller Sonne kostet laut Datenblatt höchstens etwa 10 % Wirkungsgrad. Draußen bei Sonne begrenzt der NEH7100 ohnehin auf rund 50 mW.
- Werte aus Datenblatt (KXOB25) bzw. Distributor-Listen (SM141K…), nicht nachgemessen.
- Der Lastschalter speist das 3V3-Netz. Ein Ventil hängt dann am 3V3-Pad (oder einer eigenen Versorgung). Die Eingänge 5V und 3V3 bleiben nutzbar (Flashen über USB geht wie oben).
- Reihenfolge: erst den Akku anlöten, dann die Zellen.
- Firmware: `zigbee schlaf`. Ein Ventil oder Router-Betrieb braucht deutlich mehr, als die Zellen bei wenig Licht nachladen.
- Der ESP32-H2 ist laut Datenblatt ab 3,0 V spezifiziert. Zwischen 2,5 und 3,0 V Akkuspannung läuft er außerhalb der Spezifikation, bevor der NEH7100 abschaltet (LiFePO4 liegt den größten Teil der Entladung bei 3,2–3,3 V).
- Der NEH7100 ist bei JLCPCB ein Extended-Teil und derzeit nur als Vorbestellung zu haben (C43469582).
- `16s-external-solar` für das **MINI-1U** (U.FL). Das Antennenfeld eines MINI-1 (5,4 mm vor dem Padfeld) bleibt trotzdem frei: keine Bauteile, keine Vias, keine Kupferfüllung, nur GND (oben) und 3V3 (unten) laufen deckungsgleich am unteren Rand hinüber, und eine Reihe GND-Vias säumt das Feld auf der Laderseite. Mit einem MINI-1 wäre die Leiterantenne durch Platine und Lader dahinter trotzdem verstimmt (nicht gemessen).
- `16s-internal-solar`: Das Kupfer des Laders endet 1,5 mm vor der Leiterantenne, um das Antennenfeld liegt ein GND-Via-Käfig im 0,8-mm-Raster (links vor dem Lader, unten an der Füllkante, rechts soweit Quarz und C2 Platz lassen). Die Antenne kann dadurch leicht verstimmt sein; vor einer Serie mit dem VNA nachmessen und bei Bedarf C7/C8 (π-Glied) anpassen.
- Die Halterung unten passt nur zur 100 mm langen `16s-external`.

## Firmware

| Platine | Ordner | Toolchain |
|---|---|---|
| `sumpsense-24i` | [`firmware/sumpsense-24i/`](firmware/sumpsense-24i/) | [megaTinyCore](https://github.com/SpenceKonde/megaTinyCore) 2.6.x |
| `sumpsense-16s-*` (auch `-solar`) | [`firmware/sumpsense-16s/`](firmware/sumpsense-16s/) | [arduino-esp32](https://github.com/espressif/arduino-esp32) 3.3.x, Zigbee oder Matter über Thread |

**`sumpsense-24i`:** I²C wie der Seeed-Sensor, je 12 Bytes von 0x77 und 0x78 (0 = trocken, 0xFF = nass). Nasse Stufen am Stück × 5 mm ergeben den Füllstand. Rohwerte ab Register 0x10, Trocken-Kalibrierung: 0x7F = `0xCA` (Details in `ss_protocol.h`).

```bash
cd firmware
arduino-cli compile -b megaTinyCore:megaavr:atxy6:chip=1616,clock=10internal --output-dir sumpsense-24i/build sumpsense-24i
```

```bash
UPDI_PORT=/dev/ttyACM0 ./flash.sh u1 && UPDI_PORT=/dev/ttyACM0 ./flash.sh u2
```

**`sumpsense-16s-*`:** eine Firmware für alle 16s-Platinen (die `-solar`-Varianten bauen wie ihre Basis, also `internal` bzw. `external`) mit Wasserstand, Ventil, Gieß-Automatik, unterer und oberer Schwelle und Störungsmeldung. Platine, Funk und Betriebsart wählt das Build-Skript:

| Funk, Betriebsart | Versorgung | Verhalten |
|---|---|---|
| `zigbee router` | Netzteil 5 V oder 3,3 V | Zigbee-Router, misst jede Sekunde, OTA (Image-Typ 0x1011 internal / 0x1012 external) |
| `zigbee schlaf` | Akku 3,3 V | schlafendes Endgerät: misst alle 5 min im Tiefschlaf, regelt selbst, funkt nur bei Änderung oder stündlich, beim Gießen wach bis das Ventil zu ist; kein OTA |
| `thread router` | Netzteil 5 V oder 3,3 V | Matter über Thread: Wasserstand als Feuchte in % (100 % = 80 mm), Ventil als Water Valve, Automatik als Steckdose, Störung als Kontaktsensor (offen = Störung); Schwellen nur über USB; kein OTA |

```bash
cd firmware
./build-16s.sh external zigbee schlaf
```

Ergebnis in `sumpsense-16s/build/<platine>-<funk>-<betriebsart>/`. Im Betrieb `schlaf` kommen Befehle aus dem Netz (Ventil, Automatik, Schwellen) nur an, solange der Sensor wach ist: PAIR kurz brücken hält ihn 2 min wach, ebenso das Einschalten.

Erstes Flashen: PAIR mit GND brücken, Versorgung anlegen, PAIR öffnen, USB an D+/D−, dann hochladen. Danach über USB oder bei `zigbee router` auch OTA (Zigbee2MQTT).

```bash
./build-16s.sh external thread router upload /dev/ttyACM0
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
- **Zigbee2MQTT:** Konverter [`firmware/sumpsense-16s/z2m/sumpsense-16s.mjs`](firmware/sumpsense-16s/z2m/sumpsense-16s.mjs) nach `data/external_converters/` legen.

## Halterung (16s-external)

[`hardware/sumpsense-16s-external/halterung/`](hardware/sumpsense-16s-external/halterung/) hält die bestückte `16s-external` mittig im Rohr Ø 14,5 / 16 mm. Die Platine passt längs ins Rohr: Der Querschnitt braucht Ø 14,15 mm, es bleiben 0,175 mm Luft rundum.

<img src="hardware/sumpsense-16s-external/halterung/verl-zusammenbau.png" width="200"> <img src="hardware/sumpsense-16s-external/halterung/sw-zusammenbau.png" width="380">

| Teil | Was es macht |
|---|---|
| Rohrverlängerung | verlängert das Rohr um 57 mm, Hülse mit 8 Pressrippen über das Rohr, je Seite zwei Führungsleisten für die Platine, unten 8 Schlitze à 1,5 mm (Wasser ja, Wurzeln nein) |
| Sandwich | zwei Halbzylinder an MH1, Senkkopfschraube **M2 × 12** in einen Gewindeeinsatz M2 (Ø 3,6 × 4 mm), drei Knubbel gegen Verrutschen |

**Montage:** Gewindeeinsatz in den unteren Halbzylinder einschmelzen, Platine einlegen, Schraube von oben eindrehen. Platine mit dem Elektrodenende voran bis zum Boden in die Verlängerung schieben, dann die Verlängerung mit dem Modul voran aufs Rohr stecken.

**Druck:** alle Teile ohne Stützen; Verlängerung stehend auf dem Boden, Halbzylinder auf der flachen bzw. der Taschenseite. Passung am Drucker über `press_uebermass`, `huelse_spiel` und `nut_spiel` in den SCAD-Dateien nachstellen.

## Flash-Klemme

Zum Flashen ohne Löten: eine Klemme aus einem Druckteil je Platine, Form nach der Vorlage [`hardware/klemme/vorlage.png`](hardware/klemme/vorlage.png) (Arme, Kugelgelenk und Mäanderfeder vektorisiert, nur die Spitzen sind zu Backen umgebaut). Die Platine liegt quer durch die Klemme: eine Backe trägt gefederte Prüfstifte (Ø 0,68 mm, Kolben Ø 0,48 mm, 16 mm), die andere Führungsschienen für die 14 mm breite Platine und eine Halbkugel, die ins Montageloch MH1 greift. Griffe zusammendrücken öffnet die Klemme.

```bash
python3 tools/kicad/pft.py stl "klemme_*"
```

STL in `build/stl/klemme_<platine>.stl` (`16s-internal-solar` ist gleich `16s-internal`) und ein Lochtest-Klotz.

- Flach drucken, wie das STL liegt (Feder entspannt). Die Stiftbohrungen sind waagrecht und sehr fein: am besten Resin; bei FDM erst `klemme_lochtest` drucken und `loch_zugabe` in `klemme.scad` anpassen, bis die Stifte stramm sitzen.
- Stift von hinten einschieben, bis die Hülse an der Stufe vorn anschlägt; Kabel (z. B. Dupont-Jumper) hinten an die Hülse löten. Der Kolben steht dann `weg` = 0,8 mm über die Anlage. Vorher die sichtbare Kolbenlänge des eigenen Stifts messen und `kolben_raus` setzen.
- `16s-external*`: Stifte drücken von unten auf die Lötpads, die Schienenbacke liegt oben auf dem Funkmodul auf (U.FL-Antennenkabel vorher abziehen); dahinter rückt sie mit einem Absatz auf 1,4 mm an die Platine, damit die Halbkugel ohne Sockel ins Montageloch greift. `16s-internal*` und `24i`: Stifte von oben in die Lötlöcher bzw. auf die PAIR-Pads. Die Pogo-Backe steht 0,9 mm über der Platine, die Stifte sitzen in kurzen Türmchen, die auf den Pads aufliegen; jedes Bauteil, das höher reicht (ESP32-H2, Quarz, MOSFET, Diode, ATtiny), bekommt eine eigene Tasche (Courtyard + 0,1 mm, Bauteilhöhe + 0,3 mm). Die Schienenbacke liegt flach unter der Platine.
- Die Bauteile kommen aus der `.kicad_pcb` (Courtyard), die Höhen aus der Tabelle `HOEHE` in `gen_klemme.py`. Ein neues Gehäuse ohne Eintrag bricht `gen_klemme.py` ab; ebenso, wenn ein Türmchen ein Bauteil träfe oder ein Bauteil auf der Gegenseite an die Schienenbacke stieße.
- 16s: GND, 5V, D+, D− an eine USB-Buchse/-Breakout; PAIR für das erste Flashen beim Einschalten mit GND verbinden (siehe [Firmware](#firmware)). 24i: GND, VCC und die beiden UPDI-Leitungen an den UPDI-Programmer.

| Platine | Stifte von | Stifte: Signal (Höhe über dem Druckbett / quer zur Platine) |
|---|---|---|
| `16s-external` | unten (Pads) | GND (3.5 / -5.5 mm), 5V (4.9 / -5.5 mm), D+ (4.9 / +5.5 mm), D- (3.5 / +5.5 mm), PAIR (2.0 / +5.6 mm) |
| `16s-external-solar` | unten (Pads) | GND (2.0 / -5.0 mm), 5V (4.9 / -4.9 mm), D+ (4.8 / +5.5 mm), D- (3.4 / +5.5 mm), PAIR (2.0 / +5.5 mm) |
| `16s-internal` | oben (Lötlöcher/Pads) | GND (2.0 / +5.5 mm), 5V (4.5 / +5.5 mm), D+ (17.2 / -4.7 mm), D- (19.8 / -4.7 mm), PAIR (17.2 / +6.2 mm) |
| `16s-internal-solar` | oben (Lötlöcher/Pads) | GND (2.0 / +5.5 mm), 5V (4.5 / +5.5 mm), D+ (17.2 / -4.7 mm), D- (19.8 / -4.7 mm), PAIR (17.2 / +6.2 mm) |
| `24i` | oben (Lötlöcher/Pads) | GND (3.8 / +5.0 mm), VCC (3.8 / +2.5 mm), UPDI1 (6.3 / -5.2 mm), UPDI2 (8.9 / -5.2 mm) |

**Gelenk:** In der Vorlage sitzt die Gelenkkugel nur vor der Öffnung des C-Lagers; unter Federlast rutscht sie heraus bzw. lässt sich ins zu große C drücken, dann wandert der Drehpunkt und die Backen stehen schief. Die Klemme hat deshalb einen Zapfen, der konzentrisch ins C-Lager einrastet (`gelenk_spiel` 0,2 mm, Öffnung je Seite `schnapp` = 0,5 mm schmaler als der Zapfen, umlaufende 45°-V-Nut mit Grat gegen Verschieben in Z). Gedruckt wird offen: Der rechte Arm liegt um `druck_abstand` = 6 mm nach außen verschoben, der Zapfen steht vor dem C, die Feder ist im Druck entsprechend länger. Nach dem Druck den Zapfen ins C drücken; dann stehen die Backen in Klemmstellung parallel, und die Feder ist um 6 mm vorgespannt (deshalb keine vorgedrehten Backen mehr). Die Pogo-Backe ist um den Lagerversatz unter Last (~0,4 mm) vorgehalten. Bei den `16s-external*` beginnt der Absatz hinter dem Funkmodul erst bei Courtyard + 0,5 mm (`MODUL_LUFT` in `gen_klemme.py`, vorher 0,16 mm hinter dem Gehäuse), und die Schienen sind neben dem Modul auf Modulbreite + 0,5 mm ausgespart. Rastet es zu schwer ein, `schnapp` verkleinern; ist die Klemmkraft zu hoch, `druck_abstand` verkleinern (mindestens ~5,5 mm, sonst meldet `kollision` den Zapfen im C).

Die Höhe zählt ab dem Druckbett, quer ist + oben im Profil der Vorlage. Neu erzeugen nach Änderungen an den Platinen: `python3 hardware/klemme/gen_klemme.py`; Prüfung `part="kollision"` muss leer sein.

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

Die `.kicad_pcb` sind die Originale und werden in KiCad bearbeitet, die Schaltpläne erzeugt `gen_sch.py` aus der Platine. Platinen und Druckteile stehen in [`platinen.toml`](platinen.toml). Ausnahmen: `16s-internal-solar` erzeugt `hardware/gen_solar.py` aus der Basisplatine plus dem Laderblock der `16s-external-solar` (Symbole in `hardware/lader/`); Änderungen an der Basis oder am Block also dort machen und `python3 hardware/gen_solar.py` neu laufen lassen, die Platine einmal von KiCad speichern lassen (`kicad-cli pcb drc --refill-zones --save-board`), danach `gen_sch.py` im Solar-Ordner. `16s-external-solar` ist von Hand gelegt (Ausgang war `gen_solar.py`, Block dann mit `hardware/relayout_external_solar.py` neu gepackt) und wird direkt in KiCad bearbeitet; Änderungen an der Basis dort von Hand nachziehen. Alles Erzeugte landet in `build/` und nicht in Git.

Prüfen (DRC mit Schaltplan-Parität und ERC), ohne Namen für alle Platinen:

```bash
python3 tools/kicad/pft.py check sumpsense-16s-external
```

Gerber-ZIP, BOM und CPL für JLCPCB, Handbestückungsliste, Bestückungsplan und STEP nach `build/<platine>/`:

```bash
python3 tools/kicad/pft.py export sumpsense-16s-external
```

Halterung als STL nach `build/stl/`:

```bash
python3 tools/kicad/pft.py stl
```

README-Bild einer Platine neu rendern:

```bash
python3 tools/kicad/pft.py render sumpsense-16s-external
```
