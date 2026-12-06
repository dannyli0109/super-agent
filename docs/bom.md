# Bill of materials

CardCam Zero v0.2 is deliberately **electronics-free**: the case's nine
buttons are printed plungers that press the Cardputer Zero's built-in keys.
There is no MCP23017, PCB, header, wire, switch, regulator or soldering.

Everything below is for one camera. Prices are not included; sources are
examples.

## Device and printer

| Item | Qty | Notes |
|---|---|---|
| M5Stack Cardputer Zero (C154) | 1 | with the IMX219 8 MP camera |
| Bambu Lab X2D | 1 | 256 × 256 × 260 mm build volume |
| microSD card | 1 | FAT32/exFAT; photos are stored on it |
| USB-C power supply / cable | 1 | charge and development; the bottom ports are covered by the base, the left side is open |

Product docs: <https://docs.m5stack.com/en/CardputerZero> ·
printer: <https://bambulab.com/en/x2d>.

## Printed parts

Nine STLs, all generated from `case/openscad/parts.scad` and validated to be
watertight, flat on z = 0 and within the X2D bed:

| STL | Part | Material |
|---|---|---|
| `01_front_body.stl` | front shell, base, grip, posts | black PETG/PLA |
| `02_rear_bezel.stl` | rear bezel, screen frame, panel mount | black PETG/PLA |
| `03_key_panel.stl` | mechanical key panel, 2 mm | black PETG/PLA |
| `04_key_caps.stl` | 8 normal caps + 1 shutter plunger | black/dark grey |
| `05_shutter_cap.stl` | 13 mm red shutter cap | red PETG/PLA |
| `06_lens_housing.stl` | lens barrel | black |
| `07_lens_ring.stl` | lens trim ring | silver/grey |
| `08_screen_hood.stl` | friction-fit sun hood | black |
| `09_fit_gauge.stl` | first-print fit gauge | any scrap |

Filament estimate: **~65 g** total (body/panel/caps ~55–60 g; red shutter
~2 g; silver ring ~2 g), plus supports/brim. See [print.md](print.md).

## Fasteners and finishing

| Item | Qty | Notes |
|---|---|---|
| M2.5 × 8 mm button-head screw | 4 | rear bezel into the front-body posts |
| M2 × 5 mm self-tapping screw | 2 | key panel into the rear bezel's pilot holes |
| 1/4-20 heat-set insert, 6.4 × 8 mm | 1 | tripod boss in the base |
| 1–2 mm foam pad | 2 | device cushion (base/rear), optional |
| CA glue or 2-part epoxy | small | lens ring and lens housing only |
| Craft knife / flush cutters | 1 | trim the key-cap stems |
| 2 mm and 1.5 mm hex keys | 1 each | M2.5 / M2 screws |
| Calipers | 1 | device/gauge checks |

The **only** things that touch the device are the four M2.5 screws, the foam
and the printed caps on the keys. No electrical connection is made; the EXT
header is not used by this build.

## Tools

- 3D printer with a 0.4 mm nozzle (0.6 mm works; adjust the caps' stems).
- Hex keys, craft knife, glue, calipers.
- A phone camera is handy for checking the key-cap alignment before trimming.
- Optional: a 1/4-20 tripod; a USB-C cable for charging (left side open).

## Not needed (v0.1 leftovers)

The previous revision used an MCP23017, an AMS1117-3.3, pull-up resistors,
decoupling capacitors, nine 6 × 6 × 5 mm tactile switches, an 86 × 24 mm
perfboard, a 4-pin header and four wires. **None of that is part of this
build**, and the app's optional I²C panel code is disabled
(`PANEL_ENABLED = False`). If you deliberately build the old panel, see the
git history; the case in this repository does not provide a bay for it.

## Cost/lead-time notes

- The printed parts are the long pole (~8–12 h on a 0.4 mm X2D, depending on
  infill and supports).
- The fit gauge is 4 mm tall and prints in minutes; do it first.
- M2/M2.5 screws and the 1/4-20 insert are standard camera/hobby parts.
