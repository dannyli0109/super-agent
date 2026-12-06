# CardCam Zero

A pocket camera application for the **M5Stack Cardputer Zero**: live 4:3
preview, a shutter, digital zoom, review/delete, and eight original
Fujifilm-inspired film simulations rendered through 33³ 3D LUTs. The UI is a
hand-drawn 320×170 retro camera interface in matte black, warm white and one
Fuji-red accent.

The software runs in two ways:

* **On the device** – Raspberry Pi OS (aarch64 Bookworm or later), picamera2 /
  IMX219, the 320×170 ST7789 panel, the built-in USB keyboard and the optional
  MCP23017 control panel on I²C bus 1.
* **Headless / desktop** – a clearly marked `MockCamera` synthetic alpine-lake
  scene plus a deterministic screenshot demo. No camera, I²C bus, display or
  network is required for tests or screenshots.

<p align="center">
  <img src="screenshots/live_provia.png" width="320" alt="Live view with Provia film">
  <img src="screenshots/review.png" width="320" alt="Review screen">
</p>

![CardCam Zero contact sheet](screenshots/contact_sheet.png)

---

## Features

- **Live viewfinder** – 226×170 4:3 preview, 1px frame, optional rule-of-thirds
  grid, a quiet centre focus box, film-name toast on change.
- **Shutter** – 1640×1232 stills, JPEG with CardCam EXIF, atomic writes.
- **Zoom** – 1.0× / 1.5× / 2.0× / 3.0× centre crops.
- **Exposure compensation** – ±2 EV in 0.5 EV steps (mock simulates it in
  linear light; picamera2 maps it to libcamera's `ExposureValue`).
- **Review** – last photo, older/newer navigation, index, date/time, film.
- **Delete** – two-step confirmation with a 3-second window, moves files to
  `.trash`, advances to the next photo.
- **Film picker** – eight recipes, direct number selection, live sidebar
  preview, LUTs cached lazily.
- **Keyboard + optional panel** – keyboard works by default; an MCP23017
  panel at `0x20` is auto-detected, debounced and used when present.
- **Battery** – sysfs percentage when available, 76% fallback.
- **Graceful degradation** – picamera2, smbus2, pygame and sysfs are all
  optional at import/run time; failures are reported and the UI stays alive.

---

## Quick start (desktop / headless)

Requires Python 3.9+ (the target is Python 3.11), NumPy, Pillow. For the
interactive desktop window you also need pygame.

```bash
cd app
python3 -m pip install -r requirements.txt     # numpy, Pillow, pygame
python3 -m pytest -q                           # 79 tests, ~2 s
python3 -m cardcam --demo --out screenshots    # fully headless demo
python3 run.py --demo                          # same, convenience launcher
python3 run.py --mock                          # interactive window, mock camera
```

The demo writes all UI screenshots plus a full-resolution film-processed
`captured.png`, a real EXIF `captured.jpg`, and
`screenshots/contact_sheet.png`. No pygame import is required for `--demo`.

If you want the literal command from the repository root:

```bash
cd ..
PYTHONPATH=app python3 -m cardcam --demo --out app/screenshots
```

or install the project once with `python3 -m pip install -e app`, after which
`python3 -m cardcam --demo --out app/screenshots` works from anywhere.

If pygame is missing, the interactive path prints a clear install message and
exits; `--demo` continues to work.

---

## Target install (Raspberry Pi OS aarch64, Bookworm+)

The CM0 is a BCM2837 quad-core Cortex-A53 with 512 MB RAM. Use the 64-bit
Bookworm (or later) image and the vendor's ST7789/CSI support.

```bash
sudo apt update
sudo apt install -y python3-venv python3-numpy python3-pil python3-pygame \
                    python3-picamera2 i2c-tools libcamera-tools

# System picamera2 is tied to the apt Python; expose it to a venv.
cd app
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python3 -m pip install smbus2          # optional: control panel only
python3 -m cardcam --fullscreen        # or: python3 run.py --fullscreen
```

Notes:

- `picamera2` is intentionally not in `requirements.txt`; install it with apt
  so it matches libcamera. The app imports it lazily and explicitly falls back
  to the mock camera with a clear message if it is absent or the sensor fails.
- `smbus2` is only needed for the physical control panel. Without it (or
  without a panel), the app prints a keyboard-only message and keeps running.
- No root is needed at runtime. The user must be able to read `/dev/i2c-1`
  (usually membership in the `i2c` group) and access the camera.
- Photos default to `~/Pictures/CardCam`; override with `CARDCAM_PHOTOS` or
  `--photos DIR`.
- Test the camera independently with `libcamera-hello --list-cameras` and
  `libcamera-still -o test.jpg` before debugging the app.
- Fullscreen uses SDL2. On a desktop it letterboxes the 320×170 UI to the
  current display; on the Cardputer panel it should fill the native mode.
  Window mode is scaled 3× for desktop use.

---

## Controls

### Keyboard

| Keys | Action |
| --- | --- |
| `6`, `Enter`, `Space` | Shutter / capture (also to return from review) |
| `5`, `-` | Zoom out |
| `7`, `=`, `+` | Zoom in |
| `8`, `P` | Review last photo / return to live from review |
| `Delete`, `Backspace` | Delete (review) / enter review (live) |
| Arrow keys, `WASD` | D-pad: live = previous/next film + exposure; review = previous/next photo |
| `Esc` | Back / cancel |
| `G` | Toggle rule-of-thirds grid |
| `F`, `Tab` | Open the film picker |
| `[`, `]` | Previous / next film |
| `Alt+1`…`Alt+8` | Select film 1…8 directly (see note) |
| `1`…`8` in the film picker | Select film directly and close |
| `Q` | Quit |
| `Enter` / `Space` in the film picker | Keep current film and close |

**Number-key overlap.** The brief also assigns `5/6/7/8` to zoom-out,
shutter, zoom-in and review, which is incompatible with using the same plain
keys for film 1–8. The app gives `5/6/7/8` their camera meanings in the
viewfinder. Direct film selection is therefore one keystroke away either as
`Alt+1..8` or via the film picker (`F`, then `1..8`), where plain numbers
select immediately. This is the only place the requested key list is
ambiguous; everything else follows it literally.

Live D-pad mapping: left/right cycle to the previous/next film look and show
the film toast; up/down change EV. Zoom is only on `5`/`7` (and the panel's
dedicated zoom buttons). In review, left/up go older and right/down go newer.
The panel has no dedicated film keys, so its left/right buttons deliberately
cycle films rather than duplicating zoom.

### MCP23017 control panel

Panel defaults: I²C bus **1**, address **0x20** (A0–A2 low), active-low
buttons, internal 100 kΩ pull-ups enabled. All pins are configured as inputs.
The reader ignores GPB1–GPB7 (spares), debounces each press with a 20 ms
stable-state window and emits exactly one action per press edge.

| MCP pin | Action |
| --- | --- |
| GPA0 | Shutter |
| GPA1 | Zoom in |
| GPA2 | Zoom out |
| GPA3 | Preview / review |
| GPA4 | Delete |
| GPA5 | Up |
| GPA6 | Down |
| GPA7 | Left (previous film) |
| GPB0 | Right (next film) |
| GPB1–GPB7 | Spare, ignored |

Wire each button between the GPA/GPB pin and GND; the expander's internal
pull-ups are enabled by the app. The panel takes 3.3 V (and 5 V where the
board requires it) from the EXT header and shares bus 1 SDA/SCL. Enable I²C
with `sudo raspi-config nonint do_i2c 0`, add your user to the `i2c` group,
and confirm the chip is visible with `i2cdetect -y 1` (expect `20`).

The app calls `Panel.open()` at startup. If `smbus2` is missing, `/dev/i2c-1`
cannot be opened, or nothing answers at `0x20`, it logs a clear one-line
reason and continues with keyboard-only input. No panel is required.

---

## Film simulations

### Disclaimer

The eight looks are **original approximations written for this project**, not
copied or extracted Fujifilm LUTs and not colour-managed replicas of any
specific stock. "Provia", "Velvia", "Astia", "Classic Chrome",
"Classic Negative", "Acros", "Eterna" and "Nostalgic Neg" are used only to
describe the visual intent; Fujifilm's trademarks remain Fujifilm's. Expect
to tune them to your panel, lens and taste.

### Recipe pipeline

Each `FilmProfile` in `cardcam/films.py` is a short, readable recipe:

| Field | Meaning |
| --- | --- |
| `matrix` | 3×3 colour matrix applied in **linear** sRGB (rows = output R/G/B) |
| `tone` | monotone PCHIP control points for a luminance tone curve |
| `saturation` | chroma multiplier around Rec.709 luma |
| `shadow_tint`, `highlight_tint` | additive split-tone RGB offsets weighted to shadows/highlights |
| `grain` | deterministic luminance grain amount (applied spatially) |
| `exposure` | EV shift in linear light |
| `wb` | per-channel linear white-balance multipliers |
| `vignette` | soft corner falloff amount (applied spatially) |
| `mono`, `mono_mix` | monochrome flag and green-filtered luminance weights |

The colour-only portion is baked into a reproducible **33×33×33 sRGB→sRGB 3D
LUT** (`lut[r, g, b]`) and sampled with vectorised trilinear interpolation in
numpy. LUTs are generated lazily (roughly 10 ms each here, far under the 2 s
budget) and cached in memory. Grain and vignette are applied to the image
after the LUT so the LUT stays a pure colour transform and grain remains
seed-deterministic.

Exposure compensation, white balance and the film look are applied to the
226×170 preview; capture applies the same film to the full 1640×1232 frame.

### The eight looks

| # | Key | Sidebar name | Character | Grain | Vignette |
| --- | --- | --- | --- | --- | --- |
| 1 | `provia` | PROVIA | Neutral, gentle contrast, true colour; dependable studio standard | 0.004 | 0.06 |
| 2 | `velvia` | VELVIA | Vivid saturation, deep greens/blues, punchy contrast | 0.007 | 0.10 |
| 3 | `astia` | ASTIA | Soft contrast, muted highlights, skin-friendly colour | 0.004 | 0.04 |
| 4 | `classic_chrome` | CLASSIC CHROME | Desaturated, muted blues, warm-neutral highlights; documentary | 0.009 | 0.08 |
| 5 | `classic_negative` | CLASSIC NEG | Strong contrast, warm highlights, cyan/teal shadows | 0.012 | 0.12 |
| 6 | `acros` | ACROS | Green-filtered monochrome, deep shadows, smooth highlight rolloff | 0.026 | 0.14 |
| 7 | `eterna` | ETERNA | Cinematic low contrast, muted colour, greenish-neutral shadows | 0.006 | 0.10 |
| 8 | `nostalgic_neg` | NOSTALGIC NEG | Amber highlights, green/teal shadows, saturated 1970s print feel | 0.014 | 0.16 |

To tune a look, edit the profile in `films.py`. Useful starting points:
increase `saturation` for punch; push `tone` control points up/down for
contrast; adjust `shadow_tint`/`highlight_tint` in roughly ±0.03 RGB steps for
split toning; change `grain` in 0.002 steps. Export `.cube` versions for a
grading app (optional, not needed at runtime):

```bash
cd app
python3 tools/export_luts.py --out luts
```

The golden colour-chart test (`tests/data/film_golden.json`) pins the current
looks; after an intentional tune, regenerate the golden values and inspect the
diff. Tests also assert LUT shape/range, trilinear accuracy, Velvia > Provia >
Astia > Classic Chrome saturation, exact Acros neutrality, monotone curves,
gamut clipping, deterministic grain and cache behaviour.

---

## Screenshots

Generated by `python3 -m cardcam --demo --out screenshots` (all UI shots are
exactly **320×170**):

| File | Contents |
| --- | --- |
| `screenshots/live_provia.png` | Live view, Provia, 76% battery, zero shots |
| `screenshots/live_velvia.png` | Same mock frame, Velvia look |
| `screenshots/live_acros.png` | Same mock frame, Acros monochrome |
| `screenshots/live_grid.png` | Acros with rule-of-thirds grid |
| `screenshots/film_toast.png` | Film-change toast overlay |
| `screenshots/film_picker.png` | Eight-film picker overlay |
| `screenshots/capture_flash.png` | White flash + SAVED toast, count incremented |
| `screenshots/review.png` | Review: index/total, date/time, film |
| `screenshots/delete_confirm.png` | Red two-press delete bar with countdown |
| `screenshots/captured.png` | Full-resolution 1640×1232 Provia capture |
| `screenshots/captured.jpg` | Same capture as saved, with CardCam EXIF |
| `screenshots/contact_sheet.png` | 3× nearest-neighbour contact sheet, 3 columns |

The live ProVia and Velvia comparison use the exact same raw scene frame and
seed; only the film look and sidebar change.

---

## Photo files

- Directory: `~/Pictures/CardCam` (`CARDCAM_PHOTOS` or `--photos` overrides).
- Filenames: `CCZ_YYYYMMDD_HHMMSS_mmm.jpg`; collisions get a `_01` suffix.
- JPEG (quality 92), atomic save: temporary file in the same directory then
  `os.replace`, so interrupted writes never appear in the review list.
- EXIF:
  - `DateTimeOriginal` / `DateTime` / `DateTimeDigitized`
  - `Make = M5Stack`, `Model = M5Stack Cardputer Zero`
  - `Software = CardCam Zero`
  - `UserComment = ASCII… Film: <name> | Zoom: <n.n>x | EV: <+n.n>`
  - `FocalLength = 3.04 mm`, `FocalLengthIn35mmFilm = 28`
  - `ExposureBiasValue`, `ColorSpace = sRGB`
- Deletion moves files to `<photos>/.trash/`; it never calls `unlink` on a
  photo directly. Delete is confirmed by pressing Delete twice within three
  seconds; any other action cancels.
- Battery: reads `/sys/class/power_supply/*/capacity`, falls back to 76%.
  Exceptions are swallowed by design.

---

## Mock camera vs hardware

`MockCamera` is a **mock path**, labelled as such in CLI output. It generates a
deterministic procedural 4:3 alpine lake with gradient sky, sun, cloud banks,
snow-capped ridges, a reflective lake, a small red boat, reeds and foreground
foliage. It renders 640×480 previews (via a faster internal 240×180 render,
upscaled) and 1640×1232 stills, with slow deterministic motion. GIF-style
frame-to-frame differences are intentional.

`Picamera2Source` is the real path: 640×480 RGB888 preview, 1640×1232 RGB888
still, `switch_mode_and_capture_array`, `ExposureValue` from EV, and clean
`stop()`/`close()`. It is optional and has **not been exercised against real
IMX219 hardware in this repository**.

Demo performance on the development Mac: the mock live pipeline
(preview + film + full 320×170 UI render) prints its measured FPS at the end of
`--demo`; it is comfortably above the 15 fps preview target. The renderer uses
cached text sprites to stay cheap on a 1 GHz A53.

---

## Tests

```bash
cd app
python3 -m pytest -q
```

79 tests covering:

- `test_films.py` – LUT shape/range/finiteness, interpolation, saturation
  ordering, neutral Acros, tone monotonicity, gamut, golden chart, grain
  determinism, cache, chart shape.
- `test_state.py` – modes, captures, zoom/EV, review navigation, delete
  confirmation/timeout, toasts, quit, clamping.
- `test_storage.py` – atomic JPEG saves, EXIF fields, timestamp collisions,
  sorting, trash moves, path safety, env override, foreign-file fallback.
- `test_ui.py` – 320×170 geometry, grid, toast/flash, film picker, review,
  red delete bar, battery icon, font fallback.
- `test_input.py` – key normalization/mapping, Alt film shortcuts, scripted
  input, MCP23017 configuration, active-low decoding, 20 ms debounce, spares,
  I²C failure and missing-smubus2 messaging.
- `test_imaging.py` – RGB/PIL conversion, cover/contain/zoom crops, exposure,
  formatting, battery sysfs/fallback, MockCamera shapes/determinism/motion,
  clearly labelled mock fallback.

Tests never need a camera, I²C, display, network or root.

---

## Layout

```
app/
  pyproject.toml / requirements.txt / README.md / run.py
  cardcam/
    __main__.py       CLI (--mock, --demo, --fullscreen, --window, --out, --photos)
    app.py            controller, pygame loop, deterministic demo
    camera.py         CameraSource protocol, MockCamera, Picamera2Source
    config.py         paths, geometry, palette, key/panel maps
    films.py          film recipes + 33³ LUT pipeline + colour chart
    imaging.py        RGB/PIL, crops/zoom, EV, EXIF JPEG, battery
    input.py          Action, key mapping, Panel (MCP23017), ScriptedInput
    state.py          pure LIVE/REVIEW/CONFIRM_DELETE reducer + effects
    render.py         pure-PIL 320×170 UI
    storage.py        PhotoStore, EXIF metadata, trash
    assets/fonts/     Silkscreen-Regular.ttf + OFL.txt
  tools/
    export_luts.py
    make_contact_sheet.py
  tests/
  screenshots/
```

The bundled **Silkscreen** font is licensed under the SIL Open Font License
1.1; the license text is in `cardcam/assets/fonts/OFL.txt`.

---

## Known gaps / hardware verification checklist

These are the things a human should verify on a real Cardputer Zero:

1. **IMX219 path** – confirm picamera2 opens the sensor, that 1640×1232
   stills switch modes correctly, colour format is RGB (not BGR), and the
   image orientation matches the case. A rotation/flip option is not exposed.
2. **Exposure** – verify libcamera's `ExposureValue` range/units and whether
   ±2 EV is the right UI range with this sensor; autofocus/exposure lock is
   not implemented (IMX219 is fixed-focus, AE/AWB remain automatic).
3. **Panel wiring** – verify active-low buttons, internal pull-ups, `0x20`
   address straps, bus 1 and the 20 ms debounce feel on hardware. GPB1–7 are
   intentionally ignored.
4. **Display** – verify SDL2/fullscreen fills the 320×170 ST7789 without
   cropping, and that the 3× nearest scaling looks acceptable in window mode.
   The UI assumes sRGB; the physical panel may need gamma/brightness tuning.
5. **Keyboard** – verify pygame receives the Cardputer's matrix keyboard under
   the chosen X/Wayland/kiosk setup and that its key names match the mapping
   (especially Delete and the number row).
6. **Battery** – confirm a power-supply `capacity` node exists; otherwise the
   UI intentionally shows the 76% fallback.
7. **Film look** – the recipes are taste approximations, not calibrated
   profiles. Validate against the physical display and adjust recipes/golden
   values deliberately.
8. **Storage** – free-space exhaustion and write errors are caught and shown as
   toasts, but there is no low-disk warning or retention policy. The `.trash`
   is not auto-purged.
9. **Video** – not implemented (not part of this milestone).
10. **Power/session** – no systemd/kiosk unit is included; start the app with
    your preferred display manager or a kiosk launcher.

No commits or pushes were made as part of this work.
