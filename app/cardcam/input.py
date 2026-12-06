"""Input: keyboard mapping, scripted test input and optional I2C panel.

``smbus2`` is an optional import, loaded only when a real panel is opened.
Importing this module on a desktop (or in CI) never touches I2C.
"""

from __future__ import annotations

import time
from collections import deque
from enum import Enum
from typing import Callable, Deque, Iterable, List, Optional, Union

from . import config

class Action(Enum):
    """Every semantic action the UI understands."""

    SHUTTER = "shutter"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    PREVIEW = "preview"
    DELETE = "delete"
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    BACK = "back"
    QUIT = "quit"
    GRID = "grid"
    FILM_PICKER = "film_picker"
    FILM_NEXT = "film_next"
    FILM_PREV = "film_prev"
    FILM_CONFIRM = "film_confirm"
    TICK = "tick"
    FILM_1 = "film_1"
    FILM_2 = "film_2"
    FILM_3 = "film_3"
    FILM_4 = "film_4"
    FILM_5 = "film_5"
    FILM_6 = "film_6"
    FILM_7 = "film_7"
    FILM_8 = "film_8"


FILM_ACTIONS = (
    Action.FILM_1,
    Action.FILM_2,
    Action.FILM_3,
    Action.FILM_4,
    Action.FILM_5,
    Action.FILM_6,
    Action.FILM_7,
    Action.FILM_8,
)

# ---------------------------------------------------------------------------
# Keyboard
# ---------------------------------------------------------------------------
_ALIASES = {
    "return": "enter",
    "kp_enter": "enter",
    "keypad enter": "enter",
    "escape": "esc",
    "esc": "esc",
    "del": "delete",
    "delete forward": "delete",
    "spacebar": "space",
    "minus": "-",
    "dash": "-",
    "equals": "=",
    "equal": "=",
    "plus": "+",
    "left bracket": "[",
    "bracketleft": "[",
    "right bracket": "]",
    "bracketright": "]",
    "left arrow": "left",
    "right arrow": "right",
    "up arrow": "up",
    "down arrow": "down",
}


def normalize_key(key: str) -> str:
    """Canonicalise pygame/evdev/plain key names.

    The app passes ``pygame.key.name(event.key)``; tests pass simple strings.
    Keypad keys are folded onto their main-row equivalents and evdev's
    ``KEY_...`` names are accepted too.
    """
    if not isinstance(key, str):
        raise TypeError("key name must be a string")
    name = key.strip().lower()
    if name.startswith("key_"):  # evdev style KEY_6 / KEY_A
        name = name[4:]
    name = name.replace("keypad ", "").replace("kp_", "")
    if name in _ALIASES:
        name = _ALIASES[name]
    return name


def _film_action(index: int) -> Action:
    return FILM_ACTIONS[index]


def key_to_action(
    key: str,
    mode: str = "live",
    *,
    alt: bool = False,
    ctrl: bool = False,
) -> Optional[Action]:
    """Translate a key name into a semantic :class:`Action`.

    ``mode`` is one of ``live``, ``review``, ``confirm`` or ``picker``.
    ``Alt+1..8`` is the direct film shortcut anywhere; plain ``1..8`` are
    direct in the film picker.  Unknown keys and modifier combinations return
    ``None`` (the app ignores them).  This function is pure and side-effect
    free.
    """
    del ctrl  # reserved for future shortcuts; intentionally ignored
    name = normalize_key(key)

    if alt:
        if len(name) == 1 and name in "12345678":
            return _film_action(int(name) - 1)
        return None

    binding = config.keymap_for(mode).get(name)
    if binding is None:
        return None
    try:
        return Action(binding)
    except ValueError as exc:  # a typo in config should fail loudly in tests
        raise ValueError(f"unknown action binding {binding!r}") from exc


class ScriptedInput:
    """Deterministic input queue for tests and headless demos."""

    def __init__(self, actions: Iterable[Union[Action, str]] = ()) -> None:
        self._queue: Deque[Action] = deque(
            action if isinstance(action, Action) else Action(action) for action in actions
        )

    def feed(self, action: Union[Action, str]) -> None:
        self._queue.append(action if isinstance(action, Action) else Action(action))

    def poll(self, now: Optional[float] = None) -> List[Action]:
        """Return at most one queued action per poll (like a real keypress)."""
        del now
        if not self._queue:
            return []
        return [self._queue.popleft()]

    @property
    def pending(self) -> int:
        return len(self._queue)


# ---------------------------------------------------------------------------
# MCP23017 control panel (optional hardware)
# ---------------------------------------------------------------------------
class PanelUnavailable(RuntimeError):
    """Raised when the I2C panel cannot be opened (no hardware/library)."""


# MCP23017 register addresses (BANK=0, IOCON at 0x0A).
_REG_IODIRA = 0x00
_REG_IODIRB = 0x01
_REG_GPPUA = 0x0C
_REG_GPPUB = 0x0D
_REG_GPIOA = 0x12
_REG_GPIOB = 0x13
_REG_IOCON = 0x0A


class Panel:
    """Read the 9-button control panel through an MCP23017.

    ``bus`` only needs ``read_byte_data`` / ``write_byte_data`` (and optionally
    ``close``); tests inject a fake bus, so no ``smbus2`` is required.  Buttons
    are active low with internal pull-ups enabled.  A 20 ms stable-state
    debounce emits one action on each press edge.
    """

    def __init__(
        self,
        bus: object,
        *,
        address: int = config.PANEL_ADDRESS,
        debounce: float = config.PANEL_DEBOUNCE_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if len(config.PANEL_ACTIONS) != 9:
            raise ValueError("panel action map must contain exactly 9 entries")
        self._bus = bus
        self.address = address
        self.debounce = debounce
        self._clock = clock
        self._stable: Optional[int] = None
        self._candidate = 0
        self._since = 0.0
        self.failed = False

    # -- construction ------------------------------------------------------
    @classmethod
    def open(
        cls,
        bus_number: int = config.PANEL_BUS,
        address: int = config.PANEL_ADDRESS,
        *,
        debounce: float = config.PANEL_DEBOUNCE_SECONDS,
    ) -> "Panel":
        """Open and configure the panel, or raise :class:`PanelUnavailable`."""
        try:
            from smbus2 import SMBus  # type: ignore
        except ImportError as exc:
            raise PanelUnavailable(
                "smbus2 is not installed; the control panel is disabled "
                "(keyboard only). Install it on the target with: pip install smbus2"
            ) from exc
        try:
            bus = SMBus(bus_number)
        except OSError as exc:
            raise PanelUnavailable(
                f"cannot open /dev/i2c-{bus_number}: {exc}. Enable I2C and check "
                "that the panel is connected (keyboard-only fallback active)."
            ) from exc
        try:
            # Probe the expander before claiming the panel exists.
            bus.read_byte_data(address, _REG_GPIOA)
        except OSError as exc:
            try:
                bus.close()
            except OSError:
                pass
            raise PanelUnavailable(
                f"no MCP23017 responded at 0x{address:02x} on i2c-{bus_number} "
                "(keyboard-only fallback active)."
            ) from exc
        panel = cls(bus, address=address, debounce=debounce)
        try:
            panel.configure()
        except OSError:
            panel.close()
            raise PanelUnavailable("MCP23017 did not accept its configuration")
        return panel

    def configure(self) -> None:
        """All pins inputs, pull-ups on, IOCON bank=0/mirror off."""
        bus = self._bus
        bus.write_byte_data(self.address, _REG_IOCON, 0x00)
        bus.write_byte_data(self.address, _REG_IODIRA, 0xFF)
        bus.write_byte_data(self.address, _REG_IODIRB, 0xFF)
        bus.write_byte_data(self.address, _REG_GPPUA, 0xFF)
        bus.write_byte_data(self.address, _REG_GPPUB, 0xFF)
        self._stable = None

    # -- reading -----------------------------------------------------------
    def read_pressed(self) -> int:
        """Return a bitmask of pressed buttons (bit 0 = GPA0 ... bit 8 = GPB0)."""
        raw_a = self._bus.read_byte_data(self.address, _REG_GPIOA)  # type: ignore[attr-defined]
        raw_b = self._bus.read_byte_data(self.address, _REG_GPIOB)  # type: ignore[attr-defined]
        pressed_a = (~int(raw_a)) & 0xFF
        pressed_b = (~int(raw_b)) & 0x01  # GPB1..7 are spare
        return (pressed_b << 8) | pressed_a

    def poll(self, now: Optional[float] = None) -> List[Action]:
        """Poll and emit any newly pressed buttons after debouncing."""
        if self.failed:
            return []
        when = self._clock() if now is None else float(now)
        try:
            pressed = self.read_pressed()
        except OSError:
            self.failed = True
            return []

        if self._stable is None:
            # First sample defines the rest state; never emit phantom presses.
            self._stable = pressed
            self._candidate = pressed
            self._since = when
            return []

        if pressed != self._candidate:
            self._candidate = pressed
            self._since = when
            return []
        if pressed == self._stable or (when - self._since) < self.debounce:
            return []

        newly = self._candidate & ~self._stable
        self._stable = self._candidate
        return [
            Action(config.PANEL_ACTIONS[bit])
            for bit in range(9)
            if newly & (1 << bit)
        ]

    def close(self) -> None:
        close = getattr(self._bus, "close", None)
        if callable(close):
            try:
                close()
            except OSError:
                pass
