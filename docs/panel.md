# Mechanical key panel

CardCam Zero v0.2 uses **no electronics**: nine printed caps in a 2 mm panel
press the Cardputer Zero's own keyboard keys. Each cap is a captive plunger;
the key's own spring returns it. The app maps the keys below, so there is no
firmware, driver, soldering or I²C.

![Key map](../hardware/keymap.png)

## Key map

| Control | Built-in key | App action | Cap head |
|---|---|---|---|
| Shutter | `space` (bottom-right) | take photo / confirm | 13 mm, red, big |
| D-pad up | `W` | up / EV + | 6 mm arrow |
| D-pad left | `A` | left / previous film | 6 mm arrow |
| D-pad down | `Alt` | down / EV − | 6 mm arrow (S is the cross centre) |
| D-pad right | `D` | right / next film | 6 mm arrow |
| Zoom − | `O` | zoom out | 6 mm minus |
| Zoom + | `K` | zoom in | 6 mm plus |
| Preview | `P` | review last shot | 6 mm play |
| Delete | `L` | move shot to trash | 6 mm trash |

The app's live/review maps include the aliases `o`, `k` and `l`; `space`,
`w/a/d` and `p` were already mapped. The cross's down cap presses the `Alt`
key, which the app maps through the new `left alt` alias; `S` still maps down
on the keyboard (with the panel off). The panel is simply a mechanical
keyboard overlay.

## Coordinates

Positions are in the case frame: **x** = width (device centre 0, +x = right
when looking at the front), **z** = height (device bottom 0). The panel is a
78 × 26 × 2 mm plate on the rear bezel's outer face (y = 26.1 … 28.1 mm).

| Cap | x (mm) | z (mm) |
|---|---|---|
| Shutter | 37.5 | 3.5 |
| W / up | −22.5 | 23.0 |
| A / left | −30.0 | 16.5 |
| Down (Alt) | −22.5 | 10.0 |
| S (cross centre, no cap) | −22.5 | 16.5 |
| D / right | −15.0 | 16.5 |
| O / zoom − | 30.0 | 23.0 |
| P / preview | 37.5 | 23.0 |
| K / zoom + | 22.5 | 16.5 |
| L / delete | 30.0 | 16.5 |

Panel screws: **(−33.0, 0.75)** and **(41.0, 12.0)**, 2 × M2 × 5 self-tapping.

The coordinates come from M5Stack's public Cardputer Zero front-cover model;
the keys are 7.5 mm apart in x. The four direction caps form a cross: W up,
A left, D right, Alt down; the S key is the centre of the cross and has no
hole or cap (it stays usable on the keyboard with the panel off). The caps
are deliberately small (6 mm heads) so they clear the 2 mm screen frame and
the adjacent keys. The stems are printed long on purpose — **trim them to
the real keys**.

## Cap design

Each normal cap (STL `04_key_caps.stl`) is:

- **head** Ø 6.0 × 3.0 mm above the panel;
- **neck** Ø 5.8 through the 2 mm panel;
- **flange** Ø 6.5 × 0.6 under the panel (captive — the head Ø 6.0 passes the
  6.2 hole from the inside, the flange does not);
- **stem** Ø 3.0 × 1.8 below the flange, trimmed to ~0.5–1 mm above the key.

The shutter is one normal plunger plus a separate **13 mm red cap** with a
6.1 mm socket that snaps over the plunger's head (`05_shutter_cap.stl`).

The panel has a 6.2 mm hole for each cap and two countersunk M2 holes. The
rear bezel has Ø 1.8 mm pilot holes at the screw positions.

## Build

1. Print `03_key_panel.stl` flat and the caps head-up. The shutter cap prints
   socket-down.
2. Push the nine normal caps through the panel **from the inside**, head
   first; the flange stops under the plate. The caps are captive.
3. Put the panel on the rear bezel over the lower keyboard; start the two
   M2 × 5 screws (do not overtighten — the bezel is 3 mm).
4. Fit the red shutter cap over the bottom-right plunger (the space key).
5. With the device installed and powered **off**, press each cap. Trim its
   stem with a craft knife until the key is just at rest and the cap moves
   ~0.5–1 mm before the key bottoms out. Remove material in small steps.
6. Power on, open the app, and test: shutter, D-pad, zoom, preview, delete.
   The app's UI responds exactly as if the keys were typed.

Do not glue the caps: they must float on the keys. The key spring returns
both the key and the cap.

## Keyboard access

The panel covers the lower keyboard (QWERTY/ASDF/ZXCV/space). The number row
and the top edge (EXT header, microSD) remain exposed. To type normally,
remove the two M2 screws and lift the panel off; the caps stay in the panel.
The top edge is open; the microSD is reachable without tools.

## Troubleshooting

| Symptom | Fix |
|---|---|
| A cap does nothing | Trim the stem a little more; check the cap is over the right key. |
| A key is held down | Stem too long — trim until the key rests fully up. |
| Cap pops out | The flange is worn/damaged; reprint the cap (0.1–0.15 mm lip). |
| Panel rocks | Check the two screws are seated and the keyboard opening is clear. |
| Wrong action | Check the key map; the app aliases are `o/k/l`, `space`, `w/a/d`, `left alt`, `p`. |

## Safety

The panel only presses keys; it carries no power. Power the device **off**
while fitting or trimming the stems, and do not force a cap if it binds — the
keyboard is part of the device.

See [print.md](print.md) and [assembly.md](assembly.md) for the full build.
