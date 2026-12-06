#!/usr/bin/env python3
"""Optional exporter: bake the CardCam film LUTs into IRIDAS ``.cube`` files.

Useful if you want to inspect the recipes in a colour-grading app.  The app
itself never needs these files: it samples the LUTs directly with numpy.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from cardcam import films  # noqa: E402  (path set above)


def write_cube(film_key: str, out_dir: Path, size: int = films.LUT_SIZE) -> Path:
    """Write one ``.cube`` file (red varies fastest, as the format requires)."""
    profile = films.get_profile(film_key)
    lut = films.get_lut(profile, size)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"cardcam_{profile.key}_{size}.cube"
    with path.open("w", encoding="ascii") as handle:
        handle.write(f'TITLE "CardCam Zero - {profile.display_name}"\n')
        handle.write(f"# Original approximation inspired by {profile.display_name}; not a Fujifilm LUT.\n")
        handle.write(f"LUT_3D_SIZE {size}\n")
        handle.write("DOMAIN_MIN 0.0 0.0 0.0\n")
        handle.write("DOMAIN_MAX 1.0 1.0 1.0\n")
        for blue in range(size):
            for green in range(size):
                for red in range(size):
                    r, g, b = lut[red, green, blue]
                    handle.write(f"{r:.6f} {g:.6f} {b:.6f}\n")
    return path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(APP_ROOT / "luts"), help="output directory")
    parser.add_argument("--size", type=int, default=films.LUT_SIZE, help="LUT edge size (default 33)")
    parser.add_argument(
        "--films",
        default=",".join(films.FILM_KEYS),
        help="comma-separated film keys (default: all)",
    )
    args = parser.parse_args(argv)
    keys = [key.strip() for key in args.films.split(",") if key.strip()]
    unknown = [key for key in keys if key not in films.FILM_BY_KEY]
    if unknown:
        parser.error(f"unknown film keys: {', '.join(unknown)}")
    out_dir = Path(args.out)
    for key in keys:
        print(f"wrote {write_cube(key, out_dir, size=args.size)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
