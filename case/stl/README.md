# Print-ready STLs

Regenerate with `bash case/export.sh`. Every file is oriented for printing with
its lowest point at **Z = 0**; do not let the slicer re-orient the parts.

| File | Notes |
| --- | --- |
| `01_front_body.stl` | print standing on the base; supports under the upper posts, deck bosses and grip undersides |
| `02_rear_bezel.stl` | inner face down, screen frame up; no supports |
| `03_control_deck.stl` | top face down; small supports on the rear hooks/strap lugs |
| `04_deck_bottom.stl` | base down; snap lip up; no supports |
| `05_lens_housing.stl` | front face down, bore vertical; no supports |
| `06_lens_ring.stl` | flat; no supports |
| `07_shutter_bezel.stl` | flat; no supports |
| `08_button_caps.stl` | necks down, icons up; 0.16 mm layers; no supports |
| `09_screen_hood.stl` | on its side; no supports |
| `10_fit_gauge.stl` | flat; print first |

Validate with `python3 case/validate.py`. Print settings and the colour plan
are in [docs/print.md](../../docs/print.md).
