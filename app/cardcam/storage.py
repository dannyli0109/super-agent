"""Photo library: timestamped captures, listing, EXIF metadata, trash."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

import numpy as np
from PIL import Image

from . import config, imaging

_PHOTO_SUFFIXES = {".jpg", ".jpeg"}
_DATETIME_FORMATS = ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S")


@dataclass(frozen=True)
class Photo:
    """Metadata for a single saved capture."""

    path: Path
    film: str
    taken_at: datetime
    width: int
    height: int
    size_bytes: int

    @classmethod
    def from_path(cls, path: Union[str, Path]) -> "Photo":
        """Read a photo's metadata, falling back gracefully for foreign files."""
        photo_path = Path(path)
        stat = photo_path.stat()
        width = height = 0
        try:
            with Image.open(photo_path) as image:
                width, height = image.size
                exif = image.getexif()
        except (OSError, ValueError):
            exif = None

        film = ""
        taken_at = datetime.fromtimestamp(stat.st_mtime)
        if exif is not None:
            film = imaging.film_from_user_comment(exif.get(imaging.TAG_USER_COMMENT))
            stamp = exif.get(imaging.TAG_DATETIME_ORIGINAL) or exif.get(
                imaging.TAG_DATETIME
            )
            if stamp:
                for fmt in _DATETIME_FORMATS:
                    try:
                        taken_at = datetime.strptime(str(stamp).strip(), fmt)
                        break
                    except ValueError:
                        continue
        return cls(
            path=photo_path,
            film=film or "PROVIA",
            taken_at=taken_at,
            width=width,
            height=height,
            size_bytes=stat.st_size,
        )


class PhotoStore:
    """Manage the capture directory and its ``.trash`` subfolder.

    Listing only uses metadata (no pixel decoding), so it stays cheap even on
    a slow microSD card with hundreds of photos.
    """

    def __init__(self, root: Union[str, Path, None] = None) -> None:
        self.root = Path(root) if root is not None else config.default_photos_dir()

    @property
    def trash(self) -> Path:
        return self.root / config.TRASH_DIR_NAME

    def ensure(self) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    # -- naming ------------------------------------------------------------
    def next_path(self, when: Optional[datetime] = None) -> Path:
        """Return a unique timestamped path (does not create the file)."""
        stamp = when or datetime.now()
        base = stamp.strftime("CCZ_%Y%m%d_%H%M%S_%f")[:-3]
        candidate = self.root / f"{base}.jpg"
        suffix = 1
        while candidate.exists():
            candidate = self.root / f"{base}_{suffix:02d}.jpg"
            suffix += 1
        return candidate

    # -- writes ------------------------------------------------------------
    def save(
        self,
        rgb: np.ndarray,
        *,
        film: str,
        zoom: float = 1.0,
        ev: float = 0.0,
        when: Optional[datetime] = None,
        quality: int = config.CAPTURE_QUALITY,
    ) -> Photo:
        """Save a capture atomically and return its metadata."""
        self.ensure()
        path = self.next_path(when)
        imaging.save_jpeg_with_exif(
            path,
            rgb,
            film=film,
            zoom=zoom,
            ev=ev,
            when=when,
            quality=quality,
        )
        return Photo.from_path(path)

    # -- reads -------------------------------------------------------------
    def list(self) -> List[Photo]:
        """Return photos oldest-first, skipping the trash and stray files."""
        if not self.root.exists():
            return []
        paths = [
            entry
            for entry in self.root.iterdir()
            if entry.is_file() and entry.suffix.lower() in _PHOTO_SUFFIXES
        ]
        paths.sort(key=lambda p: p.name)
        photos: List[Photo] = []
        for path in paths:
            try:
                photos.append(Photo.from_path(path))
            except OSError:
                continue
        return photos

    def count(self) -> int:
        return len(self.list())

    def latest(self) -> Optional[Photo]:
        photos = self.list()
        return photos[-1] if photos else None

    # -- deletes -----------------------------------------------------------
    def delete(self, photo: Union[Photo, str, Path]) -> Optional[Path]:
        """Move a photo into ``.trash``; return the new path (or ``None``)."""
        path = photo.path if isinstance(photo, Photo) else Path(photo)
        try:
            path = path.resolve()
            root = self.root.resolve()
            if path.parent != root or not path.is_file():
                return None
        except OSError:
            return None
        self.trash.mkdir(parents=True, exist_ok=True)
        destination = self.trash / path.name
        counter = 1
        while destination.exists():
            destination = self.trash / f"{path.stem}_{counter:02d}{path.suffix}"
            counter += 1
        try:
            os.replace(path, destination)
        except OSError:
            return None
        return destination

    # -- review helpers ----------------------------------------------------
    def load_image(self, photo: Photo) -> Optional[Image.Image]:
        """Load a photo for review, returning ``None`` if it vanished."""
        try:
            with Image.open(photo.path) as image:
                return image.convert("RGB")
        except (OSError, ValueError):
            return None
