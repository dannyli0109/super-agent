# CardCam Zero

A 3D-printable camera shell and a Fujifilm-inspired camera app for the
**M5Stack Cardputer Zero**, designed to be printed on a **Bambu Lab X2D**
(256 × 256 × 260 mm build volume).

![CardCam Zero, front three-quarter view](case/renders/front.png)

![CardCam Zero from the back, with the CardCam app running on the device screen](case/renders/back_ui.png)

> The screen image above is the real 320 × 170 app screenshot perspective-mapped
> onto the modelled screen. The case images are CAD renders, not photographs;
> the design has not been physically printed or fitted yet.

## 中文简介

CardCam Zero 是为 **M5Stack Cardputer Zero** 设计的相机外壳与相机应用：

- 外壳为参数化 OpenSCAD 设计，附可直接打印的 STL，适配拓竹 X2D；
- 相机镜头位于机身背面顶部中央（IMX219），外壳把它变成一台小型相机：
  正面是镜头与手柄，背面是屏幕和键盘，顶部是实体按键控制台；
- 控制台提供快门、方向键、变焦 +/−、预览、删除，共 9 个实体按键；
- 相机应用带 8 种富士胶片风格滤镜（Provia、Velvia、Astia、Classic Chrome、
  Classic Negative、Acros、Eterna、Nostalgic Neg）、实时取景、变焦、回看与删除；
- 详细 BOM、打印参数、装配与面板接线见 [docs/](docs/)。

设计尚未经过实机打印与装机验证；建议先打印 `10_fit_gauge.stl` 做试配。

---

## What is in the box

| Path | Contents |
| --- | --- |
| `case/openscad/` | Parametric OpenSCAD source (`parts.scad`, `lib.scad`) and preview views |
| `case/stl/print/` | **Print-ready STLs**, already oriented, lowest point at Z = 0 |
| `case/renders/` | Design renders and the app-on-screen visualisation |
| `app/` | CardCam Zero Python application, tests and screenshots |
| `hardware/` | MCP23017 button-panel wiring diagram and notes |
| `docs/` | Design notes, BOM, print settings, assembly and panel wiring |

## The idea

The Cardputer Zero is an 84 × 54 × 23.1 mm pocket Linux computer with a
320 × 170 screen, a 46-key keyboard, a 1750 mAh battery and a Sony IMX219
8 MP camera. On the bare device the camera looks out of the **back face**,
6.2 mm below the top edge and on the centre line; the screen and keyboard are
on the front face.

CardCam Zero turns that layout into a compact camera:

- the device's **back** becomes the camera front, with the lens opening and a
  right-hand grip;
- the device's **front** (screen + keyboard) becomes the camera back, framed by
  a bezel so the screen is the viewfinder and the keyboard stays usable;
- the device's **top edge** carries a screwed-on **control deck** with the
  shutter, a four-way D-pad, zoom +/−, preview and delete;
- the device's **bottom edge** sits on a 1/4-20 tripod base;
- the sides are left open for the ports, vents and the USB switch.

The physical buttons are read through an MCP23017 I²C expander on the EXT
2.54-14P header, so no firmware or kernel changes are needed. The app also
works keyboard-only if the panel is not built.

## Features

- **Camera shell** designed around the real Cardputer Zero envelope: 84 × 54
  × 23.1 mm, rounded corners, exact screen and power-switch openings.
- **Nine physical controls**: shutter, D-pad up/down/left/right, zoom +,
  zoom −, preview, delete.
- **Right-hand grip** with finger grooves, a **1/4-20 tripod socket**, a
  **screen hood** and strap lugs.
- **No permanent modification** of the device: it is clamped between the
  front body and the rear bezel with foam pads; four M2.5 screws close the
  case.
- **Parametric OpenSCAD** source, a fit gauge, print-ready STLs, and a
  documented X2D print plan.
- **CardCam app**: live 4:3 viewfinder, 1640 × 1232 JPEG capture with EXIF,
  1–3× digital zoom, ±2 EV, review/delete with a trash folder, an on-screen
  film picker and eight original Fujifilm-inspired film looks rendered through
  33³ LUTs.
- **Keyboard + panel input**, optional picamera2, optional smbus2, and a fully
  headless mock/demo mode for development and CI.

## App gallery

![CardCam Zero UI contact sheet](app/screenshots/contact_sheet.png)

Live view (Provia and Velvia), Acros, grid, film toast, film picker, capture
flash, review and delete confirmation. The screenshots are generated headlessly
from the real UI renderer with a deterministic mock camera.

## Quick start

### 1. Print the fit gauge first

```bash
# 10 minute print, checks the 23.7 mm thickness clearance and 4.2 mm corner
case/stl/print/10_fit_gauge.stl
```

Slide the Cardputer Zero's edge through the slot. If it binds, do not print the
body; measure the device and adjust the parameters in
`case/openscad/lib.scad` (see [docs/design.md](docs/design.md)).

### 2. Print the case

Print settings, orientations and supports are in
[docs/print.md](docs/print.md). All parts fit a 256 × 256 mm plate; the front
body is 110 × 36.5 × 65 mm.

### 3. Build the button panel

The 9-button panel is an MCP23017 on a small perfboard under the control deck.
The wiring diagram and pin table are in
[docs/panel.md](docs/panel.md) and
[`hardware/panel-wiring.png`](hardware/panel-wiring.png). Power the device off
before connecting or disconnecting the EXT header.

### 4. Install the app

```bash
cd app
python3 -m pip install -r requirements.txt
python3 -m pytest -q                 # 79 tests
python3 -m cardcam --demo --out screenshots
```

On the Cardputer Zero (Raspberry Pi OS aarch64 Bookworm or later), follow
[app/README.md](app/README.md):

```bash
sudo apt install -y python3-venv python3-numpy python3-pil python3-pygame \
                    python3-picamera2 i2c-tools
cd app
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python3 -m pip install smbus2
python3 -m cardcam --fullscreen
```

### 5. Assemble

Follow [docs/assembly.md](docs/assembly.md). The short version:

1. glue the lens housing and lens ring to the front body;
2. install the 1/4-20 insert in the base;
3. place the device in the front body, close the rear bezel with 4 × M2.5;
4. plug the panel cable into the EXT header, hook the deck at the back,
   fasten the 2 × M3 screws;
5. fit the button caps, shutter bezel and screen hood;
6. start the app and check all nine buttons.

## Bill of materials

See [docs/bom.md](docs/bom.md). Highlights:

- M5Stack Cardputer Zero (C154 / C154-V1);
- ~100 g PLA/PETG in black + silver/grey + red (or two colours on the X2D);
- 9 × 6 × 6 × 5 mm tactile switches;
- 1 × MCP23017 (DIP-28 or a 3.3 V module), 1 × AMS1117-3.3, 3 × 10 kΩ,
  2 × 100 nF, 2 × 10 µF;
- 4-pin 2.54 mm female header + 4 wires; 86 × 24 mm perfboard;
- 1/4-20 heat-set insert (6.4 × 8 mm);
- 2 × M3 × 16 and 4 × M2.5 × 8 self-tapping screws;
- 1 mm foam sheet, CA glue.

## Design status and limitations

This is a complete design and software package, but it has **not been
physically printed, fitted or run on hardware** in the environment where it was
made. Treat v0.1 as a design for review and a test print, not a validated
product.

Known limitations and things to verify:

- **Fit**: print the gauge, then do a dry fit of the device before gluing
  anything. The device clearance is 0.3 mm per side; the corner posts and the
  deck hooks are the tight spots.
- **Camera position**: the lens centre (x = 0, 6.2 mm below the top edge on the
  back face) is measured from M5Stack's public model-size drawing and structure
  files, not from a caliper on the actual unit. If the production unit differs,
  the lens bore is the one dimension to adjust (`LENS_Z` in
  `case/openscad/lib.scad`).
- **Screen hood**: a friction fit over the screen frame; a dab of hot glue or a
  strip of tape is a valid fix if it feels loose.
- **Bottom ports**: the base covers the bottom-edge USB-A/USB-C1/Ethernet
  ports. Charging (USB-C2) and audio are on the open left side; the microSD and
  EXT header are under the removable control deck. Remove the rear bezel to
  take the device out for full port access.
- **Panel**: the MCP23017 wiring is documented but not bench-tested here. Check
  `i2cdetect -y 1` for `0x20`, verify 3.3 V on VDD, and never put 5 V on
  SDA/SCL.
- **App on hardware**: the picamera2 path (IMX219 detection, RGB format,
  1640 × 1232 capture, libcamera EV range) and the 320 × 170 pygame fullscreen
  path need verification on the actual device. `libcamera-hello
  --list-cameras` and `libcamera-still -o test.jpg` are the first checks.
- **Film looks**: original taste approximations, not Fujifilm LUTs or
  colour-managed replicas. Tune the recipes in `app/cardcam/films.py` on the
  device panel and update the golden fixtures deliberately.
- **Keyboard**: the matrix keyboard is read through pygame; confirm key names
  on the chosen X/Wayland kiosk setup. The panel is the primary camera control
  surface and does not depend on keyboard names.
- **No physical baseline capture**: this is a new project; the "before" image
  is a reference render of the bare device, not a photo of M5Stack's stock
  camera software.

## Repository conventions

- `case/stl/print/` contains only printable STLs; the source of truth is the
  OpenSCAD in `case/openscad/`.
- `case/stl/prints/` names are stable; regenerate with
  `bash case/export.sh`.
- `app/screenshots/` is generated by `python3 -m cardcam --demo` and committed
  so the documentation is reproducible.
- Tests: `cd app && python3 -m pytest -q`; case validation:
  `python3 case/validate.py`.

## Credits and trademarks

- Cardputer Zero and M5Stack are trademarks of M5Stack.
- Fujifilm, Provia, Velvia, Astia, Classic Chrome, Classic Negative, Acros,
  Eterna and Nostalgic Neg are trademarks of FUJIFILM Corporation. The film
  looks in this project are **original approximations** written for this
  project; they are not official Fujifilm profiles, LUTs or colour-managed
  replicas, and this project is not affiliated with Fujifilm.
- The UI bundles the OFL-licensed **Silkscreen** font; the licence is in
  `app/cardcam/assets/fonts/OFL.txt`.
- Bambu Lab and X2D are trademarks of Bambu Lab.
