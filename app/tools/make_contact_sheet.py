#!/usr/bin/env python3
"""Build a 3x nearest-neighbour contact sheet from UI screenshots.

The demo calls :func:`build_contact_sheet`; the script can also be used on its
own after grabbing new screenshots.  Deliberately imports only Pillow.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from PIL import Image, ImageDraw, ImageFont

APP_ROOT = Path(__file__).resolve().parents[1]
FONT_PATH = APP_ROOT / "cardcam" / "assets" / "fonts" / "Silkscreen-Regular.ttf"
BG = (12, 12, 13)
PANEL = (18, 18, 18)
TEXT = (238, 231, 216)
DIM = (150, 143, 130)
FAINT = (86, 82, 75)
ACCENT = (227, 66, 44)


def _font(size: int):
    try:
        return ImageFont.truetype(str(FONT_PATH), size)
    except (OSError, ValueError):
        return ImageFont.load_default()


def _label(name: str) -> str:
    stem = Path(name).stem
    return stem.replace("_", " ").upper()


def build_contact_sheet(
    images: Sequence[Path],
    out_path: Path,
    *,
    scale: int = 3,
    columns: int = 3,
) -> Path:
    """Tile screenshots at ``scale``x nearest-neighbour and write a PNG sheet."""
    if scale < 1:
        raise ValueError("scale must be >= 1")
    if columns < 1:
        raise ValueError("columns must be >= 1")
    paths = [Path(p) for p in images if Path(p).is_file()]
    if not paths:
        raise ValueError("no screenshots to place on the contact sheet")

    opened: List[Image.Image] = []
    try:
        for path in paths:
            with Image.open(path) as image:
                opened.append(image.convert("RGB"))
        tile_w = max(image.width for image in opened) * scale
        tile_h = max(image.height for image in opened) * scale
        header_h = 60
        margin = 24
        gap = 14
        caption_h = 24
        rows = (len(opened) + columns - 1) // columns
        sheet_w = margin * 2 + columns * tile_w + (columns - 1) * gap
        sheet_h = header_h + rows * (tile_h + caption_h) + (rows - 1) * gap + margin

        sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
        draw = ImageDraw.Draw(sheet)
        draw.fontmode = "1"
        title_font = _font(16)
        small_font = _font(8)
        label_font = _font(10)
        draw.text((margin, 12), "CARDCAM ZERO", font=title_font, fill=TEXT)
        draw.text(
            (margin + 2, 36),
            "320 x 170  /  MOCK SCENE  /  3x NEAREST-NEIGHBOUR",
            font=small_font,
            fill=DIM,
        )
        draw.rectangle(
            (margin, 50, sheet_w - margin, 51), fill=(58, 52, 45)
        )
        draw.rectangle((margin, 50, margin + 70, 51), fill=ACCENT)
        draw.text(
            (sheet_w - margin - 82, 12),
            "CARDCAM ZERO",
            font=small_font,
            fill=FAINT,
        )

        for index, (path, image) in enumerate(zip(paths, opened)):
            row, col = divmod(index, columns)
            x = margin + col * (tile_w + gap)
            y = header_h + row * (tile_h + caption_h + gap)
            tile = image.resize((tile_w, tile_h), Image.NEAREST)
            sheet.paste(tile, (x, y))
            draw.rectangle((x, y, x + tile_w - 1, y + tile_h - 1), outline=(55, 50, 44))
            draw.text((x, y + tile_h + 7), _label(path.name), font=label_font, fill=DIM)
            draw.rectangle(
                (x + tile_w - 44, y + tile_h + 9, x + tile_w - 40, y + tile_h + 12),
                fill=ACCENT,
            )
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out, format="PNG", optimize=True)
    finally:
        for image in opened:
            image.close()
    return out


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="*", help="screenshot PNGs (default: screenshots/*.png)")
    parser.add_argument("--out", default=None, help="output contact sheet PNG")
    parser.add_argument("--scale", type=int, default=3, help="nearest-neighbour scale (default 3)")
    parser.add_argument("--columns", type=int, default=3, help="columns (default 3)")
    args = parser.parse_args(argv)

    shots_dir = APP_ROOT / "screenshots"
    if args.images:
        images = [Path(p) for p in args.images]
    else:
        images = sorted(
            p
            for p in shots_dir.glob("*.png")
            if p.name not in {"contact_sheet.png", "captured.png"}
        )
    if not images:
        parser.error("no screenshots found")
    out = Path(args.out) if args.out else shots_dir / "contact_sheet.png"
    result = build_contact_sheet(images, out, scale=args.scale, columns=args.columns)
    print(f"wrote {result} ({len(images)} tiles at {args.scale}x)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
