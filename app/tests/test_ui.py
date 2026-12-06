"""Pure-PIL UI tests: geometry, modes, overlays and font fallback."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

from cardcam import config, films, imaging, render, state, storage
from cardcam.input import Action


def scene_frame(width: int = 400, height: int = 300) -> Image.Image:
    x = np.linspace(0, 1, width, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, height, dtype=np.float32)[:, None]
    r = 0.04 + 0.32 * x + 0.05 * y
    g = 0.08 + 0.28 * y
    b = 0.30 - 0.14 * x
    arr = np.stack(
        (
            np.broadcast_to(r, (height, width)),
            np.broadcast_to(g, (height, width)),
            np.broadcast_to(b, (height, width)),
        ),
        axis=-1,
    )
    return imaging.rgb_to_pil(np.clip(arr, 0, 1))


def make_photo(film: str = "PROVIA") -> storage.Photo:
    return storage.Photo(
        path=Path("/tmp/cardcam-ui/photo.jpg"),
        film=film,
        taken_at=datetime(2026, 12, 6, 21, 12, 0),
        width=1640,
        height=1232,
        size_bytes=123456,
    )


def live_state(**overrides) -> state.AppState:
    base = state.initial_state()
    return state.AppState(**{**base.__dict__, **overrides})


def test_render_frame_size_mode_and_content() -> None:
    frame = scene_frame()
    image = render.render_frame(live_state(), frame, [], 76, now=5.0)
    assert isinstance(image, Image.Image)
    assert image.size == (config.SCREEN_W, config.SCREEN_H)
    assert image.mode == "RGB"
    arr = np.asarray(image)
    preview = arr[:, : config.PREVIEW_W]
    assert preview.std() > 5.0
    # Dark sidebar, warm type: sidebar is not identical to the preview.
    assert not np.array_equal(arr[:, : config.PREVIEW_W], arr[:, config.PREVIEW_W :])


def test_grid_overlay_changes_preview() -> None:
    frame = scene_frame()
    without = np.asarray(render.render_frame(live_state(grid=False), frame, [], 76, now=5.0))
    with_grid = np.asarray(render.render_frame(live_state(grid=True), frame, [], 76, now=5.0))
    assert not np.array_equal(without, with_grid)
    # The thirds overlay lives inside the preview, not in the sidebar.
    assert not np.array_equal(
        without[:, : config.PREVIEW_W], with_grid[:, : config.PREVIEW_W]
    )


def test_film_name_and_film_look_change_pixels() -> None:
    frame = scene_frame()
    raw = imaging.pil_to_rgb(imaging.fit_cover(frame, (config.PREVIEW_W, config.PREVIEW_H)))
    provia = imaging.rgb_to_pil(films.apply_film(raw, "provia", grain_seed=1))
    velvia = imaging.rgb_to_pil(films.apply_film(raw, "velvia", grain_seed=1))
    image_a = np.asarray(
        render.render_frame(live_state(film_index=0), provia, [], 76, now=5.0)
    )
    image_b = np.asarray(
        render.render_frame(live_state(film_index=1), velvia, [], 76, now=5.0)
    )
    assert not np.array_equal(image_a, image_b)


def test_toast_appears_and_expires() -> None:
    frame = scene_frame()
    st = state.with_toast(live_state(), "VELVIA", now=10.0, duration=1.4)
    visible = np.asarray(render.render_frame(st, frame, [], 76, now=10.2))
    expired = np.asarray(render.render_frame(st, frame, [], 76, now=12.0))
    assert not np.array_equal(visible, expired)
    # Toast sits near the bottom of the preview.
    assert not np.array_equal(
        visible[130:170, : config.PREVIEW_W], expired[130:170, : config.PREVIEW_W]
    )


def test_flash_brightens_frame_then_fades() -> None:
    st = live_state(flash_until=10.0 + config.FLASH_SECONDS)
    hot = render.render_frame(st, scene_frame(), [], 76, now=10.02)
    cool = render.render_frame(st, scene_frame(), [], 76, now=10.5)
    assert np.asarray(hot).mean() > np.asarray(cool).mean() + 5.0


def test_review_mode_renders_photo_without_live_overlays() -> None:
    photo = make_photo("VELVIA")
    review_image = scene_frame(640, 480)
    st = state.AppState(mode=state.Mode.REVIEW, review_index=0)
    image = render.render_frame(
        st, None, [photo], 55, review_image=review_image, now=5.0
    )
    assert image.size == (config.SCREEN_W, config.SCREEN_H)
    live = render.render_frame(live_state(), scene_frame(), [photo], 76, now=5.0)
    assert not np.array_equal(np.asarray(image), np.asarray(live))
    # Sidebar shows a large index and film details; sample its panel field.
    assert tuple(np.asarray(image)[5, config.PREVIEW_W + 10]) != (0, 0, 0)


def test_review_with_missing_photo_does_not_crash() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=0)
    image = render.render_frame(st, None, [make_photo()], 76, review_image=None, now=5.0)
    assert image.size == (config.SCREEN_W, config.SCREEN_H)


def test_delete_confirmation_shows_red_bar() -> None:
    st = state.AppState(
        mode=state.Mode.CONFIRM_DELETE,
        review_index=0,
        confirm_until=10.0 + config.DELETE_CONFIRM_SECONDS,
    )
    image = render.render_frame(
        st, None, [make_photo()], 76, review_image=scene_frame(640, 480), now=10.5
    )
    arr = np.asarray(image)
    bar = arr[153:168, 0:40].astype(np.int16)
    assert bar[..., 0].mean() > 150
    assert bar[..., 0].mean() > bar[..., 1].mean() + 60
    # The bar is inside the preview, and the sidebar has the confirm hint.
    assert not np.array_equal(arr[:, : config.PREVIEW_W], np.zeros_like(arr[:, : config.PREVIEW_W]))


def test_delete_bar_disappears_after_cancel() -> None:
    confirming = state.AppState(
        mode=state.Mode.CONFIRM_DELETE,
        review_index=0,
        confirm_until=10.0 + config.DELETE_CONFIRM_SECONDS,
    )
    cancelled, _ = state.reduce(confirming, Action.BACK, [make_photo()], now=10.5)
    image = render.render_frame(
        cancelled, None, [make_photo()], 76, review_image=scene_frame(), now=10.5
    )
    arr = np.asarray(image)
    pixel = arr[160, 10]
    assert not (pixel[0] > 150 and pixel[1] < 100)  # red bar is gone


def test_battery_level_changes_icon() -> None:
    frame = scene_frame()
    low = np.asarray(render.render_frame(live_state(), frame, [], 5, now=5.0))
    high = np.asarray(render.render_frame(live_state(), frame, [], 95, now=5.0))
    region_low = low[58:78, 230:316]
    region_high = high[58:78, 230:316]
    assert not np.array_equal(region_low, region_high)


def test_film_picker_overlay() -> None:
    frame = scene_frame()
    normal = np.asarray(render.render_frame(live_state(), frame, [], 76, now=5.0))
    picker = np.asarray(
        render.render_frame(live_state(picker_open=True), frame, [], 76, now=5.0)
    )
    assert not np.array_equal(normal, picker)
    # The overlay dims the scene heavily.
    assert picker[:, : config.PREVIEW_W].mean() < normal[:, : config.PREVIEW_W].mean()


def test_font_fallback_keeps_rendering() -> None:
    original = render.FONT_PATH
    render.FONT_PATH = Path("/definitely/not/a/font.ttf")
    render.clear_font_cache()
    try:
        image = render.render_frame(live_state(), scene_frame(), [], 76, now=5.0)
        assert image.size == (config.SCREEN_W, config.SCREEN_H)
    finally:
        render.FONT_PATH = original
        render.clear_font_cache()
