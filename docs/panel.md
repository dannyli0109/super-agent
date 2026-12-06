# Control panel wiring (MCP23017)

The control deck has nine buttons: shutter, D-pad up/down/left/right, zoom +,
zoom −, preview and delete. They are read through an **MCP23017** 16-bit I²C
expander on the Cardputer Zero's **EXT 2.54-14P** header. There is no firmware
and no kernel driver: the app polls the expander over I²C.

![MCP23017 control-panel wiring](../hardware/panel-wiring.png)

The diagram is a wiring aid built around net labels; the table below is the
authoritative connection list.

## 1. EXT header connections

The EXT header is a 2 × 7, 2.54 mm male header on the top edge. Only four pins
are used; they are all in the even row and can be picked up with a 4-pin
2.54 mm female header (J1).

| J1 pin | EXT pin | Signal | Direction | Notes |
| --- | --- | --- | --- | --- |
| 1 | **4** | GND | — | common ground for the panel |
| 2 | **6** | 5VOUT | power | LDO input; 5 V, not 3.3 V |
| 3 | **8** | G2 / I²C1 SDA | data | 3.3 V logic |
| 4 | **10** | G3 / I²C1 SCL | clock | 3.3 V logic |

Pin 2 (5VIN) and the other header pins are not used. Pin 4 (GND) is the only
ground on the header; take all panel grounds back to it.

> The EXT 5VOUT is a 5 V output. It is **not** 3.3 V. The CM0's I²C pins are
> 3.3 V and are not 5 V tolerant.

## 2. Power

| Part | Connection |
| --- | --- |
| AMS1117-3.3 IN (pin 3) | EXT pin 6, 5VOUT; 10 µF + 100 nF to GND |
| AMS1117-3.3 OUT (pin 2, tab) | 3.3 V rail; 10 µF + 100 nF to GND |
| AMS1117-3.3 GND (pin 1) | GND |

The MCP23017, the I²C pull-ups and the switches all run at 3.3 V. The panel
draws only a few milliamps, well inside the EXT header's 5 V budget. Check the
3.3 V rail with a multimeter **before** connecting the panel to the device.

## 3. MCP23017 connections

DIP-28 pinout; A0/A1/A2 low gives address **0x20**.

| MCP pin | Name | Connect to | Notes |
| --- | --- | --- | --- |
| 9 | VDD | 3.3 V | 100 nF to GND |
| 10 | VSS | GND | |
| 12 | SCL | EXT pin 10 / G3 | 10 kΩ pull-up to 3.3 V |
| 13 | SDA | EXT pin 8 / G2 | 10 kΩ pull-up to 3.3 V |
| 15 | A0 | GND | address 0x20 |
| 16 | A1 | GND | |
| 17 | A2 | GND | |
| 18 | /RESET | 3.3 V via 10 kΩ | or tie to 3.3 V |
| 19, 20 | INTB, INTA | not connected | the app polls |
| 11, 14 | NC | not connected | |
| 28 | GPA0 | S1 → GND | **shutter** |
| 27 | GPA1 | S2 → GND | **zoom in** |
| 26 | GPA2 | S3 → GND | **zoom out** |
| 25 | GPA3 | S4 → GND | **preview / review** |
| 24 | GPA4 | S5 → GND | **delete** |
| 23 | GPA5 | S6 → GND | **D-pad up** |
| 22 | GPA6 | S7 → GND | **D-pad down** |
| 21 | GPA7 | S8 → GND | **D-pad left** (previous film) |
| 1 | GPB0 | S9 → GND | **D-pad right** (next film) |
| 2–8 | GPB1–GPB7 | not connected | spare inputs, ignored |

Each switch connects its MCP pin to **GND**; the app enables the MCP23017's
internal 100 kΩ pull-ups (`GPPU = 0xFF`). No external pull-up resistors are
needed on the switches. The I²C lines do need their 10 kΩ pull-ups to 3.3 V
unless the expander board already provides them.

## 4. Perfboard layout

The deck's electronics bay takes an **86 × 24 mm** piece of 2.54 mm perfboard
(cut from 10 × 15 cm stock). The nine switches sit at the deck's button
positions in the case coordinate system (X = 0 at the centre, Y = 0 at the
device back; the deck spans Y = −8 … +27):

| Button | Action | X (mm) | Y (mm) | MCP pin |
| --- | --- | --- | --- | --- |
| S1 | shutter | +38 | 15 | GPA0 (28) |
| S2 | zoom in | +22 | 17 | GPA1 (27) |
| S3 | zoom out | +22 | 7 | GPA2 (26) |
| S4 | preview | −40 | 20 | GPA3 (25) |
| S5 | delete | −40 | 4 | GPA4 (24) |
| S6 | up | −22 | 20 | GPA5 (23) |
| S7 | down | −22 | 4 | GPA6 (22) |
| S8 | left | −30 | 12 | GPA7 (21) |
| S9 | right | −14 | 12 | GPB0 (1) |

Place the MCP23017, the LDO, the capacitors and the 4-pin connector in the
middle of the board, away from the switches. The switch bodies are 6 × 6 mm
and seat against the underside of the deck's 2 mm top plate; the printed cap
necks pass through the deck's 6.4 mm holes and their 3.7 mm sockets sit on the
3.5 mm switch actuators. The board is pressed up by a 2 mm foam pad on the
deck bottom cover.

Suggested build order:

1. socket or chip first, then the LDO/caps/resistors, then the 4-pin connector,
   then the nine switches;
2. keep the I²C wires short and twisted with a ground return if the panel
   proves noisy;
3. label the J1 cable before plugging it in: **GND, 5V, SDA, SCL** in that
   order.

## 5. Software configuration

The app defaults match the diagram:

```python
# app/cardcam/config.py
PANEL_BUS = 1          # /dev/i2c-1
PANEL_ADDRESS = 0x20   # A0..A2 = GND
PANEL_DEBOUNCE_SECONDS = 0.020
PANEL_ACTIONS = ("shutter", "zoom_in", "zoom_out", "preview", "delete",
                 "up", "down", "left", "right")  # GPA0..GPA7, GPB0
```

On the device:

```bash
sudo apt install -y i2c-tools
sudo raspi-config nonint do_i2c 0        # enable I2C
sudo usermod -aG i2c "$USER"             # log out / back in
i2cdetect -y 1                           # expect 20 in the grid
cd app && python3 -m pip install smbus2
```

If the expander appears on another bus, change `PANEL_BUS` (or use
`i2cdetect -l` to find the CM0 bus). If you changed A0–A2, change
`PANEL_ADDRESS`.

The app opens the panel at startup. If `smbus2` is missing, `/dev/i2c-1` cannot
be opened, or nothing answers at 0x20, it logs the reason once and continues
keyboard-only. To test the panel by itself:

```bash
cd app
python3 - <<'PY'
import time
from cardcam.input import Panel
p = Panel.open()
print("panel ready at", hex(p.address))
while True:
    actions = p.poll()
    if actions:
        print([a.value for a in actions])
    time.sleep(0.02)
PY
```

Press each button once; you should see exactly one action per press, with no
repeat until release.

## 6. Safety and hot-swap

- **Power the Cardputer Zero off** before connecting or disconnecting the EXT
  header. M5Stack documents that Cap-interface modules must not be hot-swapped;
  the header carries 5 V and the I²C bus.
- Do not feed 5 V into SDA/SCL or into the MCP23017's I²C pins.
- Do not power the panel from both the EXT header and USB while soldering; use
  a bench supply or the device with the panel disconnected for first tests.
- The AMS1117 can get warm at high input voltages; the panel current is tiny,
  so a small SOT-223 part is fine. Keep it away from the battery.
- Insulate the perfboard's underside from the device's top edge; a layer of
  Kapton or hot glue over the solder joints is enough.

## 7. Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `i2cdetect` shows nothing at 0x20 | panel not powered; SDA/SCL swapped; A0–A2 not low; MCP in the wrong orientation; I²C not enabled; wrong bus |
| 0x20 appears but no buttons | IODIR/GPPU not configured (the app does it; check the app log); switch common not connected to GND |
| One button always pressed | switch pin shorted to GND or a solder bridge |
| Buttons work but some are swapped | switch wired to the wrong GPA/GPB pin; compare with the table |
| Random ghost presses | long unshielded cable, missing I²C pull-ups, or a loose J1; add the 10 kΩ pull-ups and shorten/twist the wires |
| Panel disappears after a while | 3.3 V rail dropping; check the LDO/caps; the EXT 5VOUT may be off |
