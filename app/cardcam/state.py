"""Pure camera state machine.

No I/O happens here: the reducer takes a state, an action, the current photo
metadata and a timestamp, and returns a new immutable state plus a list of
effects for the orchestrator to perform (capture, delete, quit).

Core modes are LIVE, REVIEW and CONFIRM_DELETE.  The film picker is an
overlay flag rather than a fourth mode: it only changes how number keys map
and how the viewfinder is drawn.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import List, Sequence, Tuple, Union

from . import config, films, storage
from .input import FILM_ACTIONS, Action


class Mode(Enum):
    """The three camera modes."""

    LIVE = "live"
    REVIEW = "review"
    CONFIRM_DELETE = "confirm"


@dataclass(frozen=True)
class Capture:
    """Request the orchestrator to take and save a still."""

    film: str
    ev: float
    zoom: float


@dataclass(frozen=True)
class DeletePhoto:
    """Request the orchestrator to move a file to the trash."""

    path: str


@dataclass(frozen=True)
class Quit:
    """Request the application to exit cleanly."""


Effect = Union[Capture, DeletePhoto, Quit]


@dataclass(frozen=True)
class AppState:
    """Immutable UI state."""

    mode: Mode = Mode.LIVE
    film_index: int = config.DEFAULT_FILM_INDEX
    zoom_index: int = config.DEFAULT_ZOOM_INDEX
    ev: float = 0.0
    grid: bool = False
    picker_open: bool = False
    review_index: int = 0
    confirm_until: float = 0.0
    toast: str = ""
    toast_until: float = 0.0
    flash_until: float = 0.0
    last_saved: str = ""

    @property
    def film(self) -> films.FilmProfile:
        return films.film_for_index(self.film_index)

    @property
    def zoom(self) -> float:
        return config.ZOOM_LEVELS[self.zoom_index]


def initial_state(
    *,
    film_index: int = config.DEFAULT_FILM_INDEX,
    grid: bool = False,
    zoom_index: int = config.DEFAULT_ZOOM_INDEX,
    ev: float = 0.0,
) -> AppState:
    """Build a sane initial state (LIVE, Provia, 1x, EV 0)."""
    return AppState(
        film_index=int(film_index) % len(films.FILMS),
        zoom_index=max(0, min(int(zoom_index), len(config.ZOOM_LEVELS) - 1)),
        ev=max(config.EV_MIN, min(float(ev), config.EV_MAX)),
        grid=bool(grid),
    )


# ---------------------------------------------------------------------------
# Small pure helpers
# ---------------------------------------------------------------------------
def key_mode(state: AppState) -> str:
    """Return the mode name used for key bindings."""
    if state.mode is Mode.CONFIRM_DELETE:
        return "confirm"
    if state.picker_open:
        return "picker"
    return state.mode.value


def visible_toast(state: AppState, now: float) -> str:
    """Return the toast text if it has not expired."""
    if state.toast and now < state.toast_until:
        return state.toast
    return ""


def flash_alpha(state: AppState, now: float) -> float:
    """White-flash opacity in ``0..1`` for the current frame."""
    remaining = state.flash_until - now
    if remaining <= 0.0:
        return 0.0
    return max(0.0, min(1.0, remaining / config.FLASH_SECONDS))


def confirm_remaining(state: AppState, now: float) -> float:
    """Seconds left on the delete confirmation, or 0 when inactive."""
    if state.mode is not Mode.CONFIRM_DELETE:
        return 0.0
    return max(0.0, state.confirm_until - now)


def with_toast(state: AppState, text: str, now: float, duration: float) -> AppState:
    """Attach a transient toast."""
    return replace(state, toast=text, toast_until=float(now) + float(duration))


def notify(state: AppState, text: str, now: float, duration: float = 1.4) -> AppState:
    """Public helper for the orchestrator to show a message."""
    return with_toast(state, text, now, duration)


def mark_saved(state: AppState, now: float, path: str) -> AppState:
    """Called after a successful capture: flash, SAVED toast, new path."""
    return replace(
        state,
        last_saved=str(path),
        toast="SAVED",
        toast_until=float(now) + config.SAVE_TOAST_SECONDS,
        flash_until=float(now) + config.FLASH_SECONDS,
    )


def mark_capture_failed(state: AppState, now: float, message: str = "CAPTURE FAILED") -> AppState:
    """Called when camera/save fails; never crash the UI."""
    return replace(
        state,
        toast=message,
        toast_until=float(now) + config.SAVE_TOAST_SECONDS,
        flash_until=0.0,
    )


def tick(state: AppState, now: float) -> AppState:
    """Expire the delete confirmation after three seconds."""
    if state.mode is Mode.CONFIRM_DELETE and now >= state.confirm_until:
        return replace(state, mode=Mode.REVIEW, confirm_until=0.0)
    return state


def clamp_review(state: AppState, photo_count: int) -> AppState:
    if photo_count <= 0:
        return replace(state, review_index=0)
    index = max(0, min(int(state.review_index), photo_count - 1))
    if index != state.review_index:
        return replace(state, review_index=index)
    return state


def _select_film(state: AppState, index: int, now: float) -> AppState:
    profile = films.film_for_index(index)
    return replace(
        with_toast(state, profile.display_name, now, config.FILM_TOAST_SECONDS),
        film_index=films.film_index(profile),
        picker_open=False,
    )


# ---------------------------------------------------------------------------
# Reducer
# ---------------------------------------------------------------------------
def reduce(
    state: AppState,
    action: Action,
    photos: Sequence[storage.Photo],
    now: float = 0.0,
) -> Tuple[AppState, List[Effect]]:
    """Apply one action and return ``(new_state, effects)``.

    ``photos`` is ordered oldest-first (the same order as the review browser).
    """
    state = tick(state, now)

    if action is Action.TICK:
        return state, []
    if action is Action.QUIT:
        return state, [Quit()]

    photo_count = len(photos)
    effects: List[Effect] = []

    # --- film picker overlay ---------------------------------------------
    if state.picker_open:
        if action in FILM_ACTIONS:
            index = FILM_ACTIONS.index(action)
            return _select_film(state, index, now), []
        if action in (Action.BACK, Action.FILM_PICKER, Action.FILM_CONFIRM):
            return replace(state, picker_open=False), []
        if action in (Action.FILM_NEXT, Action.FILM_PREV):
            delta = 1 if action is Action.FILM_NEXT else -1
            new_index = (state.film_index + delta) % len(films.FILMS)
            return replace(
                state,
                film_index=new_index,
                toast=films.film_for_index(new_index).display_name,
                toast_until=now + config.FILM_TOAST_SECONDS,
            ), []
        # Other actions close the overlay but do not leak through.
        return replace(state, picker_open=False), []

    # --- LIVE -------------------------------------------------------------
    if state.mode is Mode.LIVE:
        if action is Action.SHUTTER:
            state = replace(
                state,
                toast="",
                toast_until=0.0,
                flash_until=now + config.FLASH_SECONDS,
            )
            capture = Capture(film=state.film.key, ev=state.ev, zoom=state.zoom)
            return state, [capture]

        if action in (Action.ZOOM_IN, Action.ZOOM_OUT):
            # Zoom lives only on the dedicated zoom keys/buttons; the panel's
            # D-pad has no film keys, so left/right cycle the film look instead.
            delta = 1 if action is Action.ZOOM_IN else -1
            index = max(0, min(state.zoom_index + delta, len(config.ZOOM_LEVELS) - 1))
            return replace(state, zoom_index=index), []

        if action is Action.LEFT:
            return _select_film(
                state, (state.film_index - 1) % len(films.FILMS), now
            ), []
        if action is Action.RIGHT:
            return _select_film(
                state, (state.film_index + 1) % len(films.FILMS), now
            ), []

        if action in (Action.UP, Action.DOWN):
            delta = config.EV_STEP if action is Action.UP else -config.EV_STEP
            value = round(state.ev + delta, 2)
            value = max(config.EV_MIN, min(value, config.EV_MAX))
            return replace(state, ev=value), []

        if action is Action.GRID:
            return replace(state, grid=not state.grid), []

        if action is Action.FILM_PICKER:
            return replace(state, picker_open=True), []
        if action is Action.FILM_NEXT:
            return _select_film(state, (state.film_index + 1) % len(films.FILMS), now), []
        if action is Action.FILM_PREV:
            return _select_film(state, (state.film_index - 1) % len(films.FILMS), now), []
        if action in FILM_ACTIONS:
            return _select_film(state, FILM_ACTIONS.index(action), now), []

        if action is Action.PREVIEW:
            if photo_count:
                return replace(
                    state,
                    mode=Mode.REVIEW,
                    review_index=photo_count - 1,
                    picker_open=False,
                    confirm_until=0.0,
                ), []
            return with_toast(state, "NO PHOTOS", now, config.FILM_TOAST_SECONDS), []

        if action is Action.DELETE:
            if photo_count:
                return replace(
                    state,
                    mode=Mode.REVIEW,
                    review_index=photo_count - 1,
                    picker_open=False,
                    confirm_until=0.0,
                ), []
            return with_toast(state, "NO PHOTOS", now, config.FILM_TOAST_SECONDS), []

        if action is Action.BACK:
            return state, []
        return state, []

    # --- REVIEW -----------------------------------------------------------
    if state.mode is Mode.REVIEW:
        state = clamp_review(state, photo_count)
        if action in (Action.PREVIEW, Action.BACK):
            return replace(state, mode=Mode.LIVE, confirm_until=0.0), []
        if action is Action.SHUTTER:
            # Shutter from review returns to the viewfinder, ready to shoot.
            return replace(state, mode=Mode.LIVE, confirm_until=0.0), []
        if action in (Action.LEFT, Action.UP):
            return replace(state, review_index=max(0, state.review_index - 1)), []
        if action in (Action.RIGHT, Action.DOWN):
            if photo_count <= 0:
                return with_toast(state, "NO PHOTOS", now, config.FILM_TOAST_SECONDS), []
            return replace(
                state,
                review_index=min(state.review_index + 1, photo_count - 1),
            ), []
        if action is Action.DELETE:
            if photo_count <= 0:
                return with_toast(state, "NO PHOTOS", now, config.FILM_TOAST_SECONDS), []
            return replace(
                state,
                mode=Mode.CONFIRM_DELETE,
                confirm_until=now + config.DELETE_CONFIRM_SECONDS,
                picker_open=False,
            ), []
        if action is Action.GRID:
            return replace(state, grid=not state.grid), []
        return state, []

    # --- CONFIRM_DELETE ---------------------------------------------------
    if state.mode is Mode.CONFIRM_DELETE:
        if action is not Action.DELETE:
            # Any other action cancels; it does not also perform its action.
            return replace(state, mode=Mode.REVIEW, confirm_until=0.0), []

        if photo_count <= 0:
            return replace(state, mode=Mode.REVIEW, confirm_until=0.0), []
        index = max(0, min(state.review_index, photo_count - 1))
        victim = photos[index]
        effects.append(DeletePhoto(path=str(victim.path)))
        remaining = photo_count - 1
        if remaining <= 0:
            new_state = replace(
                state,
                mode=Mode.LIVE,
                review_index=0,
                confirm_until=0.0,
                toast="DELETED",
                toast_until=now + config.FILM_TOAST_SECONDS,
            )
        else:
            new_state = replace(
                state,
                mode=Mode.REVIEW,
                review_index=min(index, remaining - 1),
                confirm_until=0.0,
                toast="DELETED",
                toast_until=now + config.FILM_TOAST_SECONDS,
            )
        return new_state, effects

    return state, []
