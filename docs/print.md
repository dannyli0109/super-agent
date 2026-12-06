# Printing

Slicer starting point for the **Bambu Lab X2D** (256 × 256 × 260 mm). The
parts are designed for a 0.4 mm nozzle; 0.6 mm also works (the key-cap stems
may need more trimming).

## Profile

| Setting | Value |
|---|---|
| Nozzle | 0.4 mm |
| Layer | 0.2 mm |
| Walls | 3 (1.2 mm) |
| Top/bottom | 4 / 4 |
| Infill | 15 % gyroid |
| Supports | tree/auto only where noted |
| Brim | 5 mm for the front body and the small caps |
| Ironing | off |
| Material | PETG preferred (grip, heat, toughness); PLA fine |

All nine STLs have their lowest point at z = 0 and fit the 256 × 256 × 260
bed. Orientations are baked into the STL export wrappers:

## Parts and orientation

| STL | Orientation | Supports / notes |
|---|---|---|
| `01_front_body.stl` | standing on the base, lens forward | tree supports under the top-post ledges and the grip overhang; 5 mm brim; the long print |
| `02_rear_bezel.stl` | inner face down, screen frame up | no supports; the keyboard opening and screen opening are through-holes |
| `03_key_panel.stl` | flat, outer face down | no supports; 9 × 6.2 holes, 2 countersunk M2 holes |
| `04_key_caps.stl` | 9 caps in a row, heads up, stems on the bed | no supports; a 5 mm brim; the flange bridges |
| `05_shutter_cap.stl` | socket down (opening on the bed), 13 mm head up | no supports; the socket roof bridges |
| `06_lens_housing.stl` | flat, spigot up | no supports |
| `07_lens_ring.stl` | flat | no supports; print in silver/grey if you like |
| `08_screen_hood.stl` | open side down | no supports; the U walls are vertical |
| `09_fit_gauge.stl` | flat | no supports; **print this first** |

## Plate plan

1. **Plate 1** — `09_fit_gauge` alone (10 min). Test the device before
   committing to the big print.
2. **Plate 2** — `01_front_body` + `02_rear_bezel` + `08_screen_hood`
   (black). The front body is tall; keep it away from the plate edges.
3. **Plate 3** — `03_key_panel` + `04_key_caps` + `06_lens_housing` (black),
   `05_shutter_cap` (red), `07_lens_ring` (silver). Use a 5 mm brim for the
   caps; the shutter cap can share the plate.

The key panel and caps are small; a smooth PEI plate is fine. The red shutter
is the only colour accent; the ring can be printed in a metallic grey.

## Material estimate

| Part | Approx. solid volume | Notes |
|---|---|---|
| Front body | 39.4 cm³ | ~35–45 g at 15 % infill |
| Rear bezel | 6.6 cm³ | ~6–8 g |
| Key panel | 4.0 cm³ | ~4–5 g |
| Caps + plunger | 1.5 cm³ | ~1.5 g |
| Shutter cap | 0.7 cm³ | ~1 g red |
| Lens housing | 2.8 cm³ | ~3 g |
| Lens ring | 0.6 cm³ | ~1 g |
| Screen hood | 1.6 cm³ | ~2 g |
| Fit gauge | 3.7 cm³ | scrap |

Budget **~65 g** including supports/brim; a 1 kg spool is plenty. The case
prints faster in PLA; PETG is better for the grip and a hot car.

## Post-processing

1. Remove the brim/supports; do not sand the key-panel top face (it must stay
   flat for the caps' flanges).
2. Deburr the 6.2 mm cap holes and the two M2 holes.
3. Test-fit the lens ring in the housing and the caps in the panel before
   gluing anything.
4. Clean the rear bezel's pilot holes (Ø 1.8) with a 2 mm drill by hand.
5. The key-cap stems are intentionally long: trim them at assembly, not now.

## First-print / fit procedure

Print `09_fit_gauge.stl`, slide the Cardputer Zero into it, and check:

- the 23.7 mm thickness clearance (foam-free);
- the 4.2 mm corner radius at the four corners;
- the device does not rock or bind.

If it is tight or loose, adjust `FIT_*` in `case/openscad/lib.scad`, re-export
and reprint the gauge before the body. The case body's tolerances are the
same as the gauge's.

## Pitfalls

- **Front body warp**: a 5 mm brim and a clean bed; the base must be flat.
- **Caps fused to the panel**: print the caps separately (they are); do not
  print-in-place.
- **Stem length**: too long holds a key down; trim in 0.2 mm steps.
- **Screw torque**: the rear bezel is 3 mm; stop when the head seats.
- **PETG stringing**: dry the filament; the key panel's holes matter.
