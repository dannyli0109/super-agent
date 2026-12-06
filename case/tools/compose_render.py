#!/usr/bin/env python3
"""Composite an OpenSCAD white-background render onto a soft studio background.

Usage: python compose_render.py in.png out.png [--width 1600] [--height 1200]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def object_mask(rgb: np.ndarray) -> np.ndarray:
    """Return a boolean mask of the rendered object.

    OpenSCAD renders on a flat background (248,248,248 for the Tomorrow
    scheme).  Pixels connected to the image border and matching that background
    are removed; isolated background-coloured pixels inside the silhouette are
    filled in.
    """
    bg_color = rgb[0, 0].astype(np.int16)
    near_white = np.all(np.abs(rgb.astype(np.int16) - bg_color) <= 4, axis=2)
    labels, n = ndimage.label(near_white)
    if n == 0:
        return np.ones(rgb.shape[:2], dtype=bool)
    border = np.concatenate(
        [labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]
    )
    background_ids = set(int(v) for v in np.unique(border) if v != 0)
    bg = np.isin(labels, list(background_ids))
    mask = ~bg
    # Remove tiny speckles and close soft edges.
    mask = ndimage.binary_opening(mask, iterations=1)
    mask = ndimage.binary_closing(mask, iterations=1)
    mask = ndimage.binary_fill_holes(mask)
    return mask


def gradient(w: int, h: int, top=(246, 246, 243), bottom=(216, 217, 211)) -> Image.Image:
    t = np.linspace(0.0, 1.0, h)[:, None, None]
    top_a = np.array(top, dtype=np.float64)[None, None, :]
    bot_a = np.array(bottom, dtype=np.float64)[None, None, :]
    arr = (top_a * (1 - t) + bot_a * t) * np.ones((1, w, 1))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def compose(src: Path, dst: Path, width: int = 1600, height: int = 1200,
            margin: float = 0.075) -> None:
    im = Image.open(src).convert("RGB")
    rgb = np.asarray(im)
    mask = object_mask(rgb)
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise SystemExit(f"no object found in {src}")
    pad = int(max(xs.max() - xs.min(), ys.max() - ys.min()) * margin) + 20
    x0 = max(0, xs.min() - pad)
    x1 = min(im.width, xs.max() + pad + 1)
    y0 = max(0, ys.min() - pad)
    y1 = min(im.height, ys.max() + pad + 1)
    crop = im.crop((x0, y0, x1, y1))
    cmask = mask[y0:y1, x0:x1]

    # Fit into the canvas (leave a little more room at the bottom for shadow).
    avail_w = int(width * 0.92)
    avail_h = int(height * 0.86)
    scale = min(avail_w / crop.width, avail_h / crop.height)
    nw, nh = max(1, int(crop.width * scale)), max(1, int(crop.height * scale))
    crop = crop.resize((nw, nh), Image.LANCZOS)
    cmask_img = Image.fromarray((cmask * 255).astype(np.uint8)).resize(
        (nw, nh), Image.LANCZOS)

    canvas = gradient(width, height)
    px = (width - nw) // 2
    py = (height - nh) // 2 - int(height * 0.02)

    # soft contact shadow
    shadow = cmask_img.filter(ImageFilter.GaussianBlur(max(8, nw // 60)))
    shadow = shadow.point(lambda v: int(v * 0.42))
    sh = Image.new("L", (width, height), 0)
    sh.paste(shadow, (px + int(nw * 0.02), py + int(nh * 0.045)))
    black = Image.new("RGB", (width, height), (30, 28, 25))
    canvas = Image.composite(black, canvas, sh)

    # object with alpha from the mask
    obj = crop.convert("RGBA")
    obj.putalpha(cmask_img)
    canvas = canvas.convert("RGBA")
    canvas.alpha_composite(obj, (px, py))
    canvas.convert("RGB").save(dst, optimize=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=1200)
    args = ap.parse_args()
    compose(Path(args.src), Path(args.dst), args.width, args.height)
    return 0


if __name__ == "__main__":
    sys.exit(main())
