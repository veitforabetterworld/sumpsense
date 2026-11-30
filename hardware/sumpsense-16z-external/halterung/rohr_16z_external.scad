// SumpSense-16z-external: Rohr + bestückte Platine, Prüfung ob die Platine längs ins Rohr passt
//
// Platinenmodell: platine_modell.scad (Daten aus gen_platine.py)
// Koordinaten: x = Rohr-/Platinenachse (0 = Platinenkante am Modul), y quer, z = 0 Platinenunterseite
//
// part = "alles"            Rohr + Platine
//        "rohr"             nur Rohr
//        "platine"          nur Platine (Handmodell)
//        "kollision"        Platine ∩ Rohrwand  (leer = passt)
//        "vorschau"         Rohr längs aufgeschnitten + Platine
//        "querschnitt"      Scheibe am Modul (Blick in Rohrachse)

include <platine_modell.scad>

part = "alles";

/* [Rohr] */
rohr_di = 14.5;          // Innendurchmesser
rohr_da = 16.0;          // Außendurchmesser
rohr_ueberstand = 5;     // Rohr steht an beiden Enden über die Platine (inkl. Antenne) über
// Lage der Rohrachse relativ zur Platine (y = quer, z über Platinenunterseite).
// 1,03 mm = Mitte des kleinsten Hüllkreises des Querschnitts (Ø 14,15 mm, pruef_querschnitt.py); zulässig 0,63 … 1,89 mm
rohr_y = 0;
rohr_z = 1.03;

rohr_l = pcb_len + antenne + 2 * rohr_ueberstand;
rohr_x0 = -antenne - rohr_ueberstand;

$fn = 180;

module rohr() {
    translate([rohr_x0, rohr_y, rohr_z]) rotate([0, 90, 0])
        difference() {
            cylinder(d = rohr_da, h = rohr_l);
            translate([0, 0, -1]) cylinder(d = rohr_di, h = rohr_l + 2);
        }
}

module scheibe() translate([4.9, -20, -20]) cube([0.5, 40, 40]);   // für part = "querschnitt"

if (part == "alles") { color("lightblue", 0.4) rohr(); platine(); }
else if (part == "rohr") rohr();
else if (part == "platine") platine();
else if (part == "kollision") intersection() { rohr(); platine(); }
else if (part == "vorschau") {
    // obere Rohrhälfte weg, Schnitt 0,3 mm neben der Platinenmitte (kein Z-Fighting)
    color("lightblue", 0.55) difference() {
        rohr();
        translate([rohr_x0 - 1, -rohr_da, rohr_z + 0.3]) cube([rohr_l + 2, 2 * rohr_da, rohr_da]);
    }
    platine();
}
else if (part == "querschnitt") {
    // 0,5 mm dicke Scheibe bei x = 4,9…5,4 mm (Schirmblech + Lötpad J1)
    color("steelblue") render() intersection() { rohr(); scheibe(); }
    color("darkgreen") render() intersection() { leiterplatte(); scheibe(); }
    color("silver") render() intersection() { modul(); scheibe(); }
    color("gold") render() intersection() { pads_unten(); scheibe(); }
    // Rohrachse als Punkt (Lage der Platine im Rohr ablesen)
    color("red") translate([5.45, rohr_y, rohr_z]) rotate([0, 90, 0]) cylinder(d = 0.3, h = 0.1, $fn = 24);
}

