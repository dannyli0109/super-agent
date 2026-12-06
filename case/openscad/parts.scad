// CardCam Zero - all printable parts (modules) + assembly preview.
// Export a part with:  openscad -D 'which="front"' -o out.stl cardcam_case.scad

include <lib.scad>

// ===========================================================================
// 1. FRONT BODY - front plate, base, corner posts, grips, deck bosses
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

            // control-deck bosses (M3 self-tapping)
            for (sx = [-1, 1])
                translate([sx * DECK_BOSS_X, DECK_BOSS_Y, 53.0])
                    cube([8.0, 5.5, 6.0], center = true);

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
            // deck screws
            translate([sx * DECK_BOSS_X, DECK_SCREW_Y, 49.8])
                cylinder(h = 6.8, r = M3_PILOT / 2);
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
// 4. REAR BEZEL - clamps the device, exposes screen, keyboard, power switch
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

            // ribs for the control-deck hooks (outside the screen hood)
            for (sx = [-1, 1])
                translate([sx * 38.0, REAR_Y1 + 0.3, 55.0])
                    cube([16.0, 0.7, 2.0], center = true);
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
// 5. CONTROL DECK - camera function panel
// ===========================================================================
module control_deck() {
    difference() {
        union() {
            difference() {
                translate([0, (DECK_Y0 + DECK_Y1) / 2,
                           (DECK_Z0 + DECK_Z1) / 2])
                    rbox([2 * DECK_X, DECK_Y1 - DECK_Y0,
                          DECK_Z1 - DECK_Z0], 3);
                translate([0, (DECK_Y0 + DECK_Y1) / 2,
                           (DECK_Z0 + DECK_Z1) / 2 - 0.5])
                    rbox([2 * DECK_X - 2 * DECK_WALL,
                          DECK_Y1 - DECK_Y0 - 2 * DECK_WALL,
                          DECK_Z1 - DECK_Z0 - DECK_TOP - 1.0], 2);
            }

            // strap lugs
            for (sx = [-1, 1])
                translate([sx * (DECK_X + 3.0), 13.0, 60.5])
                    cube([6.0, 9.0, 7.0], center = true);

            // rear hook ears (outside the screen hood's footprint)
            for (sx = [-1, 1]) {
                translate([sx * 38.0, 28.15, 54.85])
                    cube([16.0, 2.7, 6.3], center = true);
                translate([sx * 38.0, 27.9, 53.3])
                    cube([16.0, 3.2, 0.8], center = true);
            }
        }

        // ---- open the bottom ----
        translate([0, (DECK_Y0 + DECK_Y1) / 2, 57.0])
            rbox([2 * DECK_X - 2 * DECK_WALL + 4,
                  DECK_Y1 - DECK_Y0 - 2 * DECK_WALL + 4, 4.0], 2);

        // ---- front notch for the lens housing ----
        translate([0, -3.75, 60.0])
            cube([2 * NECK_X, 9.0, 12.0], center = true);

        // ---- button holes ----
        for (p = [BTN_UP, BTN_DOWN, BTN_LEFT, BTN_RIGHT,
                  BTN_PREVIEW, BTN_DELETE, BTN_SHUTTER,
                  BTN_ZOOM_IN, BTN_ZOOM_OUT])
            translate([p[0], p[1], DECK_Z1 - 2.0])
                cylinder(h = 4.0, d = BUTTON_D);

        // ---- deck mounting screws (through top plate to front-body boss) ----
        for (sx = [-1, 1])
            translate([sx * DECK_BOSS_X, DECK_SCREW_Y, 55.5])
                cylinder(h = 13.0, d = 3.4);

        // ---- strap holes ----
        for (sx = [-1, 1])
            translate([sx * (DECK_X + 3.0), 13.0, 60.5])
                cyl_y(2.0, 8.4, 17.6);
    }
}

// ===========================================================================
// 6. DECK BOTTOM COVER (snap-in, carries the cable hole and foam pad)
// ===========================================================================
module deck_bottom() {
    difference() {
        union() {
            translate([0, 11.0, 57.0])
                rbox([92.0, 31.0, 2.0], 0.8);
            translate([0, 11.0, 58.2])
                rbox([91.1, 30.1, 1.6], 0.6);
        }
        translate([0, 10.0, 57.0])
            cube([26.0, 12.0, 4.0], center = true);
    }
}

// ===========================================================================
// 7. SCREEN HOOD - friction-fit U-shaped sun shade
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

// ===========================================================================
// 8. BUTTON CAPS
// ===========================================================================
module cap_round(head_d, head_h = 2.2, neck_h = 3.2) {
    difference() {
        union() {
            translate([0, 0, neck_h])
                cylinder(h = head_h, d = head_d);
            cylinder(h = neck_h + 0.1, d = 6.0);
        }
        translate([0, 0, -0.01])
            cylinder(h = 2.6, d = 3.7);
        translate([0, 0, neck_h - 0.4])
            cylinder(h = 0.8, d = 6.6);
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

module cap_with_icon(head_d, icon) {
    union() {
        cap_round(head_d);
        translate([0, 0, 5.4])
            linear_extrude(height = 0.4) icon_2d(icon, head_d);
    }
}

module button_caps() {
    positions = [
        [BTN_UP,      "up"],
        [BTN_DOWN,    "down"],
        [BTN_LEFT,    "left"],
        [BTN_RIGHT,   "right"],
        [BTN_PREVIEW, "play"],
        [BTN_DELETE,  "delete"],
        [BTN_SHUTTER, "ring"],
        [BTN_ZOOM_IN, "plus"],
        [BTN_ZOOM_OUT,"minus"],
    ];
    for (i = [0 : len(positions) - 1])
        translate([positions[i][0][0], positions[i][0][1], 0])
            if (positions[i][1] == "ring")
                cap_with_icon(SHUTTER_HEAD, "ring");
            else
                cap_with_icon(CAP_HEAD, positions[i][1]);
}

// ===========================================================================
// 9. FIT GAUGE - print first, checks thickness and corner radius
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
// 8b. SHUTTER BEZEL (separate, printed flat, glued around the shutter)
// ===========================================================================
module shutter_bezel() {
    difference() {
        cylinder(h = 1.2, d = SHUTTER_HEAD + 4.0);
        translate([0, 0, -0.1]) cylinder(h = 1.4, d = SHUTTER_HEAD + 0.6);
        translate([0, 0, 0.8]) cylinder(h = 0.6, d = SHUTTER_HEAD + 5.2);
    }
}

// ===========================================================================
// PRINT ORIENTATION WRAPPERS
// ===========================================================================
// front_body and deck_bottom print in design orientation (base / flat face on
// the bed).  The others are rotated so their flattest face is on the bed.
// Every print STL has its lowest point at z = 0.
module print_front_body()   { translate([0, 0, 9])  front_body(); }
module print_rear_bezel()   { translate([0, 0, -23.1]) rotate([90, 0, 0]) rear_bezel(); }
module print_deck()         { translate([0, 0, 68])   rotate([180, 0, 0]) control_deck(); }
module print_deck_bottom()  { translate([0, 0, -56])  deck_bottom(); }
module print_lens_housing() { translate([0, 0, 11])   rotate([90, 0, 0]) lens_housing(); }
module print_lens_ring()    { translate([0, 0, 11])   rotate([90, 0, 0]) lens_ring(); }
module print_hood()         { translate([0, 0, -26.1]) rotate([90, 0, 0]) screen_hood(); }
module print_buttons()      { button_caps(); }
module print_shutter_bezel(){ shutter_bezel(); }
module print_fit_gauge()    { fit_gauge(); }

// ===========================================================================
// ASSEMBLY
// ===========================================================================
module button_caps_assembly() {
    p = [
        [BTN_UP, "up", false], [BTN_DOWN, "down", false],
        [BTN_LEFT, "left", false], [BTN_RIGHT, "right", false],
        [BTN_PREVIEW, "play", false], [BTN_DELETE, "delete", false],
        [BTN_SHUTTER, "ring", true],
        [BTN_ZOOM_IN, "plus", false], [BTN_ZOOM_OUT, "minus", false],
    ];
    for (i = [0 : len(p) - 1])
        translate([p[i][0][0], p[i][0][1], 64.8])
            color(p[i][2] ? [0.72, 0.10, 0.09] : [0.22, 0.22, 0.23])
                if (p[i][2]) cap_with_icon(SHUTTER_HEAD, "ring");
                else cap_with_icon(CAP_HEAD, p[i][1]);
}

module assembly() {
    color([0.10, 0.10, 0.11]) front_body();
    color([0.07, 0.07, 0.08]) lens_housing();
    color([0.78, 0.79, 0.81]) lens_ring();
    color([0.10, 0.10, 0.11]) rear_bezel();
    color([0.70, 0.71, 0.73]) control_deck();
    color([0.16, 0.16, 0.17]) deck_bottom();
    color([0.08, 0.08, 0.09]) screen_hood();
    button_caps_assembly();
    device_proxy();
}

module assembly_no_hood() {
    color([0.10, 0.10, 0.11]) front_body();
    color([0.07, 0.07, 0.08]) lens_housing();
    color([0.78, 0.79, 0.81]) lens_ring();
    color([0.10, 0.10, 0.11]) rear_bezel();
    color([0.70, 0.71, 0.73]) control_deck();
    color([0.16, 0.16, 0.17]) deck_bottom();
    button_caps_assembly();
    device_proxy();
}

module controls_preview() {
    color([0.70, 0.71, 0.73]) control_deck();
    color([0.16, 0.16, 0.17]) deck_bottom();
    color([0.07, 0.07, 0.08]) lens_housing();
    color([0.78, 0.79, 0.81]) lens_ring();
    button_caps_assembly();
}

module exploded() {
    color([0.10, 0.10, 0.11]) front_body();
    color([0.07, 0.07, 0.08]) translate([0, -50, 0]) lens_housing();
    color([0.78, 0.79, 0.81]) translate([0, -78, 0]) lens_ring();
    color([0.10, 0.10, 0.11]) translate([0, 55, 0]) rear_bezel();
    color([0.08, 0.08, 0.09]) translate([0, 88, 12]) screen_hood();
    color([0.70, 0.71, 0.73]) translate([0, 0, 55]) control_deck();
    color([0.16, 0.16, 0.17]) translate([0, 0, 40]) deck_bottom();
    translate([0, 0, 85]) button_caps_assembly();
}
