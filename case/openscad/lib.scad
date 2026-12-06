// ============================================================================
// CardCam Zero - parametric camera case for the M5Stack Cardputer Zero
// ----------------------------------------------------------------------------
// Coordinate system (design / assembly):
//   X : camera width      (-46 .. +46 for the body, grips to +-56)
//   Y : camera depth      ( -8 front lip .. +28 rear, 0 = device back)
//   Z : camera height     ( -8 base bottom .. +68 deck top, 0 = device bottom)
//
// The Cardputer Zero sits with:
//   - its back face      on Y = 0   (camera front, lens looks towards -Y)
//   - its bottom edge    on Z = 0   (inside the base)
//   - its front face     on Y = 23.1 (screen + keyboard, towards the user)
//   - its top edge       on Z = 54  (EXT header, hidden under the control deck)
//
// Device dimensions and camera position were measured from the official
// M5Stack CardputerZero model-size drawing and structure files:
//   84.0 x 54.0 x 23.1 mm, IMX219 lens at x = 0, 6.2 mm below the top edge,
//   on the back face.  Screen 42.7 x 22.7 mm at the top of the front face.
// ============================================================================

$fn = 48;

// ---------------------------------------------------------------- device ----
DEV_W = 84.0;
DEV_H = 54.0;
DEV_D = 23.1;
DEV_R = 4.0;

// Camera lens: centre of the back face, 6.2 mm below the top edge.
LENS_X = 0;
LENS_Z = DEV_H - 6.2;        // 47.8
LENS_BORE = 20.0;            // clear optical bore in the case
LENS_HOUSING_D = 30.0;       // outer diameter of the lens housing
LENS_HOUSING_LEN = 8.0;      // housing depth in front of the front plate
LENS_RING_D = 26.0;          // press-fit ring outer diameter
LENS_RING_H = 3.0;

// Screen (front face = +Y), measured from the front-cover cut-out.
SCREEN_W = 42.7;
SCREEN_H = 22.7;
SCREEN_L = -SCREEN_W / 2;    // -21.35
SCREEN_R =  SCREEN_W / 2;    // +21.35
SCREEN_B = 28.55;            // bottom
SCREEN_T = 51.25;            // top

// Power switch cut-out on the front face (measured from the front cover).
POWER_L = 24.0;
POWER_R = 35.0;
POWER_B = 43.0;
POWER_T = 52.0;

// ------------------------------------------------------------- front body ----
BODY_X   = 46.0;             // half width of the front plate
BODY_Z0  = -2.0;             // bottom of the front plate
BODY_Z1  = 56.0;             // top of the front plate
PLATE_Y0 = -3.0;             // front face of the plate
PLATE_Y1 = 0.0;              // device-contact face

BASE_X   = 46.0;             // half width of the base
BASE_Y0  = -3.0;
BASE_Y1  = 23.0;
BASE_Z0  = -9.0;
BASE_Z1  = 0.0;

POST_X   = 44.5;             // corner post centre
POST_Z   = 2.5;              // lower post centre
POST_Z2  = 51.5;             // upper post centre
POST_S   = 4.0;              // post cross-section
POST_Y1  = 23.5;             // rear end of posts

REAR_X   = 47.0;             // half width of rear bezel
REAR_Y0  = DEV_D;            // 23.1
REAR_Y1  = DEV_D + 3.0;      // 26.1
SCREEN_FRAME_Y = REAR_Y1 + 2.0; // 28.1 (raised screen surround)

// ------------------------------------------------------------------- deck ----
DECK_X   = 48.0;             // half width
DECK_Y0  = -8.0;             // front lip over the lens housing
DECK_Y1  = 27.0;
DECK_Z0  = 56.0;             // underside (top of the device / plates)
DECK_Z1  = 68.0;             // top surface
DECK_TOP = 2.0;              // top plate thickness
DECK_WALL = 2.5;

BUTTON_D = 6.4;              // cap neck holes in the top plate
CAP_HEAD = 9.0;              // normal cap head diameter
SHUTTER_HEAD = 16.0;

// button centres (x, y) on the deck top
DPAD_CX = -22;
DPAD_CY = 12;
DPAD_D  = 8;                 // offset of the four direction caps (16 mm cross)
BTN_UP      = [DPAD_CX, DPAD_CY + DPAD_D];
BTN_DOWN    = [DPAD_CX, DPAD_CY - DPAD_D];
BTN_LEFT    = [DPAD_CX - DPAD_D, DPAD_CY];
BTN_RIGHT   = [DPAD_CX + DPAD_D, DPAD_CY];
BTN_PREVIEW = [-40, 20];
BTN_DELETE  = [-40, 4];
BTN_SHUTTER = [38, 15];
BTN_ZOOM_IN = [22, 17];
BTN_ZOOM_OUT= [22, 7];

// mounting bosses on the front body for the deck (self-tapping M3)
DECK_BOSS_X = 22;
DECK_BOSS_Y = -5.25;         // centre in Y
DECK_BOSS_Z = 53.0;          // centre in Z (50..56)
DECK_SCREW_Y = -4.5;

// lens housing / deck notch clearance
NECK_X = 16.5;               // half width of the deck's front notch

// -------------------------------------------------------------- hardware ----
TRIPOD_D = 6.4;              // 1/4-20 UNC heat-set insert
TRIPOD_Z = 10.0;             // insert position in Y (base front-back)
M25_PILOT = 2.0;             // self-tapping pilot for M2.5
M3_PILOT  = 2.5;             // self-tapping pilot for M3
M25_HEAD  = 4.8;             // counterbore for M2.5 cap screw
M3_HEAD   = 6.0;

// ---------------------------------------------------------------- helpers ----
module rrect2(w, h, r) {
    hull() {
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * (w / 2 - r), sy * (h / 2 - r)])
                circle(r = r);
    }
}

// A rounded rectangle in the XZ plane, extruded from y0 to y1.
module plate_xz(w, h, r, y0, y1, zc = 0) {
    translate([0, y1, zc]) rotate([90, 0, 0])
        linear_extrude(height = y1 - y0) rrect2(w, h, r);
}

// A fully rounded box (all edges), centred on the origin.
module rbox(size, r) {
    hull() {
        for (sx = [-1, 1], sy = [-1, 1], sz = [-1, 1])
            translate([sx * (size[0] / 2 - r),
                       sy * (size[1] / 2 - r),
                       sz * (size[2] / 2 - r)])
                sphere(r = r);
    }
}

// Cylinder along +Y from y0 to y1.
module cyl_y(r, y0, y1) {
    translate([0, y0, 0]) rotate([-90, 0, 0])
        cylinder(h = y1 - y0, r = r);
}

// Cylinder along +X from x0 to x1.
module cyl_x(r, x0, x1) {
    translate([x0, 0, 0]) rotate([0, 90, 0])
        cylinder(h = x1 - x0, r = r);
}

// Counterbored hole for a metric cap screw, axis +Y (head on the +Y side).
module screw_y(d, head_d, y0, y1, head_depth = 1.6) {
    cyl_y(d / 2, y0, y1);
    cyl_y(head_d / 2, y1 - head_depth, y1 + 0.1, $fn = 24);
}

// ------------------------------------------------------------ device proxy ----
// Used only for previews / fit checks.  Not exported.
module device_proxy() {
    color([0.32, 0.33, 0.35])
        difference() {
            translate([0, DEV_D / 2, DEV_H / 2])
                rbox([DEV_W, DEV_D, DEV_H], DEV_R);
            // screen recess
            translate([0, DEV_D + 0.01, (SCREEN_B + SCREEN_T) / 2])
                cube([SCREEN_W, 1.2, SCREEN_H], center = true);
        }
    // screen (bright, so the render reads as a powered-on camera)
    color([0.45, 0.72, 0.86])
        translate([0, DEV_D + 0.4, (SCREEN_B + SCREEN_T) / 2])
            cube([SCREEN_W, 0.5, SCREEN_H], center = true);
    // lens barrel on the back (looks towards -Y)
    color([0.05, 0.05, 0.05])
        translate([LENS_X, 0, LENS_Z]) rotate([90, 0, 0])
            cylinder(h = 2.0, d = 9.0);
    color([0.25, 0.45, 0.6])
        translate([LENS_X, -0.2, LENS_Z]) rotate([90, 0, 0])
            cylinder(h = 0.2, d = 4.0);
    // EXT header on the top edge
    color([0.1, 0.1, 0.1])
        translate([0, 10, DEV_H - 1.0])
            cube([17.8, 5.1, 3.0], center = true);
    // keyboard
    color([0.16, 0.16, 0.17])
        translate([0, DEV_D + 0.3, 13])
            cube([78, 0.4, 24], center = true);
}



// ===========================================================================
// MECHANICAL KEY PANEL (rear) - printed plungers press the built-in keys.
// The app maps: space=shutter, W/A/D + Alt=d-pad (cross, S is the centre),
// O=zoom out, K=zoom in, P=preview, L=delete.  The panel sits on the rear
// bezel over the lower keyboard; the number row stays visible.
// ===========================================================================
KEY_PANEL_X0 = -36.0;
KEY_PANEL_X1 =  42.0;
KEY_PANEL_Z0 =   0.0;
KEY_PANEL_Z1 =  26.0;
KEY_PANEL_Y0 =  26.1;   // rear bezel outer face
KEY_PANEL_Y1 =  28.1;   // panel outer face (2 mm plate)
KEY_SCREWS   =  [[-33.0, 0.75], [41.0, 12.0]];   // M2 x 5, panel -> bezel
KEY_CAP_HOLE =   6.2;
KEY_CAP_HEAD =   6.0;
KEY_CAP_FLANGE = 6.5;
KEY_SHUTTER_HEAD = 13.0;
// x, z, icon, app action
KEY_CAP_POS = [
    [-22.5, 23.0, "up",    "up"],
    [-30.0, 16.5, "left",  "left"],
    [-22.5, 10.0, "down",  "down (alt key)"],
    [-15.0, 16.5, "right", "right"],
    [ 30.0, 23.0, "minus", "zoom out (o)"],
    [ 37.5, 23.0, "play",  "preview (p)"],
    [ 22.5, 16.5, "plus",  "zoom in (k)"],
    [ 30.0, 16.5, "delete","delete (l)"],
];
KEY_SHUTTER_POS = [37.5, 3.5];   // space key
