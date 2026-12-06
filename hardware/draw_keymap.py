#!/usr/bin/env python3
"""Draw the mechanical key-panel map (deterministic, no external assets)."""
from __future__ import annotations
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1420
BG = (250, 249, 246); INK = (28, 30, 33); MUTED = (95, 100, 106)
RED = (178, 34, 34); GREEN = (32, 110, 72); GREY = (226, 224, 218)
BLUE = (48, 104, 160)

FONT_DIRS = ["/System/Library/Fonts/Supplemental/",
             "/System/Library/Fonts/", "/Library/Fonts/"]
FONT_NAMES = {
    False: ["Arial.ttf", "Helvetica.ttc", "Arial Unicode.ttf"],
    True: ["Arial Bold.ttf", "Helvetica.ttc"],
}

def font(sz, bold=False):
    for d in FONT_DIRS:
        for name in FONT_NAMES[bold]:
            try:
                return ImageFont.truetype(d + name, sz)
            except OSError:
                continue
    return ImageFont.load_default()

img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
d.text((60, 36), "CardCam Zero · mechanical key panel (rear, schematic)",
       fill=INK, font=font(34, True))
d.text((60, 84), "No extra electronics: printed plungers press the Cardputer Zero's own keys.",
       fill=MUTED, font=font(20))

# rear of the case (94 x 58 mm) and device (84 x 54 mm), 10 px/mm
X0, Y0 = 330, 140
mm = 10
cx = X0 + 47 * mm
def px(x): return int(cx + x * mm)
def py(z): return int(Y0 + (54 - z) * mm)
# case rear bezel 94 x 58, with the device footprint inside
d.rounded_rectangle([X0, Y0, X0 + 940, Y0 + 580], 18, fill=(24, 25, 27))
d.rounded_rectangle([cx - 420, py(54), cx + 420, py(0)], 10,
                    outline=(58, 60, 64), width=2)
# screen 42.7 x 22.7 at z 28.55..51.25
d.rounded_rectangle([px(-21.35), py(51.25), px(21.35), py(28.55)], 8,
                    fill=(90, 138, 170), outline=(150, 190, 215), width=2)
d.text((px(0), py(40)), "320 × 170", fill=(235, 245, 250), font=font(18), anchor="mm")
# keyboard rows: number row (exposed) + 4 rows under the panel
for row_i, z in enumerate([34.0, 23.0, 16.5, 10.0, 3.5]):
    if row_i == 0:
        continue
    for c in range(11):
        x = -37.5 + c * 7.5
        fill = (52, 54, 58)
        if (x, z) in [(-22.5, 23.0), (-30.0, 16.5), (-22.5, 10.0), (-15.0, 16.5),
                      (30.0, 23.0), (37.5, 23.0), (22.5, 16.5), (30.0, 16.5)]:
            fill = (86, 90, 96)
        d.rounded_rectangle([px(x) - 31, py(z) - 12, px(x) + 31, py(z) + 12], 5,
                            fill=fill)
# key panel L-shape footprint
d.rounded_rectangle([px(-36), py(26), px(42), py(0)], 10, outline=BLUE, width=3)
d.text((px(-35), py(-1.2)), "key panel (M2 × 2)", fill=BLUE, font=font(15))
# caps
CAPS = [
    (-22.5, 23.0, "W\nup", "w"), (-30.0, 16.5, "A\nleft", "a"),
    (-22.5, 10.0, "Alt\ndown", "left alt"), (-15.0, 16.5, "D\nright", "d"),
    (30.0, 23.0, "O\nzoom −", "o"), (37.5, 23.0, "P\npreview", "p"),
    (22.5, 16.5, "K\nzoom +", "k"), (30.0, 16.5, "L\ndelete", "l"),
]
for x, z, label, key in CAPS:
    d.ellipse([px(x) - 32, py(z) - 32, px(x) + 32, py(z) + 32],
              fill=(34, 36, 40), outline=(140, 144, 150), width=2)
    d.text((px(x), py(z) - 2), label, fill=(232, 232, 230), font=font(13, True),
           anchor="mm", align="center")
# the S key is the centre of the cross; no cap
d.ellipse([px(-22.5) - 12, py(16.5) - 12, px(-22.5) + 12, py(16.5) + 12],
          outline=(150, 152, 156), width=1)
d.text((px(-22.5), py(16.5)), "S", fill=(160, 162, 166), font=font(11, True),
       anchor="mm")
# shutter (space key, bottom-right)
d.ellipse([px(37.5) - 64, py(3.5) - 64, px(37.5) + 64, py(3.5) + 64],
          fill=RED, outline=(120, 20, 20), width=3)
d.text((px(37.5), py(3.5)), "SHUTTER\nspace", fill=(255, 245, 245),
       font=font(16, True), anchor="mm", align="center")
# screws
for x, z in [(-33.0, 0.75), (41.0, 12.0)]:
    d.ellipse([px(x) - 9, py(z) - 9, px(x) + 9, py(z) + 9], outline=(210, 210, 205), width=2)
    d.line([px(x) - 6, py(z), px(x) + 6, py(z)], fill=(210, 210, 205), width=2)
# power switch
d.rounded_rectangle([px(24), py(52), px(35), py(43)], 3, outline=(160, 160, 155), width=2)
d.text((px(29.5), py(47.5)), "power", fill=(200, 200, 195), font=font(12), anchor="mm")
# legend
ly = 800
d.text((60, ly), "Key map", fill=INK, font=font(26, True))
rows = [
    ("Shutter", "space (bottom-right)", "app: space"),
    ("Zoom −", "O", "app: o"),
    ("Zoom +", "K", "app: k"),
    ("Preview", "P", "app: p"),
    ("Delete", "L", "app: l"),
    ("D-pad", "W / A / D + Alt (down)", "app: w / a / d / left alt"),
]
for i, (a, b, c) in enumerate(rows):
    yy = ly + 44 + i * 36
    d.text((60, yy), a, fill=INK, font=font(19, True))
    d.text((300, yy), b, fill=INK, font=font(19))
    d.text((640, yy), c, fill=GREEN, font=font(19))
# notes
nx = 900
d.text((nx, ly), "How it works", fill=INK, font=font(26, True))
notes = [
    "The 9 caps are captive in the 2 mm panel, which screws",
    "to the rear bezel over the lower keyboard with 2 × M2 × 5.",
    "Each cap has a flange under the panel and a stem that",
    "pushes the key below.  Trim each stem so it just touches",
    "the key at rest; the key's own spring returns the cap.",
    "No switch, PCB, I²C or firmware change: the app maps the",
    "keys shown above.  The S key is the cross centre (no cap);",
    "it still maps down on the keyboard.  The number row above",
    "the panel and the top edge (EXT/microSD) stay accessible.",
]
for i, t in enumerate(notes):
    d.text((nx, ly + 44 + i * 30), t, fill=MUTED, font=font(17))
d.text((60, H - 70), "CardCam Zero v0.2 mechanical controls · not a photograph · "
       "see docs/panel.md for the build details", fill=MUTED, font=font(15))
out = Path(__file__).resolve().parent / "keymap.png"
img.save(out)
print(out)
