# Hardware: mechanical key panel

- `keymap.png` — the rear key-panel layout, the nine caps, the built-in keys
  and the app aliases. A schematic, not a photograph.
- `draw_keymap.py` — deterministic Pillow generator for the PNG.

The v0.2 case has **no electronics**. The caps press the Cardputer Zero's own
keyboard keys; the app maps them. See [../docs/panel.md](../docs/panel.md) for
the key map, cap geometry, stem trimming and test procedure, and
[../docs/assembly.md](../docs/assembly.md) for the build.

```bash
python3 hardware/draw_keymap.py    # rewrites hardware/keymap.png
```
