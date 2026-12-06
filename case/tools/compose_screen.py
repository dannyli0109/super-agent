#!/usr/bin/env python3
"""Composite a 320x170 CardCam UI screenshot onto the screen in a case render.

The screen quad is found from the flat blue screen colour used by the device
proxy in the OpenSCAD render.  The UI is warped with a homography so the
result is an honest perspective projection of the real UI screenshot onto the
modelled screen.  This is a visualisation, not a photograph.

Usage:
  python compose_screen.py raw_back.png app/screenshots/live_velvia.png raw_back_ui.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import ConvexHull


def find_quad(rgb: np.ndarray) -> list[tuple[int, int]]:
    r, g, b = (rgb[:, :, i].astype(int) for i in range(3))
    mask = (b > r + 20) & (b > 100) & (g > 80) & (r < 120)
    labels, n = ndimage.label(mask)
    if n == 0:
        raise SystemExit("no blue screen found")
    sizes = ndimage.sum(mask, labels, range(1, n + 1))
    m = labels == int(np.argmax(sizes)) + 1
    ys, xs = np.where(m)
    pts = np.column_stack([xs, ys])
    ConvexHull(pts)  # validate; exact corners come from the diagonal extremes
    s, d = xs + ys, xs - ys
    tl = (int(xs[np.argmin(s)]), int(ys[np.argmin(s)]))
    br = (int(xs[np.argmax(s)]), int(ys[np.argmax(s)]))
    tr = (int(xs[np.argmax(d)]), int(ys[np.argmax(d)]))
    bl = (int(xs[np.argmin(d)]), int(ys[np.argmin(d)]))
    return [tl, tr, br, bl]


def homography(src, dst) -> np.ndarray:
    a = []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.asarray(a, dtype=float))
    return vt[-1].reshape(3, 3)


def warp(ui: Image.Image, quad, size: tuple[int, int]) -> Image.Image:
    """Perspective-warp ``ui`` (source rect) onto the quad in ``size``."""
    w, h = size
    tl, tr, br, bl = quad
    src = [(0, 0), (ui.width, 0), (ui.width, ui.height), (0, ui.height)]
    H = homography(src, quad)          # source -> destination pixels
    Hi = np.linalg.inv(H)              # destination -> source
    xs = np.arange(w)
    ys = np.arange(h)
    xx, yy = np.meshgrid(xs, ys)
    p = np.stack([xx.ravel(), yy.ravel(), np.ones(xx.size)])
    q = Hi @ p
    u = (q[0] / q[2]).reshape(h, w)
    v = (q[1] / q[2]).reshape(h, w)
    # inside the destination quad?
    poly = Image.new("L", (w, h), 0)
    ImageDraw.Draw(poly).polygon(quad, fill=255)
    poly_np = np.asarray(poly) > 0

    uu = np.clip(u, 0, ui.width - 1.001)
    vv = np.clip(v, 0, ui.height - 1.001)
    x0 = np.floor(uu).astype(int)
    y0 = np.floor(vv).astype(int)
    fx = uu - x0
    fy = vv - y0
    arr = np.asarray(ui.convert("RGB"), dtype=np.float64)
    out = (
        arr[y0, x0] * (1 - fx)[..., None] * (1 - fy)[..., None]
        + arr[y0, np.minimum(x0 + 1, ui.width - 1)] * fx[..., None] * (1 - fy)[..., None]
        + arr[np.minimum(y0 + 1, ui.height - 1), x0] * (1 - fx)[..., None] * fy[..., None]
        + arr[np.minimum(y0 + 1, ui.height - 1), np.minimum(x0 + 1, ui.width - 1)]
        * fx[..., None] * fy[..., None]
    )
    out = np.clip(out, 0, 255).astype(np.uint8)
    res = np.zeros((h, w, 3), dtype=np.uint8)
    res[poly_np] = out[poly_np]
    alpha = (poly_np * 255).astype(np.uint8)
    img = Image.fromarray(res, "RGB").convert("RGBA")
    img.putalpha(Image.fromarray(alpha, "L"))
    return img


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    back = Image.open(sys.argv[1]).convert("RGB")
    ui = Image.open(sys.argv[2]).convert("RGB")
    if ui.size != (320, 170):
        raise SystemExit(f"UI must be 320x170, got {ui.size}")
    quad = find_quad(np.asarray(back))
    overlay = warp(ui, quad, back.size)
    out = back.convert("RGBA")
    out.alpha_composite(overlay)
    out.convert("RGB").save(sys.argv[3])
    print("screen quad", quad, "->", sys.argv[3])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
