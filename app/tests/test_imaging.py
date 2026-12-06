"""Imaging, formatting, battery and mock-camera tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from cardcam import app as app_module
from cardcam import camera, imaging


def gradient(width: int = 160, height: int = 120) -> Image.Image:
    x = np.linspace(0, 255, width, dtype=np.uint8)[None, :]
    y = np.linspace(0, 255, height, dtype=np.uint8)[:, None]
    arr = np.stack(
        (
            np.broadcast_to(x, (height, width)),
            np.broadcast_to(y, (height, width)),
            np.full((height, width), 120, dtype=np.uint8),
        ),
        axis=-1,
    )
    return Image.fromarray(arr)


def test_rgb_pil_roundtrip() -> None:
    arr = np.zeros((7, 5, 3), dtype=np.uint8)
    arr[2, 3] = (10, 20, 30)
    image = imaging.rgb_to_pil(arr)
    assert image.size == (5, 7)
    assert image.mode == "RGB"
    back = imaging.pil_to_rgb(image)
    assert np.array_equal(back, arr)


def test_fit_cover_crops_and_resizes_without_letterboxing() -> None:
    image = gradient(200, 100)
    fitted = imaging.fit_cover(image, (100, 100))
    assert fitted.size == (100, 100)
    # Cover crops horizontally (200x100 -> 100x100 before resize).
    assert np.asarray(fitted).mean() > 0


def test_fit_contain_letterboxes_on_background() -> None:
    image = Image.new("RGB", (20, 10), (255, 255, 255))
    fitted = imaging.fit_contain(image, (30, 30), (255, 0, 255))
    assert fitted.size == (30, 30)
    assert fitted.getpixel((0, 0)) == (255, 0, 255)
    assert fitted.getpixel((15, 15)) == (255, 255, 255)


def test_zoom_crop_centres_and_scales() -> None:
    image = Image.new("RGB", (100, 100), (10, 10, 10))
    for x in range(45, 55):
        for y in range(45, 55):
            image.putpixel((x, y), (240, 30, 20))
    zoomed = imaging.zoom_crop(image, 2.0, target_size=(50, 50))
    assert zoomed.size == (50, 50)
    r, g, b = zoomed.getpixel((25, 25))
    assert r > 200 and g < 60


def test_exposure_brightens_darkens_and_is_neutral_at_zero() -> None:
    arr = np.full((4, 4, 3), 100, dtype=np.uint8)
    brighter = imaging.apply_exposure(arr, 1.0)
    darker = imaging.apply_exposure(arr, -1.0)
    neutral = imaging.apply_exposure(arr, 0.0)
    assert brighter.mean() > arr.mean() > darker.mean()
    assert np.array_equal(neutral, arr)


def test_ev_and_zoom_formatting() -> None:
    assert imaging.format_ev(0.0) == "+0.0"
    assert imaging.format_ev(0.5) == "+0.5"
    assert imaging.format_ev(-1.0) == "-1.0"
    assert imaging.format_zoom(1.0) == "1.0x"
    assert imaging.format_zoom(2.5) == "2.5x"


def test_battery_reads_sysfs_and_falls_back(tmp_path: Path) -> None:
    assert imaging.read_battery_pct(tmp_path) == imaging.BATTERY_FALLBACK_PCT
    battery = tmp_path / "BAT0"
    battery.mkdir()
    (battery / "capacity").write_text("87\n", encoding="ascii")
    assert imaging.read_battery_pct(tmp_path) == 87
    (battery / "capacity").write_text("not-a-number", encoding="ascii")
    assert imaging.read_battery_pct(tmp_path) == imaging.BATTERY_FALLBACK_PCT
    (battery / "capacity").write_text("120", encoding="ascii")
    assert imaging.read_battery_pct(tmp_path) == imaging.BATTERY_FALLBACK_PCT


def test_battery_never_raises_on_bad_roots(tmp_path: Path) -> None:
    assert imaging.read_battery_pct(tmp_path / "missing") == imaging.BATTERY_FALLBACK_PCT
    a_file = tmp_path / "file"
    a_file.write_text("x")
    assert imaging.read_battery_pct(a_file) == imaging.BATTERY_FALLBACK_PCT


def test_mock_camera_shapes_determinism_and_motion() -> None:
    cam = camera.MockCamera(seed=3)
    cam.start()
    preview = cam.preview()
    assert preview.shape == (480, 640, 3)
    assert preview.dtype == np.uint8

    a = cam.render(2.0, (320, 240))
    b = cam.render(2.0, (320, 240))
    c = cam.render(2.8, (320, 240))
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)
    assert float(np.abs(a.astype(np.float32) - c.astype(np.float32)).mean()) > 0.2

    still = cam.capture_still()
    assert still.shape == (1232, 1640, 3)
    assert still.dtype == np.uint8
    cam.stop()


def test_mock_camera_seed_changes_scene() -> None:
    first = camera.MockCamera(seed=1).render(1.0, (160, 120))
    second = camera.MockCamera(seed=2).render(1.0, (160, 120))
    assert not np.array_equal(first, second)


def test_open_camera_mock_fallback_is_clearly_labelled() -> None:
    source, notes = app_module.open_camera(force_mock=True)
    try:
        assert isinstance(source, camera.MockCamera)
        assert any("mock" in note.lower() for note in notes)
        frame = source.preview()
        assert frame.shape == (480, 640, 3)
    finally:
        source.stop()
