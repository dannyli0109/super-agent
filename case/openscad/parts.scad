// CardCam Zero - all printable parts (modules) + assembly preview.
// Export a part with:  openscad -D 'which="front"' -o out.stl cardcam_case.scad

include <lib.scad>

// ===========================================================================
// 1. FRONT BODY - front plate, base, corner posts, grips
// ===========================================================================
module front_body() {
    difference() {
        union() {
            plate_xz(2 * BODY_X, BODY_Z1 - BODY_Z0, 4,
                     PLATE_Y0, PLATE_Y1, (BODY_Z0 + BODY_Z1) / 2);

            translate([0, (BASE_Y0 + BASE_Y1) / 2, (BASE_Z0 + BASE_Z1) / 2])
                rbox([2 * BASE_X, BASE_Y1 - BASE_Y0, BASE_Z1 - BASE_Z0], 3);

            // corner posts for the rear bezel
            for (sx = [-1, 1]) {
                translate([sx * POST_X, POST_Y1 / 2, 2.25])
                    cube([POST_S, POST_Y1, 4.5], center = true);
                translate([sx * POST_X, 9.5, 51.5])
                    cube([POST_S, 19.0, 4.0], center = true);
                translate([sx * POST_X, 21.25, 51.5])
                    cube([POST_S, 4.5, 4.0], center = true);
            }

            grip_right();
            grip_left();

        }

        // clearance pocket for the device's bottom ports
        translate([0, 11.5, -0.75])
            rbox([80.0, 21.0, 1.5], 2.0);

        // lens bore and housing centring recess
        translate([LENS_X, 0, LENS_Z]) {
            cyl_y(LENS_BORE / 2, PLATE_Y0 - 0.6, PLATE_Y1 + 0.6);
            cyl_y(12.0, PLATE_Y0, PLATE_Y0 + 1.2);
        }

        // 1/4-20 tripod insert
        translate([0, TRIPOD_Z, -5.0])
            cylinder(h = 8.0, d = TRIPOD_D, center = true);
        translate([0, TRIPOD_Z, -8.8])
            cylinder(h = 0.5, d = 8.2, center = true);

        for (sx = [-1, 1]) {
            // rear bezel screws
            for (pz = [POST_Z, POST_Z2])
                translate([sx * POST_X, 17.0, pz])
                    cyl_y(M25_PILOT / 2, 17.0, POST_Y1 + 0.6);
        }

        // finger grooves, right grip
        for (z = [20, 30, 40])
            translate([52.0, -13.0, z])
                rotate([0, 90, 0])
                    cylinder(h = 18.0, r = 2.0, center = true);

        // front panel line
        translate([0, PLATE_Y0 + 0.6, 30.0])
            cube([2 * BODY_X + 1, 1.2, 0.6], center = true);
    }

    // embossed logo on the front
    translate([0, PLATE_Y0 - 0.01, 21.0]) rotate([90, 0, 0])
        linear_extrude(height = 0.55)
            text("CARDCAM ZERO", size = 5.2, halign = "center",
                 valign = "center");
}

module grip_right() {
    hull() {
        translate([51.0, -6.5, 29.0]) rbox([10.0, 13.0, 46.0], 4.0);
        translate([47.0, -1.5, 29.0]) rbox([6.0, 3.0, 40.0], 3.0);
    }
}

module grip_left() {
    hull() {
        translate([-50.0, -5.0, 29.0]) rbox([8.0, 10.0, 38.0], 3.5);
        translate([-47.0, -1.5, 29.0]) rbox([6.0, 3.0, 34.0], 3.0);
    }
}

// ===========================================================================
// 2. LENS HOUSING - separate part, glued/centred on the front plate
// ===========================================================================
module lens_housing() {
    difference() {
        union() {
            translate([LENS_X, 0, LENS_Z]) {
                cyl_y(LENS_HOUSING_D / 2,
                      PLATE_Y0 - LENS_HOUSING_LEN, PLATE_Y0);
                // centring spigot into the front plate
                cyl_y(12.0, PLATE_Y0, PLATE_Y0 + 1.0);
            }
        }
        translate([LENS_X, 0, LENS_Z]) {
            cyl_y(LENS_BORE / 2, PLATE_Y0 - LENS_HOUSING_LEN - 0.5,
                  PLATE_Y0 + 0.5);
            cyl_y(LENS_RING_D / 2 + 0.15,
                  PLATE_Y0 - LENS_HOUSING_LEN - 0.5,
                  PLATE_Y0 - LENS_HOUSING_LEN + LENS_RING_H);
        }
    }
    // raised decorative bands on the barrel
    for (d = [2.0, 4.5])
        translate([LENS_X, 0, LENS_Z])
            difference() {
                cyl_y(LENS_HOUSING_D / 2 + 0.25,
                      PLATE_Y0 - d - 0.35, PLATE_Y0 - d + 0.35);
                cyl_y(LENS_HOUSING_D / 2 - 0.75,
                      PLATE_Y0 - d - 0.36, PLATE_Y0 - d + 0.36);
            }
}

// ===========================================================================
// 3. LENS RING - press-fit into the housing
// ===========================================================================
module lens_ring() {
    difference() {
        translate([LENS_X, 0, LENS_Z])
            cyl_y(LENS_RING_D / 2,
                  PLATE_Y0 - LENS_HOUSING_LEN,
                  PLATE_Y0 - LENS_HOUSING_LEN + LENS_RING_H);
        translate([LENS_X, 0, LENS_Z])
            cyl_y(LENS_BORE / 2,
                  PLATE_Y0 - LENS_HOUSING_LEN - 0.5,
                  PLATE_Y0 - LENS_HOUSING_LEN + LENS_RING_H + 0.5);
        // outer front bevel
        translate([LENS_X, 0, LENS_Z])
            difference() {
                cyl_y(LENS_RING_D / 2 + 0.6,
                      PLATE_Y0 - LENS_HOUSING_LEN - 0.1,
                      PLATE_Y0 - LENS_HOUSING_LEN + 0.6);
                cyl_y(LENS_RING_D / 2 - 0.2,
                      PLATE_Y0 - LENS_HOUSING_LEN - 0.2,
                      PLATE_Y0 - LENS_HOUSING_LEN + 0.7);
            }
    }
}

// ===========================================================================
// 4. REAR BEZEL - clamps the device, screen/keyboard openings, key-panel mount
// ===========================================================================
module rear_bezel() {
    difference() {
        union() {
            plate_xz(2 * REAR_X, BODY_Z1 - BODY_Z0, 4,
                     REAR_Y0, REAR_Y1, (BODY_Z0 + BODY_Z1) / 2);

            // raised screen surround
            translate([-0.5, 0, 0]) difference() {
                plate_xz(48.0, 26.0, 2.0, REAR_Y1, SCREEN_FRAME_Y, 40.0);
                translate([0.4, (REAR_Y1 + SCREEN_FRAME_Y) / 2, 39.75])
                    cube([43.8, 4.0, 23.5], center = true);
            }

        }

        // keyboard opening
        translate([0, (REAR_Y0 + REAR_Y1) / 2, 14.25])
            cube([81.0, 4.0, 25.5], center = true);

        // screen opening
        translate([-0.1, (REAR_Y0 + REAR_Y1) / 2, 39.75])
            cube([43.8, 4.0, 23.5], center = true);

        // power switch opening
        translate([(23.8 + 35.0) / 2, (REAR_Y0 + REAR_Y1) / 2, 47.5])
            cube([35.0 - 23.8, 4.0, 11.0], center = true);

        // pilot holes for the mechanical key panel (M2 self-tapping)
        for (p = KEY_SCREWS)
            translate([p[0], (REAR_Y0 + REAR_Y1) / 2, p[1]])
                cyl_y(0.9, REAR_Y0 - 0.2, REAR_Y1 + 0.2);

        // corner screws
        for (sx = [-1, 1], pz = [POST_Z, POST_Z2])
            translate([sx * POST_X, (REAR_Y0 + REAR_Y1) / 2, pz])
                screw_y(2.8, M25_HEAD, REAR_Y0 - 0.5, REAR_Y1 + 0.5, 1.6);

        // rear-face lightening recess
        translate([0, REAR_Y1 - 0.5, 40.0])
            cube([2 * REAR_X - 18, 1.0, 18.0], center = true);
    }
}

// ===========================================================================
// 5. MECHANICAL KEY PANEL - printed plungers press the built-in keys
// ===========================================================================
// The 9 caps sit over the keyboard keys listed in KEY_CAP_POS.  Each cap has
// a head above the 2 mm panel, a flange under it (captive), and a stem down to
// the keycap; trim the stem at assembly so it just touches the key at rest.
module key_cap(icon = "") {
    union() {
        cyl_y(1.5, KEY_PANEL_Y0 - 2.4, KEY_PANEL_Y0 - 0.6);   // stem (trim)
        cyl_y(KEY_CAP_FLANGE / 2, KEY_PANEL_Y0 - 0.6, KEY_PANEL_Y0); // flange
        cyl_y(2.9, KEY_PANEL_Y0, KEY_PANEL_Y1);               // neck
        cyl_y(KEY_CAP_HEAD / 2, KEY_PANEL_Y1, KEY_PANEL_Y1 + 3.0); // head
        if (icon != "")
            translate([0, KEY_PANEL_Y1 + 3.0, 0]) rotate([-90, 0, 0])
                linear_extrude(height = 0.4) icon_2d(icon, KEY_CAP_HEAD);
    }
}

module shutter_cap() {
    difference() {
        cyl_y(KEY_SHUTTER_HEAD / 2, KEY_PANEL_Y1, KEY_PANEL_Y1 + 6.0);
        cyl_y(3.05, KEY_PANEL_Y1 + 0.2, KEY_PANEL_Y1 + 4.0);   // snaps on plunger
        translate([0, KEY_PANEL_Y1 + 6.0, 0]) rotate([-90, 0, 0])
            linear_extrude(height = 0.6)
                difference() { circle(d = 8.0); circle(d = 5.0); }  // ring recess
    }
}

module key_panel() {
    difference() {
        translate([(KEY_PANEL_X0 + KEY_PANEL_X1) / 2,
                   (KEY_PANEL_Y0 + KEY_PANEL_Y1) / 2,
                   (KEY_PANEL_Z0 + KEY_PANEL_Z1) / 2])
            rbox([KEY_PANEL_X1 - KEY_PANEL_X0, KEY_PANEL_Y1 - KEY_PANEL_Y0,
                  KEY_PANEL_Z1 - KEY_PANEL_Z0], 0.8);
        for (p = KEY_CAP_POS)
            translate([p[0], (KEY_PANEL_Y0 + KEY_PANEL_Y1) / 2, p[1]])
                cyl_y(KEY_CAP_HOLE / 2, KEY_PANEL_Y0 - 0.5, KEY_PANEL_Y1 + 0.5);
        translate([KEY_SHUTTER_POS[0], (KEY_PANEL_Y0 + KEY_PANEL_Y1) / 2,
                   KEY_SHUTTER_POS[1]])
            cyl_y(KEY_CAP_HOLE / 2, KEY_PANEL_Y0 - 0.5, KEY_PANEL_Y1 + 0.5);
        for (p = KEY_SCREWS) {
            translate([p[0], (KEY_PANEL_Y0 + KEY_PANEL_Y1) / 2, p[1]])
                cyl_y(1.1, KEY_PANEL_Y0 - 0.5, KEY_PANEL_Y1 + 0.5);
            translate([p[0], KEY_PANEL_Y1, p[1]]) rotate([90, 0, 0])
                cylinder(h = 1.2, d1 = 2.2, d2 = 4.4);          // countersink
        }
    }
}

module key_caps_assembly() {
    for (p = KEY_CAP_POS)
        translate([p[0], 0, p[1]]) color([0.22, 0.22, 0.23])
            key_cap(p[2]);
    translate([KEY_SHUTTER_POS[0], 0, KEY_SHUTTER_POS[1]]) {
        color([0.22, 0.22, 0.23]) key_cap();
        color([0.72, 0.10, 0.09]) shutter_cap();
    }
}

// ===========================================================================
// 6. SCREEN HOOD
// ===========================================================================
module screen_hood() {
    difference() {
        plate_xz(52.0, 27.6, 2.0, 26.1, 44.0, 40.6);
        // inner cavity, open at the bottom and right for keyboard/switch
        translate([-0.35, 35.0, 40.0])
            cube([48.7, 22.0, 26.4], center = true);
        translate([0.35, 35.0, 26.9])
            cube([60.0, 22.0, 3.0], center = true);
        translate([27.0, 35.0, 40.6])
            cube([12.0, 22.0, 36.0], center = true);
    }
}


module icon_2d(icon, head_d) {
    s = head_d * 0.30;
    if (icon == "up") polygon([[-s, -s], [s, -s], [0, s]]);
    if (icon == "down") polygon([[-s, s], [s, s], [0, -s]]);
    if (icon == "left") polygon([[s, -s], [s, s], [-s, 0]]);
    if (icon == "right") polygon([[-s, -s], [-s, s], [s, 0]]);
    if (icon == "play") polygon([[-s * 0.8, -s], [-s * 0.8, s], [s, 0]]);
    if (icon == "delete")
        union() {
            translate([-s, -s * 0.2]) square([2 * s, s * 1.8]);
            translate([-s * 0.8, s * 0.6]) square([1.6 * s, s * 0.4]);
            translate([-s * 1.1, s * 1.0]) square([2.2 * s, s * 0.35]);
        }
    if (icon == "plus")
        union() {
            square([1.6 * s, 0.45 * s], center = true);
            square([0.45 * s, 1.6 * s], center = true);
        }
    if (icon == "minus") square([1.6 * s, 0.45 * s], center = true);
    if (icon == "ring") difference() {
        circle(r = s * 0.95);
        circle(r = s * 0.55);
    }
}


// ===========================================================================
// 7. FIT GAUGE - print first, checks thickness and corner radius
// ===========================================================================
module fit_gauge() {
    difference() {
        translate([0, 0, 2.0])
            rbox([52.0, 26.0, 4.0], 2.0);
        // 23.7 mm device-thickness slot, open at the front
        translate([-7.0, -8.0, 2.0])
            cube([23.7, 18.0, 6.0], center = true);
        // 4.2 mm corner-radius check
        translate([16.0, -9.0, 2.0])
            cylinder(h = 6.0, r = 4.2);
        // M3 clearance reference
        translate([20.0, 6.0, 2.0])
            cylinder(h = 6.0, d = 3.4);
    }
}


// ===========================================================================
// PRINT ORIENTATION WRAPPERS
// ===========================================================================
// Every print STL has its lowest point at z = 0.
module print_front_body()   { translate([0, 0, 9])  front_body(); }
module print_rear_bezel()   { translate([0, 0, -23.1]) rotate([90, 0, 0]) rear_bezel(); }
module print_key_panel()    { translate([0, 0, -KEY_PANEL_Y0]) rotate([90, 0, 0]) key_panel(); }
module print_key_caps() {
    icons = ["up", "left", "down", "right", "minus", "play", "plus", "delete"];
    for (i = [0 : len(icons) - 1])
        translate([-36 + i * 9, 0, -23.7]) rotate([90, 0, 0])
            key_cap(icons[i]);
    translate([36, 0, -23.7]) rotate([90, 0, 0]) key_cap();   // shutter plunger
}
module print_shutter_cap()  { translate([0, 0, -KEY_PANEL_Y1]) rotate([90, 0, 0]) shutter_cap(); }
module print_lens_housing() { translate([0, 0, 11])   rotate([90, 0, 0]) lens_housing(); }
module print_lens_ring()    { translate([0, 0, 11])   rotate([90, 0, 0]) lens_ring(); }
module print_hood()         { translate([0, 0, -26.1]) rotate([90, 0, 0]) screen_hood(); }
module print_fit_gauge()    { fit_gauge(); }

// ===========================================================================
// ASSEMBLY
// ===========================================================================
module assembly() {
    color([0.10, 0.10, 0.11]) front_body();
    color([0.07, 0.07, 0.08]) lens_housing();
    color([0.78, 0.79, 0.81]) lens_ring();
    color([0.10, 0.10, 0.11]) rear_bezel();
    color([0.16, 0.16, 0.17]) key_panel();
    key_caps_assembly();
    color([0.08, 0.08, 0.09]) screen_hood();
    device_proxy();
}

module assembly_no_hood() {
    color([0.10, 0.10, 0.11]) front_body();
    color([0.07, 0.07, 0.08]) lens_housing();
    color([0.78, 0.79, 0.81]) lens_ring();
    color([0.10, 0.10, 0.11]) rear_bezel();
    color([0.16, 0.16, 0.17]) key_panel();
    key_caps_assembly();
    device_proxy();
}

module controls_preview() {
    color([0.10, 0.10, 0.11]) rear_bezel();
    color([0.16, 0.16, 0.17]) key_panel();
    key_caps_assembly();
    device_proxy();
}

module exploded() {
    color([0.10, 0.10, 0.11]) front_body();
    color([0.07, 0.07, 0.08]) translate([0, -50, 0]) lens_housing();
    color([0.78, 0.79, 0.81]) translate([0, -78, 0]) lens_ring();
    color([0.10, 0.10, 0.11]) translate([0, 55, 0]) rear_bezel();
    color([0.16, 0.16, 0.17]) translate([0, 80, 0]) key_panel();
    translate([0, 80, 0]) key_caps_assembly();
    color([0.08, 0.08, 0.09]) translate([0, 88, 12]) screen_hood();
    device_proxy();
}
