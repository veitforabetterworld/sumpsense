// Flash-Klemme für die SumpSense-Platinen: ein Druckteil nach der Vorlage vorlage.png
//
// - Arme und Mäanderfeder sind die vektorisierte Vorlage (klemme_vorlage.scad aus vektorisiere.py), nur
//   maßstäblich skaliert. Kugel, Steg und C der Vorlage sind ersetzt: In der Vorlage sitzt die Kugel nur vor der
//   Öffnung des C, unter Federlast rutscht sie heraus, der Drehpunkt wandert und die Backen stehen schief.
// - Gelenk: Zapfen genau im Drehpunkt, C-Lager konzentrisch darum (Spiel `gelenk_spiel`), Öffnung um
//   2 × `schnapp` schmaler als der Zapfen (Rastung), umlaufende 45°-V-Nut mit Grat gegen Verschieben in Z.
// - Druck offen: Der rechte Arm (Zapfen, Pogo-Backe) liegt um `druck_abstand` nach +X verschoben, der Zapfen
//   steht vor der Öffnung des C, die Feder ist im Druck um so viel länger. Nach dem Druck den Zapfen ins C
//   drücken: Dann steht der rechte Arm genau in Klemmstellung (Backen parallel), und die Feder ist um
//   `druck_abstand` zusammengedrückt. Das ist die Vorspannung.
// - Modulaussparung (B-Platinen): Absatz erst hinter dem Funkmodul (Courtyard + MODUL_LUFT aus gen_klemme.py),
//   Schienen neben dem Modul innen auf Modulbreite + Luft ausgespart.
// - die Zahnspitzen der Vorlage sind durch zwei Backen ersetzt:
//   Pogo-Backe (+X) mit eingesteckten Prüfstiften (Ø 0,68 mm, Kolben Ø 0,48 mm, 16 mm),
//   Schienenbacke (-X) mit Führungsschienen (Platinenbreite + Spiel) und Halbkugel ins Montageloch MH1
// - Griffe zusammendrücken öffnet die Backen
// Die Platine liegt quer durch die Klemme (Längsachse = Z = Druckhöhe), Daten aus gen_klemme.py.
//
// Stiftbohrung: hinten Ø Stift (Klemmsitz), vorn ein kurzes Stück nur für den Kolben. Stift von
// hinten einschieben, bis die Hülse an der Stufe anschlägt: Der Kolben steht dann um `weg` über
// die Anlagefläche und wird beim Klemmen um so viel eingedrückt. Kabel hinten an die Hülse löten.
//
// Gedruckt wird flach (Z nach oben), Feder entspannt, Gelenk offen (siehe oben). `vorspannung` dreht die
// Backen zusätzlich vor (Standard 0, die Vorspannung kommt vom Einrasten).
//
// part = "druck"        Druckteil (STL)
//        "kollision"    leer = passt (Backen im Druck näher als `luft`, Backen gegen Platine)
//        "zusammenbau"  Backen in Klemmstellung mit Platine und Stiften (Kontrolle)
//        "lochtest"     Probeklotz mit Stiftbohrungen in mehreren Durchmessern

include <klemme_daten.scad>
include <klemme_vorlage.scad>

platine = "sumpsense-16s-external";
part = "druck";

/* [Prüfstift] */
stift_d = 0.68;
kolben_d = 0.48;
stift_l = 16;
kolben_raus = 2.0;      // sichtbare Kolbenlänge am ungedrückten Stift: nachmessen!
weg = 0.8;              // Einfederung beim Klemmen (kleiner als der Federweg des Stifts)
loch_zugabe = 0.0;      // + auf den Stift-Ø für den Klemmsitz (Resin 0, FDM etwa +0,05 … +0,1, Lochtest)
kolben_zugabe = 0.12;   // Spiel um den Kolben

/* [Backen] */
pogo_t = 9;             // Tiefe der Pogo-Backe (Bohrungslänge ohne Türmchen)
turm_band = 6.5;        // Türmchen reichen in Y höchstens so weit (Luft zu den Schienen)
schiene_spiel = 0.1;    // je Seite zur Platinenkante
schiene_b = 2.0;
schienen_t = 4;         // Dicke der Schienenbacke hinter der Auflage
kugel_spiel = 0.2;      // Halbkugel radial kleiner als MH1
luft = 0.4;             // Mindestabstand beweglicher Teile im Druck
vorspannung_unten = 0;     // Vorspannung kommt vom Einrasten (druck_abstand), Backen in Klemmstellung parallel
vorspannung_oben = 0;
taschen_spalt = 0.1;    // Taschen: seitlich über das Courtyard hinaus
taschen_luft = 0.3;     // Taschen: über der Bauteilhöhe

/* [Gelenk] */
gelenk_spiel = 0.2;     // radiales Spiel Zapfen - Lager nach dem Einrasten
schnapp = 0.5;          // Öffnung des C je Seite so viel schmaler als der Zapfen (Rastung)
druck_abstand = 6;      // Zapfen im Druck so weit vor der Lagermitte (+X); = Federweg beim Einrasten
gelenk_wand = 3.0;      // Wandstärke des C-Lagers
steg_b = 4.5;           // Breite des Stegs Zapfen - rechter Arm
lager_steg_b = 7;       // Höhe des Stegs C-Lager - linker Arm
nut_tiefe = 0.8;        // V-Nut im Zapfen / Grat im Lager gegen Verschieben in Z (0 = aus)
// Innenkanten der Arme und Höhe des Gelenkbereichs in Vorlage-Bildpunkten relativ zur Gelenkkugel
// (aus der Vorlage abgelesen): x = x0 + k * dy; alles dazwischen wird durch das neue Gelenk ersetzt
arm_links = [-121.6, 0.3611];
arm_rechts = [72.54, -0.3628];
zone_dy = [-61.2, 63.2];

/* [Vorlage] */
hebel = 22;             // Abstand Gelenkkugel - Backenmitte in mm, legt den Maßstab der Vorlage fest
schnitt_zugabe = 0.5;   // Zahnspitzen so viel unterhalb ihres Endes abschneiden
anschluss_h = 3;        // Höhe des Armstücks, an das die Backen angesetzt werden

$fn = 48;

d = klemmen[search([platine], klemmen)[0]][1];
seite = d[0]; s_r = d[1]; dicke = d[2]; breite = d[3]; W = d[4]; mh = d[5]; stifte = d[6]; absatz = d[7];
s_p = d[8]; taschen = d[9];             // Pogo-Fläche über der Platine, Bauteiltaschen
oben = seite == "F";                      // Oberseite (Bauteile) zu den Stiften: Türmchen
vorspannung = oben ? vorspannung_oben : vorspannung_unten;
x_r = -(dicke / 2 + s_r);                 // Auflagefläche der Schienenbacke
x_p = dicke / 2 + s_p;                    // Fläche der Pogo-Backe
y_s = breite / 2 + schiene_spiel;         // Innenkante der Schienen
kugel_r = mh[2] / 2 - kugel_spiel;        // Radius, mit dem die Halbkugel die Platinenebene schneidet
x_r2 = -(dicke / 2 + absatz[1]);          // Schienenbacke ab dem Absatz (hinter dem Modul)
// Halbkugel direkt auf der Backenfläche: so groß, dass sie in der Platinenebene den Radius kugel_r hat
halbkugel_r = sqrt(pow(absatz[1], 2) + pow(kugel_r, 2));
L_k = kolben_raus - weg;                  // Kolbenführung vor der Stufe
modul = len(d) > 10 ? d[10] : [0, 0, 0, 0, 0];   // Funkmodul auf der Schienenseite (Z0, Z1, Y0, Y1, Höhe)
absatz_z = modul[4] > 0 ? max(absatz[0], modul[1]) : absatz[0];   // Absatz erst hinter dem Modul
y_m = modul[4] > 0 ? max(y_s, -modul[2], modul[3]) : y_s;          // Schienen innen neben dem Modul
// Pogo-Backe in Y: Liegt sie auf der Platine (Unterseite zu den Stiften), muss sie zwischen die Schienen
// passen; unten etwas weniger, weil die Drehung die untere Schiene zur Backe kippt. Bei Türmchen
// (Oberseite) steht sie höher als die Schienen und darf breiter sein (Stiftbohrungen nahe am Rand).
pogo_h = oben ? 6.95 : 6.5;
pogo_u = oben ? 6.95 : 6.4;
schiene_l = oben ? s_r + 0.5 : s_r + dicke;   // Schienen: unten 0,5 mm der Platinenkante bzw. bis zur Pogo-Fläche

massstab = hebel / (vorlage_backe[1] - vorlage_gelenk[1]);   // mm je Bildpunkt
drehpunkt = (vorlage_gelenk - vorlage_backe) * massstab;     // Platinenmitte = Ursprung
y_schnitt = (vorlage_schnitt - vorlage_backe[1]) * massstab - schnitt_zugabe;
alpha = atan(vorspannung / 2 / hebel);    // Drehung je Arm aus der Klemm- in die Druckstellung

module um_drehpunkt(a) {
    translate([drehpunkt[0], drehpunkt[1], 0]) rotate([0, 0, a]) translate([-drehpunkt[0], -drehpunkt[1], 0]) children();
}
module um_drehpunkt2(a) {
    translate(drehpunkt) rotate(a) translate(-drehpunkt) children();
}
module x_zyl(x0, x1, y, z, r) { translate([min(x0, x1), y, z]) rotate([0, 90, 0]) cylinder(r = r, h = abs(x1 - x0)); }

// ---------------------------------------------------------------- Vorlage (Druckstellung)
module vorlage_mm() { scale(massstab) translate(-vorlage_backe) polygon(vorlage); }
module vorlage_ohne_spitzen() {
    intersection() { vorlage_mm(); translate([-500, -1000]) square([1000, 1000 + y_schnitt]); }
}
module armstueck(s) {     // Stück des linken (s = -1) bzw. rechten Arms direkt unter dem Schnitt
    intersection() {
        vorlage_ohne_spitzen();
        translate([s < 0 ? -500 : drehpunkt[0], y_schnitt - anschluss_h]) square([500 + (s < 0 ? drehpunkt[0] : 0), anschluss_h]);
    }
}

// ---------------------------------------------------------------- Gelenk
zapfen_r = vorlage_kugel_r * massstab;
lager_ri = zapfen_r + gelenk_spiel;
lager_ra = lager_ri + gelenk_wand;
maul = asin((zapfen_r - schnapp) / lager_ri);   // halber Öffnungswinkel des C (~61°)
// Unter Last ziehen Backe und Feder die Arme am Gelenk auseinander: Der Zapfen legt sich um gelenk_versatz in +X
// an die Lippen des C-Lagers. Die Pogo-Backe steht im Druck um so viel weiter links, unter Last dann genau richtig.
gelenk_versatz = lager_ri * cos(maul) - sqrt(pow(zapfen_r, 2) - pow(lager_ri * sin(maul), 2));
module pogo_lage() { translate([-gelenk_versatz, 0, 0]) um_drehpunkt(alpha) children(); }
module pogo_lage2() { translate([-gelenk_versatz, 0]) um_drehpunkt2(alpha) children(); }
function arm_x(a, dy) = (a[0] + a[1] * dy) * massstab;    // Innenkante eines Arms, relativ zum Drehpunkt
module gelenk_zone() {    // Kugel, Steg und C der Vorlage: alles zwischen den Armen in dieser Höhe
    y0 = zone_dy[0] * massstab; y1 = zone_dy[1] * massstab; e = 0.05;
    translate(drehpunkt) polygon([[arm_x(arm_links, y0) - e, y0], [arm_x(arm_rechts, y0) + e, y0],
                                  [arm_x(arm_rechts, y1) + e, y1], [arm_x(arm_links, y1) - e, y1]]);
}
module maul_keil() { translate(drehpunkt) polygon([[0, 0], [40 * cos(maul), -40 * sin(maul)], [40, -40], [40, 40], [40 * cos(maul), 40 * sin(maul)]]); }
module lager_2d() {       // C-Lager (noch ohne Bohrung) mit Steg zum linken Arm
    difference() {
        union() {
            translate(drehpunkt) circle(lager_ra, $fn = 128);
            translate(drehpunkt + [arm_x(arm_links, 0) - 1.5, -lager_steg_b / 2]) square([-arm_x(arm_links, 0) + 1.5, lager_steg_b]);
        }
        maul_keil();
    }
}
// Zapfenprofil r(z) mit V-Nut in halber Höhe; zu = radiale Zugabe (Lagerbohrung), ueber = über die Enden hinaus
module zapfen_rot(zu, ueber = 0) {
    t = nut_tiefe; r = zapfen_r + zu;
    translate([drehpunkt[0], drehpunkt[1], 0]) rotate_extrude($fn = 128)
        polygon(t > 0 ? [[0, -ueber], [r, -ueber], [r, W / 2 - t], [r - t, W / 2], [r, W / 2 + t], [r, W + ueber], [0, W + ueber]]
                      : [[0, -ueber], [r, -ueber], [r, W + ueber], [0, W + ueber]]);
}
module zapfen() {         // Zapfen mit Steg zum rechten Arm
    zapfen_rot(0);
    translate([drehpunkt[0], drehpunkt[1] - steg_b / 2, 0]) cube([arm_x(arm_rechts, 0) + 1.5, steg_b, W]);
}
module vorlage_arme() { difference() { vorlage_ohne_spitzen(); gelenk_zone(); } }
module arme() {        // Arme, Feder und neues Gelenk
    difference() { linear_extrude(W) union() { vorlage_arme(); lager_2d(); } zapfen_rot(gelenk_spiel, 1); }
    zapfen();
}

// ---------------------------------------------------------------- Schienenbacke (-X), Klemmstellung
module schienen_profil() {
    translate([x_r - schienen_t, -y_s - schiene_b]) square([schienen_t, 2 * (y_s + schiene_b)]);
    difference() {
        for (s = [-1, 1])   // Schienen: decken die Platinenkante ab
            translate([x_r - 0.01, s > 0 ? y_s : -y_s - schiene_b]) square([schiene_l + 0.01, schiene_b]);
        // neben dem Modul (zwischen Backenfläche und Platinenoberseite) innen auf Modulbreite + Luft
        if (y_m > y_s) translate([x_r - 0.02, -y_m]) square([s_r - 0.3 + 0.02, 2 * y_m]);
    }
}
module schienen_anker() { translate([x_r - schienen_t, -y_s - schiene_b]) square([schienen_t, schiene_b]); }
module schienen_backe() {
    linear_extrude(W) schienen_profil();
    // Absatz: hinter dem Modul rückt die Backenfläche näher an die Platine
    if (absatz[1] < s_r) translate([x_r - 0.01, -y_s, absatz_z]) cube([s_r - absatz[1] + 0.01, 2 * y_s, W - absatz_z]);
    // Halbkugel auf der Backenfläche, greift ins Montageloch MH1
    translate([x_r2, mh[0], mh[1]]) intersection() {
        sphere(halbkugel_r, $fn = 64);
        translate([0, -halbkugel_r, -halbkugel_r]) cube(2 * halbkugel_r);
    }
}
module kugel_frei() {   // Freiraum für die Halbkugel in der Pogo-Backe
    x_zyl(x_r2, x_r2 + halbkugel_r + luft + 2 * vorspannung, mh[0], mh[1], halbkugel_r + luft + 0.1);
}

// ---------------------------------------------------------------- Pogo-Backe (+X), Klemmstellung
module pogo_profil() { translate([x_p, -pogo_u]) square([pogo_t, pogo_u + pogo_h]); }
module pogo_anker() { translate([x_p + 2.5, -pogo_u]) square([pogo_t - 2.5, 0.4]); }   // unter den Stiften, Abstand zur unteren Schiene
module tuermchen() {
    if (oben) for (s = stifte) intersection() {
        x_zyl(dicke / 2, x_p + 0.01, s[1], s[2], (s[3] ? 1.5 : 1.0) / 2);
        translate([0, -turm_band, 0]) cube([x_p + 1, 2 * turm_band, W]);
    }
}
module turm_frei() {    // Freiraum für Türmchen und Kolbenspitzen in der Schienenbacke (nur Oberseite)
    if (oben) for (s = stifte) x_zyl(x_r - luft - 2 * vorspannung, x_p,
                                     s[1], s[2], (s[3] ? 1.5 : 1.0) / 2 + luft + 0.1);
}
module bohrungen() {
    for (s = stifte) {
        x_kontakt = dicke / 2;      // Türmchenspitze bzw. Backenfläche liegt auf der Platine
        x_zyl(x_kontakt - 0.1, x_kontakt + L_k, s[1], s[2], (kolben_d + kolben_zugabe) / 2);
        x_zyl(x_kontakt + L_k, x_p + pogo_t + 30, s[1], s[2], (stift_d + loch_zugabe) / 2);
        x_zyl(x_p + pogo_t - 0.6, x_p + pogo_t + 0.1, s[1], s[2], stift_d / 2 + 0.3);   // Einführfase
    }
}
module bauteil_taschen() {   // jedes Bauteil auf der Stiftseite, das bis nah an die Pogo-Fläche reicht
    for (b = taschen)
        translate([dicke / 2 - 0.01, b[0] - taschen_spalt, b[2] - taschen_spalt])
            cube([b[4] + taschen_luft + 0.01, b[1] - b[0] + 2 * taschen_spalt, b[3] - b[2] + 2 * taschen_spalt]);
}
module pogo_backe() {
    difference() { linear_extrude(W) pogo_profil(); bauteil_taschen(); }
    tuermchen();
}

// ---------------------------------------------------------------- Teile
// Linker Teil (C-Lager, Schienenbacke) und rechter Teil (Zapfen, Pogo-Backe) in Klemmstellung; die Feder wird
// bei X = 0 getrennt (dort kreuzt nur ihr unterer Bogen) und im Druck um druck_abstand verlängert.
module halbebene(s) { translate([s < 0 ? -500 : 0, -500]) square([500, 1000]); }
module links() {
    difference() { linear_extrude(W) union() { intersection() { vorlage_arme(); halbebene(-1); } lager_2d(); } zapfen_rot(gelenk_spiel, 1); }
    verbinder_schiene();
    difference() { um_drehpunkt(-alpha) schienen_backe(); pogo_lage() turm_frei(); }
}
module rechts() {
    difference() {
        union() {
            linear_extrude(W) intersection() { vorlage_arme(); halbebene(1); }
            zapfen();
            verbinder_pogo();
            difference() { pogo_lage() pogo_backe(); um_drehpunkt(-alpha) kugel_frei(); }
        }
        pogo_lage() bohrungen();
    }
}
module feder_schnitt() { intersection() { vorlage_arme(); translate([-0.01, -500]) square([0.02, 1000]); } }
module feder_bruecke() { linear_extrude(W) hull() { feder_schnitt(); translate([druck_abstand, 0]) feder_schnitt(); } }
module druck() { links(); translate([druck_abstand, 0, 0]) rechts(); feder_bruecke(); }

module platine_k() {
    difference() {
        translate([-dicke / 2, -breite / 2, -4]) cube([dicke, breite, W + 8]);
        x_zyl(-dicke, dicke, mh[0], mh[1], mh[2] / 2);
    }
}

module zusammenbau() {
    color("SteelBlue") difference() { schienen_backe(); turm_frei(); }
    color("Orange") difference() { pogo_backe(); kugel_frei(); bohrungen(); }
    color("ForestGreen", 0.6) platine_k();
    color("Gold") for (s = stifte) {
        x_k = dicke / 2;
        x_zyl(x_k, x_k + L_k, s[1], s[2], kolben_d / 2);
        x_zyl(x_k + L_k, x_k + L_k + stift_l - kolben_raus, s[1], s[2], stift_d / 2);
    }
}

module verbinder_schiene() { linear_extrude(W) hull() { um_drehpunkt2(-alpha) schienen_anker(); armstueck(-1); } }
module verbinder_pogo() { linear_extrude(W) hull() { pogo_lage2() pogo_anker(); armstueck(1); } }
module kollision_backen() {   // linker und rechter Teil im Druck näher als `luft` (ohne Federbrücke)
    intersection() {
        links();
        for (v = [[1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]])
            translate((luft - 0.01) * [v[0], v[1], 0] + [druck_abstand, 0, 0]) rechts();
    }
}
module kollision_platine() {  // Backen in Klemmstellung in der Platine
    intersection() { translate([-0.02, 0, 0]) schienen_backe(); platine_k(); }
    intersection() { translate([0.02, 0, 0]) pogo_backe(); platine_k(); }
}
module kollision_stifte() {   // Stifte (mit Lötstelle Ø 1,2) gegen die Vorlage hinter der Pogo-Backe
    intersection() {
        linear_extrude(W) vorlage_arme();
        pogo_lage() for (s = stifte) x_zyl(x_p + pogo_t, x_p + pogo_t + 8, s[1], s[2], 0.6);
    }
}
module kollision_gelenk() {   // Zapfen gegen Lager bei ±12° Drehung (nur außerhalb des Spiels)
    for (a = [-12, 0, 12]) intersection() {
        difference() { linear_extrude(W) lager_2d(); zapfen_rot(gelenk_spiel - 0.05, 1); }
        um_drehpunkt(a) zapfen();
    }
}
module kollision() { kollision_backen(); kollision_platine(); kollision_stifte(); kollision_gelenk(); }   // leer = passt

module lochtest() {   // Klotz mit waagrechten Bohrungen wie in der Pogo-Backe, Ø 0,60 … 0,80
    difference() {
        cube([pogo_t, 12, 4]);
        for (i = [0 : 4]) {
            dd = 0.60 + 0.05 * i;
            translate([-0.1, 1.5 + 2.2 * i, 2]) rotate([0, 90, 0]) cylinder(d = dd, h = pogo_t + 0.2);
            translate([pogo_t - 0.6, 1.5 + 2.2 * i, 3.3]) cube([0.5, 0.3, 1]);
        }
    }
}

if (part == "druck") druck();
else if (part == "kollision") kollision();
else if (part == "kollision_backen") kollision_backen();
else if (part == "kollision_platine") kollision_platine();
else if (part == "kollision_stifte") kollision_stifte();
else if (part == "kollision_gelenk") kollision_gelenk();
else if (part == "gelenk") arme();
else if (part == "zusammenbau") zusammenbau();
else if (part == "lochtest") lochtest();
