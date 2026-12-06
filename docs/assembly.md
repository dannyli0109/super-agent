# Assembly

This build has **no electronics**: no soldering, no MCP23017, no wiring. The
only electrical parts are the Cardputer Zero itself and its IMX219 camera.
The nine printed caps press the built-in keys.

Parts: see [bom.md](bom.md). Print plan: see [print.md](print.md). Key-panel
detail: see [panel.md](panel.md).

Tools: 2 mm and 1.5 mm hex keys, a craft knife for the cap stems, CA glue or
epoxy, a clean cloth, the fit gauge.

---

## 1. Print and check the fit gauge

1. Print `case/stl/print/09_fit_gauge.stl` in the final profile.
2. Remove the brim, slide the Cardputer Zero into the gauge (screen/keyboard
   toward you). Check the 23.7 mm thickness clearance and the 4.2 mm corner
   radius. It should be snug but not forced.
3. If it is tight/loose, adjust `FIT_*` in `case/openscad/lib.scad`, re-export
   and reprint the gauge **before** the large parts.

## 2. Prepare the front body and lens

1. Deburr the lens bore, the lens-housing recess, the base and the top posts.
2. Test-fit the silver lens ring in the lens housing; it should press in by
   hand. Test-fit the housing's spigot in the front plate's recess.
3. Glue the **lens ring** into the **lens housing** with a thin ring of CA/epoxy.
   Keep the bore clear.
4. Glue the **lens housing** onto the front plate: the spigot into the recess,
   the bore concentric with the lens. Let it cure flat.
5. Check the 1/4-20 insert: heat-set or epoxy it into the base (6.4 × 8 mm).
   It should be flush with the base's outer face.

## 3. Place the device

1. Power the device **off**. Insert the microSD and charge it if needed.
2. Cut two thin foam pads (1–2 mm) for the front body's plate: one under the
   device's lower edge and one near the top, avoiding the lens bore, the
   screen and the ports.
3. Lay the Cardputer Zero into the front body with its **back** (lens side)
   against the front plate. The lens must sit in the housing bore; the screen
   and keyboard face up/out. The device's bottom edge sits on the base; the
   top edge is at the case's top.
4. Check the side clearance (0.3 mm), the screen position and the power switch
   before closing the bezel.

## 4. Close the rear bezel

1. Offer the **rear bezel** over the device: the screen opening over the
   screen, the keyboard opening over the keyboard, the power-switch opening
   over the switch, the four corner holes over the front-body posts.
2. Start the **4 × M2.5 × 8** screws by hand. Tighten in a cross pattern until
   the bezel seats; the rear bezel is 3 mm, so stop at the first firm contact.
3. Verify the screen is centred, the keyboard is not pinched, the power switch
   moves freely, and the device does not rock.

## 5. Insert the key caps

1. The **key panel** is a 78 × 26 × 2 mm plate with nine 6.2 mm holes and two
   countersunk M2 holes.
2. Push each of the **eight normal caps** (and the ninth shutter plunger)
   through the panel **from the inside**, head first. The Ø 6.5 flange stops
   under the plate; the cap is captive and can move ~0.5 mm.
3. The caps are intentionally left until the device is closed; do not trim the
   stems yet.
4. Put the panel on the rear bezel over the lower keyboard, aligning the two
   holes with the bezel's pilot holes. Start the **2 × M2 × 5** screws and
   snug them — do not crush the panel.
5. Fit the red **shutter cap** over the bottom-right plunger (the space key).
   It snaps onto the 6 mm head.

## 6. Trim and test the stems

1. Power **off**. Press each cap gently; it should move ~0.5–1 mm before it
   stops on the key, and the key must return fully when released.
2. If a cap bottoms out early (the key is held), remove it and trim its stem
   by 0.2–0.3 mm with the craft knife. Test again. Repeat in small steps —
   too short and the cap will not press the key.
3. The four direction caps (W/A/D/Alt), O/K/P/L and the shutter must each produce one distinct
   action. The keys under the panel's solid area must stay at rest.
4. Power on. Open the app. Test: shutter, D-pad (film/EV in live), zoom,
   preview, delete. The app behaves exactly as if the keys were typed.
5. Re-check after 10 minutes of use: no key held down, no cap popping out,
   no panel rocking.

## 7. Fit the screen hood

1. The hood is a friction fit around the screen's raised frame. Slide it on
   from the top/front; the open bottom and right side clear the screen and
   the power switch.
2. It should not touch the screen surface. Remove it for transport if you
   prefer.

## 8. Install and test the app

1. On the device (Raspberry Pi OS aarch64), install the app as described in
   [../app/README.md](../app/README.md).
2. `python3 -m cardcam --mock` first: the UI, the demo and the keys respond
   without a camera.
3. `python3 run.py --camera picamera2 --fullscreen` on the device. Confirm the
   IMX219 image, the 320×170 fullscreen fill and the keyboard events.
4. The app never opens I²C (`PANEL_ENABLED = False`); there is no panel to
   configure.
5. Take a few test shots; confirm the files land in `~/Pictures/CardCam`, the
   EXIF is present and review/delete work.
6. Optional: install a 1/4-20 tripod plate; the case's base has the insert.

## 9. Using the camera

- **Hold**: the grip is on the right-hand side of the front; the shutter is
  the big red cap at the rear's lower right. The D-pad is on the rear's left
  (the device's W/A/D + Alt; S is the centre), the zoom/preview/delete caps above the shutter.
- **Screen**: the app is a 320×170 landscape UI; the number row and the top
  edge (EXT/microSD) stay exposed.
- **Keyboard**: remove the two M2 screws and lift the key panel to type
  normally. The caps stay in the panel.
- **Charging / audio**: the left side is open; the bottom USB-C/audio ports
  are behind the base, so use the side/left access or remove the device.

## 10. Removing the device

1. Power off.
2. Remove the 2 × M2 key-panel screws and lift the panel/caps off.
3. Remove the 4 × M2.5 rear-bezel screws.
4. Lift the rear bezel away, then tilt the device out of the front body.
   Do not pull the lens through the housing; lift the device's top edge first.
5. The lens ring/housing and the insert stay with the case.

## Checklist

- [ ] Fit gauge comfortable (23.7 mm / 4.2 mm).
- [ ] Lens ring and housing glued concentric; no glue in the bore.
- [ ] Device seated, screen/keyboard/power switch aligned.
- [ ] 4 × M2.5 snug; no rocking or pinching.
- [ ] 9 caps captive; 2 × M2 snug.
- [ ] Each stem trimmed: key at rest, ~0.5–1 mm travel.
- [ ] Shutter cap snaps on; red cap does not rub the panel.
- [ ] Hood clears the screen and the power switch.
- [ ] App: mock, then picamera2 on device; all nine keys tested.
- [ ] Photos land on the SD; review/delete/trash works.

## Troubleshooting

| Problem | Cause / fix |
|---|---|
| A key is held down | Stem too long; trim 0.2 mm and retest. |
| A cap does nothing | Stem too short or the cap is off the key; check the key map. |
| Cap falls out | Flange damaged; reprint the cap; the panel's lip is small. |
| Panel rocks | Screws not seated or the keyboard opening has debris. |
| Device does not seat | Foam too thick, lens not in the bore, or a port is pinched. |
| Screen off-centre | Rear bezel not seated on the posts; loosen and re-align. |
| Camera image rotated | The case keeps the IMX219 orientation; see app/README's gaps. |

## Safety

- Power off before fitting or trimming the stems; the panel only presses keys.
- Do not force the device into the case; the 0.3 mm clearance is intentional.
- Keep the lens bore and the screen clean; do not use solvents on the display.
