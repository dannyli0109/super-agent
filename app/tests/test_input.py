"""Keyboard mapping, scripted input and MCP23017 panel tests (no hardware)."""

from __future__ import annotations

import builtins

import pytest

from cardcam import config, input as input_mod
from cardcam.input import Action


class FakeBus:
    """Minimal smbus2-compatible fake used to exercise the panel driver."""

    def __init__(self) -> None:
        self.raw_a = 0xFF
        self.raw_b = 0xFF
        self.writes = []
        self.closed = False
        self.fail_reads = False

    def write_byte_data(self, address: int, register: int, value: int) -> None:
        self.writes.append((address, register, value))

    def read_byte_data(self, address: int, register: int) -> int:
        if self.fail_reads:
            raise OSError("I2C went away")
        if register == 0x12:
            return self.raw_a
        if register == 0x13:
            return self.raw_b
        raise AssertionError(f"unexpected register {register:#x}")

    def close(self) -> None:
        self.closed = True


def press_a(bus: FakeBus, bits: int) -> None:
    bus.raw_a = (~bits) & 0xFF


def press_b(bus: FakeBus, bits: int) -> None:
    bus.raw_b = (~bits) & 0xFF


def test_normalize_key_aliases() -> None:
    assert input_mod.normalize_key("RETURN") == "enter"
    assert input_mod.normalize_key("escape") == "esc"
    assert input_mod.normalize_key("keypad 6") == "6"
    assert input_mod.normalize_key("keypad enter") == "enter"
    assert input_mod.normalize_key("KEY_6") == "6"
    assert input_mod.normalize_key("KEY_A") == "a"
    assert input_mod.normalize_key("left bracket") == "["
    assert input_mod.normalize_key("minus") == "-"


def test_shutter_zoom_preview_and_delete_keys() -> None:
    for key in ("6", "enter", "space", "keypad 6"):
        assert input_mod.key_to_action(key) is Action.SHUTTER
    assert input_mod.key_to_action("5") is Action.ZOOM_OUT
    assert input_mod.key_to_action("-") is Action.ZOOM_OUT
    assert input_mod.key_to_action("7") is Action.ZOOM_IN
    assert input_mod.key_to_action("+") is Action.ZOOM_IN
    assert input_mod.key_to_action("8") is Action.PREVIEW
    assert input_mod.key_to_action("p") is Action.PREVIEW
    assert input_mod.key_to_action("delete") is Action.DELETE
    assert input_mod.key_to_action("backspace") is Action.DELETE


def test_mechanical_key_panel_aliases() -> None:
    """The printable key panel presses these keys; pin the aliases it relies on."""
    assert input_mod.key_to_action("space") is Action.SHUTTER
    assert input_mod.key_to_action("o") is Action.ZOOM_OUT
    assert input_mod.key_to_action("k") is Action.ZOOM_IN
    assert input_mod.key_to_action("l") is Action.DELETE
    assert input_mod.key_to_action("p") is Action.PREVIEW
    # The cross's down cap presses Alt; S stays the cross centre.
    assert input_mod.key_to_action("left alt") is Action.DOWN
    assert input_mod.key_to_action("alt", "review") is Action.DOWN
    for key, action in (
        ("w", Action.UP),
        ("a", Action.LEFT),
        ("s", Action.DOWN),
        ("d", Action.RIGHT),
    ):
        assert input_mod.key_to_action(key) is action
    # The panel's delete/zoom/preview keys also work in review mode.
    assert input_mod.key_to_action("l", "review") is Action.DELETE
    assert input_mod.key_to_action("o", "review") is Action.ZOOM_OUT
    assert input_mod.key_to_action("k", "review") is Action.ZOOM_IN
    assert input_mod.key_to_action("p", "review") is Action.PREVIEW


def test_dpad_wasd_arrows_and_global_keys() -> None:
    for key, action in (
        ("up", Action.UP),
        ("w", Action.UP),
        ("down", Action.DOWN),
        ("s", Action.DOWN),
        ("left", Action.LEFT),
        ("a", Action.LEFT),
        ("right", Action.RIGHT),
        ("d", Action.RIGHT),
        ("g", Action.GRID),
        ("q", Action.QUIT),
        ("esc", Action.BACK),
        ("f", Action.FILM_PICKER),
        ("[", Action.FILM_PREV),
        ("]", Action.FILM_NEXT),
    ):
        assert input_mod.key_to_action(key) is action


def test_mode_specific_mapping() -> None:
    assert input_mod.key_to_action("left", "review") is Action.LEFT
    assert input_mod.key_to_action("8", "review") is Action.PREVIEW
    assert input_mod.key_to_action("6", "review") is None
    assert input_mod.key_to_action("delete", "confirm") is Action.DELETE
    assert input_mod.key_to_action("1", "picker") is Action.FILM_1
    assert input_mod.key_to_action("8", "picker") is Action.FILM_8
    assert input_mod.key_to_action("enter", "picker") is Action.FILM_CONFIRM


def test_alt_digits_select_films_directly() -> None:
    for index in range(1, 9):
        assert input_mod.key_to_action(str(index), "live", alt=True) is Action(
            f"film_{index}"
        )
    assert input_mod.key_to_action("q", "live", alt=True) is None
    assert input_mod.key_to_action("2", "review", alt=True) is Action.FILM_2


def test_unknown_keys_are_ignored() -> None:
    assert input_mod.key_to_action("f13") is None
    assert input_mod.key_to_action("x", "live", ctrl=True) is None


def test_scripted_input_queue() -> None:
    scripted = input_mod.ScriptedInput([Action.GRID, "shutter"])
    assert scripted.pending == 2
    assert scripted.poll() == [Action.GRID]
    assert scripted.poll() == [Action.SHUTTER]
    assert scripted.poll() == []
    scripted.feed(Action.QUIT)
    assert scripted.poll() == [Action.QUIT]


def test_panel_configure_sets_directions_and_pullups() -> None:
    bus = FakeBus()
    panel = input_mod.Panel(bus)
    panel.configure()
    values = {(register, value) for _, register, value in bus.writes}
    assert (0x0A, 0x00) in values
    assert (0x00, 0xFF) in values
    assert (0x01, 0xFF) in values
    assert (0x0C, 0xFF) in values
    assert (0x0D, 0xFF) in values
    assert all(address == config.PANEL_ADDRESS for address, _, _ in bus.writes)


def test_panel_debounce_and_action_emission() -> None:
    bus = FakeBus()
    panel = input_mod.Panel(bus, debounce=0.02)
    panel.configure()
    assert panel.poll(now=0.0) == []  # establishes the rest state

    press_a(bus, 0b00000001)  # GPA0 (shutter) active low
    assert panel.poll(now=0.10) == []  # edge detected, waiting
    assert panel.poll(now=0.119) == []  # still inside 20 ms
    assert panel.poll(now=0.122) == [Action.SHUTTER]
    assert panel.poll(now=0.200) == []  # held: no repeat

    bus.raw_a = 0xFF
    assert panel.poll(now=0.30) == []
    assert panel.poll(now=0.321) == []  # release is not an action

    press_a(bus, 0b00000110)  # GPA1 zoom-in + GPA2 zoom-out
    panel.poll(now=0.40)
    assert panel.poll(now=0.421) == [Action.ZOOM_IN, Action.ZOOM_OUT]


def test_panel_spare_bits_and_gpb0() -> None:
    bus = FakeBus()
    panel = input_mod.Panel(bus)
    panel.configure()
    panel.poll(now=0.0)
    press_b(bus, 0b00000010)  # GPB1 is spare
    panel.poll(now=0.1)
    assert panel.poll(now=0.121) == []
    press_b(bus, 0b00000001)  # GPB0 -> right
    panel.poll(now=0.2)
    assert panel.poll(now=0.221) == [Action.RIGHT]


def test_panel_read_failure_degrades_quietly() -> None:
    bus = FakeBus()
    panel = input_mod.Panel(bus)
    panel.configure()
    panel.poll(now=0.0)
    bus.fail_reads = True
    assert panel.poll(now=0.1) == []
    assert panel.failed is True
    assert panel.poll(now=0.2) == []


def test_panel_open_without_smbus2_has_clear_message(monkeypatch) -> None:
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "smbus2":
            raise ImportError("blocked for test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(input_mod.PanelUnavailable) as error:
        input_mod.Panel.open()
    assert "smbus2" in str(error.value)
    assert "keyboard" in str(error.value)
