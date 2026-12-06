# Print-ready STLs

Nine watertight parts, all sitting on z = 0 and fitting the Bambu Lab X2D
(256 × 256 × 260 mm). The committed files are generated from
`case/openscad/parts.scad`; do not edit them by hand.

| File | Part | Print orientation |
|---|---|---|
| `print/01_front_body.stl` | front shell, base, grip, posts | standing on the base |
| `print/02_rear_bezel.stl` | rear bezel + screen frame + key-panel mount | inner face down |
| `print/03_key_panel.stl` | mechanical key panel | flat |
| `print/04_key_caps.stl` | 8 caps + 1 shutter plunger | heads up, stems on the bed |
| `print/05_shutter_cap.stl` | 13 mm red shutter cap | socket down |
| `print/06_lens_housing.stl` | lens barrel | flat |
| `print/07_lens_ring.stl` | lens trim ring | flat |
| `print/08_screen_hood.stl` | friction-fit screen hood | open side down |
| `print/09_fit_gauge.stl` | device fit gauge | flat |

**Print the fit gauge first** (`09_fit_gauge.stl`); it takes minutes and
checks the device's 23.7 mm thickness and 4.2 mm corner radius before the
large prints. The 9 parts take ~8–12 h and ~65 g of filament in total.

Regenerate and validate:

```bash
bash case/export.sh                 # rewrites case/stl/print/
python3 case/validate.py            # watertight / z=0 / bed checks
```

The OpenSCAD source: `case/openscad/cardcam_case.scad` (the `which=` dispatcher)
and `case/openscad/parts.scad` (modules). The animation/render views are in
`case/openscad/view_*.scad`; `case/render.sh` regenerates `case/renders/`.

The design is **not physically printed or fitted**; see
[../../docs/print.md](../../docs/print.md), [../../docs/assembly.md](../../docs/assembly.md)
and [../../docs/panel.md](../../docs/panel.md).
