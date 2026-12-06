# Assembly

![Exploded view of the printed parts](../case/renders/exploded.png)

Print the parts first ([print.md](print.md)), then follow these steps. The
whole assembly is reversible except for the glued lens housing/ring; no holes
are drilled in the Cardputer Zero.

## Tools and consumables

- 2.0 mm and 2.5 mm hex/Phillips drivers for M2.5 and M3 screws;
- flush cutters, 2.0 mm / 2.5 mm drill bits for hand-reaming pilot holes;
- soldering iron for the panel and the 1/4-20 insert;
- CA glue or epoxy, isopropyl alcohol, cotton buds;
- 1 mm foam sheet, scissors;
- multimeter;
- the printed fit gauge.

## 0. Pre-flight

1. Print `10_fit_gauge.stl` first. Slide the Cardputer Zero's bottom edge
   through the 23.7 mm slot and check the 4.2 mm corner notch. It should be a
   light sliding fit, not tight. If it binds, measure the device and adjust
   the parameters before printing the front body.
2. Test-fit the lens ring in the lens housing and the button caps in the deck.
   A few strokes with a file are normal; the parts should not need force.
3. Check the three screw types: 4 × M2.5 × 8 (rear bezel), 2 × M3 × 16 (deck),
   1 × 1/4-20 insert (base).

## 1. Lens housing and ring

1. Clean the front plate's lens recess and the housing's spigot.
2. Dry-fit the housing: the spigot goes into the 24 mm recess, the 20 mm bore
   lines up with the plate's hole.
3. Put three small dots of CA/epoxy on the spigot (not in the bore), press the
   housing home and hold for a minute. Wipe any squeeze-out immediately.
4. Press the lens ring into the housing's 26 mm recess. If it is loose, use two
   small drops of glue on the **outside** of the ring, never inside.
5. Look through the bore from the front: it should be clear, round and free of
   glue strings. A rolled paper cone is a safe cleaner.

## 2. Base and tripod insert

1. From the bottom of the base, press the 1/4-20 heat-set insert into its
   8 mm hole with a soldering iron at ~220 °C. Keep it flush with the bottom
   face and straight.
2. Let it cool, then thread a 1/4-20 screw in and out to clear any plastic.
3. Put two small foam pads on the front plate where the device's back rests
   (top-left and bottom-right corners, away from the lens and the battery
   bulge). They should be about 10 × 10 × 1 mm.

## 3. Rear bezel

1. Cut four foam pads for the rear bezel's inner lip: top-left, top-right,
   bottom-left, bottom-right of the screen/keyboard opening.
2. Leave the bezel aside until the device is in the front body.

## 4. Control panel

1. Build the panel as described in [panel.md](panel.md). Test the 3.3 V rail
   and `i2cdetect -y 1` **before** connecting it to the device.
2. Power the Cardputer Zero **off**.
3. Plug the 4-pin J1 connector onto EXT header pins **4, 6, 8, 10** (GND, 5V,
   SDA, SCL, in that order). The header is on the top edge under the deck.
4. Route the four-wire cable through the deck-bottom cable opening and plug it
   into the panel board.
5. Put the panel board on the deck bottom cover with a 2 mm foam pad under it.
   The nine switches must pass through the deck's 6.4 mm holes and sit against
   the underside of the top plate.
6. Snap the deck bottom cover into the deck; the board is now held between the
   foam and the switch bodies. Fit the nine caps; the shutter cap is the red
   16 mm one, the two 9 mm caps next to it are zoom +/−, the four arrow caps
   are the D-pad, and the two round caps at the left are preview and delete.
7. Glue the shutter bezel around the shutter hole (optional but neat).

> Do not connect or disconnect the EXT header with the device powered on.
> M5Stack explicitly warns against hot-swapping Cap-interface modules.

## 5. Device into the front body

1. Check that the base's port clearance pocket and the front plate are clean.
2. Lower the Cardputer Zero into the front body: its **back** against the
   front plate, its **bottom edge** on the base, its **top edge** toward the
   lens, the screen/keyboard facing up/back. The two lower corner posts should
   sit outside the device's bottom corners.
3. Check the lens alignment: looking from the front, the IMX219 lens should be
   centred in the 20 mm bore. If it is off by more than ~1 mm, stop and check
   `LENS_Z` / `LENS_X` in `case/openscad/lib.scad`; do not force anything.
4. The device should sit flat with the foam pads compressing slightly. The
   bottom-edge ports are hidden by the base; that is intentional (charge on the
   left side, data by removing the bezel).

## 6. Close the rear bezel

1. Slide the rear bezel over the device's front: the screen frame around the
   screen, the keyboard window over the keys, the power-switch cut-out over the
   switch, the four corner holes over the posts.
2. Start the four M2.5 × 8 screws by hand. Tighten in a diagonal pattern until
   the bezel just touches the device front; the foam pads supply the clamp.
   Stop if the screen frame starts to distort. Do not overtighten: the posts
   are printed plastic.
3. Check that the keyboard keys do not rub on the window edges, that the screen
   is not covered, and that the power switch can move fully.

## 7. Control deck

1. Plug the panel cable into the board if it is not already connected.
2. Hook the deck's two rear ears under the rear bezel's top ribs: lower the
   deck's rear edge first, then tilt the front down.
3. The deck's front screw holes should line up with the two bosses on the front
   body. Start 2 × M3 × 16 screws by hand and tighten gently. The deck should
   not rock; if it does, check that the rear ears are fully under the ribs.
4. Fit the screen hood over the screen frame: it slides on from the rear and is
   open at the bottom/right. It should not touch the power switch.

## 8. App and first test

```bash
# on the device
cd app
. .venv/bin/activate
python3 -m cardcam --fullscreen
```

The app starts in live view. Check, in this order:

1. the preview appears and the sidebar shows `PROVIA`, `4:3`, `ZOOM 1.0X`,
   `EV +0.0`;
2. press the shutter: a white flash and `SAVED` appear, and a JPEG is written
   under `~/Pictures/CardCam`;
3. press **preview** (or the round left cap) to review; **D-pad left/right**
   changes the photo in review; **preview** returns to live;
4. press **delete** twice within 3 seconds in review: the file moves to
   `.trash` and the next photo is shown;
5. press **zoom +/−** and watch the sidebar change 1.0 → 1.5 → 2.0 → 3.0;
6. D-pad **left/right** in live view cycles the film look and shows the toast;
   D-pad **up/down** changes EV;
7. open the film picker from the keyboard (`F`), choose a look with `1`–`8`;
8. the keyboard `6`/`Enter` also fires the shutter, and `5`/`7` zoom — a useful
   fallback if the panel is not fitted.

If the panel is not detected, the app logs one line and runs keyboard-only; see
[panel.md](panel.md#7-troubleshooting).

## 9. Removing the device

1. Power off.
2. Remove the two deck screws, lift the front of the deck and slide it off the
   rear ribs; unplug the panel cable.
3. Remove the four rear-bezel screws and lift the bezel off.
4. Lift the device out. Do not pull it by the lens or the keyboard.

The **microSD** and the EXT header are under the deck; the device must come out
for the bottom-edge USB-A/USB-C1/Ethernet ports. Charging (USB-C2), audio and
the USB host/slave switch are exposed on the open left side.

## 10. Checks before calling it done

- [ ] lens bore clear; no glue on the glass;
- [ ] all nine caps move freely and return; each one fires exactly once;
- [ ] screen fully visible, no pressure marks;
- [ ] power switch moves fully on/off;
- [ ] charging cable inserts in USB-C2 without removing the case;
- [ ] tripod screw engages at least 4 full turns;
- [ ] screen hood clears the power switch and the top keyboard row;
- [ ] deck screws and bezel screws snug, not stripped;
- [ ] photos and EXIF written; delete-to-trash works;
- [ ] the device does not rattle when shaken gently.

## 11. Troubleshooting

| Problem | Fix |
| --- | --- |
| Device binds in the front body | sand the four corner posts and the base's front edge; check the fit gauge first |
| Rear bezel will not seat | check the screen frame is not over the screen; check the foam pads are not bunching; do not force the screws |
| Deck rocks | the rear ears are not under the bezel ribs; loosen the front screws, re-hook, retighten |
| Deck sits too high | the panel board or cable is pinched; re-seat the bottom cover |
| Shutter/button sticks | ream the cap neck or the deck hole lightly; check the switch is square |
| Lens ring loose | two small drops of CA on the outside; do not glue the aperture |
| Tripod insert pulls out | the hole was over-cored; re-glue with epoxy or use a larger insert |
| Panel not found | 3.3 V rail, A0–A2, SDA/SCL order, J1 orientation, `i2cdetect -y 1` |
| Ghost button presses | I²C pull-ups, cable length, bad ground; see [panel.md](panel.md) |
| Screen hard to see outdoors | fit the screen hood; it shades the panel, not the lens |
