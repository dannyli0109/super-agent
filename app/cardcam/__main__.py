"""Command-line entry point for CardCam Zero.

Examples
--------
    python -m cardcam --mock              # desktop window, synthetic camera
    python -m cardcam --fullscreen        # kiosk mode on the Cardputer LCD
    python -m cardcam --demo --out app/screenshots
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__, config
from .app import run_demo, run_interactive


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cardcam",
        description="CardCam Zero -- a pocket Linux camera for the M5Stack Cardputer Zero.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="force the synthetic MockCamera (clearly marked mock path; no hardware)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="run fully headless and write demo screenshots, then exit",
    )
    parser.add_argument(
        "--out",
        metavar="DIR",
        default=None,
        help="demo screenshot directory (default: app/screenshots)",
    )
    parser.add_argument(
        "--photos",
        metavar="DIR",
        default=None,
        help="capture directory (overrides the CARDCAM_PHOTOS environment variable)",
    )
    display = parser.add_mutually_exclusive_group()
    display.add_argument(
        "--fullscreen",
        action="store_true",
        help="run fullscreen, integer/aspect-scaled and letterboxed to the display",
    )
    display.add_argument(
        "--window",
        action="store_true",
        help="run in a window (default)",
    )
    parser.add_argument("--version", action="version", version=f"CardCam Zero {__version__}")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.demo:
        out_dir = Path(args.out) if args.out else config.default_screenshots_dir()
        print("CardCam Zero headless demo")
        print(f"OUT: {out_dir}")
        run_demo(out_dir)
        return 0

    return run_interactive(
        force_mock=bool(args.mock),
        fullscreen=bool(args.fullscreen),
        photos_dir=Path(args.photos) if args.photos else None,
    )


if __name__ == "__main__":
    sys.exit(main())
