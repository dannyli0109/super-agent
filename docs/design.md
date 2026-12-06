# Design notes

## Sources

- M5Stack Cardputer Zero product docs: <https://docs.m5stack.com/en/CardputerZero>
- Usage / pinmap: <https://docs.m5stack.com/en/compute/cardputerzero/usage>
- Model/size drawing: <https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154_CardputerZero_model_size.pdf>
- M5Stack public structure files (front/back covers, keyboard holes):
  <https://github.com/m5stack/M5_Hardware/tree/master/Products/C154_CardputerZero/Structures>
- Bambu Lab X2D: <https://bambulab.com/en/x2d>

The camera position below (x = 0, 6.2 mm below the top edge) was measured from
M5Stack's public back-cover structure file and checked against the product
renders. It is the one dimension worth re-checking on a real unit before
printing; `LENS_X` / `LENS_Z` in `case/openscad/lib.scad` are the parameters.

## Device facts used by the model

| Feature | Value |
|---|---|
| Body | 84 × 54 × 23.1 mm, rounded corners |
| SoC / RAM | Raspberry Pi CM0 (BCM2837, 4 × Cortex-A53), 512 MB |
| Camera | Sony IMX219, 8 MP, CSI, on the **back**, centred x = 0, 6.2 mm below the top edge |
| Screen | 320 × 170 ST7789, visible 42.7 × 22.7 mm, on the **front**, z 28.55 … 51.25 |
| Keyboard | 46-key matrix on the **front** below the screen (TCA8418) |
| Power switch | front top-right, cutout x 24 … 35, z 43 … 52 |
| EXT header | 2.54 mm 14-pin on the top edge: 4 GND, 6 5VOUT, 8 SDA, 10 SCL (not used by v0.2) |
| microSD | top edge; remains accessible |
| Battery | 1750 mAh; USB-A / USB-C1 / Ethernet on the bottom edge, covered by the base |
| Audio / speaker | left side; left open |

## Concept

The device's **back** is the camera's **front**: the lens looks forward through
the case's lens housing. The device's **front** is the camera's **back**: the
screen and keyboard face the photographer. The case:

- clamps the device between a front plate and a rear bezel (4 × M2.5);
- leaves the screen and the keyboard's number row visible;
- adds a **mechanical key panel** over the lower keyboard: nine printed
  plungers press the device's own keys (space, W/A/D + Alt, O, K, P, L; S is
  the cross centre). No
  electronics, no firmware, no I2C;
- adds a right grip, a 1/4-20 tripod boss, a screen hood and a fit gauge;
- leaves the top edge (EXT header, microSD) open; there is no top control
  deck in this revision.

The previous revision (closed PR #1) used an MCP23017 button panel on the
EXT header. This version removes that entirely: the panel is a printed
keyboard overlay, and the app's keyboard map is the only "interface".

## Overall dimensions

| Assembly | Size (mm) | Notes |
|---|---|---|
| Overall | ≈ 112 × 57 × 72 | grip to hood, lens top; fits the X2D |
| Front body | 110 × 36.5 × 65 | plate + base + grip + posts |
| Rear bezel | 94 × 58 × 5 | screen frame, keyboard/power openings |
| Mechanical key panel | 78 × 26 × 2 | on the bezel's outer face; 2 × M2 |
| Key caps | Ø 6 × 3 head | 8 normal + 1 shutter plunger |
| Shutter cap | Ø 13 × 6 | snaps on the space-key plunger |
| Lens housing | Ø 30.5 × 9 | glued to the front plate |
| Lens ring | Ø 26 × 3 | press/glue into the housing |
| Screen hood | 47 × 26 × 17.9 | friction fit |
| Fit gauge | 52 × 26 × 4 | print first |

The case adds 0.3 mm side clearance around the device and uses the same
23.7 mm thickness / 4.2 mm corner tolerances in the fit gauge.

## Mechanical key panel

The panel sits on the rear bezel over the lower keyboard, at y = 26.1 … 28.1.
The nine caps are captive plungers: a 6 mm head above the panel, a 5.8 mm
neck through it, a 6.5 mm flange underneath and a trimmed stem to the key.
The head (Ø 6.0) passes a 6.2 mm hole from the inside; the flange (Ø 6.5)
stops under the plate, so the cap cannot pull out. The key's own spring
returns the cap and key.

| Cap | Key | App action |
|---|---|---|
| Shutter (13 mm red) | `space` | shutter |
| D-pad | `W`/`A`/`D` + `Alt` | up/left/right/down (cross; S is the centre) |
| Zoom −/+ | `O`/`K` | zoom out/in |
| Preview | `P` | review |
| Delete | `L` | delete |

The positions (x, z in mm, device centre/bottom origin) are in
[panel.md](panel.md). They come from M5Stack's front-cover key holes; the caps
are small (6 mm) to clear the screen frame and adjacent keys. Stems are
printed long and **trimmed at assembly** to the real keys.

No key is pressed at rest; the panel's solid area covers the other lower keys
without touching them. The number row and the top edge remain accessible; the
panel is removed with two M2 screws to type normally.

## App

`app/cardcam` is a Python 3.11 camera app: 320 × 170 pygame/PIL UI, live
viewfinder, 1640 × 1232 JPEG + EXIF, 1–3× zoom, ±2 EV, review/delete-to-trash,
a film picker and eight original Fujifilm-inspired 33³ LUT looks (Provia,
Velvia, Astia, Classic Chrome, Classic Negative, Acros, Eterna, Nostalgic
Neg). It reads the built-in keyboard; the mechanical panel presses those keys.
The optional MCP23017 code is disabled (`PANEL_ENABLED = False`). On a desktop
the mock camera and the deterministic screenshot demo need only NumPy and
Pillow.

## Clearances / fit

| Interface | Clearance |
|---|---|
| Device sides to front body | 0.3 mm each side |
| Device thickness | 23.7 mm gauge (23.1 + 0.6) |
| Rear bezel to front posts | 4 × M2.5 × 8 |
| Key-panel plate to keys | ~0.5 mm at rest, stem trimmed |
| Screen frame | 0.5 mm around the visible screen |
| Power switch | 0.5 mm around the cutout |
| Top edge (EXT/microSD) | open; no cover |
| Bottom ports | covered by the base; left side open |

The fit gauge is the first print: 23.7 mm thickness, 4.2 mm corner radius,
84.2 × 54.2 mm pocket. It uses the same printer/profile as the case.

## Verification performed here

- **STLs**: all 9 are watertight, positive volume, lowest point z = 0 and fit
  the 256 × 256 × 260 mm bed (`python3 case/validate.py`).
- **App**: 80 tests pass; the headless demo writes the 9 committed screenshots
  byte-for-byte; the film LUTs are deterministic.
- **Renders**: `case/renders/` are generated from the OpenSCAD source by
  `case/render.sh`; the screen UI is a real app screenshot perspective-mapped
  onto the modelled screen (a visualisation, not a photograph).
- **CI**: app tests + demo, committed STL validation, and an OpenSCAD source
  smoke test (the lens ring) on every push/PR.

## Limitations / not verified

- **No physical print, dry fit or hardware run.** The key positions come from
  M5Stack's public structure; the cap stems must be trimmed to the real keys.
  The panel/caps are the parts most likely to need a small local adjustment.
- **Camera position** is from the public model; if a unit differs, adjust
  `LENS_Z` (and `LENS_X`) and reprint the front body/housing.
- **Hardware paths** (picamera2, the 320 × 170 pygame fullscreen, the IMX219
  orientation) need bench verification on the device. The app's known-gaps
  list in `app/README.md` covers them.
- **Bottom ports** (USB-A/USB-C1/Ethernet) are behind the base; charging and
  audio are reachable from the open left side. The microSD is on the top edge.
- **Keyboard coverage**: the panel covers the lower keyboard; the number row
  and top edge stay visible. Remove the panel to type normally.
- **Film looks** are original approximations, not official Fujifilm LUTs.
- **Baseline**: new project; the "before" in the PR is the bare device and the
  previous electronics-panel revision, not a prior consumer implementation.

## Repository / reproducibility

- `case/openscad/lib.scad` — measured constants and helpers (device, lens,
  key-panel coordinates, fit gauge, device proxy).
- `case/openscad/parts.scad` — all printable modules + assembly views.
- `case/export.sh` — regenerate the 9 STLs; `case/render.sh` — regenerates the
  renders; `case/validate.py` — watertight/bed/fit checks.
- `hardware/draw_keymap.py` — regenerates `hardware/keymap.png` deterministically.
- `app/tools/export_luts.py` — regenerates the film LUT fixtures.
