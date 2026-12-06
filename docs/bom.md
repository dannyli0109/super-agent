# Bill of materials

Prices are omitted on purpose; they change by region and vendor. The links are
starting points, not endorsements.

## 1. The computer and printer

| Qty | Part | Notes |
| --- | --- | --- |
| 1 | **M5Stack Cardputer Zero** (C154 / C154-V1) | The full version with the IMX219 camera, 32 GB microSD, 1750 mAh battery and 46-key keyboard. The Lite version has no camera and cannot use this design as a camera. |
| 1 | **Bambu Lab X2D** | 256 × 256 × 260 mm build volume; 0.4 mm nozzle. |
| 1 | microSD card | The standard Cardputer Zero includes 32 GB; the Lite needs one. The app runs from the device's OS card. |

References: <https://docs.m5stack.com/en/CardputerZero> ·
<https://bambulab.com/en/x2d>

## 2. Filament

| Qty | Part | Notes |
| --- | --- | --- |
| ~100 g | PLA Matte / PLA+ or PETG, **black** | front body, rear bezel, lens housing, hood, deck bottom, caps, gauge; include supports/brim |
| ~25 g | PLA Matte / PLA+ or PETG, **warm silver / light grey** | control deck, lens ring, shutter bezel |
| ~5 g | PLA, **red** | shutter cap (or paint a black cap) |

1.75 mm. The X2D can print two colours in one job; see
[print.md](print.md#3-plates-and-colours).

## 3. Control panel electronics

| Qty | Part | Notes |
| --- | --- | --- |
| 1 | **MCP23017** I²C expander, DIP-28 (`MCP23017-E/SP`) + 28-pin DIP socket | 3.3 V; A0–A2 to GND → address 0x20. A ready-made 3.3 V MCP23017 breakout works too, if its I²C pull-ups go to 3.3 V. |
| 1 | **AMS1117-3.3** LDO, SOT-223 | The EXT header has 5 V but no 3.3 V. Input from 5VOUT (pin 6). |
| 2 | 10 kΩ resistors | I²C pull-ups to 3.3 V (skip if the expander board already has them). |
| 1 | 10 kΩ resistor | RESET pull-up to 3.3 V. |
| 2 | 10 µF capacitors, ≥ 10 V | LDO input/output. |
| 2 | 100 nF capacitors | LDO and MCP23017 decoupling. |
| 9 | **6 × 6 × 5 mm through-hole tactile switches** | 3.5 mm round actuator; the printed caps have 3.7 mm sockets. |
| 1 | 4-pin 2.54 mm female header (or 4 × Dupont sockets) | Plugs onto EXT pins 4 / 6 / 8 / 10; order GND, 5V, SDA, SCL. |
| 1 | 86 × 24 mm piece of 2.54 mm perfboard | Cut from a 10 × 15 cm board; see [panel.md](panel.md). |
| — | 30 AWG wire / solder | For the point-to-point panel build. |
| 1 | `smbus2` Python package | `pip install smbus2` in the app venv; the panel reader is optional at runtime. |

Reference pinout: <https://docs.m5stack.com/en/CardputerZero#pinmap>

> **Do not** take 5 V to the MCP23017's I²C pins or to the CM0. The expander
> and the I²C pull-ups must be 3.3 V. The EXT 5VOUT is only the LDO input.

## 4. Mechanical hardware

| Qty | Part | Notes |
| --- | --- | --- |
| 1 | **1/4-20 UNC heat-set insert**, 6.4 mm OD × 8 mm long | Tripod socket, installed from the bottom of the base. |
| 2 | **M3 × 16 mm** self-tapping / thread-forming screws | Control deck into the front-body bosses. Pan or button head. |
| 4 | **M2.5 × 8 mm** self-tapping / thread-forming screws | Rear bezel into the four corner posts. |
| 4 | M2.5 washers (optional) | Under the bezel screw heads if the counterbores are deep. |
| 1 sheet | **1 mm closed-cell foam** (EVA/neoprene) | Four ~10 × 10 mm pads: device back, rear bezel lip, deck/PCB pad, base. |
| 1 | CA glue / epoxy | Lens housing to the front plate; lens ring; optional shutter bezel. |
| — | Masking tape / hot glue | Screen-hood friction fit if it feels loose. |

No screws go into the device and no holes are drilled in it. The device is
clamped between the printed front plate and the rear bezel.

## 5. Tools

- 2.0 mm and 2.5 mm drill bits (hand reaming of pilot holes), 2.5 mm hex key,
  small Phillips / hex drivers for the screws;
- soldering iron, solder, flush cutters, multimeter;
- heat-set insert tip or a flat soldering tip for the 1/4-20 insert;
- tweezers, CA glue, isopropyl alcohol;
- a computer with Bambu Studio and (optionally) OpenSCAD 2021+.

## 6. Substitutions and notes

- **MCP23017 module instead of a bare chip**: verify it is happy at 3.3 V and
  that its SDA/SCL pull-ups go to 3.3 V, not 5 V. Many modules include a 5 V
  regulator and 5 V pull-ups; in that case power the module from 5VOUT and add
  a 3.3 V level shifter, or remove/relocate the pull-ups. The bare-chip build
  in [panel.md](panel.md) avoids this ambiguity.
- **MCP23017 vs PCF8574**: one MCP23017 has 16 I/O, enough for all nine buttons
  plus spares. Two PCF8574s would also work but need two addresses and two
  chips.
- **Switches**: 6 × 6 × 5 mm is the common through-hole size. Taller switches
  will not fit the 12 mm deck; shorter ones need a thicker cap stem.
- **Tripod insert**: if your insert is 10 mm long, use a 6 mm spacer or trim
  it; the base is 9 mm thick and the insert is installed from the bottom.
- **Filament**: PETG is tougher for the deck hooks and the grip; PLA is
  stiffer and easier to print. Both work. Do not use a brittle silk PLA for
  the thin rear-bezel frame.
- **SD card**: the app and photos can live on the device's microSD. A 32 GB
  card is plenty; the app itself is a few MB.
