# Printing on the Bambu Lab X2D

All parts fit the X2D's **256 × 256 × 260 mm** build volume. The largest part
is the front body at **110 × 36.5 × 65 mm**; the deck is
**108 × 37.5 × 16.3 mm**. The STLs in `case/stl/print/` are already oriented
with their lowest point at **Z = 0**; do not let the slicer re-orient them.

> Print the fit gauge first. It takes about ten minutes and can save a
> five-hour front-body print.

## 1. Material and profile

| Setting | Recommendation |
| --- | --- |
| Printer | Bambu Lab X2D, 0.4 mm nozzle |
| Filament | PLA Matte / PLA+ or PETG, 1.75 mm |
| Colours | black body, warm-silver deck/ring, red shutter (see §4) |
| Layer height | 0.20 mm (0.16 mm for the button caps) |
| First layer | 0.20–0.25 mm, 0.4 mm line width |
| Walls | 3 perimeters (1.2 mm) |
| Top / bottom | 4 / 4 layers |
| Infill | 15 % gyroid |
| Supports | tree/auto, only where listed in §3 |
| Bed | textured PEI, 60 °C PLA / 80 °C PETG |
| Brim | 5 mm on the front body, none elsewhere |

The case is mostly thin walls and a few structural bosses. Three perimeters
are enough; do not use lightning infill for the front body or the deck, because
the deck's top plate and the front posts are small and benefit from a few solid
layers.

## 2. Part list and orientation

| # | STL | Print orientation | Supports | Notes |
| --- | --- | --- | --- | --- |
| 01 | `01_front_body.stl` | standing on the base, as exported | yes: upper corner posts, deck bosses, grip undersides | the long print; add a 5 mm brim |
| 02 | `02_rear_bezel.stl` | inner face on the bed, screen frame up | no | four counterbores on top |
| 03 | `03_control_deck.stl` | top face down (button holes on the bed) | small: rear hook ears, strap lugs | the cavity opens upwards |
| 04 | `04_deck_bottom.stl` | base on the bed, snap lip up | no | closes the deck |
| 05 | `05_lens_housing.stl` | front face on the bed, bore vertical | no | print black; the bore must stay clean |
| 06 | `06_lens_ring.stl` | flat on either face | no | print silver; 0.16 mm layers look good |
| 07 | `07_shutter_bezel.stl` | flat | no | print silver/red |
| 08 | `08_button_caps.stl` | necks down, icons up | no | 0.16 mm; split objects for the red shutter |
| 09 | `09_screen_hood.stl` | on its side, U opening sideways | no | print black |
| 10 | `10_fit_gauge.stl` | flat | no | print first; any colour |

### Front body supports

The front body is a 2.5D part: standing on the base, the front plate is a
vertical wall, the grips and the corner posts stick out along Y. Only three
places need support:

1. under the **two upper corner posts** (`x = ±44.5`, `z ≈ 49.5 … 53.5`);
2. under the **two deck bosses** on the front face (`z = 50 … 56`);
3. under the **underside of both grips** (`z ≈ 6`).

Use tree supports and set the support style to **tree (auto)** with
"supports only from the build plate" so the case interior stays clear. If your
slicer wants to support the 20 mm lens bore, check that the bore is actually
part of the separate lens housing — it is; the front body only has the 20 mm
hole through its 3 mm plate, which prints as a short bridge.

### Deck supports

The deck is printed **top face down**, so the button holes, shutter collar
opening and front notch are open to the bed. The two rear hook ears and the
side strap lugs are the only overhangs; paint tree supports on those four small
areas (or let auto-support find them). Keep supports out of the button holes
and the camera cable opening.

### Rear bezel, hood, caps, ring

All four print flat with no supports:

- rear bezel: inner face down; the screen frame rises 5 mm; the keyboard and
  screen openings are through-holes;
- hood: on its side so the U cross-section is on the bed; 18 mm tall;
- button caps: necks down, icons up; the 3.7 mm switch socket is a blind hole
  from the bed;
- lens housing/ring and shutter bezel: flat, bore/face up.

## 3. Plates and colours

The X2D has two nozzles, so two colours per plate are possible. A simple plan:

**Plate 1 — black (with supports)**
`01_front_body`, `02_rear_bezel`, `05_lens_housing`, `09_screen_hood`,
`04_deck_bottom`, `08_button_caps` (all except the shutter), `10_fit_gauge`.

**Plate 2 — warm silver**
`03_control_deck`, `06_lens_ring`, `07_shutter_bezel`.

**Plate 3 — red**
the shutter cap (split `08_button_caps` into objects in Bambu Studio and move
the 16 mm shutter cap to this plate), or do a filament swap at the top of the
shutter cap.

If you only have one colour, print everything in black and use the silver deck
as a contrast: it is the single part that most changes the look. The shutter
cap can be painted.

## 4. Estimated material

The solid part volumes are about 75 cm³ in total:

| Part | Volume (cm³) |
| --- | --- |
| front body | 39.8 |
| control deck | 10.0 |
| deck bottom | 7.4 |
| rear bezel | 6.6 |
| lens housing | 2.8 |
| button caps | 2.0 |
| screen hood | 1.6 |
| lens ring | 0.6 |
| shutter bezel | 0.1 |
| fit gauge | 3.7 |

With 3 walls and 15 % gyroid, expect roughly **55–75 g** of filament plus
supports and brim. Buy a 250 g spool if you are unsure. The front body is the
long print; the whole set is roughly half a day on a 0.4 mm nozzle. Use your
slicer's estimate rather than these numbers for planning.

## 5. Post-processing

1. Remove the tree supports with flush cutters; pay attention to the two deck
   bosses and the upper posts.
2. Test the **fit gauge** against the device edge before anything else.
3. Ream the four M2.5 pilot holes and the two M3 pilot holes with a 2.0 mm /
   2.5 mm drill **by hand** if the screws feel tight. Self-tapping screws in
   PLA strip easily; stop when the head touches the part.
4. Install the 1/4-20 heat-set insert in the base from the bottom at
   ≈ 220 °C, flush with the bottom face.
5. Test-fit the lens ring in the housing; if it is loose, use two small drops
   of CA glue, not a flood — the ring is cosmetic and the bore must stay clear.
6. Check that the deck's rear hooks clear the rear bezel ribs before final
   assembly; a few strokes with a file on the hook's top face is normal.

## 6. Print pitfalls

- **Warping**: the front body is 110 mm wide; use a brim and keep the chamber
  closed for PETG.
- **Stringing in the lens bore**: the lens housing prints face-down with the
  bore vertical, so there should be no supports inside. If stringing occurs,
  clean the bore with a 20 mm drill bit **by hand** or a rolled paper cone.
- **Deck top plate**: if the first layer of the deck is not perfect, the button
  caps will sit unevenly. Re-print the deck rather than sanding the button
  holes out of round.
- **Button cap fit**: the 6.4 mm holes in the deck and the 6.0 mm cap necks
  leave 0.2 mm per side. If your printer over-extrudes, ream the caps' necks
  slightly (not the deck holes).
- **Threads**: the rear bezel screws go into 4 × 4 mm posts. Do not overtighten;
  the foam pads provide the clamping force, not screw torque.
