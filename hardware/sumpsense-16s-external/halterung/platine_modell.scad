// SumpSense-16s-external: bestückte Platine als 3D-Modell (für rohr_16s_external.scad und verlaengerung_16s_external.scad)
// Daten: platine_16s_external.scad, erzeugt von gen_platine.py aus der .kicad_pcb
// Koordinaten: x = Längsachse (0 = Platinenkante am Modul, +x Richtung E16), y quer, z = 0 Platinenunterseite

include <platine_16s_external.scad>

/* [Platine] */
loet_h = 0.5;            // Lötzinn/Drahtansatz auf den Pads der Unterseite
pad_cu = 0.035;          // Kupfer + Maske der Pads
mit_schraube = false;    // M2.5-Schraubenkopf auf MH1 (Ø 6 mm)
schraube_dk = 6.0;
schraube_k = 2.0;

// Modul ESP32-H2-MINI-1 nach 3d/ESP32-H2-MINI-1.wrl (Footprint-Koordinaten, y nach oben)
modul_pcb = [13.2, 16.6, 0.8];
modul_schirm = [12.8, 11.0, 1.6];
modul_schirm_y = -2.7;   // Schirmblech zur Platine hin versetzt, Antennenbereich frei

antenne = modul_pcb[1] / 2 - u1_pos[0];   // Überstand der Antenne über die Platinenkante (5,4 mm)

module leiterplatte() {
    difference() {
        linear_extrude(pcb_thick) polygon(pcb_outline);
        for (h = pcb_holes) translate([h[0], h[1], -1]) cylinder(d = h[2], h = pcb_thick + 2, $fn = 48);
    }
}

module modul() {
    translate([u1_pos[0], u1_pos[1], pcb_thick]) rotate(u1_pos[2]) {
        translate([-modul_pcb[0] / 2, -modul_pcb[1] / 2, 0]) cube(modul_pcb);
        translate([-modul_schirm[0] / 2, modul_schirm_y - modul_schirm[1] / 2, modul_pcb[2]]) cube(modul_schirm);
    }
}

module bauteile_oben() {
    for (p = pcb_top_parts)
        translate([p[1], p[2], pcb_thick]) rotate(p[3]) translate([-p[4] / 2, -p[5] / 2, 0]) cube([p[4], p[5], p[6]]);
}

module pads_unten() {
    for (p = pcb_bottom_pads)
        translate([p[1], p[2], 0]) rotate(p[3]) translate([-p[4] / 2, -p[5] / 2, -(pad_cu + loet_h)])
            cube([p[4], p[5], pad_cu + loet_h + 0.01]);
}

module schraube() {
    for (h = pcb_holes) translate([h[0], h[1], pcb_thick]) cylinder(d = schraube_dk, h = schraube_k, $fn = 48);
}

module platine() {
    color("darkgreen") leiterplatte();
    color("silver") modul();
    color("dimgray") bauteile_oben();
    color("gold") pads_unten();
    if (mit_schraube) color("lightgray") schraube();
}
