"""Pure-Pillow 320x170 UI renderer.

No pygame (and no numpy image work) here: the renderer takes prepared PIL
frames plus pure state and draws the viewfinder, review screen, delete
confirmation, film picker and toasts.  Keeping it pure makes screenshots and
UI tests deterministic.
"""

from __future__ import annotations

import time
from functools import lru_cache
from typing import Dict, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import config, films, imaging, state, storage

FONT_PATH = config.FONT_PATH

LIVE_FRAME_BOX = (0, 0, config.PREVIEW_W - 1, config.PREVIEW_H - 1)
SIDEBAR_X = config.PREVIEW_W
SIDEBAR_INNER_X = SIDEBAR_X + config.SIDEBAR_MARGIN
SIDEBAR_RIGHT = config.SCREEN_W - config.SIDEBAR_MARGIN

_font_cache: Dict[int, object] = {}


@lru_cache(maxsize=4)
def _load_font(size: int):
    try:
        return ImageFont.truetype(str(FONT_PATH), int(size))
    except (OSError, ValueError):
        # Bundled font missing? A clean bitmap fallback keeps the UI usable.
        return ImageFont.load_default()


def font_for(size: int):
    """Return a cached font for ``size`` (Silkscreen or bitmap fallback)."""
    cached = _font_cache.get(size)
    if cached is None:
        cached = _load_font(size)
        _font_cache[size] = cached
    return cached


def clear_font_cache() -> None:
    """Clear cached fonts and rendered text (tests monkeypatch the font path)."""
    _font_cache.clear()
    _load_font.cache_clear()
    _text_sprite.cache_clear()


@lru_cache(maxsize=512)
def _text_sprite(text: str, size: int, color: Tuple[int, int, int]) -> Image.Image:
    """Render a small text sprite once, then paste it instead of re-hinting.

    FreeType rasterisation dominates a naive 320x170 UI redraw; caching the
    ~static labels and dynamic values keeps the whole frame well under a
    millisecond for text.
    """
    font = font_for(size)
    bbox = font.getbbox(text)
    width = max(1, int(bbox[2] - bbox[0]))
    height = max(1, int(bbox[3] - bbox[1]))
    sprite = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sprite)
    draw.fontmode = "1"
    draw.text((-bbox[0], -bbox[1]), text, font=font, fill=color)
    return sprite


def _draw_text(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, size: int, fill) -> None:
    """Draw text aligned by its visible ink top-left (pixel-font friendly)."""
    color = tuple(int(c) for c in fill[:3])  # type: ignore[index]
    image = getattr(draw, "_image", None)
    if image is None:  # very old/alternate Pillow: draw directly, uncached.
        draw.text((x, y), text, font=font_for(size), fill=color)
        return
    sprite = _text_sprite(text, int(size), color)
    image.paste(sprite, (int(round(x)), int(round(y))), sprite)


def text_width(text: str, size: int) -> int:
    """Pixel width of ``text`` as drawn by the UI."""
    bbox = font_for(size).getbbox(text)
    return max(1, int(bbox[2] - bbox[0]))


def _draw_text_right(
    draw: ImageDraw.ImageDraw, right: float, y: float, text: str, size: int, fill
) -> None:
    _draw_text(draw, right - text_width(text, size), y, text, size, fill)


def _draw_text_center(
    draw: ImageDraw.ImageDraw, cx: float, y: float, text: str, size: int, fill
) -> None:
    _draw_text(draw, cx - text_width(text, size) / 2.0, y, text, size, fill)


def _wrap_text(text: str, size: int, max_width: int) -> Tuple[str, ...]:
    """Greedy word wrap, with hard splitting for single long words."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and text_width(candidate, size) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    if not lines:
        return ("",)
    # Hard-split pathological words.
    final = []
    for line in lines:
        while text_width(line, size) > max_width and len(line) > 1:
            cut = len(line)
            while cut > 1 and text_width(line[:cut], size) > max_width:
                cut -= 1
            final.append(line[:cut])
            line = line[cut:]
        final.append(line)
    return tuple(final)


def _as_pil(image) -> Optional[Image.Image]:
    if image is None:
        return None
    if isinstance(image, Image.Image):
        return image
    arr = np.asarray(image)
    if arr.ndim == 3 and arr.shape[2] == 3:
        return imaging.rgb_to_pil(arr)
    raise TypeError("frame must be a PIL image or (H, W, 3) uint8 array")


# ---------------------------------------------------------------------------
# Small drawn icons
# ---------------------------------------------------------------------------
def _battery_icon(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    pct: int,
    *,
    width: int = 24,
    height: int = 11,
    color: Tuple[int, int, int] = config.COLOR_DIM,
) -> None:
    """Draw a battery outline, fill and terminal nub (no font glyphs)."""
    pct = max(0, min(100, int(pct)))
    fill_color = config.COLOR_ACCENT if pct <= 20 else config.COLOR_TEXT
    draw.rounded_rectangle(
        (x, y, x + width, y + height),
        radius=2,
        outline=color,
        width=1,
    )
    draw.rectangle(
        (x + width + 1, y + height // 3, x + width + 3, y + height - height // 3),
        fill=color,
    )
    inner_left = x + 2
    inner_width = width - 4
    bar_w = int(round(inner_width * pct / 100.0))
    if bar_w > 0:
        draw.rectangle(
            (inner_left, y + 3, inner_left + bar_w - 1, y + height - 3),
            fill=fill_color,
        )


def _shot_icon(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    color: Tuple[int, int, int] = config.COLOR_DIM,
) -> None:
    """A tiny photo-frame icon for the shot counter."""
    draw.rounded_rectangle((x, y, x + 12, y + 9), radius=1, outline=color, width=1)
    draw.ellipse((x + 2, y + 2, x + 5, y + 5), outline=color, width=1)
    draw.polygon(
        ((x + 2, y + 8), (x + 6, y + 4), (x + 9, y + 7), (x + 11, y + 5), (x + 11, y + 8)),
        fill=color,
    )


def _play_icon(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    color: Tuple[int, int, int] = config.COLOR_DIM,
) -> None:
    draw.polygon(((x, y), (x, y + 8), (x + 7, y + 4)), fill=color)


def _trash_icon(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    color: Tuple[int, int, int] = config.COLOR_DIM,
) -> None:
    draw.rectangle((x + 2, y + 3, x + 8, y + 10), outline=color, width=1)
    draw.rectangle((x + 1, y + 1, x + 9, y + 2), fill=color)
    draw.rectangle((x + 4, y, x + 6, y + 1), fill=color)
    draw.line((x + 4, y + 5, x + 4, y + 8), fill=color)
    draw.line((x + 6, y + 5, x + 6, y + 8), fill=color)


def _rule(draw: ImageDraw.ImageDraw, y: int, color: Tuple[int, int, int] = config.COLOR_LINE) -> None:
    draw.line((SIDEBAR_INNER_X, y, SIDEBAR_RIGHT, y), fill=color, width=1)


def _swatch_bar(draw: ImageDraw.ImageDraw, x: int, y: int, width: int, colors) -> None:
    gap = 2
    count = len(colors)
    segment = max(4, (width - gap * (count - 1)) // count)
    for index, color in enumerate(colors):
        left = x + index * (segment + gap)
        draw.rectangle((left, y, left + segment - 1, y + 3), fill=color)
    draw.line(
        (x, y + 5, x + width - 1, y + 5),
        fill=config.COLOR_SWATCH_BORDER,
        width=1,
    )


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def _draw_sidebar_live(
    draw: ImageDraw.ImageDraw,
    state_: state.AppState,
    photos: Sequence[storage.Photo],
    battery_pct: int,
) -> None:
    x = SIDEBAR_INNER_X
    film = state_.film
    _draw_text(draw, x, 5, "FILM", 8, config.COLOR_DIM)
    draw.rectangle((x + 30, 9, x + 38, 9), fill=config.COLOR_ACCENT)
    for line_no, line in enumerate(film.lines[:2]):
        _draw_text(draw, x, 14 + line_no * 13, line, 12, config.COLOR_TEXT)

    # Swatch strip in a fixed slot so the sidebar does not jump between films.
    swatch_y = 43
    _swatch_bar(draw, x, swatch_y, config.SIDEBAR_INNER_W, film.swatch)
    _rule(draw, swatch_y + 10)

    battery_y = swatch_y + 19
    _battery_icon(draw, x, battery_y, battery_pct)
    _draw_text(draw, x + 29, battery_y - 1, f"{int(battery_pct)}%", 10, config.COLOR_TEXT)

    count_y = battery_y + 17
    _shot_icon(draw, x, count_y + 1)
    _draw_text(draw, x + 17, count_y, f"{len(photos):03d}", 10, config.COLOR_TEXT)
    _draw_text(draw, x + 42, count_y + 2, "SHOTS", 8, config.COLOR_DIM)

    _rule(draw, count_y + 16)
    row_y = count_y + 23
    _draw_text(draw, x, row_y, "4:3", 8, config.COLOR_DIM)
    _draw_text(draw, x, row_y + 11, "ZOOM", 8, config.COLOR_DIM)
    _draw_text_right(
        draw, SIDEBAR_RIGHT, row_y + 11, imaging.format_zoom(state_.zoom), 8, config.COLOR_TEXT
    )
    _draw_text(draw, x, row_y + 22, "EV", 8, config.COLOR_DIM)
    _draw_text_right(
        draw, SIDEBAR_RIGHT, row_y + 22, imaging.format_ev(state_.ev), 8, config.COLOR_TEXT
    )

    # Bottom hint: a lit dot means the grid is on.
    hint_y = 153
    dot = config.COLOR_ACCENT if state_.grid else config.COLOR_LINE
    draw.rectangle((x, hint_y + 3, x + 3, hint_y + 6), fill=dot)
    _draw_text(draw, x + 8, hint_y, "GRID", 8, config.COLOR_DIM)
    _draw_text_right(draw, SIDEBAR_RIGHT, hint_y, "G", 8, config.COLOR_FAINT)


def _photo_film_lines(photo: storage.Photo) -> Tuple[str, ...]:
    wanted = photo.film.strip().upper()
    for film in films.FILMS:
        if wanted in (film.display_name, film.name):
            return film.lines
    return _wrap_text(wanted or "UNKNOWN", 10, config.SIDEBAR_INNER_W)


def _draw_sidebar_review(
    draw: ImageDraw.ImageDraw,
    state_: state.AppState,
    photos: Sequence[storage.Photo],
    battery_pct: int,
) -> None:
    x = SIDEBAR_INNER_X
    draw.rectangle((x, 7, x + 3, 10), fill=config.COLOR_ACCENT)
    _draw_text(draw, x + 8, 5, "REVIEW", 8, config.COLOR_DIM)

    total = len(photos)
    if total:
        index = max(0, min(state_.review_index, total - 1))
        photo = photos[index]
        counter = f"{index + 1:02d}/{total:02d}"
        counter_size = 16 if text_width(counter, 16) <= config.SIDEBAR_INNER_W else 12
        _draw_text(draw, x, 18, counter, counter_size, config.COLOR_TEXT)
        _rule(draw, 42)
        _draw_text(draw, x, 49, photo.taken_at.strftime("%Y-%m-%d"), 8, config.COLOR_DIM)
        _draw_text(draw, x, 60, photo.taken_at.strftime("%H:%M:%S"), 8, config.COLOR_DIM)
        _rule(draw, 74)
        _draw_text(draw, x, 81, "FILM", 8, config.COLOR_FAINT)
        for line_no, line in enumerate(_photo_film_lines(photo)[:2]):
            _draw_text(draw, x, 91 + line_no * 12, line, 10, config.COLOR_TEXT)
    else:
        _draw_text(draw, x, 18, "00/00", 16, config.COLOR_TEXT)
        _rule(draw, 42)
        _draw_text(draw, x, 50, "NO PHOTOS", 10, config.COLOR_DIM)
        _draw_text(draw, x, 64, "8  TO RETURN", 8, config.COLOR_FAINT)

    battery_y = 131
    _battery_icon(draw, x, battery_y, battery_pct, width=20, height=9)
    _draw_text(draw, x + 25, battery_y - 1, f"{int(battery_pct)}%", 8, config.COLOR_DIM)

    hint_y = 153
    _trash_icon(draw, x, hint_y - 1, config.COLOR_FAINT)
    if state_.mode is state.Mode.CONFIRM_DELETE:
        _draw_text(draw, x + 14, hint_y, "DEL AGAIN", 8, config.COLOR_ACCENT_SOFT)
    else:
        _draw_text(draw, x + 14, hint_y, "DEL TRASH", 8, config.COLOR_FAINT)
    _play_icon(draw, SIDEBAR_RIGHT - 7, hint_y - 1, config.COLOR_FAINT)


# ---------------------------------------------------------------------------
# View overlays
# ---------------------------------------------------------------------------
def _draw_grid(image: Image.Image) -> None:
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for frac in (1 / 3, 2 / 3):
        x = int(round(config.PREVIEW_W * frac))
        y = int(round(config.PREVIEW_H * frac))
        draw.line((x, 0, x, config.PREVIEW_H), fill=(238, 231, 216, 52), width=1)
        draw.line((0, y, config.PREVIEW_W, y), fill=(238, 231, 216, 52), width=1)
    image.alpha_composite(overlay)


def _draw_focus_box(image: Image.Image) -> None:
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx = config.PREVIEW_W // 2
    cy = config.PREVIEW_H // 2
    w, h = 11, 8
    arm = 4
    color = (238, 231, 216, 170)
    # Four corner brackets, deliberately small and understated.
    segments = (
        ((cx - w, cy - h), (cx - w + arm, cy - h)),
        ((cx - w, cy - h), (cx - w, cy - h + arm)),
        ((cx + w, cy - h), (cx + w - arm, cy - h)),
        ((cx + w, cy - h), (cx + w, cy - h + arm)),
        ((cx - w, cy + h), (cx - w + arm, cy + h)),
        ((cx - w, cy + h), (cx - w, cy + h - arm)),
        ((cx + w, cy + h), (cx + w - arm, cy + h)),
        ((cx + w, cy + h), (cx + w, cy + h - arm)),
    )
    for start, end in segments:
        draw.line((start, end), fill=color, width=1)
    draw.point((cx, cy), fill=(238, 231, 216, 110))
    image.alpha_composite(overlay)


def _draw_flash(image: Image.Image, alpha: float) -> None:
    if alpha <= 0.0:
        return
    overlay = Image.new("RGBA", image.size, (255, 255, 255, int(max(0.0, min(1.0, alpha)) * 225)))
    image.alpha_composite(overlay)


def _draw_toast(image: Image.Image, text: str) -> None:
    if not text:
        return
    size = 10
    text_w = text_width(text, size)
    box_w = min(config.PREVIEW_W - 16, text_w + 26)
    box_h = 20
    left = (config.PREVIEW_W - box_w) // 2
    top = config.PREVIEW_H - box_h - 12
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle(
        (left, top, left + box_w, top + box_h),
        radius=3,
        fill=(8, 8, 8, 222),
        outline=(74, 68, 59, 255),
        width=1,
    )
    draw.rectangle((left + 5, top + 6, left + 6, top + box_h - 6), fill=config.COLOR_ACCENT)
    image.alpha_composite(overlay)
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    _draw_text_center(draw, left + box_w / 2 + 3, top + 5, text, size, config.COLOR_TEXT)


def _draw_delete_bar(image: Image.Image, remaining: float, total: float) -> None:
    draw = ImageDraw.Draw(image)
    bar_top = config.PREVIEW_H - 22
    draw.rectangle((0, bar_top, config.PREVIEW_W - 1, config.PREVIEW_H - 1), fill=(185, 42, 28))
    draw.rectangle((0, bar_top, config.PREVIEW_W - 1, bar_top + 1), fill=config.COLOR_ACCENT_SOFT)
    _draw_text_center(
        draw, config.PREVIEW_W / 2, bar_top + 5, "DELETE? PRESS AGAIN", 10, (255, 244, 228)
    )
    fraction = max(0.0, min(1.0, remaining / total if total > 0 else 0.0))
    if fraction > 0:
        draw.rectangle(
            (0, config.PREVIEW_H - 3, int((config.PREVIEW_W - 1) * fraction), config.PREVIEW_H - 1),
            fill=(255, 214, 170),
        )


def _draw_picker(image: Image.Image, active_index: int) -> None:
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, config.PREVIEW_W, config.PREVIEW_H), fill=(7, 7, 7, 228))
    draw.fontmode = "1"
    _draw_text(draw, 10, 5, "SELECT FILM", 8, config.COLOR_DIM)
    _draw_text_right(draw, config.PREVIEW_W - 10, 5, "1-8", 8, config.COLOR_ACCENT_SOFT)

    left = 8
    top = 20
    cell_w = (config.PREVIEW_W - 2 * left - 4) // 2
    cell_h = 30
    for index, film in enumerate(films.FILMS):
        row, col = divmod(index, 2)
        x = left + col * (cell_w + 4)
        y = top + row * (cell_h + 2)
        selected = index == active_index
        fill = (33, 30, 27, 245) if selected else (17, 16, 15, 220)
        outline = config.COLOR_ACCENT if selected else (52, 48, 43, 255)
        draw.rectangle((x, y, x + cell_w - 1, y + cell_h - 1), fill=fill, outline=outline)
        number_color = config.COLOR_ACCENT if selected else config.COLOR_FAINT
        _draw_text(draw, x + 5, y + 5, str(index + 1), 8, number_color)
        for line_no, line in enumerate(film.lines[:2]):
            _draw_text(
                draw,
                x + 16,
                y + 5 + line_no * 9,
                line,
                8,
                config.COLOR_TEXT if selected else config.COLOR_DIM,
            )
    _draw_text(draw, 10, 156, "ESC  CANCEL", 8, config.COLOR_FAINT)
    _draw_text_right(draw, config.PREVIEW_W - 10, 156, "ENTER  KEEP", 8, config.COLOR_FAINT)
    image.alpha_composite(overlay)


def _draw_no_frame(image: Image.Image, message: str = "NO SIGNAL") -> None:
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    draw.rectangle((0, 0, config.PREVIEW_W - 1, config.PREVIEW_H - 1), fill=config.COLOR_CHARCOAL)
    _draw_text_center(draw, config.PREVIEW_W / 2, 76, message, 10, config.COLOR_FAINT)


# ---------------------------------------------------------------------------
# Main renderer
# ---------------------------------------------------------------------------
def render_frame(
    state_: state.AppState,
    frame,
    photos: Sequence[storage.Photo] = (),
    battery_pct: int = 76,
    *,
    review_image=None,
    now: Optional[float] = None,
) -> Image.Image:
    """Render one complete 320x170 frame.

    ``frame`` is the live preview (already cropped/zoomed/film-processed by
    the controller).  In REVIEW/CONFIRM_DELETE, pass the full photo via
    ``review_image``.  ``now`` controls toasts, flash and the delete countdown;
    pass a fixed value for deterministic screenshots.
    """
    if now is None:
        now = time.monotonic()
    canvas = Image.new("RGBA", (config.SCREEN_W, config.SCREEN_H), config.COLOR_BG + (255,))
    canvas.paste(Image.new("RGB", (config.PREVIEW_W, config.PREVIEW_H), config.COLOR_CHARCOAL), (0, 0))

    reviewish = state_.mode in (state.Mode.REVIEW, state.Mode.CONFIRM_DELETE)
    if reviewish:
        photo_image = _as_pil(review_image)
        if photo_image is None:
            _draw_no_frame(canvas, "PHOTO MISSING")
        else:
            fitted = imaging.fit_contain(
                photo_image, (config.PREVIEW_W, config.PREVIEW_H), (0, 0, 0)
            )
            canvas.paste(fitted, (0, 0))
    else:
        live = _as_pil(frame)
        if live is None:
            _draw_no_frame(canvas)
        else:
            fitted = imaging.fit_cover(live, (config.PREVIEW_W, config.PREVIEW_H))
            canvas.paste(fitted, (0, 0))

    # --- preview overlays (RGBA compositing for subtle lines) -------------
    if state_.mode is state.Mode.LIVE:
        ImageDraw.Draw(canvas).rectangle(LIVE_FRAME_BOX, outline=(58, 53, 47), width=1)
        if state_.grid:
            _draw_grid(canvas)
        if not state_.picker_open:
            _draw_focus_box(canvas)
        _draw_flash(canvas, state.flash_alpha(state_, now))
        toast = state.visible_toast(state_, now)
        if toast and not state_.picker_open:
            _draw_toast(canvas, toast)
        if state_.picker_open:
            _draw_picker(canvas, state_.film_index)
    else:
        ImageDraw.Draw(canvas).rectangle(LIVE_FRAME_BOX, outline=(52, 47, 41), width=1)
        if state_.mode is state.Mode.CONFIRM_DELETE:
            _draw_delete_bar(
                canvas,
                state.confirm_remaining(state_, now),
                config.DELETE_CONFIRM_SECONDS,
            )
        else:
            toast = state.visible_toast(state_, now)
            if toast:
                _draw_toast(canvas, toast)

    # --- sidebar ----------------------------------------------------------
    draw = ImageDraw.Draw(canvas)
    draw.fontmode = "1"
    draw.rectangle(
        (SIDEBAR_X, 0, config.SCREEN_W - 1, config.SCREEN_H - 1), fill=config.COLOR_PANEL
    )
    draw.line((SIDEBAR_X, 0, SIDEBAR_X, config.SCREEN_H), fill=(50, 45, 40), width=1)
    if state_.mode is state.Mode.LIVE:
        _draw_sidebar_live(draw, state_, photos, battery_pct)
    else:
        _draw_sidebar_review(draw, state_, photos, battery_pct)
    return canvas.convert("RGB")


__all__ = [
    "clear_font_cache",
    "font_for",
    "render_frame",
    "text_width",
]
