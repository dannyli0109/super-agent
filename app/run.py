#!/usr/bin/env python3
"""Convenience launcher: ``python run.py --mock`` or ``python run.py --demo``.

Keeps the working directory on ``sys.path`` so the bundled package and font
are found without installing the project.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cardcam.__main__ import main  # noqa: E402  (path set above)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
