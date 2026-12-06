"""PhotoStore tests: atomic EXIF saves, sorting, trash moves, env paths."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from cardcam import config, imaging, storage


def solid(width: int = 8, height: int = 6, color=(40, 90, 140)) -> np.ndarray:
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    arr[:, :] = color
    arr[height // 2, width // 2] = (240, 220, 180)
    return arr


def test_save_creates_timestamped_exif_jpeg(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path / "photos")
    when = datetime(2026, 1, 2, 3, 4, 5)
    photo = store.save(
        solid(),
        film="VELVIA",
        zoom=1.5,
        ev=0.5,
        when=when,
    )
    assert photo.path.exists()
    assert photo.path.parent == store.root
    assert photo.path.name.startswith("CCZ_20260102_030405")
    assert photo.path.suffix == ".jpg"
    assert store.count() == 1
    assert photo.width == 8 and photo.height == 6
    assert photo.film == "VELVIA"

    with Image.open(photo.path) as image:
        exif = image.getexif()
        assert exif[imaging.TAG_MAKE] == "M5Stack"
        assert exif[imaging.TAG_MODEL] == "M5Stack Cardputer Zero"
        assert exif[imaging.TAG_SOFTWARE] == "CardCam Zero"
        assert str(exif[imaging.TAG_DATETIME_ORIGINAL]) == "2026:01:02 03:04:05"
        focal = exif[imaging.TAG_FOCAL_LENGTH]
        if isinstance(focal, tuple):
            focal = focal[0] / focal[1]
        assert float(focal) == pytest.approx(3.04, abs=0.001)
        assert int(exif[imaging.TAG_FOCAL_LENGTH_35MM]) == 28
        comment = exif[imaging.TAG_USER_COMMENT]
        if isinstance(comment, bytes):
            comment = comment.decode("ascii", "replace")
        assert "Film: VELVIA" in comment
        assert "Zoom: 1.5x" in comment
        assert "EV: +0.5" in comment


def test_save_is_atomic_and_leaves_no_temp_files(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path)
    store.save(solid(), film="PROVIA")
    leftovers = [p.name for p in store.root.iterdir() if p.suffix != ".jpg"]
    assert leftovers == []
    assert all(not p.name.endswith(".tmp") for p in store.root.iterdir())


def test_same_timestamp_gets_unique_filenames(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path)
    when = datetime(2026, 2, 3, 4, 5, 6)
    first = store.save(solid(), film="PROVIA", when=when)
    second = store.save(solid(), film="PROVIA", when=when)
    assert first.path != second.path
    assert first.path.exists() and second.path.exists()
    assert store.count() == 2


def test_list_is_sorted_and_ignores_non_jpgs(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path)
    store.ensure()
    store.save(solid(), film="PROVIA", when=datetime(2026, 1, 1, 1, 0, 0))
    store.save(solid(), film="VELVIA", when=datetime(2026, 1, 1, 2, 0, 0))
    (tmp_path / "notes.txt").write_text("ignore me")
    store.trash.mkdir(exist_ok=True)
    (store.trash / "old.jpg").write_bytes(b"not listed")
    photos = store.list()
    assert [p.film for p in photos] == ["PROVIA", "VELVIA"]
    assert photos[0].taken_at < photos[1].taken_at
    assert store.latest() is not None
    assert store.latest().film == "VELVIA"


def test_delete_moves_to_trash_and_advances_listing(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path)
    photo = store.save(solid(), film="PROVIA")
    trashed = store.delete(photo)
    assert trashed is not None
    assert trashed.exists()
    assert trashed.parent == store.trash
    assert not photo.path.exists()
    assert store.count() == 0
    # A second delete of the now-missing original is a no-op.
    assert store.delete(photo) is None


def test_delete_rejects_paths_outside_the_store(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path / "photos")
    store.ensure()
    outsider = tmp_path / "outsider.jpg"
    outsider.write_bytes(b"x")
    assert store.delete(outsider) is None
    assert outsider.exists()


def test_env_variable_selects_photo_directory(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "elsewhere"
    monkeypatch.setenv(config.PHOTOS_DIR_ENV, str(target))
    assert config.default_photos_dir() == target
    assert storage.PhotoStore().root == target


def test_foreign_jpeg_metadata_falls_back_gracefully(tmp_path: Path) -> None:
    path = tmp_path / "foreign.jpg"
    Image.new("RGB", (12, 9), (10, 20, 30)).save(path, "JPEG")
    photo = storage.Photo.from_path(path)
    assert photo.film == "PROVIA"
    assert photo.width == 12 and photo.height == 9
    assert photo.size_bytes > 0
    assert isinstance(photo.taken_at, datetime)


def test_delete_does_not_clobber_existing_trash_names(tmp_path: Path) -> None:
    store = storage.PhotoStore(tmp_path)
    first = store.save(solid(), film="PROVIA", when=datetime(2026, 1, 1))
    # Manually put a conflicting file in the trash.
    store.trash.mkdir(exist_ok=True)
    collision = store.trash / first.path.name
    collision.write_bytes(b"old trash")
    trashed = store.delete(first)
    assert trashed is not None
    assert trashed != collision
    assert collision.read_bytes() == b"old trash"
