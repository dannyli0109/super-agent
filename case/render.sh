#!/usr/bin/env bash
# Regenerate the committed design renders (OpenSCAD + Python/Pillow/scipy).
#   bash case/render.sh
# The screen-with-UI image additionally needs app/screenshots/live_velvia.png.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OPENSCAD="${OPENSCAD:-openscad}"
mkdir -p "$HERE/renders/raw"
cd "$HERE/openscad"

for v in front back controls hood exploded bare fit; do
    echo "  rendering $v"
    "$OPENSCAD" -o "$HERE/renders/raw/$v.png" --imgsize=1800,1300 \
        --viewall --autocenter --colorscheme=Tomorrow "view_$v.scad"
done

for v in front back controls hood exploded bare fit; do
    python3 "$HERE/tools/compose_render.py" "$HERE/renders/raw/$v.png" "$HERE/renders/$v.png"
done

UI="$HERE/../app/screenshots/live_velvia.png"
if [ -f "$UI" ]; then
    python3 "$HERE/tools/compose_screen.py" "$HERE/renders/raw/back.png" "$UI" \
        "$HERE/renders/raw/back_ui.png"
    python3 "$HERE/tools/compose_render.py" "$HERE/renders/raw/back_ui.png" \
        "$HERE/renders/back_ui.png"
else
    echo "note: $UI missing; skipped back_ui.png (run the app demo first)"
fi
echo "Renders written to $HERE/renders/"
