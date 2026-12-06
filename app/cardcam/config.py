"""Central configuration for CardCam Zero.

This module holds *data* only: paths, display geometry, defaults, palette,
keyboard bindings and panel wiring.  Keeping it dependency-free means the
pure modules (state, render, input) can import it without cycles.

About the number keys
---------------------
The product brief lists both ``5/6/7/8`` camera controls *and* ``1-8`` for
direct film selection.  Those overlap, so the app resolves it explicitly:

* in the viewfinder, ``5`` / ``6`` / ``7`` / ``8`` keep their camera meaning
  (zoom out, shutter, zoom in, review);
* ``Alt+1`` .. ``Alt+8`` select a film in the viewfinder -- one keystroke;
* pressing ``F`` (or Tab) opens the on-screen film picker, where plain
  ``1`` .. ``8`` choose a film directly and immediately.

The panel has no film keys, so it never runs into this ambiguity.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Mapping, Tuple

# ---------------------------------------------------------------------------
# Files and paths
# ---------------------------------------------------------------------------
APP_ROOT = Path(__file__).resolve().parent.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_ROOT / "assets"
FONT_PATH = ASSETS_DIR / "fonts" / "Silkscreen-Regular.ttf"

PHOTOS_DIR_ENV = "CARDCAM_PHOTOS"
TRASH_DIR_NAME = ".trash"


def default_photos_dir() -> Path:
    """Return the capture directory, honouring ``CARDCAM_PHOTOS``."""
    override = os.environ.get(PHOTOS_DIR_ENV)
    if override:
        return Path(override).expanduser()
    return Path.home() / "Pictures" / "CardCam"


def default_screenshots_dir() -> Path:
    """Default output for ``--demo`` (inside the checkout)."""
    return APP_ROOT / "screenshots"


# ---------------------------------------------------------------------------
# Display / UI geometry
# ---------------------------------------------------------------------------
SCREEN_W = 320
SCREEN_H = 170
PREVIEW_W = 226
PREVIEW_H = 170
SIDEBAR_W = SCREEN_W - PREVIEW_W  # 94
SIDEBAR_MARGIN = 8
SIDEBAR_INNER_W = SIDEBAR_W - 2 * SIDEBAR_MARGIN  # 78

# 4:3 sensor frames.
PREVIEW_FRAME_SIZE: Tuple[int, int] = (640, 480)
CAPTURE_SIZE: Tuple[int, int] = (1640, 1232)

FPS = 30
CAPTURE_QUALITY = 92

# Exposure is mapped to -2..+2 EV (third-stop-friendly in the UI).
EV_MIN = -2.0
EV_MAX = 2.0
EV_STEP = 0.5

# Digital zoom stops.  1.0x is the full sensor view.
ZOOM_LEVELS: Tuple[float, ...] = (1.0, 1.5, 2.0, 3.0)
DEFAULT_ZOOM_INDEX = 0

DEFAULT_FILM_INDEX = 0

# Toast / flash timings (seconds).
FILM_TOAST_SECONDS = 1.4
SAVE_TOAST_SECONDS = 1.4
FLASH_SECONDS = 0.18
DELETE_CONFIRM_SECONDS = 3.0

# ---------------------------------------------------------------------------
# Palette -- matte blacks, warm white, one Fuji-red accent.
# ---------------------------------------------------------------------------
COLOR_BG = (12, 12, 13)
COLOR_PANEL = (18, 18, 18)
COLOR_TEXT = (238, 231, 216)
COLOR_DIM = (150, 143, 130)
COLOR_FAINT = (86, 82, 75)
COLOR_LINE = (42, 39, 35)
COLOR_ACCENT = (227, 66, 44)
COLOR_ACCENT_SOFT = (247, 122, 60)
COLOR_CHARCOAL = (24, 23, 22)
COLOR_SWATCH_BORDER = (62, 57, 50)

# ---------------------------------------------------------------------------
# Keyboard bindings
# ---------------------------------------------------------------------------
# Keys are canonical, lower-case names produced by input.normalize_key.  An
# "action" is the string value of input.Action.  All bindings are merged
# with the "*" table, then mode-specific entries win.
#
# Live-view D-pad: LEFT/RIGHT cycle films (the panel has no film keys), while
# UP/DOWN adjust exposure.  Zoom is exclusively ZOOM_OUT/ZOOM_IN (5/7 or the
# panel's dedicated zoom buttons).
KEY_BINDINGS: Mapping[str, Mapping[str, str]] = {
    "*": {
        "q": "quit",
        "esc": "back",
        "g": "grid",
        "f": "film_picker",
        "tab": "film_picker",
        "[": "film_prev",
        "]": "film_next",
    },
    "live": {
        "6": "shutter",
        "enter": "shutter",
        "space": "shutter",
        "5": "zoom_out",
        "-": "zoom_out",
        "7": "zoom_in",
        "=": "zoom_in",
        "+": "zoom_in",
        "8": "preview",
        "p": "preview",
        "o": "zoom_out",
        "k": "zoom_in",
        "l": "delete",
        "delete": "delete",
        "backspace": "delete",
        "up": "up",
        "w": "up",
        "down": "down",
        "s": "down",
        "left": "left",
        "a": "left",
        "right": "right",
        "d": "right",
        # Mechanical panel: the cross's down cap presses the Alt key.
        "left alt": "down",
        "right alt": "down",
        "alt": "down",
        "leftalt": "down",
        "rightalt": "down",
    },
    "review": {
        "8": "preview",
        "p": "preview",
        "o": "zoom_out",
        "k": "zoom_in",
        "l": "delete",
        "enter": "shutter",
        "space": "shutter",
        "delete": "delete",
        "backspace": "delete",
        "up": "up",
        "w": "up",
        "down": "down",
        "s": "down",
        "left": "left",
        "a": "left",
        "right": "right",
        "d": "right",
        "left alt": "down",
        "right alt": "down",
        "alt": "down",
        "leftalt": "down",
        "rightalt": "down",
    },
    "confirm": {
        "delete": "delete",
        "backspace": "delete",
        "up": "up",
        "down": "down",
        "left": "left",
        "right": "right",
    },
    "picker": {
        "1": "film_1",
        "2": "film_2",
        "3": "film_3",
        "4": "film_4",
        "5": "film_5",
        "6": "film_6",
        "7": "film_7",
        "8": "film_8",
        "enter": "film_confirm",
        "space": "film_confirm",
    },
}

# Panel bit order: MCP23017 GPA0..GPA7, then GPB0.  Bits 1..7 of port B are
# spare and ignored.  All buttons are active low.
# The mechanical case in this revision presses the built-in keyboard keys
# through printed plungers; the optional MCP23017 panel is disabled.  Set this
# to True only if you build the old I2C button panel.
PANEL_ENABLED = False
PANEL_BUS = 1
PANEL_ADDRESS = 0x20
PANEL_DEBOUNCE_SECONDS = 0.020
PANEL_ACTIONS: Tuple[str, ...] = (
    "shutter",   # GPA0
    "zoom_in",   # GPA1
    "zoom_out",  # GPA2
    "preview",   # GPA3
    "delete",    # GPA4
    "up",        # GPA5
    "down",      # GPA6
    "left",      # GPA7
    "right",     # GPB0
)

# Photo EXIF identity.
CAMERA_MAKE = "M5Stack"
CAMERA_MODEL = "M5Stack Cardputer Zero"
SOFTWARE = "CardCam Zero"
FOCAL_LENGTH_35MM = 28
FOCAL_LENGTH_MM = 3.04

# Demo screenshot names (kept here so tests and docs agree).
DEMO_SCREENSHOTS = (
    "live_provia.png",
    "live_velvia.png",
    "live_acros.png",
    "live_grid.png",
    "film_toast.png",
    "film_picker.png",
    "capture_flash.png",
    "review.png",
    "delete_confirm.png",
)
DEMO_FULLSIZE = "captured.png"
DEMO_CAPTURE_JPG = "captured.jpg"
DEMO_CONTACT_SHEET = "contact_sheet.png"


def keymap_for(mode: str) -> Dict[str, str]:
    """Merge the global key table with a mode-specific one."""
    merged: Dict[str, str] = dict(KEY_BINDINGS["*"])
    merged.update(KEY_BINDINGS.get(mode, {}))
    return merged
