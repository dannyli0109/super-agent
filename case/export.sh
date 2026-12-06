#!/usr/bin/env bash
# Regenerate every print-ready STL from the OpenSCAD source.
#   bash case/export.sh [output-dir]
# OpenSCAD 2021+ is required (set OPENSCAD=/path/to/openscad if needed).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="${1:-$HERE/stl/print}"
OPENSCAD="${OPENSCAD:-openscad}"
mkdir -p "$OUT"

if ! command -v "$OPENSCAD" >/dev/null 2>&1; then
    echo "error: OpenSCAD not found (set OPENSCAD=/path/to/openscad)" >&2
    exit 1
fi

cd "$HERE/openscad"

export_part() {
    local which="$1" name="$2"
    echo "  $name"
    "$OPENSCAD" -D "which=\"$which\"" -o "$OUT/$name.stl" cardcam_case.scad
}

echo "Exporting CardCam Zero print STLs to $OUT"
export_part front_print          01_front_body
export_part rear_print           02_rear_bezel
export_part deck_print           03_control_deck
export_part deck_bottom_print    04_deck_bottom
export_part lens_housing_print   05_lens_housing
export_part lens_ring_print      06_lens_ring
export_part shutter_bezel_print  07_shutter_bezel
export_part buttons_print        08_button_caps
export_part hood_print           09_screen_hood
export_part gauge_print          10_fit_gauge
echo "Done. Validate with: python3 case/validate.py $OUT"
