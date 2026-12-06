"""Pure state-machine tests: modes, effects, toasts, delete confirmation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from cardcam import config, films, state, storage
from cardcam.input import Action


def make_photo(index: int, film: str = "PROVIA") -> storage.Photo:
    return storage.Photo(
        path=Path(f"/tmp/cardcam-test/CCZ_{index:04d}.jpg"),
        film=film,
        taken_at=datetime(2026, 1, 1, 12, 0, index % 60),
        width=640,
        height=480,
        size_bytes=1024,
    )


def photos(count: int) -> list:
    return [make_photo(index) for index in range(count)]


def test_initial_state_defaults() -> None:
    st = state.initial_state()
    assert st.mode is state.Mode.LIVE
    assert st.film.key == "provia"
    assert st.zoom == 1.0
    assert st.ev == 0.0
    assert st.grid is False
    assert st.picker_open is False
    assert st.review_index == 0
    assert state.visible_toast(st, 0.0) == ""


def test_shutter_emits_capture_effect_and_flash() -> None:
    st = state.initial_state()
    new, effects = state.reduce(st, Action.SHUTTER, photos(0), now=10.0)
    assert len(effects) == 1
    assert isinstance(effects[0], state.Capture)
    assert effects[0].film == "provia"
    assert effects[0].ev == 0.0
    assert effects[0].zoom == 1.0
    assert new.mode is state.Mode.LIVE
    assert state.flash_alpha(new, 10.0) > 0.0
    assert state.flash_alpha(new, 11.0) == 0.0


def test_capture_effect_uses_current_film_zoom_ev() -> None:
    st = state.initial_state(film_index=1, zoom_index=2)
    st, _ = state.reduce(st, Action.UP, photos(0), now=0.0)
    _, effects = state.reduce(st, Action.SHUTTER, photos(0), now=1.0)
    assert isinstance(effects[0], state.Capture)
    assert effects[0].film == "velvia"
    assert effects[0].zoom == 2.0
    assert effects[0].ev == config.EV_STEP


def test_zoom_clamps_in_live() -> None:
    st = state.initial_state()
    for _ in range(20):
        st, _ = state.reduce(st, Action.ZOOM_IN, photos(0))
    assert st.zoom == config.ZOOM_LEVELS[-1]
    for _ in range(20):
        st, _ = state.reduce(st, Action.ZOOM_OUT, photos(0))
    assert st.zoom == config.ZOOM_LEVELS[0]


def test_live_dpad_left_right_cycle_films_and_up_down_exposure() -> None:
    st = state.initial_state()
    right, _ = state.reduce(st, Action.RIGHT, photos(0), now=5.0)
    assert right.film.key == "velvia"
    assert right.zoom == 1.0  # zoom stays on the dedicated zoom keys
    assert state.visible_toast(right, 5.1) == "VELVIA"
    left, _ = state.reduce(right, Action.LEFT, photos(0), now=6.0)
    assert left.film.key == "provia"
    assert left.zoom == 1.0
    assert state.visible_toast(left, 6.1) == "PROVIA"

    # The cycle wraps in both directions.
    wrapped, _ = state.reduce(state.initial_state(), Action.LEFT, photos(0), now=7.0)
    assert wrapped.film.key == "nostalgic_neg"
    assert state.visible_toast(wrapped, 7.1) == "NOSTALGIC NEG"
    back, _ = state.reduce(wrapped, Action.RIGHT, photos(0), now=8.0)
    assert back.film.key == "provia"

    # Dedicated zoom keys still change zoom.
    zoomed, _ = state.reduce(st, Action.ZOOM_IN, photos(0))
    assert zoomed.zoom_index == 1

    st, _ = state.reduce(st, Action.UP, photos(0))
    assert st.ev == pytest.approx(config.EV_STEP)
    for _ in range(20):
        st, _ = state.reduce(st, Action.DOWN, photos(0))
    assert st.ev == pytest.approx(config.EV_MIN)


def test_preview_without_photos_shows_toast_and_stays_live() -> None:
    st = state.initial_state()
    new, effects = state.reduce(st, Action.PREVIEW, photos(0), now=5.0)
    assert effects == []
    assert new.mode is state.Mode.LIVE
    assert state.visible_toast(new, 5.1) == "NO PHOTOS"
    assert state.visible_toast(new, 8.0) == ""


def test_preview_enters_review_at_latest_photo() -> None:
    st = state.initial_state()
    new, effects = state.reduce(st, Action.PREVIEW, photos(3), now=5.0)
    assert effects == []
    assert new.mode is state.Mode.REVIEW
    assert new.review_index == 2


def test_direct_film_selection_sets_toast_and_picker_closes() -> None:
    st = state.AppState(mode=state.Mode.LIVE, picker_open=True)
    new, effects = state.reduce(st, Action.FILM_3, photos(0), now=2.0)
    assert effects == []
    assert new.film.key == "astia"
    assert new.picker_open is False
    assert state.visible_toast(new, 2.5) == "ASTIA"
    assert state.visible_toast(new, 4.0) == ""


def test_film_picker_toggles_and_escape_cancels() -> None:
    st = state.initial_state()
    opened, _ = state.reduce(st, Action.FILM_PICKER, photos(0))
    assert opened.picker_open is True
    assert state.key_mode(opened) == "picker"
    closed, _ = state.reduce(opened, Action.BACK, photos(0))
    assert closed.picker_open is False
    assert state.key_mode(closed) == "live"


def test_grid_toggles() -> None:
    st = state.initial_state()
    st, _ = state.reduce(st, Action.GRID, photos(0))
    assert st.grid is True
    st, _ = state.reduce(st, Action.GRID, photos(0))
    assert st.grid is False


def test_review_navigation_and_escape() -> None:
    st = state.initial_state()
    st = state.AppState(mode=state.Mode.REVIEW, review_index=1)
    left, _ = state.reduce(st, Action.LEFT, photos(3))
    assert left.review_index == 0
    left_again, _ = state.reduce(left, Action.LEFT, photos(3))
    assert left_again.review_index == 0
    right, _ = state.reduce(left, Action.RIGHT, photos(3))
    assert right.review_index == 1
    back, _ = state.reduce(right, Action.BACK, photos(3))
    assert back.mode is state.Mode.LIVE


def test_review_shutter_returns_to_live_without_capture() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=0)
    new, effects = state.reduce(st, Action.SHUTTER, photos(1))
    assert effects == []
    assert new.mode is state.Mode.LIVE


def test_delete_requires_confirmation_and_another_action_cancels() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=1)
    confirming, effects = state.reduce(st, Action.DELETE, photos(3), now=10.0)
    assert effects == []
    assert confirming.mode is state.Mode.CONFIRM_DELETE
    assert confirming.confirm_until == pytest.approx(10.0 + config.DELETE_CONFIRM_SECONDS)

    cancelled, effects = state.reduce(confirming, Action.RIGHT, photos(3), now=10.5)
    assert effects == []
    assert cancelled.mode is state.Mode.REVIEW
    assert cancelled.review_index == 1


def test_second_delete_confirms_and_advances() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=1)
    confirming, _ = state.reduce(st, Action.DELETE, photos(3), now=10.0)
    deleted, effects = state.reduce(confirming, Action.DELETE, photos(3), now=11.0)
    assert len(effects) == 1
    assert isinstance(effects[0], state.DeletePhoto)
    assert effects[0].path == str(photos(3)[1].path)
    assert deleted.mode is state.Mode.REVIEW
    assert deleted.review_index == 1  # next photo shifts into this slot
    assert state.visible_toast(deleted, 11.2) == "DELETED"


def test_delete_last_photo_selects_previous() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=2)
    confirming, _ = state.reduce(st, Action.DELETE, photos(3), now=0.0)
    new, effects = state.reduce(confirming, Action.DELETE, photos(3), now=0.5)
    assert isinstance(effects[0], state.DeletePhoto)
    assert new.mode is state.Mode.REVIEW
    assert new.review_index == 1


def test_delete_only_photo_returns_live() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=0)
    confirming, _ = state.reduce(st, Action.DELETE, photos(1), now=0.0)
    new, effects = state.reduce(confirming, Action.DELETE, photos(1), now=0.5)
    assert isinstance(effects[0], state.DeletePhoto)
    assert new.mode is state.Mode.LIVE
    assert new.review_index == 0


def test_confirm_times_out_after_three_seconds() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=0)
    confirming, _ = state.reduce(st, Action.DELETE, photos(2), now=10.0)
    expired = state.tick(confirming, 13.1)
    assert expired.mode is state.Mode.REVIEW
    assert expired.confirm_until == 0.0
    # A later delete starts a fresh confirmation rather than deleting.
    again, effects = state.reduce(expired, Action.DELETE, photos(2), now=13.1)
    assert effects == []
    assert again.mode is state.Mode.CONFIRM_DELETE
    assert again.confirm_until == pytest.approx(16.1)


def test_quit_effect_works_in_any_mode() -> None:
    for mode in (state.Mode.LIVE, state.Mode.REVIEW, state.Mode.CONFIRM_DELETE):
        _, effects = state.reduce(state.AppState(mode=mode), Action.QUIT, photos(1))
        assert len(effects) == 1
        assert isinstance(effects[0], state.Quit)


def test_flash_and_toast_helpers() -> None:
    st = state.initial_state()
    st = state.with_toast(st, "VELVIA", now=5.0, duration=1.4)
    assert state.visible_toast(st, 5.0) == "VELVIA"
    assert state.visible_toast(st, 6.39) == "VELVIA"
    assert state.visible_toast(st, 6.4) == ""
    st = state.mark_saved(st, 7.0, "/tmp/a.jpg")
    assert st.toast == "SAVED"
    assert st.last_saved == "/tmp/a.jpg"
    assert state.flash_alpha(st, 7.0) > 0.9
    assert state.mark_capture_failed(st, 8.0).toast == "CAPTURE FAILED"


def test_clamp_review() -> None:
    st = state.AppState(mode=state.Mode.REVIEW, review_index=9)
    assert state.clamp_review(st, 3).review_index == 2
    assert state.clamp_review(st, 0).review_index == 0


def test_film_index_helpers() -> None:
    assert films.film_for_index(0).key == "provia"
    assert films.film_for_index(8).key == "provia"
    assert films.film_index("acros") == 5
