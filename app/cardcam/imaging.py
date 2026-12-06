"""Imaging helpers: RGB/PIL conversion, cover crops, zoom, EV, JPEG+EXIF.

Pure NumPy/Pillow; safe to import on a desktop.  Nothing here touches the
camera or the display.
"""

from __future__ import annotations

import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np
from PIL import Image

from . import config, films

Size = Tuple[int, int]

# EXIF tag numbers (Pillow accepts integer tag ids).
TAG_MAKE = 271
TAG_MODEL = 272
TAG_SOFTWARE = 305
TAG_DATETIME = 306
TAG_DATETIME_ORIGINAL = 36867
TAG_DATETIME_DIGITIZED = 36868
TAG_EXIF_VERSION = 36864
TAG_EXPOSURE_BIAS = 37380
TAG_FOCAL_LENGTH = 37386
TAG_USER_COMMENT = 37510
TAG_COLOR_SPACE = 40961
TAG_FOCAL_LENGTH_35MM = 41989

_PHOTO_FILM_RE = re.compile(r"Film:\s*([^|]+)")


# ---------------------------------------------------------------------------
# Conversion and geometry
# ---------------------------------------------------------------------------
def rgb_to_pil(rgb: np.ndarray) -> Image.Image:
    """Convert an ``(H, W, 3)`` uint8 array to an RGB PIL image."""
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("expected an (H, W, 3) RGB array")
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0.0, 1.0)
        if np.issubdtype(arr.dtype, np.floating):
            arr = np.round(arr * 255.0)
        arr = arr.astype(np.uint8)
    return Image.fromarray(arr)


def pil_to_rgb(image: Image.Image) -> np.ndarray:
    """Convert a PIL image to an ``(H, W, 3)`` uint8 RGB array."""
    return np.asarray(image.convert("RGB"), dtype=np.uint8)


def fit_cover(image: Image.Image, size: Size, resample: int = Image.LANCZOS) -> Image.Image:
    """Center-crop to the target aspect ratio and resize (no letterboxing)."""
    target_w, target_h = size
    if target_w <= 0 or target_h <= 0:
        raise ValueError("target size must be positive")
    src_w, src_h = image.size
    scale = max(target_w / src_w, target_h / src_h)
    crop_w = min(src_w, max(1, int(round(target_w / scale))))
    crop_h = min(src_h, max(1, int(round(target_h / scale))))
    left = (src_w - crop_w) // 2
    top = (src_h - crop_h) // 2
    return image.crop((left, top, left + crop_w, top + crop_h)).resize(
        (target_w, target_h), resample
    )


def fit_contain(
    image: Image.Image,
    size: Size,
    background: Tuple[int, int, int] = (0, 0, 0),
) -> Image.Image:
    """Letterbox an image into ``size`` on a solid background."""
    target_w, target_h = size
    copy = image.convert("RGB").copy()
    copy.thumbnail((target_w, target_h), Image.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), background)
    canvas.paste(copy, ((target_w - copy.width) // 2, (target_h - copy.height) // 2))
    return canvas


def zoom_crop(image: Image.Image, zoom: float, target_size: Optional[Size] = None) -> Image.Image:
    """Center-crop by a digital zoom factor, optionally resizing to target."""
    zoom = max(1.0, float(zoom))
    src_w, src_h = image.size
    crop_w = max(1, int(round(src_w / zoom)))
    crop_h = max(1, int(round(src_h / zoom)))
    left = (src_w - crop_w) // 2
    top = (src_h - crop_h) // 2
    cropped = image.crop((left, top, left + crop_w, top + crop_h))
    if target_size is not None:
        cropped = cropped.resize(target_size, Image.LANCZOS)
    return cropped


# ---------------------------------------------------------------------------
# Exposure
# ---------------------------------------------------------------------------
def apply_exposure(rgb: np.ndarray, ev: float) -> np.ndarray:
    """Apply an EV gain in linear light (mock exposure simulation)."""
    arr = np.asarray(rgb)
    if not np.isfinite(ev) or abs(ev) < 1e-6:
        return arr.astype(np.uint8, copy=True) if arr.dtype == np.uint8 else arr
    if arr.dtype != np.uint8:
        raise ValueError("apply_exposure expects uint8 RGB")
    floats = arr.astype(np.float32) / 255.0
    linear = films.srgb_to_linear(floats) * np.float32(2.0 ** float(ev))
    out = films.linear_to_srgb(np.clip(linear, 0.0, 1.0))
    return np.round(out * 255.0).astype(np.uint8)


# ---------------------------------------------------------------------------
# Formatting helpers used by the UI
# ---------------------------------------------------------------------------
def format_ev(ev: float) -> str:
    """Format EV as ``+0.5`` / ``-0.0``? (negative zero is normalised)."""
    value = 0.0 if abs(ev) < 1e-9 else float(ev)
    return f"{value:+.1f}"


def format_zoom(zoom: float) -> str:
    """Format zoom as ``1.0x``."""
    return f"{float(zoom):.1f}x"


# ---------------------------------------------------------------------------
# JPEG + EXIF, atomically
# ---------------------------------------------------------------------------
def build_exif(
    *,
    when: datetime,
    film: str,
    zoom: float,
    ev: float,
    make: str = config.CAMERA_MAKE,
    model: str = config.CAMERA_MODEL,
    software: str = config.SOFTWARE,
) -> Image.Exif:
    """Build the EXIF block described in the product brief."""
    exif = Image.Exif()
    stamp = when.strftime("%Y:%m:%d %H:%M:%S")
    comment = f"Film: {film} | Zoom: {zoom:.1f}x | EV: {ev:+.1f}"
    exif[TAG_MAKE] = make
    exif[TAG_MODEL] = model
    exif[TAG_SOFTWARE] = software
    exif[TAG_DATETIME] = stamp
    exif[TAG_DATETIME_ORIGINAL] = stamp
    exif[TAG_DATETIME_DIGITIZED] = stamp
    exif[TAG_EXIF_VERSION] = b"0232"
    exif[TAG_USER_COMMENT] = b"ASCII\x00\x00\x00" + comment.encode("ascii", "replace")
    exif[TAG_FOCAL_LENGTH] = (304, 100)  # 3.04 mm
    exif[TAG_FOCAL_LENGTH_35MM] = int(config.FOCAL_LENGTH_35MM)
    exif[TAG_EXPOSURE_BIAS] = (int(round(ev * 6)), 6)  # 1/6 stop rational
    exif[TAG_COLOR_SPACE] = 1
    return exif


def save_jpeg_with_exif(
    path: Union[str, Path],
    rgb: np.ndarray,
    *,
    film: str,
    zoom: float = 1.0,
    ev: float = 0.0,
    when: Optional[datetime] = None,
    quality: int = config.CAPTURE_QUALITY,
) -> Path:
    """Atomically write a JPEG with CardCam EXIF metadata.

    The image is written to a temporary file in the destination directory and
    renamed into place, so a power loss or crash never leaves a truncated
    ``.jpg`` that the photo browser might pick up.
    """
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    stamp = when or datetime.now()
    image = rgb_to_pil(rgb)
    exif = build_exif(when=stamp, film=film, zoom=zoom, ev=ev)

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{destination.stem}-", suffix=".jpg.tmp", dir=str(destination.parent)
    )
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        image.save(
            tmp_path,
            format="JPEG",
            quality=int(quality),
            optimize=True,
            exif=exif.tobytes(),
        )
        os.replace(tmp_path, destination)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise
    return destination


def film_from_user_comment(raw: object) -> str:
    """Extract ``Film: NAME`` from a raw EXIF UserComment value."""
    if raw is None:
        return ""
    if isinstance(raw, bytes):
        text = raw.decode("ascii", "replace")
        if text.startswith("ASCII"):
            text = text[5:].lstrip("\x00")
    else:
        text = str(raw)
    match = _PHOTO_FILM_RE.search(text)
    return match.group(1).strip() if match else ""


# ---------------------------------------------------------------------------
# Battery
# ---------------------------------------------------------------------------
BATTERY_FALLBACK_PCT = 76


def read_battery_pct(root: Union[str, Path, None] = None) -> int:
    """Read a sysfs battery percentage, falling back to 76.

    Scans every ``/sys/class/power_supply/*/capacity`` (the Cardputer reports
    one battery).  Any I/O or parse problem is swallowed: the UI must render
    even when no battery is exposed.
    """
    base = Path(root) if root is not None else Path("/sys/class/power_supply")
    try:
        candidates = sorted(base.glob("*/capacity"))
    except OSError:
        return BATTERY_FALLBACK_PCT
    for candidate in candidates:
        try:
            value = int(candidate.read_text(encoding="ascii").strip())
        except (OSError, ValueError):
            continue
        if 0 <= value <= 100:
            return value
    return BATTERY_FALLBACK_PCT
