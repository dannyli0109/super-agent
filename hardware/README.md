# Hardware: control panel

- `panel-wiring.png` — MCP23017 wiring diagram and control-panel pin map.
- `draw_panel.py` — deterministic generator for the diagram (Pillow).

The authoritative connection tables, the perfboard layout, the app
configuration and the troubleshooting steps are in
[../docs/panel.md](../docs/panel.md).

The panel plugs onto EXT header pins **4 / 6 / 8 / 10** (GND, 5VOUT,
I²C1 SDA G2, I²C1 SCL G3) and needs a 3.3 V regulator: the EXT header has no
3.3 V pin. Power the Cardputer Zero off before connecting or disconnecting the
panel.
