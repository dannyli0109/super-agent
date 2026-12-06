"""Camera sources.

* :class:`MockCamera` -- deterministic, procedural alpine-lake scene used for
  headless demos/tests and desktop development.  Clearly a mock.
* :class:`Picamera2Source` -- optional real IMX219 implementation.  It imports
  ``picamera2`` lazily so the package works on machines without libcamera.

Both return uint8 RGB arrays of the configured preview/still sizes.
"""

from __future__ import annotations

from typing import Optional, Protocol, Tuple, runtime_checkable

import numpy as np
from PIL import Image

from . import config, imaging


@runtime_checkable
class CameraSource(Protocol):
    """Minimal camera interface used by the app/controller."""

    name: str

    def start(self) -> None:
        ...

    def preview(self, ev: float = 0.0) -> np.ndarray:
        ...

    def capture_still(self, ev: float = 0.0) -> np.ndarray:
        ...

    def stop(self) -> None:
        ...


# ---------------------------------------------------------------------------
# Procedural mock landscape
# ---------------------------------------------------------------------------
_TWO_PI = 2.0 * np.pi


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _mix(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Out-of-place mix helper used for 1D colour ramps."""
    if np.ndim(t) == 2:
        t = t[..., None]
    return (a * (1.0 - t) + b * t).astype(np.float32, copy=False)


def _blend(dst: np.ndarray, color, alpha: np.ndarray) -> None:
    """In-place alpha blend of ``color`` into an ``(H, W, 3)`` float view."""
    a = alpha[..., None] if alpha.ndim == 2 else alpha
    dst *= 1.0 - a
    dst += np.asarray(color, dtype=np.float32) * a


class MockCamera:
    """A synthetic, slowly moving 4:3 landscape.

    The scene is built from gradients, layered sine ridges, a reflective lake,
    a small red boat, reeds and a dark near bank.  Motion is a deterministic
    function of an internal scene clock, so the demo is reproducible while
    consecutive frames visibly differ.  Live preview renders at a smaller
    internal resolution and is upscaled to the promised 640x480 output, keeping
    the mock comfortably above 15 fps on modest hardware.
    """

    name = "mock"

    def __init__(
        self,
        seed: int = 7,
        *,
        preview_size: Tuple[int, int] = config.PREVIEW_FRAME_SIZE,
        still_size: Tuple[int, int] = config.CAPTURE_SIZE,
        time_step: float = 0.10,
        preview_render_size: Tuple[int, int] = (240, 180),
    ) -> None:
        self.seed = int(seed)
        self.preview_size = (int(preview_size[0]), int(preview_size[1]))
        self.still_size = (int(still_size[0]), int(still_size[1]))
        self.preview_render_size = (int(preview_render_size[0]), int(preview_render_size[1]))
        self.time_step = float(time_step)
        self._rng = np.random.default_rng(self.seed)
        self._phases = self._rng.uniform(0.0, _TWO_PI, size=10).astype(np.float32)
        self._started = False
        self._scene_time = 0.0
        self._frame_index = 0

    # -- lifecycle ---------------------------------------------------------
    def start(self) -> None:
        self._started = True

    def stop(self) -> None:
        self._started = False

    def reset(self, seed: Optional[int] = None) -> None:
        """Reset the scene clock (and optionally the seed)."""
        if seed is not None:
            self.seed = int(seed)
            self._rng = np.random.default_rng(self.seed)
            self._phases = self._rng.uniform(0.0, _TWO_PI, size=10).astype(np.float32)
        self._scene_time = 0.0
        self._frame_index = 0

    def seek(self, time_s: float) -> None:
        """Set the scene clock explicitly (used for reproducible captures)."""
        self._scene_time = float(time_s)

    @property
    def scene_time(self) -> float:
        return self._scene_time

    @property
    def frame_index(self) -> int:
        return self._frame_index

    # -- capture -----------------------------------------------------------
    def preview(self, ev: float = 0.0) -> np.ndarray:
        """Render the next live frame (advances the scene clock)."""
        self._scene_time += self.time_step
        self._frame_index += 1
        small = self.render(self._scene_time, self.preview_render_size)
        if self.preview_render_size == self.preview_size:
            rgb = small
        else:
            rgb = np.asarray(
                Image.fromarray(small).resize(self.preview_size, Image.BILINEAR),
                dtype=np.uint8,
            )
        return imaging.apply_exposure(rgb, ev)

    def capture_still(self, ev: float = 0.0) -> np.ndarray:
        """Render a high-resolution still at the current scene time."""
        return self.render(self._scene_time, self.still_size, ev=ev)

    # -- scene helpers -----------------------------------------------------
    def _ridge(
        self,
        x: np.ndarray,
        base: float,
        amplitude: float,
        freqs: Tuple[float, float, float],
        phases: Tuple[float, float, float],
    ) -> np.ndarray:
        # Sharpened sine peaks make the skyline feel like rock, not dunes.
        p0 = (0.5 + 0.5 * np.sin(_TWO_PI * freqs[0] * x + phases[0])) ** 2.1
        p1 = 0.5 + 0.5 * np.sin(_TWO_PI * freqs[1] * x + phases[1])
        p2 = np.abs(np.sin(_TWO_PI * freqs[2] * x + phases[2]))
        return (base - amplitude * (0.62 * p0 + 0.24 * p1 + 0.14 * p2)).astype(np.float32)

    def render(
        self,
        time_s: float,
        size: Tuple[int, int],
        *,
        ev: float = 0.0,
    ) -> np.ndarray:
        """Render the scene at an explicit time and size (deterministic)."""
        width, height = int(size[0]), int(size[1])
        if width < 16 or height < 12:
            raise ValueError("scene size is too small")
        aspect = width / float(height)
        t = float(time_s)
        p = self._phases
        horizon = 0.615
        split = max(4, min(height - 4, int(round(horizon * height))))
        upper_h = split
        lower_h = height - split

        x = np.linspace(0.0, 1.0, width, dtype=np.float32)
        y = np.linspace(0.0, 1.0, height, dtype=np.float32)
        xx = np.broadcast_to(x[None, :], (height, width))
        yy = np.broadcast_to(y[:, None], (height, width))

        # ================= sky =================
        y_sky = y[:upper_h][:, None]
        sky_t = np.clip(y_sky / horizon, 0.0, 1.0)
        top = np.array((0.055, 0.135, 0.225), dtype=np.float32)
        mid = np.array((0.30, 0.46, 0.56), dtype=np.float32)
        warm = np.array((0.94, 0.69, 0.46), dtype=np.float32)
        haze_color = np.array((0.95, 0.75, 0.54), dtype=np.float32)
        sky_rows = _mix(top, mid, _smoothstep(0.0, 0.72, sky_t))
        sky_rows = _mix(sky_rows, warm, _smoothstep(0.60, 1.0, sky_t) * 0.88)
        sky_rows = _mix(sky_rows, haze_color, _smoothstep(0.84, 1.0, sky_t) * 0.5)

        upper = np.empty((upper_h, width, 3), dtype=np.float32)
        upper[:] = sky_rows

        xx_up = xx[:upper_h]
        yy_up = yy[:upper_h]

        sun_x = 0.705 + 0.012 * np.sin(t * 0.045 + p[0])
        sun_y = 0.255 + 0.006 * np.sin(t * 0.06 + p[1])
        dist = np.sqrt(((xx_up - sun_x) * aspect) ** 2 + (yy_up - sun_y) ** 2)
        glow = np.exp(-((dist / 0.23) ** 2)).astype(np.float32)
        _blend(upper, np.array((1.0, 0.88, 0.63), dtype=np.float32), np.clip(glow * 0.58, 0.0, 0.75))
        disc = (1.0 - _smoothstep(0.035, 0.046, dist)).astype(np.float32)
        _blend(upper, np.array((1.0, 0.96, 0.80), dtype=np.float32), disc)

        # Soft, overlapping cloud banks.  Gaussian blobs give lumpy, feathered
        # edges; slow drift and a light wisp modulation keep them alive.
        drift = 0.018 * np.sin(t * 0.035 + p[2])
        cloud = np.zeros((upper_h, width), dtype=np.float32)
        cloud_blobs = (
            (0.08, 0.205, 0.24, 0.075, 1.0),
            (0.24, 0.180, 0.20, 0.055, 0.9),
            (0.40, 0.235, 0.25, 0.070, 0.65),
            (0.66, 0.155, 0.27, 0.045, 0.55),
            (0.84, 0.305, 0.23, 0.060, 0.8),
            (0.55, 0.385, 0.18, 0.028, 0.4),
        )
        for cx, cy, rx, ry, amp in cloud_blobs:
            cx = cx + drift * (0.4 + 0.6 * np.sin(cx * 13.0 + p[4]))
            cy = cy + 0.004 * np.sin(t * 0.04 + cx * 7.0 + p[3])
            d = ((xx_up - cx) / rx) ** 2 + ((yy_up - cy) / ry) ** 2
            cloud += amp * np.exp(-1.7 * d)
        wisp = 0.80 + 0.20 * np.sin(_TWO_PI * (2.7 * xx_up + 1.1 * yy_up) + p[2] + t * 0.025)
        cloud = _smoothstep(0.22, 0.95, cloud) * wisp
        cloud *= _smoothstep(0.015, 0.07, yy_up) * (1.0 - _smoothstep(0.50, 0.605, yy_up))
        cloud_color = _mix(
            np.array((0.68, 0.71, 0.77), dtype=np.float32),
            np.array((1.0, 0.79, 0.61), dtype=np.float32),
            _smoothstep(0.10, 0.46, sky_t) * 0.85,
        )
        sun_side = np.clip(glow * 1.3, 0.0, 1.0)
        cloud_color = _mix(cloud_color, np.array((1.0, 0.87, 0.68), dtype=np.float32), sun_side * 0.45)
        _blend(upper, cloud_color, cloud * 0.55)

        # ================= mountains =================
        ridges = []
        ridge_specs = (
            (0.505, 0.115, (0.85, 2.1, 4.7), (p[4], p[5], p[6])),
            (0.558, 0.078, (1.35, 3.1, 6.3), (p[5], p[6], p[7])),
            (0.590, 0.036, (2.25, 5.7, 9.1), (p[6], p[7], p[8])),
        )
        layer_colors = (
            np.array((0.35, 0.43, 0.50), dtype=np.float32),
            np.array((0.16, 0.25, 0.27), dtype=np.float32),
            np.array((0.07, 0.13, 0.11), dtype=np.float32),
        )
        y_up = yy_up
        for layer_index, (spec, color) in enumerate(zip(ridge_specs, layer_colors)):
            ridge = self._ridge(x, spec[0], spec[1], spec[2], spec[3])
            if layer_index == 0:
                # A dominant alpine peak and a secondary shoulder anchor the skyline.
                ridge = ridge - 0.105 * np.exp(-((x - 0.27) / 0.055) ** 2)
                ridge = ridge - 0.055 * np.exp(-((x - 0.77) / 0.043) ** 2)
            elif layer_index == 1:
                ridge = ridge - 0.020 * np.exp(-((x - 0.60) / 0.08) ** 2)
            ridges.append(ridge)
            below = _smoothstep(-0.002, 0.003, y_up - ridge[None, :])
            height_norm = np.clip((y_up - ridge[None, :]) / (horizon - ridge[None, :] + 1e-4), 0.0, 1.0)
            shade = 0.80 - 0.22 * height_norm
            if layer_index == 2:
                forest = 0.5 + 0.5 * np.sin(_TWO_PI * 55.0 * xx_up + 23.0 * y_up + p[9])
                shade = shade * (0.82 + 0.28 * forest)
            layer = color[None, None, :] * shade[..., None]
            # Warm rim light catching the peaks, stronger on the sun side.
            rim = (
                _smoothstep(0.0, 0.018, y_up - ridge[None, :])
                * (1.0 - _smoothstep(0.035, 0.09, y_up - ridge[None, :]))
                * (0.55 + 0.45 * xx_up)
            )
            layer = _mix(layer, np.array((0.85, 0.66, 0.45), np.float32), rim * 0.16)
            _blend(upper, layer, below)

        # Snow above a broken altitude line, confined to the far mountain mask.
        far = ridges[0]
        snow_texture = 0.86 + 0.14 * np.sin(
            _TWO_PI * 3.2 * xx_up + 0.9 * np.sin(_TWO_PI * 1.4 * y_up + p[3]) + p[4]
        )
        snow_line = 0.455 + 0.014 * np.sin(_TWO_PI * 1.7 * xx_up + p[6]) + 0.007 * np.sin(
            _TWO_PI * 4.3 * xx_up + p[2]
        )
        cap = (
            _smoothstep(-0.002, 0.003, y_up - far[None, :])
            * _smoothstep(snow_line + 0.005, snow_line - 0.003, y_up)
            * snow_texture
        )
        _blend(upper, np.array((0.93, 0.89, 0.81), dtype=np.float32), cap * 0.72)
        # A little rock showing through the snow near the ridgeline.
        rock = (
            _smoothstep(-0.002, 0.003, y_up - far[None, :])
            * _smoothstep(0.018, 0.003, y_up - far[None, :])
            * (0.55 + 0.45 * np.sin(_TWO_PI * 61.0 * xx_up + p[5]))
        )
        _blend(upper, np.array((0.30, 0.29, 0.30), dtype=np.float32), rock * 0.20)

        # Atmospheric haze near the waterline ties the layers together.
        haze = _smoothstep(horizon - 0.12, horizon, y_up) * 0.16
        _blend(upper, np.array((0.78, 0.70, 0.58), dtype=np.float32), haze)
        upper_snapshot = upper.copy()

        # ================= lake =================
        yy_low = yy[split:]
        xx_low = xx[split:]
        depth = np.clip((yy_low - horizon) / (1.0 - horizon), 0.0, 1.0)
        near_water = np.array((0.24, 0.25, 0.22), dtype=np.float32)
        deep_water = np.array((0.035, 0.095, 0.135), dtype=np.float32)
        water_rows = _mix(near_water, deep_water, _smoothstep(0.0, 0.65, depth))
        lower = np.empty((lower_h, width, 3), dtype=np.float32)
        lower[:] = water_rows

        # Mirror the upper world with a compression factor and ripples.
        ripple = 0.010 * np.sin(_TWO_PI * (7.0 * yy_low - 0.22 * t) + 2.0 * np.sin(5.0 * xx_low + p[2]))
        y_src = horizon - 0.85 * (yy_low - horizon) + ripple
        x_src = np.clip(xx_low + 0.006 * np.sin(_TWO_PI * 9.0 * yy_low + 1.3 * t + p[3]), 0.0, 1.0)
        row = np.clip((y_src * (height - 1)).astype(np.intp), 0, upper_h - 1)
        col = np.clip((x_src * (width - 1)).astype(np.intp), 0, width - 1)
        reflected = upper_snapshot[row, col] * np.array((0.70, 0.76, 0.80), dtype=np.float32)
        refl_alpha = 0.68 * (1.0 - depth) ** 1.25 * (0.82 + 0.18 * np.sin(8.0 * yy_low + p[4]))
        _blend(lower, reflected, refl_alpha.astype(np.float32))

        # Fine wave striations and the sun's glitter path.
        ripple_light = 0.5 + 0.5 * np.sin(95.0 * yy_low + 3.0 * t + 5.0 * np.sin(11.0 * xx_low + p[5]))
        ripple_light *= 0.5 + 0.5 * np.sin(31.0 * yy_low - 1.7 * t + p[6])
        lower += (ripple_light * 0.018)[..., None]
        glitter_x = np.exp(-(((xx_low - sun_x) / (0.032 + 0.030 * depth)) ** 2))
        glitter = (
            glitter_x
            * (0.5 + 0.5 * np.sin(160.0 * yy_low + 2.4 * t + 4.0 * np.sin(13.0 * xx_low)))
            * _smoothstep(0.0, 0.25, depth)
            * (1.0 - _smoothstep(0.55, 0.95, depth))
        )
        _blend(lower, np.array((1.0, 0.79, 0.48), dtype=np.float32), glitter * 0.24)

        # ================= boat =================
        boat_x = 0.345 + 0.012 * np.sin(t * 0.035 + p[7])
        boat_y = horizon + 0.112 + 0.0035 * np.sin(t * 1.25 + p[8])
        hull_rx, hull_ry = 0.025, 0.0058
        hull_eq = ((xx_low - boat_x) / hull_rx) ** 2 + ((yy_low - boat_y) / hull_ry) ** 2
        hull = (1.0 - _smoothstep(0.82, 1.02, hull_eq)).astype(np.float32)
        boat_red = np.array((0.69, 0.16, 0.11), dtype=np.float32)
        boat_dark = np.array((0.33, 0.08, 0.06), dtype=np.float32)
        boat_color = _mix(
            boat_red[None, None, :],
            boat_dark[None, None, :],
            _smoothstep(boat_y - 0.001, boat_y + hull_ry, yy_low)[..., None],
        )
        _blend(lower, boat_color, hull)
        # Mast.
        mast = (np.abs(xx_low - (boat_x + 0.0015)) < 0.0009) & (yy_low > boat_y - 0.075) & (
            yy_low < boat_y
        )
        _blend(lower, np.array((0.16, 0.12, 0.09), dtype=np.float32), mast.astype(np.float32))
        # Small cream sail.
        sail = (
            (xx_low > boat_x + 0.003)
            & (xx_low < boat_x + 0.022)
            & (yy_low > boat_y - 0.066)
            & (yy_low < boat_y - 0.002)
            & ((xx_low - boat_x) < (boat_y - yy_low) * 0.30 + 0.002)
        )
        _blend(lower, np.array((0.93, 0.87, 0.74), dtype=np.float32), sail.astype(np.float32) * 0.92)
        streak_x = np.exp(-(((xx_low - boat_x) / 0.03) ** 2))
        streak_y = np.clip((yy_low - boat_y) / 0.06, 0.0, 1.0)
        streak = streak_x * (1.0 - streak_y) * (0.55 + 0.45 * np.sin(90.0 * yy_low + p[1]) ** 2)
        _blend(
            lower,
            np.array((0.58, 0.16, 0.12), dtype=np.float32),
            streak * (yy_low > boat_y).astype(np.float32) * 0.22,
        )

        # ================= foreground =================
        # Leafy silhouettes in the lower corners, made from overlapping ferns
        # (ellipse clusters avoid a costly atan2 over the whole frame).
        leaf_mask = np.zeros((lower_h, width), dtype=np.float32)
        for side in (-1.0, 1.0):
            cx = 0.5 + side * 0.57
            cy = 1.20
            radial = ((xx_low - cx) * aspect) ** 2 + (yy_low - cy) ** 2
            fern = 0.5 + 0.5 * np.sin(21.0 * np.sqrt(np.maximum(radial, 0.0)) - 2.0 * t + p[5])
            edge = 0.47 + 0.07 * fern
            mask = 1.0 - _smoothstep(edge - 0.05, edge, np.sqrt(np.maximum(radial, 0.0)))
            leaf_mask = np.maximum(leaf_mask, mask)
        leaf_texture = 0.5 + 0.5 * np.sin(33.0 * xx_low + 17.0 * yy_low + 0.4 * t + p[6])
        _blend(
            lower,
            np.array((0.048, 0.105, 0.065), dtype=np.float32),
            leaf_mask * (0.82 + 0.18 * leaf_texture),
        )
        _blend(
            lower,
            np.array((0.13, 0.22, 0.10), dtype=np.float32),
            leaf_mask * leaf_texture * 0.28,
        )

        # Soft out-of-focus leaves (bokeh clumps) in the near corners.
        for cx, cy, rx, ry, tone in (
            (0.035, 0.905, 0.105, 0.085, 0),
            (0.145, 0.955, 0.075, 0.060, 1),
            (0.955, 0.875, 0.070, 0.090, 1),
            (0.885, 0.960, 0.060, 0.050, 0),
        ):
            blob = 1.0 - _smoothstep(
                0.72,
                1.0,
                ((xx_low - cx) / rx) ** 2 + ((yy_low - cy) / ry) ** 2,
            )
            leaf_color = (
                np.array((0.075, 0.16, 0.075), dtype=np.float32)
                if tone
                else np.array((0.035, 0.085, 0.052), dtype=np.float32)
            )
            _blend(lower, leaf_color, blob * 0.55)

        # Irregular dark near bank.
        bank_top = 0.852 + 0.020 * np.sin(8.0 * xx_low + 0.5 + p[2]) + 0.009 * np.sin(23.0 * xx_low + p[7])
        bank_mask = _smoothstep(bank_top - 0.004, bank_top + 0.002, yy_low)
        bank_texture = 0.5 + 0.5 * np.sin(43.0 * xx_low + 19.0 * yy_low + p[9])
        _blend(
            lower,
            np.array((0.026, 0.061, 0.043), dtype=np.float32) * (0.8 + 0.3 * bank_texture[..., None]),
            bank_mask,
        )
        bank_rim = np.exp(-((yy_low - bank_top) / 0.004) ** 2) * (0.55 + 0.45 * np.sin(9.0 * xx_low + p[4]))
        _blend(lower, np.array((0.16, 0.18, 0.09), dtype=np.float32), bank_rim * 0.18)

        # Reeds on the right edge, swaying just enough to feel alive.
        reed_mask = np.zeros((lower_h, width), dtype=np.float32)
        for idx, base_x in enumerate((0.905, 0.935, 0.965)):
            sway = 0.0025 * np.sin(t * 0.55 + idx * 1.7 + yy_low * 8.0)
            stem = np.abs(xx_low - (base_x + sway * (1.0 - yy_low))) < 0.00075
            stem &= (yy_low > 0.72) & (yy_low < 0.995)
            reed_mask = np.maximum(reed_mask, stem.astype(np.float32))
            head = ((xx_low - (base_x + sway * 0.25)) / 0.0035) ** 2 + (
                (yy_low - 0.742) / 0.011
            ) ** 2 < 1.0
            reed_mask = np.maximum(reed_mask, head.astype(np.float32))
        _blend(lower, np.array((0.035, 0.075, 0.055), dtype=np.float32), reed_mask * 0.9)

        # ================= finishing =================
        canvas = np.empty((height, width, 3), dtype=np.float32)
        canvas[:upper_h] = upper
        canvas[upper_h:] = lower
        texture = np.sin(xx * 817.0 + yy * 433.0 + self.seed * 1.7) * np.sin(
            xx * 283.0 - yy * 911.0 + p[0]
        )
        canvas += texture[..., None] * 0.004
        canvas *= 1.0 - 0.10 * _smoothstep(0.82, 1.0, yy)[..., None]
        rgb = np.round(np.clip(canvas, 0.0, 1.0) * 255.0).astype(np.uint8)
        if abs(ev) > 1e-6:
            rgb = imaging.apply_exposure(rgb, ev)
        return rgb


# ---------------------------------------------------------------------------
# Real camera (optional)
# ---------------------------------------------------------------------------
class Picamera2Source:
    """IMX219 camera via libcamera/picamera2.

    Configured for a 640x480 RGB888 preview and a 1640x1232 RGB888 still,
    matching the Cardputer Zero's 4:3 panel.  Import of ``picamera2`` happens
    only when this class is instantiated.
    """

    name = "picamera2"

    def __init__(
        self,
        *,
        preview_size: Tuple[int, int] = (640, 480),
        still_size: Tuple[int, int] = config.CAPTURE_SIZE,
    ) -> None:
        try:
            from picamera2 import Picamera2  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "picamera2 is not available. On Raspberry Pi OS install it with "
                "'sudo apt install python3-picamera2', or run with --mock."
            ) from exc
        self.preview_size = preview_size
        self.still_size = still_size
        self._last_ev: Optional[float] = None
        self._started = False
        self._picam = Picamera2()
        self._preview_config = self._picam.create_preview_configuration(
            main={"size": preview_size, "format": "RGB888"},
            buffer_count=4,
        )
        self._still_config = self._picam.create_still_configuration(
            main={"size": still_size, "format": "RGB888"},
            buffer_count=1,
        )

    @staticmethod
    def available() -> bool:
        """True only if the optional picamera2 module can be found."""
        import importlib.util

        return importlib.util.find_spec("picamera2") is not None

    def start(self) -> None:
        if self._started:
            return
        try:
            self._picam.configure(self._preview_config)
            self._picam.start()
        except Exception as exc:
            raise RuntimeError(
                f"could not start the IMX219 camera: {exc}. Check the CSI ribbon, "
                "camera auto-detect and that no other process holds the sensor."
            ) from exc
        self._started = True

    def _set_ev(self, ev: float) -> None:
        ev = max(-4.0, min(4.0, float(ev)))
        if self._last_ev is not None and abs(ev - self._last_ev) < 1e-6:
            return
        try:
            self._picam.set_controls({"ExposureValue": ev})
            self._last_ev = ev
        except Exception:
            # Auto-exposure may not have started yet; the next capture retries.
            pass

    def _as_rgb(self, array: np.ndarray) -> np.ndarray:
        rgb = np.asarray(array)
        if rgb.ndim == 3 and rgb.shape[2] == 4:
            rgb = rgb[..., :3]
        if rgb.dtype != np.uint8:
            rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        return np.ascontiguousarray(rgb)

    def preview(self, ev: float = 0.0) -> np.ndarray:
        if not self._started:
            self.start()
        self._set_ev(ev)
        array = self._picam.capture_array("main")
        return self._as_rgb(array)

    def capture_still(self, ev: float = 0.0) -> np.ndarray:
        if not self._started:
            self.start()
        self._set_ev(ev)
        array = self._picam.switch_mode_and_capture_array(self._still_config, "main")
        try:
            # Leave the camera in preview mode for the next frame.
            self._picam.switch_mode(self._preview_config)
        except Exception:
            pass
        return self._as_rgb(array)

    def stop(self) -> None:
        if not self._started:
            return
        self._started = False
        try:
            self._picam.stop()
        except Exception:
            pass
        try:
            self._picam.close()
        except Exception:
            pass


def camera_available() -> bool:
    """Whether picamera2 can be imported (does not open the sensor)."""
    return Picamera2Source.available()
