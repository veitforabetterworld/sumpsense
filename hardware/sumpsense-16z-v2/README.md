# SumpSense-16z-v2

Wie [SumpSense-16z](../sumpsense-16z/README.md), aber mit dem Modul **ESP32-H2-MINI-1-H4S** statt nacktem Chip: Quarz und Antenne sitzen im Modul, Quarz, Leiterantenne und Anpassnetz entfallen. Platine **14 × 100,0 mm**, die Modulantenne steht **5,4 mm** über (gesamt 105,4 mm; v1: 125 mm). Rohr **14,5 mm**, 16 Stufen à **5 mm**, Ausgang für **5-V-Magnetventil**.

<img src="preview/3d.png" alt="SumpSense-16z-v2" width="280">

## v1 oder v2?

| | v1 (`sumpsense-16z`) | v2 (`sumpsense-16z-v2`) |
|---|---|---|
| Funk | ESP32-H2FH4 + 32-MHz-Quarz + Leiterantenne DN007 | ESP32-H2-MINI-1-H4S (Quarz, Antenne, Funkzulassung im Modul) |
| Länge | 125 mm | 100,0 mm Platine + 5,4 mm Antenne = 105,4 mm |
| Bauhöhe Kopf | ca. 1,2 mm | **2,4 mm** (Modul) |
| LCSC-Lage | Chip „nicht für neue Designs“, Restbestand | Modul neu, Bestand schwankt |
| Teilepreis Funk (1 Stk.) | ≈ 2,19 $ | ≈ 3,77 $ |

Beide Platinen bleiben gepflegt: v1 fertigen, wenn das Modul nicht lieferbar ist.

## Platine bestellen (JLCPCB)

1. Gerber-ZIP, BOM, CPL erzeugen: `python tools/kicad/pft.py export sumpsense-16z-v2` (im Repo-Wurzelverzeichnis) → `build/sumpsense-16z-v2/`
2. **PCBA einseitig (oben):** Gerber, BOM und CPL hochladen. Die Lötpads auf der Unterseite (J1, J3, JP1) werden nicht bestückt.
3. **Antenne steht über die Platine:** So empfehlen es Espressif und JLCPCB selbst für Module mit Leiterantenne. JLCPCB bestückt nur mit Nutzenrand; der Rand darf nur an den Längsseiten liegen, am Antennenende muss frei bleiben. In der Bestellung als Bemerkung angeben: *„ESP32 module antenna overhangs the board edge on purpose, edge rails on the long sides only“*.
4. In der Bestückungsvorschau prüfen, dass die **Antenne des Moduls über das Platinenende** zeigt (CPL-Drehung des Moduls ist nicht gegen eine echte Bestellung geprüft).

## Anschluss

| Wo | Funktion |
|----|----------|
Alle Anschlüsse sind Lötpads (1,1 × 2,2 mm, Raster 1,425 mm) auf der **Unterseite unter dem Modul**:

| Wo | Pads | Funktion |
|----|------|----------|
| Unterkante | **PAIR** (JP1), **GND**, **5V**, **VLV** (J1) | Versorgung; Magnetventil zwischen **5V** und **VLV**. PAIR = GPIO9, mit dem GND-Pad daneben brücken: Pairing, Werksreset, Download-Modus |
| Oberkante | **D−**, **D+** (J3) | USB nur zum Flashen, dazu GND und 5V von der Unterkante |

Drähte von den Pads weg nach hinten oder zur Seite führen, nicht unter der überstehenden Antenne entlang.

## Aufbau

- **Modul am Platinenende**, nur der Antennenteil (5,4 mm) steht über; die Platinenkante liegt auf der Antennengrenze, 0,3 mm vor den äußeren GND-Pads.
- **Vias unter dem Modul:** Seitenpins und Endreihe gehen direkt unter dem Modul auf die Unterseite. Dadurch beginnen die Bauteile direkt hinter dem Modul.
- **Bauteile hinter dem Modul, dicht gepackt:** Pull-ups R18/R17 und C6 in einer Spalte am Modul, C3 und C4 untereinander daneben, rechts Regler U2, Freilaufdiode D1 senkrecht, R23 und Ventiltreiber Q1; R19 quer unter C4.
- **Alle 16 Sense-Leitungen auf der Unterseite**, kreuzungsfrei; vor der Widerstandsbank gehen sie über Vias nach oben.
- **Widerstandsbank direkt vor MAX:** Die MAX-Linie liegt gleich hinter der Bank in der Lücke vor E1; der Fächer zu den Elektroden knickt direkt hinter der Bank ab und reicht über MAX hinaus. Der Schraubenkopf MH1 (Ø 6 mm) ragt etwa 0,5 mm über die MAX-Linie.
- **GND-Fläche auf Ober- und Unterseite**, freie Flächen im Kopf über GND-Vias verbunden.
- **Vias 0,45/0,2 mm** (JLCPCB-Standard ohne Aufpreis).
- **Bahnbreiten:** Sense 0,2 mm, 3V3 0,3 mm (0,4 mm auf der Unterseite), GND 0,2–0,4 mm je nach Platz, 5V und Ventil 0,5 mm, Elektroden 0,25 mm.
- **Bestückungsdruck nur auf der Unterseite:** MAX-Linie, Eintauchtiefen (in den Lücken vor den Elektroden), Padbeschriftung und Platinenname. Die Gerber-Daten enthalten keinen Druck für die Oberseite (`ohne_ebenen` in `platinen.toml`).
- **GPIO-Zuordnung** folgt der Modul-Pinreihe (E01…E16 = GPIO 10, 11, 8, 9, 22, 25, 23, 24, 5, 4, 12, 14, 13, 1, 3, 2). Die Firmware braucht dafür `SS_BOARD=2`.
- **EN** mit 10 kΩ / 1 µF (R19, C6) nach Datenblatt; **VBAT** bleibt offen (im Modul an 3V3).
- Pull-ups **R17/R18 (1 MΩ)** an GPIO8/9 wie bei v1 (Messverfahren und Strapping).
- Der Schaltplan wird mit `python3 gen_sch.py` aus der Platine erzeugt.

## Firmware, Pairing, Smart Home

**[Firmware-README](../../firmware/README.md#sumpsense-16z)**: Bauen mit `SS_BOARD=2`, Flashen, PAIR-Tabelle, Home Assistant. Zigbee-Modell und Zigbee2MQTT-Konverter sind dieselben wie bei v1; OTA-Images haben einen eigenen Image-Typ (0x1012), damit v1- und v2-Images nicht vertauscht werden.

## Ungeprüft

- Kein Musteraufbau: Antennenleistung im Rohr, Kapazitätsmessung und Einschaltverhalten (EN-RC) sind nur nach Datenblatt ausgelegt.
- Überstehende Antenne bei JLCPCB nicht mit einer echten Bestellung geprüft (Nutzenrand siehe oben).
- Das Landmuster des Moduls ist nach Espressifs KiCad-Bibliothek nachgebaut; das 3D-Modell ist vereinfacht.
