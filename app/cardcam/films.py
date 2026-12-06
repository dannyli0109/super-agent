"""Fujifilm-inspired film simulations for CardCam Zero.

Design notes
------------
These are **original approximations**, not manufacturer LUTs.  Each profile is
a small, readable recipe:

* ``matrix``         3x3 colour matrix applied in *linear* sRGB (row = output)
* ``tone``           monotone control points for a luminance tone curve
* ``saturation``     chroma multiplier around luminance
* ``shadow_tint`` /  small additive RGB offsets weighted toward shadows /
  ``highlight_tint``  highlights (split toning)
* ``grain``          luminance grain amount (applied spatially)
* ``exposure``       EV shift in linear light
* ``wb``             per-channel linear white-balance multipliers
* ``vignette``       corner falloff amount (applied spatially)

The colour-only part of a profile is baked into a reproducible 33x33x33 3D LUT
(sRGB -> sRGB) and applied with vectorised trilinear interpolation.  Spatial
effects (grain, vignette) are applied to the image after the LUT so that the
LUT stays a pure colour transform.  Everything is numpy only.

All functions accept either float RGB in ``[0, 1]`` or, for the convenience
wrapper :func:`apply_film`, uint8 RGB.

The film names are used descriptively; Fujifilm's own trademarks belong to
Fujifilm.  See the README disclaimer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Sequence, Tuple, Union

import numpy as np

RGB = Tuple[float, float, float]
TonePoint = Tuple[float, float]

LUT_SIZE = 33
_LUT_CHUNK = 262_144  # pixels per LUT gather chunk (keeps 512 MB-friendly)


# ---------------------------------------------------------------------------
# Small numeric helpers
# ---------------------------------------------------------------------------
def _clip01(arr: np.ndarray) -> np.ndarray:
    return np.clip(arr, 0.0, 1.0)


def srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    """Standard sRGB EOTF (vectorised)."""
    rgb = np.asarray(rgb, dtype=np.float32)
    return np.where(
        rgb <= 0.04045,
        rgb / 12.92,
        np.power((rgb + 0.055) / 1.055, 2.4),
    ).astype(np.float32)


def linear_to_srgb(rgb: np.ndarray) -> np.ndarray:
    """Standard sRGB OETF (vectorised)."""
    rgb = np.asarray(rgb, dtype=np.float32)
    return np.where(
        rgb <= 0.0031308,
        rgb * 12.92,
        1.055 * np.power(np.maximum(rgb, 0.0), 1.0 / 2.4) - 0.055,
    ).astype(np.float32)


def luminance(rgb: np.ndarray) -> np.ndarray:
    """Rec.709 luma of display-referred RGB (shape broadcasts to (...))."""
    rgb = np.asarray(rgb, dtype=np.float32)
    return (
        0.2126 * rgb[..., 0]
        + 0.7152 * rgb[..., 1]
        + 0.0722 * rgb[..., 2]
    ).astype(np.float32)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    """Hermite smoothstep clamped to 0..1."""
    if edge0 == edge1:
        return (np.asarray(x) >= edge1).astype(np.float32)
    t = _clip01((np.asarray(x, dtype=np.float32) - edge0) / (edge1 - edge0))
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def pchip_curve(points: Sequence[TonePoint], x: np.ndarray) -> np.ndarray:
    """Evaluate a monotone cubic Hermite (PCHIP) curve.

    ``points`` is a sequence of ``(x, y)`` control points with strictly
    increasing coordinates.  PCHIP was chosen over a plain spline because it
    never overshoots, so a monotone set of control points yields a monotone
    curve -- important for a film tone curve.
    """
    pts = np.asarray(points, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 2:
        raise ValueError("tone curve needs at least two (x, y) points")
    xs, ys = pts[:, 0], pts[:, 1]
    if not np.all(np.diff(xs) > 0):
        raise ValueError("tone curve x values must be strictly increasing")

    h = np.diff(xs)
    delta = np.diff(ys) / h
    n = len(xs)
    slopes = np.zeros(n, dtype=np.float64)
    if n == 2:
        slopes[:] = delta[0]
    else:
        for k in range(1, n - 1):
            d0, d1 = delta[k - 1], delta[k]
            if d0 * d1 <= 0:
                slopes[k] = 0.0
            else:
                w1 = 2.0 * h[k] + h[k - 1]
                w2 = h[k] + 2.0 * h[k - 1]
                slopes[k] = (w1 + w2) / (w1 / d0 + w2 / d1)
        # One-sided endpoint slopes, clipped as in Fritsch-Carlson.
        slopes[0] = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
        if np.sign(slopes[0]) != np.sign(delta[0]):
            slopes[0] = 0.0
        elif np.sign(delta[0]) != np.sign(delta[1]) and abs(slopes[0]) > abs(3.0 * delta[0]):
            slopes[0] = 3.0 * delta[0]
        slopes[-1] = (
            (2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]
        ) / (h[-1] + h[-2])
        if np.sign(slopes[-1]) != np.sign(delta[-1]):
            slopes[-1] = 0.0
        elif np.sign(delta[-1]) != np.sign(delta[-2]) and abs(slopes[-1]) > abs(3.0 * delta[-1]):
            slopes[-1] = 3.0 * delta[-1]

    xx = np.asarray(x, dtype=np.float64)
    idx = np.searchsorted(xs, xx, side="right") - 1
    idx = np.clip(idx, 0, n - 2)
    t = (xx - xs[idx]) / h[idx]
    t2, t3 = t * t, t * t * t
    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2
    out = (
        h00 * ys[idx]
        + h10 * h[idx] * slopes[idx]
        + h01 * ys[idx + 1]
        + h11 * h[idx] * slopes[idx + 1]
    )
    # Floating point can take the very endpoints a hair outside 0..1.
    return np.clip(out.astype(np.float32), 0.0, 1.0)


# ---------------------------------------------------------------------------
# Film profiles
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FilmProfile:
    """A readable, tunable film recipe."""

    key: str
    name: str
    lines: Tuple[str, ...]
    description: str
    mono: bool
    matrix: Tuple[RGB, RGB, RGB]
    tone: Tuple[TonePoint, ...]
    saturation: float
    shadow_tint: RGB
    highlight_tint: RGB
    grain: float = 0.0
    exposure: float = 0.0
    wb: RGB = (1.0, 1.0, 1.0)
    vignette: float = 0.0
    mono_mix: RGB = (0.2126, 0.7152, 0.0722)
    swatch: Tuple[str, str, str, str] = (
        "#1b1b1b",
        "#8f8f8f",
        "#e8e1d2",
        "#e3422c",
    )

    def __post_init__(self) -> None:
        if len(self.matrix) != 3 or any(len(row) != 3 for row in self.matrix):
            raise ValueError(f"{self.key}: matrix must be 3x3")
        if len(self.tone) < 2:
            raise ValueError(f"{self.key}: tone curve needs >= 2 points")
        xs = [p[0] for p in self.tone]
        ys = [p[1] for p in self.tone]
        if xs[0] != 0.0 or xs[-1] != 1.0:
            raise ValueError(f"{self.key}: tone curve must span x=0..1")
        if any(b <= a for a, b in zip(xs, xs[1:])):
            raise ValueError(f"{self.key}: tone curve x must increase")
        if any(b < a for a, b in zip(ys, ys[1:])):
            raise ValueError(f"{self.key}: tone curve y must be monotone")

    @property
    def display_name(self) -> str:
        return " ".join(self.lines)

    @property
    def saturation_label(self) -> str:
        if self.mono:
            return "MONO"
        if self.saturation >= 1.25:
            return "VIVID"
        if self.saturation >= 1.0:
            return "NATURAL"
        if self.saturation >= 0.8:
            return "SOFT"
        return "MUTED"


def _p(
    key: str,
    name: str,
    lines: Tuple[str, ...],
    description: str,
    mono: bool,
    matrix: Tuple[RGB, RGB, RGB],
    tone: Tuple[TonePoint, ...],
    saturation: float,
    shadow_tint: RGB,
    highlight_tint: RGB,
    grain: float,
    exposure: float,
    wb: RGB,
    vignette: float,
    swatch: Tuple[str, str, str, str],
    mono_mix: RGB = (0.2126, 0.7152, 0.0722),
) -> FilmProfile:
    return FilmProfile(
        key=key,
        name=name,
        lines=lines,
        description=description,
        mono=mono,
        matrix=matrix,
        tone=tone,
        saturation=saturation,
        shadow_tint=shadow_tint,
        highlight_tint=highlight_tint,
        grain=grain,
        exposure=exposure,
        wb=wb,
        vignette=vignette,
        mono_mix=mono_mix,
        swatch=swatch,
    )


FILMS: Tuple[FilmProfile, ...] = (
    _p(
        "provia",
        "PROVIA",
        ("PROVIA",),
        "Neutral, gentle contrast and true colour. A dependable studio standard.",
        False,
        ((1.000, 0.006, -0.004), (0.002, 1.000, 0.004), (-0.002, 0.004, 0.998)),
        ((0.0, 0.012), (0.25, 0.235), (0.5, 0.505), (0.75, 0.775), (1.0, 0.985)),
        1.02,
        (0.000, 0.000, 0.000),
        (0.006, 0.003, -0.002),
        grain=0.004,
        exposure=0.0,
        wb=(1.0, 1.0, 1.0),
        vignette=0.06,
        swatch=("#20384a", "#4f7f7a", "#d7b48a", "#b04a3a"),
    ),
    _p(
        "velvia",
        "VELVIA",
        ("VELVIA",),
        "Vivid saturation, deep greens and blues, punchy contrast.",
        False,
        ((1.035, -0.020, 0.000), (-0.008, 1.045, -0.018), (0.000, -0.030, 1.060)),
        ((0.0, 0.000), (0.18, 0.115), (0.42, 0.445), (0.72, 0.820), (1.0, 1.000)),
        1.42,
        (-0.006, 0.000, 0.010),
        (0.012, 0.005, -0.005),
        grain=0.007,
        exposure=-0.04,
        wb=(1.0, 1.0, 1.015),
        vignette=0.10,
        swatch=("#0b2f45", "#16705e", "#d6a339", "#c22f27"),
    ),
    _p(
        "astia",
        "ASTIA",
        ("ASTIA",),
        "Soft contrast, muted highlights and skin-friendly colour.",
        False,
        ((1.010, 0.018, -0.006), (0.010, 1.000, 0.004), (-0.004, 0.012, 0.982)),
        ((0.0, 0.040), (0.25, 0.280), (0.5, 0.535), (0.75, 0.755), (1.0, 0.955)),
        0.88,
        (0.010, 0.008, 0.006),
        (0.012, 0.007, 0.000),
        grain=0.004,
        exposure=0.04,
        wb=(1.012, 1.000, 0.990),
        vignette=0.04,
        swatch=("#815f52", "#b98970", "#d8c6ac", "#8f5f48"),
    ),
    _p(
        "classic_chrome",
        "CLASSIC CHROME",
        ("CLASSIC", "CHROME"),
        "Desaturated, muted blues and warm-neutral highlights; documentary.",
        False,
        ((1.025, 0.002, -0.018), (0.000, 0.990, 0.004), (-0.010, 0.012, 0.965)),
        ((0.0, 0.018), (0.3, 0.278), (0.5, 0.498), (0.7, 0.715), (1.0, 0.958)),
        0.62,
        (-0.004, 0.000, 0.007),
        (0.016, 0.010, 0.000),
        grain=0.009,
        exposure=0.0,
        wb=(1.010, 1.000, 0.990),
        vignette=0.08,
        swatch=("#303a3c", "#63706d", "#b8ac97", "#8c5a44"),
    ),
    _p(
        "classic_negative",
        "CLASSIC NEG",
        ("CLASSIC", "NEG"),
        "Strong contrast, warm highlights, cyan/teal shadows, muted greens.",
        False,
        ((1.055, -0.026, 0.000), (0.000, 1.005, -0.008), (-0.018, 0.020, 1.000)),
        ((0.0, 0.004), (0.2, 0.128), (0.45, 0.435), (0.7, 0.760), (1.0, 0.990)),
        0.92,
        (-0.014, 0.008, 0.022),
        (0.024, 0.010, -0.008),
        grain=0.012,
        exposure=0.0,
        wb=(1.020, 1.000, 0.982),
        vignette=0.12,
        swatch=("#173b3a", "#426c67", "#c49a6a", "#9e4938"),
    ),
    _p(
        "acros",
        "ACROS",
        ("ACROS",),
        "Green-filtered monochrome: deep shadows, smooth highlight rolloff.",
        True,
        ((1.000, 0.000, 0.000), (0.000, 1.000, 0.000), (0.000, 0.000, 1.000)),
        ((0.0, 0.000), (0.15, 0.070), (0.4, 0.360), (0.7, 0.720), (0.9, 0.950), (1.0, 0.990)),
        0.0,
        (0.000, 0.000, 0.000),
        (0.000, 0.000, 0.000),
        grain=0.026,
        exposure=0.0,
        wb=(1.0, 1.0, 1.0),
        vignette=0.14,
        swatch=("#101010", "#5a5a58", "#b9b7b0", "#efebe2"),
        mono_mix=(0.20, 0.68, 0.12),
    ),
    _p(
        "eterna",
        "ETERNA",
        ("ETERNA",),
        "Cinematic low contrast, muted colour, greenish-neutral shadows.",
        False,
        ((0.990, 0.006, 0.010), (0.000, 1.000, 0.000), (0.008, 0.012, 0.995)),
        ((0.0, 0.042), (0.3, 0.312), (0.55, 0.558), (0.8, 0.802), (1.0, 0.962)),
        0.72,
        (-0.006, 0.012, 0.009),
        (0.005, 0.005, 0.000),
        grain=0.006,
        exposure=0.05,
        wb=(0.992, 1.000, 1.004),
        vignette=0.10,
        swatch=("#233634", "#4a625d", "#a49a84", "#6a5a4a"),
    ),
    _p(
        "nostalgic_neg",
        "NOSTALGIC NEG",
        ("NOSTALGIC", "NEG"),
        "Amber highlights, green/teal shadows, saturated 1970s print feel.",
        False,
        ((1.045, -0.012, -0.010), (0.014, 1.000, -0.014), (-0.020, 0.024, 0.996)),
        ((0.0, 0.012), (0.25, 0.240), (0.5, 0.540), (0.75, 0.820), (1.0, 0.998)),
        1.26,
        (-0.012, 0.016, 0.016),
        (0.036, 0.020, -0.002),
        grain=0.014,
        exposure=0.02,
        wb=(1.030, 1.000, 0.970),
        vignette=0.16,
        swatch=("#254c46", "#6f8b5c", "#d69b52", "#b23c2a"),
    ),
)

FILM_BY_KEY: Mapping[str, FilmProfile] = {film.key: film for film in FILMS}
FILM_KEYS: Tuple[str, ...] = tuple(film.key for film in FILMS)


def film_for_index(index: int) -> FilmProfile:
    """Return a profile by display index, wrapping like a film dial."""
    return FILMS[int(index) % len(FILMS)]


def film_index(key: Union[str, FilmProfile]) -> int:
    """Return the display index of a film key/profile."""
    film_key = key if isinstance(key, str) else key.key
    for idx, film in enumerate(FILMS):
        if film.key == film_key:
            return idx
    raise KeyError(f"unknown film: {film_key!r}")


def get_profile(film: Union[str, FilmProfile]) -> FilmProfile:
    """Resolve a profile from a key or profile object."""
    if isinstance(film, FilmProfile):
        return film
    try:
        return FILM_BY_KEY[film]
    except KeyError as exc:
        raise KeyError(f"unknown film: {film!r}") from exc


# ---------------------------------------------------------------------------
# Synthetic 24-patch colour chart
# ---------------------------------------------------------------------------
# Values approximate a classic 24-patch reference chart in sRGB; names include
# skin, sky, foliage, primaries and neutrals.
COLOR_CHART_PATCHES: Tuple[Tuple[str, RGB], ...] = (
    ("dark_skin", (115, 82, 68)),
    ("light_skin", (194, 150, 130)),
    ("blue_sky", (98, 122, 157)),
    ("foliage", (87, 108, 67)),
    ("blue_flower", (133, 128, 177)),
    ("bluish_green", (103, 189, 170)),
    ("orange", (214, 126, 44)),
    ("purplish_blue", (80, 91, 166)),
    ("moderate_red", (193, 90, 99)),
    ("purple", (94, 60, 108)),
    ("yellow_green", (157, 188, 64)),
    ("orange_yellow", (224, 163, 46)),
    ("blue", (56, 61, 150)),
    ("green", (70, 148, 73)),
    ("red", (175, 54, 60)),
    ("yellow", (231, 199, 31)),
    ("magenta", (187, 86, 149)),
    ("cyan", (8, 133, 161)),
    ("white", (243, 243, 242)),
    ("neutral_8", (200, 200, 200)),
    ("neutral_6_5", (160, 160, 160)),
    ("neutral_5", (122, 122, 121)),
    ("neutral_3_5", (85, 85, 85)),
    ("black", (52, 52, 52)),
)


def color_chart_pixels() -> np.ndarray:
    """Return the 24 chart patches as a float32 ``(24, 3)`` array."""
    values = np.asarray([rgb for _, rgb in COLOR_CHART_PATCHES], dtype=np.float32)
    return values / 255.0


def synthetic_color_chart(patch_size: int = 32) -> np.ndarray:
    """Build a small 6x4, 24-patch synthetic colour chart image (uint8)."""
    if patch_size < 1:
        raise ValueError("patch_size must be positive")
    patches = color_chart_pixels().reshape(4, 6, 3)
    blocks = np.repeat(patches, patch_size, axis=0)
    blocks = np.repeat(blocks, patch_size, axis=1)
    return np.round(blocks * 255.0).astype(np.uint8)


# ---------------------------------------------------------------------------
# Direct colour pipeline
# ---------------------------------------------------------------------------
def evaluate_profile(rgb: np.ndarray, film: Union[str, FilmProfile]) -> np.ndarray:
    """Evaluate a film's colour transform directly (no LUT, no grain/vignette).

    This is the reference implementation used to bake LUTs and to test the
    interpolator.  Input and output are float32 sRGB in ``[0, 1]``.
    """
    profile = get_profile(film)
    rgb = _clip01(np.asarray(rgb, dtype=np.float32))

    lin = srgb_to_linear(rgb)
    matrix = np.asarray(profile.matrix, dtype=np.float32)
    lin = np.einsum("...c,oc->...o", lin, matrix, optimize=True)
    gain = np.float32((2.0 ** profile.exposure))
    lin = lin * gain * np.asarray(profile.wb, dtype=np.float32)
    rgb = _clip01(linear_to_srgb(np.maximum(lin, 0.0)))

    if profile.mono:
        gray = np.einsum("...c,c->...", rgb, np.asarray(profile.mono_mix, dtype=np.float32))
        gray = pchip_curve(profile.tone, gray)
        return _clip01(np.repeat(gray[..., None], 3, axis=-1)).astype(np.float32)

    luma = luminance(rgb)
    mapped = pchip_curve(profile.tone, luma)
    # Preserve hue ratios while moving luminance along the curve.
    rgb = _clip01(rgb * (mapped / np.maximum(luma, 1e-4))[..., None])

    # Saturation around luma.
    luma = luminance(rgb)
    rgb = luma[..., None] + (rgb - luma[..., None]) * np.float32(profile.saturation)
    rgb = _clip01(rgb)

    # Split toning: strongest near black and near white respectively.
    luma = luminance(rgb)
    shadow_w = (1.0 - luma) ** 2
    highlight_w = luma ** 2
    shadow = np.asarray(profile.shadow_tint, dtype=np.float32)
    highlight = np.asarray(profile.highlight_tint, dtype=np.float32)
    rgb = rgb + shadow_w[..., None] * shadow + highlight_w[..., None] * highlight
    return _clip01(rgb).astype(np.float32)


# ---------------------------------------------------------------------------
# 3D LUT: build, cache, trilinear apply
# ---------------------------------------------------------------------------
def build_lut(film: Union[str, FilmProfile], size: int = LUT_SIZE) -> np.ndarray:
    """Bake a colour-only ``size^3`` LUT (float32, sRGB->sRGB).

    Axis order is ``lut[r, g, b]`` where each axis is the *input* channel.
    """
    if size < 2:
        raise ValueError("LUT size must be >= 2")
    profile = get_profile(film)
    axis = np.linspace(0.0, 1.0, size, dtype=np.float32)
    rr, gg, bb = np.meshgrid(axis, axis, axis, indexing="ij")
    grid = np.stack((rr, gg, bb), axis=-1).reshape(-1, 3)
    transformed = evaluate_profile(grid, profile)
    return transformed.reshape(size, size, size, 3).astype(np.float32)


_LUT_CACHE: Dict[Tuple[str, int], np.ndarray] = {}
_LUT_CACHE_LIMIT = 16


def get_lut(film: Union[str, FilmProfile], size: int = LUT_SIZE) -> np.ndarray:
    """Return a cached LUT for ``film`` (built lazily)."""
    profile = get_profile(film)
    key = (profile.key, int(size))
    lut = _LUT_CACHE.get(key)
    if lut is None:
        if len(_LUT_CACHE) >= _LUT_CACHE_LIMIT:
            # Simple FIFO eviction; there are only eight films in practice.
            _LUT_CACHE.pop(next(iter(_LUT_CACHE)))
        lut = build_lut(profile, size)
        _LUT_CACHE[key] = lut
    return lut


def clear_lut_cache() -> None:
    """Drop all baked LUTs (used by tests/tools)."""
    _LUT_CACHE.clear()


def lut_cache_info() -> Dict[str, int]:
    """Expose cache stats for diagnostics and tests."""
    return {"size": len(_LUT_CACHE), "limit": _LUT_CACHE_LIMIT}


def _trilinear_chunk(points: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Trilinear interpolation for an ``(N, 3)`` float array of sRGB points."""
    n = lut.shape[0]
    coord = np.clip(points, 0.0, 1.0).astype(np.float32) * np.float32(n - 1)
    lo = np.floor(coord).astype(np.intp)
    hi = np.minimum(lo + 1, n - 1)
    frac = (coord - lo).astype(np.float32)

    r0, g0, b0 = lo[:, 0], lo[:, 1], lo[:, 2]
    r1, g1, b1 = hi[:, 0], hi[:, 1], hi[:, 2]
    fr, fg, fb = frac[:, 0:1], frac[:, 1:2], frac[:, 2:3]

    c000 = lut[r0, g0, b0]
    c100 = lut[r1, g0, b0]
    c010 = lut[r0, g1, b0]
    c110 = lut[r1, g1, b0]
    c001 = lut[r0, g0, b1]
    c101 = lut[r1, g0, b1]
    c011 = lut[r0, g1, b1]
    c111 = lut[r1, g1, b1]

    c00 = c000 * (1.0 - fr) + c100 * fr
    c10 = c010 * (1.0 - fr) + c110 * fr
    c01 = c001 * (1.0 - fr) + c101 * fr
    c11 = c011 * (1.0 - fr) + c111 * fr
    c0 = c00 * (1.0 - fg) + c10 * fg
    c1 = c01 * (1.0 - fg) + c11 * fg
    return (c0 * (1.0 - fb) + c1 * fb).astype(np.float32)


def apply_lut(rgb: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Apply a LUT with vectorised trilinear interpolation.

    Works on any array ending in 3 (an image or a list of colours).  Large
    images are processed in pixel chunks to keep peak memory sane on a
    512 MB Raspberry Pi.
    """
    arr = np.asarray(rgb, dtype=np.float32)
    if arr.shape[-1] != 3:
        raise ValueError("RGB input must have a trailing dimension of 3")
    if lut.ndim != 4 or lut.shape[0] != lut.shape[1] or lut.shape[1] != lut.shape[2]:
        raise ValueError("LUT must have shape (n, n, n, 3)")
    if lut.shape[3] != 3:
        raise ValueError("LUT must have shape (n, n, n, 3)")

    original_shape = arr.shape
    flat = np.clip(arr, 0.0, 1.0).reshape(-1, 3)
    out = np.empty_like(flat, dtype=np.float32)
    for start in range(0, len(flat), _LUT_CHUNK):
        stop = min(start + _LUT_CHUNK, len(flat))
        out[start:stop] = _trilinear_chunk(flat[start:stop], lut)
    return out.reshape(original_shape)


# ---------------------------------------------------------------------------
# Spatial effects and image entry points
# ---------------------------------------------------------------------------
def apply_vignette(rgb: np.ndarray, amount: float) -> np.ndarray:
    """Multiply in a soft radial vignette (0 = off, 1 = black corners)."""
    arr = _clip01(np.asarray(rgb, dtype=np.float32))
    if amount <= 0.0 or arr.ndim != 3 or min(arr.shape[:2]) < 2:
        return arr
    h, w = arr.shape[:2]
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    dist = np.sqrt((xx * 0.92) ** 2 + (yy * 0.92) ** 2) / np.sqrt(2.0 * 0.92 ** 2)
    falloff = smoothstep(0.35, 1.0, dist) * np.float32(amount)
    return _clip01(arr * (1.0 - falloff)[..., None]).astype(np.float32)


def apply_grain(rgb: np.ndarray, amount: float, seed: Optional[int]) -> np.ndarray:
    """Add deterministic luminance-weighted grain.

    The same ``seed`` and image shape always produce identical output.  Grain
    is strongest in the midtones and is applied equally to R/G/B so mono films
    stay neutral.
    """
    arr = _clip01(np.asarray(rgb, dtype=np.float32))
    if amount <= 0.0 or seed is None or arr.ndim != 3 or min(arr.shape[:2]) < 2:
        return arr
    h, w = arr.shape[:2]
    rng = np.random.default_rng(int(seed))
    noise = rng.standard_normal((h, w, 1), dtype=np.float32)
    luma = luminance(arr)
    weight = (4.0 * luma * (1.0 - luma))[..., None]  # 0 at clipping, 1 midtone
    return _clip01(arr + noise * np.float32(amount) * weight).astype(np.float32)


def apply_film_float(
    rgb: np.ndarray,
    film: Union[str, FilmProfile],
    *,
    grain_seed: Optional[int] = 0,
    use_vignette: bool = True,
    lut_size: int = LUT_SIZE,
) -> np.ndarray:
    """Apply a full film look to float RGB in ``[0, 1]``.

    Grain/vignette are spatial and are *not* in the LUT.  Set
    ``grain_seed=None`` to disable grain, or ``use_vignette=False`` for a pure
    colour transform (used for golden tests).
    """
    profile = get_profile(film)
    arr = _clip01(np.asarray(rgb, dtype=np.float32))
    if arr.ndim < 1 or arr.shape[-1] != 3:
        raise ValueError("RGB input must have a trailing dimension of 3")
    lut = get_lut(profile, lut_size)
    out = apply_lut(arr, lut)
    if use_vignette and profile.vignette > 0.0:
        out = apply_vignette(out, profile.vignette)
    if grain_seed is not None and profile.grain > 0.0:
        out = apply_grain(out, profile.grain, grain_seed)
    if profile.mono:
        # Guarantee an exactly neutral result even after spatial effects.
        out = np.repeat(out[..., :1], 3, axis=-1)
    return _clip01(out).astype(np.float32)


def apply_film(
    rgb: np.ndarray,
    film: Union[str, FilmProfile],
    *,
    grain_seed: Optional[int] = 0,
    use_vignette: bool = True,
    lut_size: int = LUT_SIZE,
) -> np.ndarray:
    """Apply a film look to a uint8 sRGB image; returns uint8."""
    arr = np.asarray(rgb)
    if arr.dtype != np.uint8:
        raise ValueError("apply_film expects uint8 RGB; use apply_film_float for floats")
    out = apply_film_float(
        arr.astype(np.float32) / 255.0,
        film,
        grain_seed=grain_seed,
        use_vignette=use_vignette,
        lut_size=lut_size,
    )
    return np.round(out * 255.0).astype(np.uint8)


def mean_chroma(rgb: np.ndarray) -> float:
    """Mean max-min channel spread of an RGB array (used for chart tests)."""
    arr = np.asarray(rgb, dtype=np.float32)
    return float(np.mean(arr.max(axis=-1) - arr.min(axis=-1)))


def chart_saturation(film: Union[str, FilmProfile]) -> float:
    """Mean chroma of the 24-patch chart after a film's colour transform."""
    patches = color_chart_pixels()
    return mean_chroma(apply_film_float(patches, film, grain_seed=None, use_vignette=False))


__all__ = [
    "COLOR_CHART_PATCHES",
    "FILMS",
    "FILM_BY_KEY",
    "FILM_KEYS",
    "FilmProfile",
    "LUT_SIZE",
    "apply_film",
    "apply_film_float",
    "apply_grain",
    "apply_lut",
    "apply_vignette",
    "build_lut",
    "chart_saturation",
    "clear_lut_cache",
    "color_chart_pixels",
    "evaluate_profile",
    "film_for_index",
    "film_index",
    "get_lut",
    "get_profile",
    "linear_to_srgb",
    "luminance",
    "lut_cache_info",
    "mean_chroma",
    "pchip_curve",
    "smoothstep",
    "srgb_to_linear",
    "synthetic_color_chart",
]
