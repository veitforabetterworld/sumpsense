# 16z-v2 im Rohr Ø 14,5 / 16 mm

Ergebnis: **Die bestückte Platine passt längs ins Rohr.** Der Querschnitt hat einen kleinsten Hüllkreis von **Ø 14,15 mm**, beim Innendurchmesser 14,5 mm bleiben **0,175 mm** Luft rundum, wenn die Platine richtig liegt.

<img src="querschnitt.png" alt="Querschnitt am Modul" width="360"> <img src="vorschau-kopf.png" alt="Kopf im aufgeschnittenen Rohr" width="440">

## Dateien

| Datei | Inhalt |
|---|---|
| `rohr_16z_v2.scad` | Rohr (parametrisch) + Platinenmodell, Schalter `part` für Kollision, Vorschau, Querschnitt |
| `platine_modell.scad` | Platinenmodell (Leiterplatte, Modul, Bauteile, Pads), von Rohr und Verlängerung eingebunden |
| `verlaengerung_16z_v2.scad` | Rohrverlängerung zum Drucken, siehe unten (STL: `python tools/kicad/pft.py stl` → `build/stl/`) |
| `platine_16z_v2.scad` | Platinendaten, **erzeugt** mit `python3 gen_platine.py` aus `../sumpsense-16z-v2.kicad_pcb` |
| `pruef_querschnitt.py` | Gegenprobe mit dem KiCad-3D-Export (`platine-kicad.stl`) |

Rohrlänge = 100,0 mm Platine + 5,4 mm Antenne + 2 × 5 mm Überstand = **115,4 mm** (`rohr_ueberstand`).

## Datengrundlage

- Umriss aus Edge.Cuts: **100,011 × 14,0 mm**, Ecken am Ende 0,5 mm gefast, Dicke **1,6 mm**, MH1 Ø 2,7 mm.
- Modul ESP32-H2-MINI-1 nach `../3d/ESP32-H2-MINI-1.wrl`: Modulplatine 13,2 × 16,6 × 0,8 mm, Schirmblech **12,8 × 11,0 × 1,6 mm**, Oberkante **2,4 mm** über der Platine; Antenne steht 5,4 mm über.
- Übrige Bauteile als Hüllquader der KiCad-10-STEP-Modelle: SOD-123 1,26 mm, SOT-23 1,2 mm, 0603 0,8 mm, C 0402 0,5 mm, R 0402 0,35 mm hoch. Alle liegen weit innen und bestimmen die Passung nicht.
- Unterseite: Lötpads J1/JP1/J3 2,2 × 1,1 mm, äußere Kante bei **±6,6 mm** von der Mitte; Lötzinn als `loet_h` = 0,5 mm angenommen. Sonst nur Kupfer (Elektroden), keine Durchsteckteile.

## Querschnitt und Lage

Maßgebend ist der Kopf (erste 11 mm): 14,0 mm breite Platine unten, 12,8 mm breites Schirmblech oben, Gesamthöhe 4,0 mm.

| Engstelle | Punkt (y, z über Platinenunterseite) | Bedingung für Rohrachse z |
|---|---|---|
| Unterkante Platine | ±7,0 / 0 | z ≤ 1,89 mm |
| Oberkante Schirmblech | ±6,42 / 4,0 | z ≥ 0,63 mm |
| Oberkante Platine | ±7,0 / 1,6 | z ≥ −0,29 mm (unkritisch) |

- **Rohrachse 1,03 mm über der Platinenunterseite**, also 0,23 mm unter der Platinenmitte, seitlich mittig. Dort 0,175 mm Luft an den unteren Platinenkanten und 0,18–0,22 mm am Schirmblech (das Modul sitzt 0,02 mm außermittig).
- Zulässiger Bereich der Achse: **0,63 … 1,89 mm** (1,26 mm Spiel in der Höhe). Kopfüber eingeschoben gilt dasselbe gespiegelt.
- Ohne Bauteile hätte die Platine viel Platz: bei 14,0 mm Breite bleiben an der Kante nur ±1,89 mm Höhe, mehr als 1,6 mm Dicke. Das Modul passt nur, weil es 0,6 mm schmaler ist als die Platine.

## Prüfungen

`part = "kollision"` (Platine ∩ Rohrwand, OpenSCAD 2021.01/CGAL):

| Fall | Ergebnis |
|---|---|
| Nennmaße, Achse z = 1,03 | leer → passt |
| Platinendicke 1,76 mm (+10 %) | leer |
| Rohr-Ø innen 14,2 mm | leer |
| Lötzinn/Draht 1,9 mm hoch auf den Pads | leer |
| M2.5-Schraubenkopf Ø 6 × 2 mm auf MH1 | leer |
| Gegenprobe Rohr-Ø 14,1 mm | Treffer (Platinenkanten, Modul) |
| Gegenprobe Achse z = 0,5 | Treffer am Schirmblech, z 3,86–4,0 |
| Gegenprobe Achse z = 1,95 | Treffer an den unteren Platinenkanten |
| Gegenprobe Lötzinn 2,1 mm | Treffer an den Padkanten ±6,6 mm |

Gegenprobe mit dem kompletten KiCad-3D-Export (`pruef_querschnitt.py`): kleinster Hüllkreis Ø 14,15 mm bei Achse z = 1,03, zulässig 0,63 … 1,89 mm, deckt sich mit dem Handmodell. Der Schnitt des KiCad-STL mit dem Rohr in OpenSCAD scheitert an CGAL (STL nicht geschlossen), deshalb die Python-Prüfung.

## Grenzen

- **Wenig Luft:** 0,175 mm radial. Grat am Platinenrand, Rohr-Ovalität oder ein Innen-Ø unter 14,15 mm reichen zum Klemmen. Platinenbreite hat bei JLCPCB ±0,2 mm Toleranz: bei 14,2 mm Breite sinkt die obere Grenze der Achse auf 1,47 mm, es passt noch.
- Lötpads: Lötzinn bzw. Draht darf an der Padaußenkante (±6,6 mm) höchstens **1,9 mm** auftragen; Drähte nach hinten über die Platinenmitte führen, dort ist unten bis 6,2 mm Platz.
- Modulmaße aus dem vereinfachten Projektmodell (Schirmblech 12,8 mm breit). Ist das echte Modul bis 2,4 mm Höhe volle 13,2 mm breit, schrumpft der zulässige Bereich der Achse auf 1,0 … 1,89 mm; bei z = 1,03 bleiben am Modulrand nur 0,01 mm, besser z = 1,32 mm mit 0,13 mm Luft rundum.

# Rohrverlängerung (3D-Druck)

`verlaengerung_16z_v2.scad` → `verlaengerung_16z_v2.stl` (`part = "druck"`). Verlängert das Rohr um **57 mm**, hält die Platine und lässt unten Wasser durch.

<img src="verl-zusammenbau.png" alt="Zusammenbau, aufgeschnitten" width="260"> <img src="verl-querschnitt.png" alt="Querschnitt Führung und Schlitze" width="360"> <img src="verl-huelse.png" alt="Hülse mit Pressrippen" width="360"> <img src="verl-boden.png" alt="Boden mit Schlitzen" width="360">

| | Maß |
|---|---|
| Gesamtlänge | 72 mm = 15 mm Hülse + 57 mm Verlängerung (Boden 2 mm) |
| Wandstärke | durchgehend 2,0 mm: außen Ø 20,4 mm an der Hülse, Ø 18,5 mm unten, dazwischen 45°-Übergang (0,95 mm) unter dem Anschlag |
| Hülse | Bohrung Ø 16,4 mm (0,2 mm Spiel), Einführfase 1 mm, Anschlag fürs Rohrende |
| Pressrippen | 8 Stück, 1,2 mm breit, Spitzen auf Ø 15,7 mm → 0,15 mm Übermaß je Seite, 12,5 mm lang + 1,5 mm Auslauf |
| Innenraum | Ø 14,5 mm wie das Rohr |
| Platinenführung | je Seite zwei Leisten 1,0 × 1,0 mm über/unter dem Platinenrand, Nut 1,9 mm hoch (Platine 1,6 + 2 × 0,15), Nutgrund ±7,15 mm (Platine ±7,0) |
| Schlitze | 8 × 1,5 mm breit, bei 22,5° + n × 45° (zwischen den Führungsleisten). In der Wand von der Unterkante bis 12 mm über die Bodenoberkante, über die Kante weiter im Boden bis 3,5 mm an die Mitte heran, dort keilförmig von 1,5 mm am Bohrungsrand auf 0,5 mm innen verjüngt |
| Boden | 2 mm am Rand, Oberseite als Kegel mit 10° Gefälle nach außen (Spitze 1,28 mm höher), Wasser läuft zu den Schlitzen |

Die Führung hält die Platine in derselben Lage wie im Rohr (Achse 1,03 mm über der Platinenunterseite). So läuft das überstehende Ende beim Aufstecken mit den Abständen von oben ins Rohr. Spiel in der Nut: ±0,15 mm in der Höhe (Achse 0,88…1,18, zulässig 0,63…1,89) und ±0,15 mm seitlich (Rohr lässt am Platinenrand 0,18 mm zu).

**Montage:** Platine mit dem Ende E16 voran bis zum Boden einschieben (0,3 mm Luft zur Kegelspitze). In der Verlängerung stecken dann 53,4 mm Platine (E6…E16), 46,6 mm Platine plus 5,4 mm Antenne stehen über. Danach die Verlängerung mit dem Modul voran auf das Rohr stecken, bis das Rohrende am Anschlag sitzt.

**Druck:** stehend, Boden auf dem Druckbett, ohne Stützen. Die Rippen und Leisten laufen senkrecht, der Anschlag zeigt nach oben, der Außenübergang hat 45°, über den Schlitzen werden 1,5 mm überbrückt.

**Prüfungen:**
- `part = "kollision"` Platine ∩ (Verlängerung ∪ Rohr): leer.
- Gegenprobe mit `nut_spiel = -0.1`: Treffer.
- `part = "pressfit"` Rohr ∩ Verlängerung: nur die 8 Rippenspitzen (radial 7,85…8,0 mm, Z 0…13 mm).

**Am Drucker einstellen:** `press_uebermass` (Pressfit zu fest oder zu lose), `huelse_spiel`, `nut_spiel` und `nut_y`, falls die Platine klemmt oder wackelt. `schlitz_b` = 1,5 mm ist geschätzt, Wurzelspitzen können dünner sein. `boden_neigung` für mehr Gefälle im Boden.

# Platinen-Sandwich an MH1

`sandwich_16z_v2.scad` → `sandwich_oben.stl`, `sandwich_unten.stl`. Zwei Halbzylinder klemmen die Platine am Montageloch MH1 ein und halten sie mittig im Rohr.

<img src="sw-querschnitt.png" alt="Schnitt durch die Schraube" width="360"> <img src="sw-zusammenbau.png" alt="Sandwich auf der Platine" width="440"> <img src="sw-oben-unterseite.png" alt="Oberer Halbzylinder von unten" width="300"> <img src="sw-taschen-plan.png" alt="Taschenplan: rot 1,51 mm, orange 0,75 mm, grau Auflage, schwarz Bauteile" width="300">

| | Maß |
|---|---|
| Lage | x = 11,6 … 20,6 mm (9 mm lang): 0,4 mm hinter dem Modul bis 0,7 mm vor E1, MH1 bei x = 17,66 |
| Außen-Ø | 14,2 mm (0,15 mm Spiel zum Rohr), koaxial zum Rohr (Achse 1,03 mm über der Platinenunterseite) |
| unterer Halbzylinder | flach an der Platinenunterseite (dort nur Kupfer), 6,07 mm dick; Bohrung Ø 3,2 × 4,5 mm für Gewindeeinsatz M2 (Ø 3,6 × 4,0 mm), darunter Ø 2,2 durchgehend |
| oberer Halbzylinder | Taschen nur über den Bauteilen (0,15 mm Luft seitlich, 0,25 mm oben), in zwei Stufen: **1,51 mm** über Reglerbereich (D1, U2, Q1, C3/C4 …), **0,75 mm** über der Widerstandsbank. Lücken und Stege unter 1,2 mm werden zu Hohlraum oder zur Seite geöffnet, es gibt keine dünnen Randstege mehr. Auflage auf der Platine: Streifen ±1,68 mm um MH1 und eine Insel 1,4 × 1,9 mm zwischen den Bauteilen; neben dem Schraubenloch (Ø 2,3) bleiben 0,53 mm, nur 0,75 mm hoch und an die Decke angebunden |
| Schraube | **M2 × 12 Senkkopf** (DIN 965, Kopf Ø 3,8 × 1,2 mm) von oben durch MH1 (Ø 2,7) in den Einsatz; Kopfrand und Spitze je 1,1 mm von der Rohrwand |
| Knubbel | 3 Stück, 1,5 mm breit, 0,05 mm Übermaß zum Rohr: oben bei 30° und 150° (7,4 mm lang), unten bei 270° vor dem Schraubenloch (3,3 mm lang) |

**Warum M2 × 12 Senkkopf:** Der Rohr-Innendurchmesser 14,5 mm ist der ganze Platz für Kopf und Schaft. Beim Senkkopf zählt der Kopf zur Länge. M2 × 14 Senkkopf ginge gerade noch (`schraube_l = 14`): Kopf und Spitze bleiben nur 0,12 mm von der Rohrwand, die Spitze schaut 0,03 mm aus dem unteren Halbzylinder. Mit Zylinderkopf wären es 14 + 2 mm, das geht nicht. M1,6 hätte keinen Vorteil: Die Länge ist dieselbe, Einsätze sind seltener. M1,5 ist kein gängiges Maß.

Mit M2 × 12 sitzt der Kopf 1 mm tiefer, und die Spitze bleibt im Bauteil. Die Gewindelänge im Einsatz ist bei beiden 4 mm.

**Montage:** Einsatz mit dem Lötkolben von der flachen Seite in den unteren Halbzylinder drücken. Platine dazwischenlegen und die Schraube von oben eindrehen. Danach Platine in die Verlängerung, Verlängerung aufs Rohr. Das Sandwich rutscht dabei ca. 26–35 mm weit ins Rohr.

**Druck:**
- Unten: flache Seite aufs Druckbett, ohne Stützen.
- Oben: Taschenseite aufs Druckbett. Die Taschen sind höchstens 1,51 mm tief und zur Seite offen, die Decken überbrücken nur die Bauteilbereiche.

**Prüfungen** (`part = "kollision"`):
- Halbzylinder ∩ Modul/Bauteile/Pads, Halbzylinder (ohne Knubbel) + Schraube + Einsatz ∩ Rohrwand, Schraube ∩ Halbzylinder/Platine: leer.
- Auch mit M2 × 14 leer. Gegenproben mit Treffer: Schraube 14,4 mm (Rohrwand), Taschen 0,3 mm zu flach (`luft_h = -0.3`).
- `part = "knubbel"`: nur die drei Knubbelspitzen schneiden die Rohrwand.
