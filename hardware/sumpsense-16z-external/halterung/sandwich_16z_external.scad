// SumpSense-16z-external: Platinen-Sandwich am Montageloch MH1
//
// Zwei Halbzylinder klemmen die Platine zwischen Modul und Elektrode E1 ein:
// - unten: flache Auflage, Gewindeeinsatz M2 (per Hitze eingesetzt)
// - oben: Taschen nur über den Bauteilen (zwei Stufen nach Bauteilhöhe), dünne Stege werden
//   automatisch zu Taschen zusammengefasst oder zur Außenseite geöffnet; Auflage um MH1, Senkung
// - Senkkopfschraube M2 × 12 (DIN 965 / ISO 7046) von oben durch MH1 in den Einsatz
// - drei längliche Knubbel außen klemmen das Sandwich im Rohr
//
// Koordinaten wie rohr_16z_external.scad: x = Längsachse (0 = Platinenkante am Modul), y quer,
// z = 0 Platinenunterseite, Rohrachse bei z = rohr_z
//
// part = "unten" / "oben"   Druckposition (flache Seite auf dem Druckbett), für STL-Export
//        "zusammenbau"      Platine + Halbzylinder + Schraube + Einsatz, Rohr längs aufgeschnitten
//        "kollision"        Halbzylinder/Schraube/Einsatz ∩ Bauteile und Rohrwand (leer = passt)
//        "knubbel"          Knubbel ∩ Rohrwand (soll nur die Spitzen zeigen)
//        "querschnitt"      Schnitt durch die Schraubenachse (Blick längs der Platine)

include <platine_modell.scad>

part = "zusammenbau";

/* [Rohr] */
rohr_di = 14.5;
rohr_da = 16.0;
rohr_z = 1.03;              // Rohrachse über Platinenunterseite (Mitte des kleinsten Hüllkreises, siehe rohr_16z_external.scad)

/* [Sandwich] */
sw_spiel = 0.15;            // radial zum Rohr
sw_r = rohr_di / 2 - sw_spiel;
sw_x0 = u1_pos[0] + modul_pcb[1] / 2 + 0.4;   // 0,4 mm hinter dem Modul (Modulplatine endet bei 11,2)
sw_x1 = 20.6;               // E1 beginnt bei x = 21,31 (Pad 3,4 mm breit, Mitte 23,01), MAX-Linie bei 20,11
luft_xy = 0.15;             // Taschen: seitlicher Abstand zu den Bauteilen
luft_h = 0.25;              // Taschen: Luft über dem Bauteil
stufe_grenze = 0.6;         // Bauteile niedriger als das (0402) bekommen die flache Tasche
steg_min = 1.2;             // Stege/Wände dünner als das werden zu Hohlraum (Druckbarkeit)

/* [Schraube M2 Senkkopf] */
schraube_l = 12;            // Gesamtlänge inkl. Kopf (Senkkopf); 14 passt nur mit 0,12 mm Luft zur Rohrwand
schraube_d = 2.0;
loch_d = 2.3;               // Durchgang im oberen Halbzylinder
kopf_dk = 3.8;              // DIN 965 M2
kopf_k = 1.2;
// Kopfoberkante über der Rohrachse: so gewählt, dass Kopfrand und Spitze gleich weit von der Rohrwand bleiben
kopf_top = (schraube_l + sqrt(pow(rohr_di / 2, 2) - pow(kopf_dk / 2, 2)) - rohr_di / 2) / 2;

/* [Gewindeeinsatz M2] */
einsatz_d = 3.6;            // Außen-Ø (z. B. ruthex M2: 3,6 × 4,0 mm)
einsatz_l = 4.0;
einsatz_loch_d = 3.2;       // Bohrung für das Einschmelzen
einsatz_loch_t = 4.5;
spitze_loch_d = 2.2;        // Freiraum für die Schraubenspitze unter dem Einsatz

/* [Knubbel] */
knubbel_b = 1.5;
knubbel_uebermass = 0.05;   // radial über den Rohr-Innendurchmesser hinaus
knubbel_r = rohr_di / 2 + knubbel_uebermass;

mh = pcb_holes[0];          // MH1 [x, y, Ø]
z_ob = pcb_thick;           // Platinenoberseite

$fn = 96;

module zyl(x0 = sw_x0, x1 = sw_x1, r = sw_r) {
    translate([x0, 0, rohr_z]) rotate([0, 90, 0]) cylinder(r = r, h = x1 - x0);
}

// Knubbel: länglicher Steg in Achsrichtung, Winkel a von +y Richtung +z
module knubbel(a, xa, xe) {
    translate([0, 0, rohr_z]) rotate([a - 90, 0, 0])
        intersection() {
            hull() for (x = [xa + knubbel_b / 2, xe - knubbel_b / 2])
                translate([x, 0, sw_r - 0.5]) cylinder(d = knubbel_b, h = 1, $fn = 32);
            translate([xa - 1, 0, 0]) rotate([0, 90, 0]) cylinder(r = knubbel_r, h = xe - xa + 2);
        }
}

module halb_unten() {
    difference() {
        union() {
            intersection() { zyl(); translate([sw_x0 - 1, -10, -20]) cube([sw_x1 - sw_x0 + 2, 20, 20]); }
            knubbel(270, sw_x0 + 0.8, mh[0] - 2.0);   // unten, vor dem Schraubenloch
        }
        translate([mh[0], mh[1], -einsatz_loch_t]) cylinder(d = einsatz_loch_d, h = einsatz_loch_t + 0.01);
        translate([mh[0], mh[1], 0]) cylinder(d1 = einsatz_loch_d + 0.6, d2 = einsatz_loch_d, h = 0.3);   // Fase oben
        translate([mh[0], mh[1], -20]) cylinder(d = spitze_loch_d, h = 20);
    }
}

function max_h(lo, hi) = max([for (p = pcb_top_parts) if (p[6] >= lo && p[6] < hi) p[6]]);
tasche_h_flach = max_h(0, stufe_grenze) + luft_h;     // 0402: 0,5 + 0,25 = 0,75 mm
tasche_h_hoch = max_h(stufe_grenze, 99) + luft_h;     // D1: 1,26 + 0,25 = 1,51 mm
rand_y = sqrt(sw_r * sw_r - pow(z_ob - rohr_z, 2));   // Außenkante des Halbzylinders auf Platinenhöhe

module bauteile_2d(lo) {
    for (p = pcb_top_parts) if (p[6] >= lo)
        translate([p[1], p[2]]) rotate(p[3]) square([p[4] + 2 * luft_xy, p[5] + 2 * luft_xy], center = true);
}

// alles außerhalb der Halbzylinder-Grundfläche
module aussen_2d() {
    difference() {
        translate([sw_x0 - 10, -20]) square([sw_x1 - sw_x0 + 20, 40]);
        translate([sw_x0, -rand_y]) square([sw_x1 - sw_x0, 2 * rand_y]);
    }
}

// Taschenfläche: Bauteile + Außenbereich, Lücken < steg_min geschlossen (Schließen = erst wachsen, dann schrumpfen)
module tasche_2d(lo) {
    difference() {
        offset(delta = -steg_min / 2) offset(delta = steg_min / 2) union() { bauteile_2d(lo); aussen_2d(); }
        aussen_2d();
    }
}

module halb_oben() {
    difference() {
        union() {
            difference() {
                intersection() { zyl(); translate([sw_x0 - 1, -10, z_ob]) cube([sw_x1 - sw_x0 + 2, 20, 20]); }
                translate([0, 0, z_ob - 0.01]) linear_extrude(tasche_h_flach + 0.01) offset(delta = 0.01) tasche_2d(0);
                translate([0, 0, z_ob - 0.01]) linear_extrude(tasche_h_hoch + 0.01) offset(delta = 0.01) tasche_2d(stufe_grenze);
            }
            for (a = [30, 150]) knubbel(a, sw_x0 + 0.8, sw_x1 - 0.8);
        }
        translate([mh[0], mh[1], z_ob - 1]) cylinder(d = loch_d, h = 20);
        // Senkung 90° und Freiraum über dem Kopf
        translate([mh[0], mh[1], rohr_z + kopf_top - (kopf_dk + 0.2 - loch_d) / 2])
            cylinder(d1 = loch_d, d2 = kopf_dk + 0.2, h = (kopf_dk + 0.2 - loch_d) / 2 + 0.001);
        translate([mh[0], mh[1], rohr_z + kopf_top]) cylinder(d = kopf_dk + 0.2, h = 10);
    }
}

module schraube() {
    translate([mh[0], mh[1], rohr_z + kopf_top]) mirror([0, 0, 1]) {
        cylinder(d1 = kopf_dk, d2 = schraube_d, h = (kopf_dk - schraube_d) / 2);
        cylinder(d = schraube_d, h = schraube_l);
    }
}

module einsatz() {
    translate([mh[0], mh[1], -einsatz_l]) difference() {
        cylinder(d = einsatz_d, h = einsatz_l - 0.01);
        translate([0, 0, -1]) cylinder(d = schraube_d + 0.01, h = einsatz_l + 2);
    }
}

module scheibe_mh() translate([mh[0] - 0.5, -20, -20]) cube([0.5, 40, 40]);   // endet in der Schraubenachse

module rohrwand(x0 = sw_x0 - 5, x1 = sw_x1 + 5) {
    difference() { zyl(x0, x1, rohr_da / 2); zyl(x0 - 1, x1 + 1, rohr_di / 2); }
}

module ohne_knubbel_oben() {
    // für die Rohrprüfung: obere Hälfte ohne Knubbel
    intersection() { halb_oben(); zyl(sw_x0 - 1, sw_x1 + 1, sw_r + 0.001); }
}
module ohne_knubbel_unten() {
    intersection() { halb_unten(); zyl(sw_x0 - 1, sw_x1 + 1, sw_r + 0.001); }
}

if (part == "unten") translate([-sw_x0, 0, 0]) rotate([180, 0, 0]) halb_unten();
else if (part == "oben") translate([-sw_x0, 0, -z_ob]) halb_oben();
else if (part == "zusammenbau") {
    color("orange") halb_oben();
    color("chocolate") halb_unten();
    color("silver") schraube();
    color("gold") einsatz();
    platine();
    color("lightblue", 0.4) difference() {
        zyl(-8, 60, rohr_da / 2); zyl(-9, 61, rohr_di / 2);
        translate([-10, -20, -20]) cube([80, 20, 40]);   // Rohrhälfte y < 0 weg
    }
}
else if (part == "kollision") {
    intersection() { union() { halb_oben(); halb_unten(); } union() { modul(); bauteile_oben(); pads_unten(); } }
    intersection() { union() { ohne_knubbel_oben(); ohne_knubbel_unten(); schraube(); einsatz(); } rohrwand(); }
    intersection() { schraube(); union() { halb_oben(); halb_unten(); leiterplatte(); } }
}
else if (part == "knubbel") intersection() { union() { halb_oben(); halb_unten(); } rohrwand(); }
else if (part == "querschnitt") {
    // 0,5 mm Scheibe durch die Schraubenachse
    color("orange") render() intersection() { halb_oben(); scheibe_mh(); }
    color("chocolate") render() intersection() { halb_unten(); scheibe_mh(); }
    color("silver") render() intersection() { schraube(); scheibe_mh(); }
    color("gold") render() intersection() { einsatz(); scheibe_mh(); }
    color("darkgreen") render() intersection() { leiterplatte(); scheibe_mh(); }
    color("dimgray") render() intersection() { bauteile_oben(); scheibe_mh(); }
    color("steelblue") render() intersection() { rohrwand(); scheibe_mh(); }
}
