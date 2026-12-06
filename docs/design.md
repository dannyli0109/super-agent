# Design notes

## 1. The device

The Cardputer Zero is a pocket Linux computer built around a Raspberry Pi
Compute Module Zero (BCM2837, quad Cortex-A53, 512 MB), a 320 × 170 ST7789v3
LCD, a 46-key matrix keyboard, a 1750 mAh battery and a Sony IMX219 8 MP CSI
camera. The public specifications (84.0 × 54.0 × 23.1 mm) and the EXT
2.54-14P pinout are documented by M5Stack:

- <https://docs.m5stack.com/en/CardputerZero>
- <https://docs.m5stack.com/en/compute/cardputerzero/usage>

For the mechanical design, M5Stack also publishes the model-size drawing and
the enclosure structure files:

- <https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154_CardputerZero_model_size.pdf>
- <https://github.com/m5stack/M5_Hardware/tree/master/Products/C154_CardputerZero/Structures>

Those files were used to cross-check the envelope, the screen and power-switch
openings, the corner radius, the four back-cover screw bosses and the camera
opening. They are **not redistributed** in this repository; download them from
M5Stack if you want to verify the numbers yourself.

### Coordinate system used by the case

OpenSCAD uses Z up. The case model uses:

| Axis | Meaning | Reference |
| --- | --- | --- |
| X | width | −42 … +42 mm on the device |
| Y | depth | 0 = device back (camera front), +23.1 = device front (screen) |
| Z | height | 0 = device bottom edge, +54 = device top edge |

The case front is therefore **−Y**; the screen looks towards **+Y**.

### Measured features

| Feature | Value | Source |
| --- | --- | --- |
| Device envelope | 84.0 × 54.0 × 23.1 mm, R4 corners | M5Stack drawing |
| Screen opening | 42.7 × 22.7 mm, x = ±21.35, z = 28.55 … 51.25 | front-cover structure |
| Power-switch cut-out | x = 24.0 … 35.0, z = 43.0 … 52.0 | front-cover structure |
| IMX219 lens centre | x = 0, **6.2 mm below the top edge**, on the back face (y = 0) | back-cover section / product render |
| Lens aperture in the shell | ≈ 2.5 mm at the surface, flaring to ≈ 7.5 mm inside | back-cover section |
| EXT header | top edge, centre, 2 × 7 × 2.54 mm | M5Stack pinout |
| Back-cover screws | four M2.5 screws in the back face near the top | M5Stack drawing |

The lens is the one dimension that is hard to measure from published data. The
official back cover has a stepped camera window centred on x = 0 and 6.2 mm
below the top edge; the product render agrees. The case therefore puts a
20 mm optical bore on that centre, with a 30 mm housing and a 26 mm decorative
ring. If your production unit differs by a millimetre or two, the housing can
be reprinted (or the ring re-centred) — that is deliberate: the lens bore is
the only tight optical dimension, and the housing is a separate part.

## 2. Design concept

The camera is on the **back** of the device, and the screen/keyboard are on the
**front**. A normal camera wants exactly that: lens on the front, screen on the
back. The case simply puts the device into a camera-shaped frame:

```
             front body  ── device back (lens) ── camera front
                 │
             device      ── screen/keyboard ───── camera back
                 │
             rear bezel  ── screen frame + hood
                 │
             control deck ── camera top plate
```

- **Front body** (`01_front_body`): the structural spine. A 3 mm front plate
  covers the device back; a full-width 9 mm base sits under the bottom edge; a
  right-hand grip and a smaller left-hand grip are printed in; two upper and
  two lower corner posts carry the rear-bezel screws; two bosses on the front
  take the control deck.
- **Lens housing** (`05_lens_housing`): a separate 30 mm barrel with the 20 mm
  optical bore, a 26 mm ring recess and a centring spigot. It is glued to the
  front plate so that it can be printed with the bore vertical (no supports in
  the light path).
- **Lens ring** (`06_lens_ring`): a 26 mm ring, press-fit/glued into the
  housing, with a small front bevel. It is the visible lens surround.
- **Rear bezel** (`02_rear_bezel`): a 3 mm frame that clamps the device front
  and exposes the screen, keyboard and power switch. A raised 2 mm screen
  surround locates the screen hood. Four M2.5 self-tapping screws pull it
  towards the front body.
- **Control deck** (`03_control_deck`): the camera's top plate, 96 mm wide and
  12 mm tall, with a front notch around the lens housing. It carries nine
  6.4 mm button holes, a rear hook that slips under the rear bezel ribs, and
  two front screw holes into the front-body bosses.
- **Deck bottom** (`04_deck_bottom`): a snap-in cover under the deck that
  closes the electronics bay, carries the EXT-header cable hole and presses a
  foam pad against the button PCB.
- **Shutter bezel** (`07_shutter_bezel`): a separate ring printed flat and
  glued around the shutter hole, so the deck can print top-face-down.
- **Button caps** (`08_button_caps`): nine caps, 6 mm stems, 3.7 mm switch
  sockets and raised icons; printed neck-down.
- **Screen hood** (`09_screen_hood`): an optional black U-shaped sunshade that
  slides over the screen surround. It is open at the bottom and the right side
  so it does not cover the top keyboard row or the power switch.
- **Fit gauge** (`10_fit_gauge`): a 52 × 26 × 4 mm test coupon with a 23.7 mm
  thickness slot and a 4.2 mm corner-radius notch. Print it first.

### Why a top control deck?

The Cardputer Zero's top edge is free (the EXT header is there), the screen is
on the back and the lens is on the front top. The top edge is the only place a
camera-style top plate can live without covering the screen or the lens. The
deck also puts the shutter under the right index finger and the D-pad under the
left thumb, with the zoom rocker and preview/delete next to the shutter. The
device's keyboard remains usable underneath the screen for app shortcuts.

### Why the bezel leaves the keyboard exposed

The case is a camera, not a sealed housing. Leaving the keyboard exposed keeps
the device usable as the computer it is, and it lets heat out. The 1.5 mm bezel
lip on the front border is enough to clamp the device with four screws; the
screen is protected by the raised frame and the optional hood.

## 3. Key dimensions and clearances

| Item | Value |
| --- | --- |
| Device clearance | 0.3 mm per side (84.6 × 54.6 mm internal) |
| Front plate | 3 mm, at y = −3 … 0 |
| Base | 92 × 26 × 9 mm, bottom at z = −9 |
| Corner posts | 4 × 4 mm, at x = ±44.5, z = 2.5 / 51.5 |
| Rear bezel | 94 × 58 × 3 mm, y = 23.1 … 26.1; screen frame to 28.1 |
| Control deck | 96 × 35 × 12 mm, z = 56 … 68; top plate 2 mm |
| Deck screws | 2 × M3 × 16 self-tapping into the front bosses |
| Rear bezel screws | 4 × M2.5 × 8 self-tapping into the posts |
| Lens bore | Ø 20 mm; housing Ø 30 mm, 8 mm long; ring Ø 26 mm |
| Lens centre | x = 0, z = 47.8, y = 0 |
| Tripod socket | 1/4-20 UNC insert, Ø 6.4 × 8 mm, at x = 0, y = 10 |
| Grip | right: 10 × 13 × 46 mm; left: 8 × 10 × 38 mm |
| Screen hood | 52 × 27.6 × 18 mm, 1.5 mm walls |
| Overall silhouette | ≈ 112 W × 55 D × 79 H mm (including caps and hood) |

The **fit gauge** is 23.7 mm wide in its slot: the device is 23.1 mm, so
0.6 mm of clearance, matching the case. The 4.2 mm corner notch matches the
R4 device corner with 0.2 mm clearance. If the gauge is tight, the device is
larger than the published drawing — measure it before printing the body.

## 4. What is deliberately not in this version

- No electronics modification of the device. The panel uses the EXT header
  (5VOUT, GND, I2C1 SDA/SCL) and the app reads the expander over I2C.
- No motorised lens, autofocus or optical zoom. The IMX219 has a fixed lens;
  "zoom" is a centre crop in software (1.0× / 1.5× / 2.0× / 3.0×).
- No hot shoe or filter thread. The lens ring is a 26 mm decorative/press-fit
  ring; a 37–46 mm filter adapter is a possible later remix because the ring is
  a separate part.
- No sealed battery compartment: the device stays intact and charges through
  its left-side USB-C2 port, which the open side frame exposes.
- The bottom-edge USB-A/USB-C1/Ethernet ports are covered by the base. The
  device can be lifted out by removing the rear bezel for full port access.
- The stock camera app, if installed, is not modified. CardCam Zero is a
  separate application; the physical panel only drives its own I2C reader.

## 5. Verification done here

- Every part exports as a watertight mesh (checked with trimesh).
- Every print STL fits the X2D 256 × 256 × 260 mm envelope with margin.
- The control deck, bezel, hood, screen opening and power-switch cut-out are
  placed from the measured front-cover geometry.
- The app has 79 passing tests, a deterministic screenshot demo, and a golden
  colour-chart fixture for all eight film looks.
- The app screen in the render is the real 320 × 170 screenshot, warped onto the
  modelled screen; it is a visualisation, not a photograph.

Not done here: printing, dry-fitting and running on hardware. The fit gauge and
the checklist in `docs/assembly.md` are the bridge to that step.
