#!/usr/bin/env python3
"""Draw the CardCam Zero MCP23017 control-panel wiring diagram.

A readable wiring aid built around net labels (not a formal EDA schematic).
Running it is deterministic.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 2200, 1320
BG = (251, 250, 247)
INK = (28, 27, 25)
MUTED = (110, 105, 97)
LINE = (70, 66, 60)
RED = (198, 40, 30)
ORANGE = (222, 128, 30)
BLACK = (30, 30, 30)
BLUE = (30, 86, 160)
GREEN = (32, 122, 72)
ACCENT = (214, 58, 40)
WHITE = (255, 255, 255)
FONT_CANDIDATES = {
    False: ["/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    True: ["/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


def font(size: int, bold: bool = False):
    for path in FONT_CANDIDATES[bold]:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def text(d, xy, s, size=20, fill=INK, bold=False, anchor="la"):
    d.text(xy, s, font=font(size, bold), fill=fill, anchor=anchor)


def box(d, xy, fill=None, outline=LINE, width=2, radius=9):
    d.rounded_rectangle(xy, radius=radius, outline=outline, width=width, fill=fill)


def net(d, x, y, label, color, anchor="la", size=17):
    """A short stub + net label."""
    d.line([x, y, x + 16, y], fill=color, width=3)
    text(d, (x + 24, y), label, size, color, anchor="lm", bold=True)


def main() -> int:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    text(d, (60, 40), "CardCam Zero — control panel wiring", 40, INK, True)
    text(d, (60, 94), "MCP23017 • 9 buttons • I²C bus 1 • address 0x20 • 3.3 V logic",
         21, MUTED)
    d.line([60, 130, W - 60, 130], fill=(212, 208, 200), width=2)

    # legend
    legend = [("5 V", RED), ("3.3 V", ORANGE), ("GND", BLACK),
              ("SDA", BLUE), ("SCL", GREEN)]
    for i, (name, color) in enumerate(legend):
        x = 1360 + i * 150
        d.line([x, 105, x + 40, 105], fill=color, width=5)
        text(d, (x + 48, 105), name, 17, MUTED, anchor="lm")

    # ------------------------------------------------------------------ EXT
    text(d, (60, 158), "Cardputer Zero EXT 2.54-14P", 23, INK, True)
    text(d, (60, 190), "top edge; J1 is the 4-pin connector on pins 4/6/8/10",
         16, MUTED)
    pins = [("1", "HAT_P0"), ("2", "5VIN"), ("3", "HAT_P1"), ("4", "GND"),
            ("5", "G22"), ("6", "5VOUT"), ("7", "G11"), ("8", "G2 / SDA"),
            ("9", "G10"), ("10", "G3 / SCL"), ("11", "G9"), ("12", "G14"),
            ("13", "G7"), ("14", "G15")]
    hx, hy, pw, ph = 60, 235, 112, 58
    for i, (num, name) in enumerate(pins):
        col, row = i % 2, i // 2
        x, y = hx + col * (pw + 10), hy + row * (ph + 8)
        used = num in {"4", "6", "8", "10"}
        box(d, (x, y, x + pw, y + ph),
            fill=(255, 244, 235) if used else WHITE,
            outline=ORANGE if used else (188, 183, 174),
            width=3 if used else 2)
        text(d, (x + 8, y + 5), num, 17, ACCENT if used else MUTED, True)
        text(d, (x + 8, y + 26), name, 14, INK)
    # used pins to net labels
    for num, label, color in [("4", "GND", BLACK), ("6", "5V", RED),
                              ("8", "SDA", BLUE), ("10", "SCL", GREEN)]:
        row = {"4": 1, "6": 2, "8": 3, "10": 4}[num]
        y = hy + row * (ph + 8) + ph // 2
        net(d, hx + 2 * pw + 14, y, label, color)
    text(d, (60, 760), "pin 1 (odd) / pin 2 (even)", 14, MUTED)
    text(d, (60, 786), "J1 order: GND • 5V • SDA • SCL", 15, MUTED, bold=True)

    # --------------------------------------------------------------- power
    text(d, (470, 158), "Power", 23, INK, True)
    lx, ly = 470, 235
    box(d, (lx, ly, lx + 270, ly + 125), fill=WHITE)
    text(d, (lx + 14, ly + 10), "AMS1117-3.3", 20, INK, True)
    text(d, (lx + 14, ly + 40), "IN 5 V → OUT 3.3 V", 16, MUTED)
    text(d, (lx + 14, ly + 66), "10 µF + 100 nF each rail", 14, MUTED)
    net(d, lx + 20, ly + 100, "5V", RED)
    net(d, lx + 155, ly + 100, "3V3", ORANGE)
    net(d, lx + 260, ly + 100, "GND", BLACK)
    # 3.3V rail up to the pull-ups
    d.line([lx + 155, ly, lx + 155, 205], fill=ORANGE, width=3)
    d.line([lx + 155, 214, 1030, 214], fill=ORANGE, width=3)
    text(d, (lx + 170, 195), "3.3 V rail", 15, ORANGE, True)

    # ------------------------------------------------------------ pull-ups
    text(d, (820, 158), "I²C pull-ups", 23, INK, True)
    text(d, (820, 184), "10 kΩ to 3.3 V (skip if on the module)", 15, MUTED)
    for i, (name, color) in enumerate([("SDA", BLUE), ("SCL", GREEN)]):
        x = 840 + i * 130
        d.line([x, 214, x, 255], fill=ORANGE, width=3)
        text(d, (x + 8, 235), "10k", 14, MUTED)
        pts = [(x, 255)]
        for k in range(6):
            pts.append((x + (11 if k % 2 == 0 else -11), 268 + k * 8))
        d.line(pts, fill=LINE, width=3)
        d.line([x, 315, x, 350], fill=color, width=3)
        text(d, (x, 365), name, 18, color, anchor="ma", bold=True)
    net(d, 1000, 214, "3V3", ORANGE)

    # ---------------------------------------------------------------- MCP
    mx, my, mw, mh = 520, 450, 580, 660
    box(d, (mx, my, mx + mw, my + mh), fill=WHITE, width=3, radius=14)
    text(d, (mx + 22, my + 16), "MCP23017", 30, INK, True)
    text(d, (mx + 22, my + 54), "DIP-28 • A0–A2 = GND → 0x20", 16, MUTED)
    text(d, (mx + 22, my + 78), "power + I²C on the left; buttons on the right", 14, MUTED)

    left = [("VDD", "9", "3V3", ORANGE), ("VSS", "10", "GND", BLACK),
            ("SDA", "13", "SDA", BLUE), ("SCL", "12", "SCL", GREEN),
            ("RESET", "18", "3V3", ORANGE), ("A0", "15", "GND", BLACK),
            ("A1", "16", "GND", BLACK), ("A2", "17", "GND", BLACK)]
    for i, (name, pin, netname, color) in enumerate(left):
        y = my + 118 + i * 38
        text(d, (mx + 18, y), name, 17, color, True, anchor="lm")
        text(d, (mx + 145, y), f"pin {pin}", 13, MUTED, anchor="lm")
        d.ellipse([mx - 3, y - 5, mx + 7, y + 5], fill=color)
        d.line([mx - 3, y, mx - 22, y], fill=color, width=3)
        text(d, (mx - 28, y), netname, 15, color, anchor="ra", bold=True)

    right = [("GPA0", "28", "shutter"), ("GPA1", "27", "zoom +"),
             ("GPA2", "26", "zoom −"), ("GPA3", "25", "preview"),
             ("GPA4", "24", "delete"), ("GPA5", "23", "up"),
             ("GPA6", "22", "down"), ("GPA7", "21", "left"),
             ("GPB0", "1", "right")]
    for i, (name, pin, action) in enumerate(right):
        y = my + 115 + i * 62
        text(d, (mx + mw - 18, y), name, 17, INK, True, anchor="rm")
        text(d, (mx + mw - 105, y), f"pin {pin}", 13, MUTED, anchor="rm")
        d.ellipse([mx + mw - 7, y - 5, mx + mw + 3, y + 5], fill=INK)
        sx, sy = 1415, y
        d.line([mx + mw + 3, y, sx - 6, sy], fill=LINE, width=2)
        # switch symbol
        d.ellipse([sx - 6, sy - 5, sx + 4, sy + 5], fill=BLACK)
        d.ellipse([sx + 58, sy - 5, sx + 68, sy + 5], fill=BLACK)
        d.line([sx + 2, sy - 12, sx + 56, sy - 20], fill=BLACK, width=3)
        d.line([sx + 2, sy + 12, sx + 56, sy - 20], fill=BLACK, width=3)
        d.line([sx + 66, sy, 1665, sy], fill=BLACK, width=3)
        text(d, (sx + 34, sy - 30), action, 18, INK, anchor="ma", bold=True)
        text(d, (sx - 22, sy), f"S{i+1}", 14, MUTED, anchor="ra")
    # ground rail
    d.line([1665, my + 100, 1665, my + 9 * 62 + 20], fill=BLACK, width=4)
    for i in range(9):
        y = my + 115 + i * 62
        d.line([1665, y, 1665, y], fill=BLACK, width=3)
    # ground symbol
    gy = my + 9 * 62 + 30
    d.line([1665, gy, 1665, gy + 22], fill=BLACK, width=3)
    for i, wv in enumerate([36, 22, 10]):
        d.line([1665 - wv, gy + 22 + i * 8, 1665 + wv, gy + 22 + i * 8],
               fill=BLACK, width=3)
    text(d, (1680, gy + 14), "GND", 17, BLACK, True)
    text(d, (mx + mw + 8, my + 640), "GPB1–GPB7 unused", 13, MUTED)

    # ---------------------------------------------------------------- notes
    ny = 1160
    d.line([60, ny - 18, W - 60, ny - 18], fill=(212, 208, 200), width=2)
    notes = [
        "Each switch goes between its MCP pin and GND. The app enables the internal pull-ups (GPPU = 0xFF); no switch resistors.",
        "The EXT header has no 3.3 V pin: power the panel from 5VOUT (pin 6) through the LDO. Never apply 5 V to SDA/SCL.",
        "I²C bus 1, address 0x20. SDA = EXT pin 8 (G2), SCL = EXT pin 10 (G3); 10 kΩ pull-ups to 3.3 V if the board has none.",
        "Power the Cardputer Zero off before (dis)connecting the EXT header — M5Stack Cap-interface hot-swap warning.",
        "Verify the panel with: i2cdetect -y 1  → 20. App wiring lives in app/cardcam/config.py (PANEL_BUS / PANEL_ADDRESS).",
    ]
    for i, line in enumerate(notes):
        y = ny + i * 30
        d.ellipse([80, y + 7, 88, y + 15], fill=ACCENT)
        text(d, (102, y), line, 18, INK)

    out = Path(__file__).with_name("panel-wiring.png")
    im.save(out, optimize=True)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
