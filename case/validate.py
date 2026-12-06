#!/usr/bin/env python3
"""Validate the committed print STLs: watertight, positive volume, bed fit.

Usage: python3 case/validate.py [stl-dir]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh

BED = (256.0, 256.0, 260.0)
EXPECTED = 10


def main() -> int:
    root = Path(__file__).resolve().parent
    stl_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "stl" / "print"
    files = sorted(stl_dir.glob("*.stl"))
    if not files:
        print(f"no STLs in {stl_dir}", file=sys.stderr)
        return 1
    failures: list[str] = []
    print(f"{'part':28s} {'watertight':11s} {'volume mm³':>11s} "
          f"{'X':>7s} {'Y':>7s} {'Z':>7s}  bed")
    for f in files:
        m = trimesh.load(f, process=True)
        size = m.bounds[1] - m.bounds[0]
        zmin = float(m.bounds[0][2])
        ok_wt = bool(m.is_watertight)
        ok_vol = bool(m.volume > 0)
        ok_bed = bool(size[0] <= BED[0] and size[1] <= BED[1] and size[2] <= BED[2])
        ok_flat = abs(zmin) <= 0.15
        status = "yes" if (ok_wt and ok_vol and ok_bed and ok_flat) else "FAIL"
        print(f"{f.name:28s} {str(ok_wt):11s} {m.volume:11.0f} "
              f"{size[0]:7.1f} {size[1]:7.1f} {size[2]:7.1f}  {status}")
        if not (ok_wt and ok_vol and ok_bed and ok_flat):
            reasons = []
            if not ok_wt:
                reasons.append("not watertight")
            if not ok_vol:
                reasons.append("non-positive volume")
            if not ok_bed:
                reasons.append("does not fit the X2D bed")
            if not ok_flat:
                reasons.append(f"lowest point is z={zmin:.2f}, not 0")
            failures.append(f"{f.name}: {', '.join(reasons)}")
    if len(files) != EXPECTED:
        failures.append(f"expected {EXPECTED} STLs, found {len(files)}")
    print()
    if failures:
        print("FAILED:")
        for line in failures:
            print("  -", line)
        return 1
    print("PASS: all parts are watertight, sit on z=0 and fit the 256×256×260 mm X2D bed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
