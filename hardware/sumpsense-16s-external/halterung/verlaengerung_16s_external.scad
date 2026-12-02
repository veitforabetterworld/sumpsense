// SumpSense-16s-external: Rohrverlängerung zum 3D-Druck
//
// - Hülse oben wird über das Rohr (Ø 16 mm außen) gestülpt, 8 Längsrippen innen als Pressfit
// - verlängert das Rohr um verl_l (57 mm), Innen-Ø wie das Rohr (14,5 mm)
// - je Seite zwei Führungsleisten innen, die Platine steckt mit ihren Längskanten dazwischen
// - durchgehend gleiche Wandstärke: außen oben Ø huelse_d + 2·wand, unten Ø rohr_di + 2·wand, 45°-Übergang
// - unten 8 schmale Schlitze, die über die Kante bis in den Boden laufen; Bodenoberseite als flacher Kegel
//   nach außen geneigt, damit kein Wasser stehen bleibt (Wasser rein/raus, keine Wurzeln)
//
// Montage: Platine mit dem Elektrodenende (E16) voran bis zum Boden in die Verlängerung schieben,
// dann die Verlängerung mit der überstehenden Platine (Modul voran) auf das Rohr stecken.
//
// Koordinaten: Z = Rohrachse, Z = 0 Anschlag (Rohrende), Boden bei Z = -verl_l, Hülse bis Z = huelse_l
//              X = Platinennormale, Y = Platinenbreite
//
// part = "druck"         Verlängerung in Druckposition (Boden auf dem Druckbett), für STL-Export
//        "verlaengerung" Verlängerung in Einbaulage
//        "zusammenbau"   Verlängerung + Rohr + Platine, längs aufgeschnitten
//        "kollision"     Platine ∩ (Verlängerung ∪ Rohr)  (leer = passt)
//        "pressfit"      Rohr ∩ Verlängerung (soll nur die Rippenspitzen zeigen)
//        "querschnitt"   Scheibe durch Führung und Schlitze (Blick in Rohrachse)

include <platine_modell.scad>

part = "druck";

/* [Rohr] */
rohr_di = 14.5;
rohr_da = 16.0;
rohr_z = 1.03;          // Rohrachse über Platinenunterseite (Mitte des kleinsten Hüllkreises, siehe rohr_16s_external.scad)

/* [Verlängerung] */
verl_l = 57;            // Verlängerung über das Rohrende hinaus
boden = 2.0;            // Bodendicke
wand = 2.0;             // Wandstärke, oben an der Hülse und unten gleich
huelse_l = 15;          // Steckhülse: Überdeckung mit dem Rohr
huelse_spiel = 0.2;     // radial, Hülsenbohrung = rohr_da + 2 * huelse_spiel
huelse_fase = 1.0;      // Einführfase an der Hülsenöffnung

/* [Pressfit-Rippen] */
press_n = 8;
press_uebermass = 0.15; // radial: Rippenspitze liegt so weit innerhalb des Rohr-Außendurchmessers
press_b = 1.2;          // Rippenbreite am Fuß
press_auslauf = 1.5;    // Rippen laufen oben schräg aus (Einführung)

/* [Schlitze unten] */
schlitz_n = 8;
schlitz_b = 1.5;        // Breite: Wasser ja, Wurzeln nein
schlitz_l = 12;         // Länge in der Wand, ab Bodenoberkante am Rand
schlitz_r_innen = 3.5;  // Schlitze laufen im Boden bis zu diesem Radius nach innen
schlitz_b_innen = 0.5;  // im Boden verjüngt von schlitz_b am Rand auf diese Breite innen (druckbar)
boden_neigung = 10;     // Bodenoberseite fällt zur Wand hin ab (Grad)
schlitz_w0 = 22.5;      // Winkel des ersten Schlitzes (zwischen den Führungsleisten bei 0°/180°)

/* [Platinenführung] */
nut_spiel = 0.15;       // je Seite über/unter der Platine
nut_y = 7.15;           // Nutgrund seitlich (Platinenkante bei 7,0; Rohr lässt 7,18 zu)
leiste_b = 1.0;         // Überdeckung Leiste/Platinenrand
leiste_h = 1.0;         // Leistendicke senkrecht zur Platine
boden_luft = 0.3;       // Platinenende über der Kegelspitze des Bodens

huelse_d = rohr_da + 2 * huelse_spiel;
aussen_d = huelse_d + 2 * wand;                 // oben an der Hülse
aussen_d_unten = rohr_di + 2 * wand;            // unten
uebergang_h = (aussen_d - aussen_d_unten) / 2;  // 45°-Übergang außen unter dem Anschlag
kegel_h = (rohr_di / 2) * tan(boden_neigung);   // Bodenkegel: Höhe der Spitze über dem Rand
gesamt_l = verl_l + huelse_l;
z_pcb_ende = -verl_l + boden + kegel_h + boden_luft;   // Platinenende E16
xb0 = -rohr_z;                                  // Platinenunterseite (X)
xb1 = pcb_thick - rohr_z;                       // Platinenoberseite (X)

$fn = 120;

module fuehrungsleisten() {
    for (s = [-1, 1]) {
        translate([xb0 - nut_spiel - leiste_h, s > 0 ? pcb_w / 2 - leiste_b : -10]) square([leiste_h, 10 - pcb_w / 2 + leiste_b]);
        translate([xb1 + nut_spiel, s > 0 ? pcb_w / 2 - leiste_b : -10]) square([leiste_h, 10 - pcb_w / 2 + leiste_b]);
    }
}

module bohrung_profil() {
    union() {
        difference() { circle(d = rohr_di); fuehrungsleisten(); }
        translate([xb0 - nut_spiel, -nut_y]) square([pcb_thick + 2 * nut_spiel, 2 * nut_y]);
    }
}

module press_rippe_profil(spitze = true) {
    r0 = huelse_d / 2 + 0.1;
    r1 = spitze ? rohr_da / 2 - press_uebermass : huelse_d / 2 + 0.05;
    polygon([[r0, -press_b / 2], [r0, press_b / 2], [r1, press_b / 4], [r1, -press_b / 4]]);
}

module press_rippen() {
    rl = huelse_l - huelse_fase - press_auslauf;
    for (i = [0 : press_n - 1]) rotate(i * 360 / press_n)
        hull() {
            linear_extrude(rl) press_rippe_profil(true);
            translate([0, 0, rl + press_auslauf]) linear_extrude(0.01) press_rippe_profil(false);
        }
}

module koerper() {
    translate([0, 0, -verl_l]) cylinder(d = aussen_d_unten, h = verl_l);
    translate([0, 0, -uebergang_h]) cylinder(d1 = aussen_d_unten, d2 = aussen_d, h = uebergang_h + 0.01);
    cylinder(d = aussen_d, h = huelse_l);
}

module schlitze() {
    // in der Wand ab Unterkante Boden bis schlitz_l über dem Boden, im Boden von außen bis schlitz_r_innen,
    // dort keilförmig von schlitz_b (Bohrungsrand) auf schlitz_b_innen verjüngt
    // (Wandteil erst ab dem Bohrungsrand, damit die Führungsleisten nicht angeschnitten werden)
    for (i = [0 : schlitz_n - 1]) rotate(schlitz_w0 + i * 360 / schlitz_n) {
        translate([rohr_di / 2 - 0.05, -schlitz_b / 2, -verl_l - 1]) cube([aussen_d, schlitz_b, 1 + boden + schlitz_l]);
        translate([0, 0, -verl_l - 1]) linear_extrude(1 + boden + kegel_h + 0.1)
            polygon([[schlitz_r_innen, -schlitz_b_innen / 2], [rohr_di / 2, -schlitz_b / 2], [aussen_d, -schlitz_b / 2],
                     [aussen_d, schlitz_b / 2], [rohr_di / 2, schlitz_b / 2], [schlitz_r_innen, schlitz_b_innen / 2]]);
    }
}

module verlaengerung() {
    difference() {
        union() {
            difference() {
                koerper();
                // Steckhülse mit Pressrippen, Anschlag bei Z = 0
                difference() {
                    cylinder(d = huelse_d, h = huelse_l + 1);
                    press_rippen();
                }
                translate([0, 0, huelse_l - huelse_fase]) cylinder(d1 = huelse_d, d2 = huelse_d + 2 * huelse_fase + 0.02, h = huelse_fase + 0.01);
                // Innenraum mit Platinenführung
                translate([0, 0, -verl_l + boden]) linear_extrude(verl_l - boden + 0.01) bohrung_profil();
            }
            // Bodenoberseite als Kegel, fällt nach außen zu den Schlitzen ab
            translate([0, 0, -verl_l + boden - 0.01]) cylinder(r1 = rohr_di / 2 + 0.2, r2 = 0, h = kegel_h + 0.01 + 0.2 * tan(boden_neigung));
        }
        schlitze();
    }
}

module rohr_stueck(l = 60) {
    difference() {
        cylinder(d = rohr_da, h = l);
        translate([0, 0, -1]) cylinder(d = rohr_di, h = l + 2);
    }
}

module platine_eingebaut() {
    translate([-rohr_z, 0, z_pcb_ende + pcb_len]) rotate([0, 90, 0]) platine();
}

module schnitt_weg() translate([2, -30, -verl_l - 5]) cube([30, 60, gesamt_l + 80]);   // alles mit X > 2 weg: Blick auf Platinenoberseite und Leisten

if (part == "druck") translate([0, 0, verl_l]) verlaengerung();
else if (part == "verlaengerung") verlaengerung();
else if (part == "zusammenbau") {
    color("orange") difference() { verlaengerung(); schnitt_weg(); }
    color("lightblue", 0.5) difference() { rohr_stueck(); schnitt_weg(); }
    platine_eingebaut();
}
else if (part == "kollision") intersection() { union() { verlaengerung(); rohr_stueck(); } platine_eingebaut(); }
else if (part == "pressfit") intersection() { verlaengerung(); rohr_stueck(); }
else if (part == "querschnitt") {
    // Scheibe bei Z = -verl_l + boden + 4 … +4,5: Führungsleisten und Schlitze
    z0 = -verl_l + boden + 4;
    color("orange") render() intersection() { verlaengerung(); translate([-20, -20, z0]) cube([40, 40, 0.5]); }
    color("darkgreen") render() intersection() { platine_eingebaut(); translate([-20, -20, z0]) cube([40, 40, 0.5]); }
    color("red") translate([0, 0, z0 + 0.5]) cylinder(d = 0.3, h = 0.1, $fn = 24);
}
