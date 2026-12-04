// Flash-Klemme für die SumpSense-Platinen: ein Druckteil nach der Vorlage vorlage.png
//
// - Arme, Gelenk (Kugel im C-Lager) und Mäanderfeder sind die vektorisierte Vorlage
//   (klemme_vorlage.scad aus vektorisiere.py), nur maßstäblich skaliert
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
// Gedruckt wird flach (Z nach oben) so, wie die Vorlage gezeichnet ist (Feder entspannt, Kugel vor dem C).
// Nach dem Druck die Kugel ins C drücken (einrasten): Der rechte Arm rückt dabei um `schnapp_weg` (~7,4 mm) nach
// links, die Feder wird um so viel zusammengedrückt, das ist die Vorspannung. Die Backen sind deshalb für den
// eingerasteten Zustand gebaut: Die Pogo-Backe steht im Druck um `schnapp_weg` (abzüglich `gelenk_versatz`)
// weiter rechts und ist mit eingerasteter Kugel und Platine parallel zur Schienenbacke (`vorspannung` = 0).
// Kugel und C haben in halber Höhe eine umlaufende 45°-V-Nut bzw. einen Grat: Das Gelenk kann sich nur drehen,
// nicht in Z verschieben.
//
// part = "druck"        Druckteil (STL)
//        "kollision"    leer = passt (Backen im Druck näher als `luft`, Backen gegen Platine)
//        "zusammenbau"  Backen in Klemmstellung mit Platine und Stiften (Kontrolle)
//        "lochtest"     Probeklotz mit Stiftbohrungen in mehreren Durchmessern

include <klemme_daten.scad>
include <klemme_vorlage.scad>

platine = "sumpsense-16s-external";
part = "druck";
winkel = 0;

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
vorspannung_unten = 0;     // Backen zusätzlich vorgedreht (0: Vorspannung kommt vom Einrasten der Kugel)
vorspannung_oben = 0;
taschen_spalt = 0.1;    // Taschen: seitlich über das Courtyard hinaus
taschen_luft = 0.3;     // Taschen: über der Bauteilhöhe

/* [Gelenk] */
gelenk_spiel = 0.1;     // radiales Spiel Kugel - C nach dem Einrasten (Vorlage: 0,2)
nut_tiefe = 0.8;        // 45°-V-Nut in der Kugel / Grat im C, in halber Höhe (0 = aus)
lager_versatz = 2.0;    // C gegenüber der Vorlage so weit nach links (Platz für die engere, gedrehte Öffnung)
lippe_oben = 38;        // Enden der C-Öffnung in ° um die Lagermitte (Vorlage: +50 / -50). Enger als die Vorlage
lippe_unten = -58;      // (Kugel rastet fester), im Uhrzeigersinn gedreht (Klemme öffnet ~8° weiter)
// C-Lager der Vorlage (Mitte, Außenradius), aus der Vorlage gemessen
vorlage_lager = vorlage_gelenk - [49.14, 0.57];
vorlage_lager_ra = 57.79;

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
// Pogo-Backe in Y: Liegt sie auf der Platine (Unterseite zu den Stiften), muss sie zwischen die Schienen
// passen; unten etwas weniger, weil die Drehung die untere Schiene zur Backe kippt. Bei Türmchen
// (Oberseite) steht sie höher als die Schienen und darf breiter sein (Stiftbohrungen nahe am Rand).
modul = len(d) > 10 ? d[10] : [0, 0, 0, 0, 0];   // Funkmodul auf der Schienenseite (Z0, Z1, Y0, Y1, Höhe)
absatz_z = modul[4] > 0 ? max(absatz[0], modul[1]) : absatz[0];   // Absatz erst hinter dem Modul
y_m = modul[4] > 0 ? max(y_s, -modul[2], modul[3]) : y_s;          // Schienen innen neben dem Modul (+ Luft)
pogo_h = oben ? 6.95 : 6.5;
pogo_u = oben ? 6.95 : 6.4;
schiene_l = oben ? s_r + 0.5 : s_r + dicke;   // Schienen: unten 0,5 mm der Platinenkante bzw. bis zur Pogo-Fläche

massstab = hebel / (vorlage_backe[1] - vorlage_gelenk[1]);   // mm je Bildpunkt
drehpunkt = (vorlage_gelenk - vorlage_backe) * massstab;     // Platinenmitte = Ursprung
y_schnitt = (vorlage_schnitt - vorlage_backe[1]) * massstab - schnitt_zugabe;
alpha = atan(vorspannung / 2 / hebel);    // Drehung je Arm aus der Klemm- in die Druckstellung
gk_r = vorlage_kugel_r * massstab;   // Gelenkkugel
lager_alt = (vorlage_lager - vorlage_backe) * massstab;
lager_ra = vorlage_lager_ra * massstab;
lager_mitte = lager_alt - [lager_versatz, 0];
lager_r = gk_r + gelenk_spiel;
schnapp_weg = drehpunkt - lager_mitte;    // Kugel rückt beim Einrasten um so viel ins C (~9,4 mm nach -X)
// Unter Last ziehen Platine und Feder die Kugel in die Öffnung gegen beide Lippen: so weit steht der rechte Arm
// dann wieder von der Lagermitte weg (entlang der Öffnungsachse)
maul_h = (lippe_oben - lippe_unten) / 2;
maul_a = (lippe_oben + lippe_unten) / 2;
gelenk_versatz = lager_r * cos(maul_h) - sqrt(pow(gk_r, 2) - pow(lager_r * sin(maul_h), 2));
versatz_druck = [schnapp_weg[0] - gelenk_versatz * cos(maul_a), schnapp_weg[1] - gelenk_versatz * sin(maul_a), 0];

module um_drehpunkt(a) {
    translate([drehpunkt[0], drehpunkt[1], 0]) rotate([0, 0, a]) translate([-drehpunkt[0], -drehpunkt[1], 0]) children();
}
module um_drehpunkt2(a) {
    translate(drehpunkt) rotate(a) translate(-drehpunkt) children();
}
module pogo_lage() { translate(versatz_druck) um_drehpunkt(alpha) children(); }
module pogo_lage2() { translate([versatz_druck[0], versatz_druck[1]]) um_drehpunkt2(alpha) children(); }

// ---------------------------------------------------------------- Gelenk: C neu, Kugel rund, Nut und Grat
module sektor(a0, a1, r = 40) { polygon(concat([[0, 0]], [for (a = [a0 : (a1 - a0) / 32 : a1]) r * [cos(a), sin(a)]])); }
module lager_2d() {     // C-Lager: Ring um lager_mitte ohne die Öffnung, Lippen gerundet
    translate(lager_mitte) offset(r = 0.4) offset(delta = -0.4) difference() {
        circle(lager_ra, $fn = 128);
        circle(lager_r, $fn = 128);
        sektor(lippe_unten, lippe_oben);
    }
}
module kugel_rand() {   // Ausbeulungen der vektorisierten Kugel über gk_r (außer am Steg)
    translate(drehpunkt) difference() { circle(gk_r + 0.6, $fn = 128); circle(gk_r, $fn = 128); sektor(-35, 35); }
}
module vorlage_gelenk_neu() {   // Vorlage mit neuem C (alter Ring weg, Kugel rund)
    difference() {
        vorlage_ohne_spitzen();
        difference() { translate(lager_alt) circle(lager_ra + 0.06, $fn = 128); translate(drehpunkt) circle(gk_r + 0.25, $fn = 128); }
        kugel_rand();
    }
    lager_2d();
}
module v_ring(r_aussen, r_innen) {   // Dreieck in halber Höhe, 45°-Flanken, um die Z-Achse
    t = r_aussen - r_innen;
    rotate_extrude($fn = 128) polygon([[r_aussen, W / 2 - t], [r_innen, W / 2], [r_aussen, W / 2 + t]]);
}
module kugel_nut() { if (nut_tiefe > 0) translate([drehpunkt[0], drehpunkt[1], 0]) v_ring(gk_r + 0.01, gk_r - nut_tiefe); }
module lager_grat() {
    if (nut_tiefe > 0) intersection() {
        translate([lager_mitte[0], lager_mitte[1], 0]) v_ring(lager_r + 0.3, lager_r - nut_tiefe);
        // nur im C, nicht in der Öffnung
        linear_extrude(W) translate(lager_mitte) difference() {
            circle(lager_r + 0.3, $fn = 128);
            sektor(lippe_unten - 8, lippe_oben + 8);   // Grat endet 8° vor den Lippen (Platz für den Steg)
        }
    }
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

// ---------------------------------------------------------------- Schienenbacke (-X), Klemmstellung
module schienen_profil() {
    translate([x_r - schienen_t, -y_s - schiene_b]) square([schienen_t, 2 * (y_s + schiene_b)]);
    difference() {
        for (s = [-1, 1])   // Schienen: decken die Platinenkante ab
            translate([x_r - 0.01, s > 0 ? y_s : -y_s - schiene_b]) square([schiene_l + 0.01, schiene_b]);
        // neben dem Funkmodul (zwischen Backenfläche und Platinenoberseite) innen auf Modulbreite + Luft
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
module druck() {
    difference() {
        union() {
            linear_extrude(W) vorlage_gelenk_neu();
            lager_grat();
            verbinder_schiene();
            verbinder_pogo();
            difference() { um_drehpunkt(-alpha) schienen_backe(); turm_frei(); }   // Klemmstellung
            pogo_lage() difference() { pogo_backe(); kugel_frei(); }
        }
        pogo_lage() bohrungen();
        kugel_nut();
    }
}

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
module kollision_backen() {   // Backen samt Verbindern im Druck näher als `luft`
    intersection() {
        union() {
            difference() { um_drehpunkt(-alpha) schienen_backe(); turm_frei(); }
            verbinder_schiene();
        }
        for (v = [[1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]])
            translate((luft - 0.01) * [v[0], v[1], 0]) union() {
                pogo_lage() difference() { pogo_backe(); kugel_frei(); }
                verbinder_pogo();
            }
    }
}
module kollision_platine() {  // Backen in Klemmstellung in der Platine
    intersection() { translate([-0.02, 0, 0]) schienen_backe(); platine_k(); }
    intersection() { translate([0.02, 0, 0]) pogo_backe(); platine_k(); }
}
module kollision_stifte() {   // Stifte (mit Lötstelle Ø 1,2) gegen die Vorlage hinter der Pogo-Backe
    intersection() {
        linear_extrude(W) vorlage_gelenk_neu();
        pogo_lage() for (s = stifte) x_zyl(x_p + pogo_t, x_p + pogo_t + 8, s[1], s[2], 0.6);
    }
}
module kollision_gelenk() { kg1(); kg2(); }
module kg1() {   // Druck: C samt Grat näher als `luft` an der Kugel
    intersection() {
        union() { linear_extrude(W) lager_2d(); lager_grat(); }
        translate([drehpunkt[0], drehpunkt[1], 0]) cylinder(r = gk_r + luft, h = W, $fn = 128);
    }
}
module kg2(aa = [-20, 0, 10]) {   // eingerastet: öffnen (-) bis 20°, schließen (+) bis 10°
    for (a = aa) intersection() {
        union() { linear_extrude(W) lager_2d(); lager_grat(); }
        translate([lager_mitte[0], lager_mitte[1], 0]) rotate([0, 0, a]) translate([-drehpunkt[0], -drehpunkt[1], 0])
            difference() {
                linear_extrude(W) intersection() { difference() { vorlage_gelenk_neu(); lager_2d(); } translate(drehpunkt) circle(9.5); }
                kugel_nut();
            }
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
else if (part == "kg1") kg1();
else if (part == "kg2") kg2([winkel]);
else if (part == "zusammenbau") zusammenbau();
else if (part == "lochtest") lochtest();
