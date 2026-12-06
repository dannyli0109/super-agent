"""Application orchestration, pygame display loop and headless demo.

The :class:`Controller` is display-independent: it owns the camera/store and
turns state-machine effects into real captures and trash moves.  The pygame
loop is a thin adapter around it; the demo bypasses pygame entirely so it can
run headlessly on a Mac or in CI.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional, Tuple

import numpy as np
from PIL import Image

from . import (
    camera as camera_mod,
    config,
    films,
    imaging,
    input as input_mod,
    render,
    state as state_machine,
    storage,
)

Clock = Callable[[], float]
BatteryReader = Callable[[], int]


# ---------------------------------------------------------------------------
# Controller
# ---------------------------------------------------------------------------
class Controller:
    """Owns the app state and performs camera/storage side effects."""

    def __init__(
        self,
        camera: camera_mod.CameraSource,
        store: storage.PhotoStore,
        *,
        clock: Clock = time.monotonic,
        battery_reader: BatteryReader = imaging.read_battery_pct,
    ) -> None:
        self.camera = camera
        self.store = store
        self.clock = clock
        self._battery_reader = battery_reader
        self.state = state_machine.initial_state()
        self.photos: List[storage.Photo] = store.list()
        self.battery_pct = self._safe_battery()
        self.running = True
        self.last_error = ""
        self.last_capture_rgb: Optional[np.ndarray] = None
        self.last_capture_path: Optional[Path] = None
        self._review_cache_path: Optional[Path] = None
        self._review_cache_image: Optional[Image.Image] = None
        self._battery_at = -1e9

    # -- housekeeping ------------------------------------------------------
    def _safe_battery(self) -> int:
        try:
            return max(0, min(100, int(self._battery_reader())))
        except Exception:
            return 76

    def update_battery(self, now: Optional[float] = None, interval: float = 2.0) -> None:
        if now is None:
            now = self.clock()
        if now - self._battery_at >= interval:
            self.battery_pct = self._safe_battery()
            self._battery_at = now

    def refresh_photos(self) -> None:
        try:
            self.photos = self.store.list()
        except OSError as exc:
            self.photos = []
            self.last_error = f"photo listing failed: {exc}"

    def _invalidate_review(self) -> None:
        self._review_cache_path = None
        self._review_cache_image = None

    def review_image(self) -> Optional[Image.Image]:
        """Load the currently reviewed photo (single-entry cache)."""
        if not self.photos:
            return None
        index = max(0, min(self.state.review_index, len(self.photos) - 1))
        photo = self.photos[index]
        if self._review_cache_path == photo.path and self._review_cache_image is not None:
            return self._review_cache_image
        image = self.store.load_image(photo)
        self._review_cache_path = photo.path
        self._review_cache_image = image
        return image

    # -- effects -----------------------------------------------------------
    def dispatch(self, action: input_mod.Action, now: Optional[float] = None) -> List[state_machine.Effect]:
        """Reduce an action and perform its effects synchronously."""
        if now is None:
            now = self.clock()
        new_state, effects = state_machine.reduce(
            self.state, action, self.photos, float(now)
        )
        self.state = new_state
        for effect in effects:
            if isinstance(effect, state_machine.Capture):
                self._capture(effect, float(now))
            elif isinstance(effect, state_machine.DeletePhoto):
                self._delete(effect, float(now))
            elif isinstance(effect, state_machine.Quit):
                self.running = False
        return effects

    def _capture_seed(self, now: float) -> int:
        return int(abs(now) * 1000.0) & 0x7FFFFFFF

    def _capture(self, request: state_machine.Capture, now: float) -> None:
        try:
            raw = self.camera.capture_still(ev=request.ev)
            looked = films.apply_film(
                raw,
                request.film,
                grain_seed=self._capture_seed(now),
            )
            when = datetime.fromtimestamp(max(now, self.clock()))
            photo = self.store.save(
                looked,
                film=films.get_profile(request.film).display_name,
                zoom=request.zoom,
                ev=request.ev,
                when=when,
            )
        except Exception as exc:  # camera or SD-card failure: never crash the UI
            self.last_error = f"capture failed: {exc}"
            self.state = state_machine.mark_capture_failed(self.state, self.clock())
            return
        self.last_capture_rgb = looked
        self.last_capture_path = photo.path
        self.refresh_photos()
        self._invalidate_review()
        self.state = state_machine.mark_saved(self.state, self.clock(), str(photo.path))

    def _delete(self, request: state_machine.DeletePhoto, now: float) -> None:
        trashed = self.store.delete(request.path)
        self.refresh_photos()
        self._invalidate_review()
        if trashed is None:
            self.last_error = f"delete failed: {request.path}"
            self.state = state_machine.notify(self.state, "DELETE FAILED", now, 1.4)
        else:
            self.state = state_machine.clamp_review(self.state, len(self.photos))

    # -- rendering ---------------------------------------------------------
    def preview_frame(self, raw: Optional[np.ndarray] = None) -> Optional[Image.Image]:
        """Prepare the live preview (zoom crop, resize, film look)."""
        try:
            if raw is None:
                raw = self.camera.preview(self.state.ev)
        except Exception as exc:
            self.last_error = f"preview failed: {exc}"
            return None
        try:
            image = imaging.zoom_crop(imaging.rgb_to_pil(raw), self.state.zoom)
            image = imaging.fit_cover(image, (config.PREVIEW_W, config.PREVIEW_H))
            looked = films.apply_film(
                imaging.pil_to_rgb(image), self.state.film, grain_seed=13
            )
            return imaging.rgb_to_pil(looked)
        except Exception as exc:
            self.last_error = f"preview processing failed: {exc}"
            return None

    def render_current(self, now: Optional[float] = None) -> Image.Image:
        """Produce one complete 320x170 UI image."""
        if now is None:
            now = self.clock()
        # Expire a stale delete confirmation even if the user does nothing.
        self.state = state_machine.tick(self.state, float(now))
        if self.state.mode in (state_machine.Mode.REVIEW, state_machine.Mode.CONFIRM_DELETE):
            image = self.review_image()
            return render.render_frame(
                self.state,
                None,
                self.photos,
                self.battery_pct,
                review_image=image,
                now=now,
            )
        frame = self.preview_frame()
        return render.render_frame(
            self.state, frame, self.photos, self.battery_pct, now=now
        )


# ---------------------------------------------------------------------------
# Camera / panel discovery
# ---------------------------------------------------------------------------
def open_camera(force_mock: bool = False) -> Tuple[camera_mod.CameraSource, List[str]]:
    """Open the best available camera and return it plus human-readable notes."""
    notes: List[str] = []
    if force_mock:
        source: camera_mod.CameraSource = camera_mod.MockCamera()
        source.start()
        notes.append("CAMERA: MockCamera -- synthetic scene, no hardware (--mock).")
        return source, notes

    if camera_mod.camera_available():
        try:
            source = camera_mod.Picamera2Source()
            source.start()
            notes.append("CAMERA: Picamera2 IMX219, preview 640x480 / still 1640x1232.")
            return source, notes
        except Exception as exc:
            notes.append(f"CAMERA: picamera2 failed ({exc}); falling back to MockCamera.")
    else:
        notes.append(
            "CAMERA: picamera2 not available; using MockCamera synthetic scene. "
            "This is a clearly-marked mock path -- hardware capture is disabled."
        )
    source = camera_mod.MockCamera()
    source.start()
    return source, notes


def open_panel() -> Tuple[Optional[input_mod.Panel], List[str]]:
    """Try to open the optional MCP23017 panel; keyboard-only when absent."""
    if not config.PANEL_ENABLED:
        return None, []
    try:
        panel = input_mod.Panel.open()
    except input_mod.PanelUnavailable as exc:
        return None, [f"PANEL: {exc}"]
    except Exception as exc:  # never let an I2C surprise kill the camera UI
        return None, [f"PANEL: disabled ({exc}); keyboard only."]
    return panel, ["PANEL: MCP23017 at 0x20, 9 active-low buttons, 20 ms debounce."]


# ---------------------------------------------------------------------------
# Interactive pygame loop
# ---------------------------------------------------------------------------
def _fit_rect(image_size: Tuple[int, int], bounds: Tuple[int, int]) -> Tuple[int, int]:
    img_w, img_h = image_size
    box_w, box_h = bounds
    scale = min(box_w / img_w, box_h / img_h)
    return max(1, int(img_w * scale)), max(1, int(img_h * scale))


def run_interactive(
    *,
    force_mock: bool = False,
    fullscreen: bool = False,
    photos_dir: Optional[Path] = None,
) -> int:
    """Open the camera UI.  Requires pygame; the demo path does not."""
    source, notes = open_camera(force_mock=force_mock)
    panel, panel_notes = open_panel()
    for note in notes + panel_notes:
        print(note)

    store = storage.PhotoStore(photos_dir)
    try:
        store.ensure()
    except OSError as exc:
        print(f"PHOTOS: cannot create {store.root}: {exc}")
        source.stop()
        if panel:
            panel.close()
        return 1
    print(f"PHOTOS: {store.root} ({store.count()} existing)")

    try:
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame  # type: ignore
    except ImportError:
        print(
            "DISPLAY: pygame is not installed. Install it with "
            "'python3 -m pip install pygame', or run the headless demo "
            "('python -m cardcam --demo --out screenshots')."
        )
        source.stop()
        if panel:
            panel.close()
        return 1

    controller = Controller(source, store)
    clock = pygame.time.Clock()

    pygame.display.init()
    pygame.font.init()
    try:
        if fullscreen:
            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            screen = pygame.display.set_mode((config.SCREEN_W * 3, config.SCREEN_H * 3))
    except pygame.error as exc:
        print(f"DISPLAY: could not open {config.SCREEN_W}x{config.SCREEN_H} display: {exc}")
        source.stop()
        if panel:
            panel.close()
        pygame.quit()
        return 1
    pygame.display.set_caption("CardCam Zero")
    target_size = _fit_rect(
        (config.SCREEN_W, config.SCREEN_H), screen.get_size()
    )
    target_x = (screen.get_width() - target_size[0]) // 2
    target_y = (screen.get_height() - target_size[1]) // 2
    print(
        f"DISPLAY: {screen.get_width()}x{screen.get_height()} window; logical "
        f"{config.SCREEN_W}x{config.SCREEN_H} scaled to {target_size[0]}x{target_size[1]}. "
        "Q quits, F opens the film picker."
    )
    print("KEYS: 5/6/7/8 zoom-out/shutter/zoom-in/review; Enter/Space shutter; "
          "D-pad A/D (or arrows) cycles films, W/S adjusts EV; Alt+1..8 direct film; "
          "G grid; Del trash; Esc back; Q quit.")

    running = True
    reported_error = ""
    try:
        while running and controller.running:
            now = time.monotonic()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    action = input_mod.key_to_action(
                        pygame.key.name(event.key),
                        state_machine.key_mode(controller.state),
                        alt=bool(event.mod & pygame.KMOD_ALT),
                    )
                    if action is not None:
                        controller.dispatch(action, now)
            if panel is not None:
                for action in panel.poll(now):
                    controller.dispatch(action, now)
            controller.update_battery(now)
            image = controller.render_current(now)
            surface = pygame.image.fromstring(image.tobytes(), image.size, "RGB")
            if target_size != image.size:
                surface = pygame.transform.scale(surface, target_size)
            screen.fill((0, 0, 0))
            screen.blit(surface, (target_x, target_y))
            pygame.display.flip()
            if controller.last_error and controller.last_error != reported_error:
                reported_error = controller.last_error
                print(f"WARNING: {reported_error}")
            clock.tick(config.FPS)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            if panel is not None:
                panel.close()
        finally:
            source.stop()
            pygame.quit()
    return 0


# ---------------------------------------------------------------------------
# Headless demo
# ---------------------------------------------------------------------------
def _save_png(image: Image.Image, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")
    return path


def run_demo(out_dir: Path) -> List[Path]:
    """Generate the committed screenshots headlessly (no pygame, no hardware)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    demo_now = 1_797_000_000.0  # arbitrary fixed clock for reproducibility
    scene_time = 3.4
    clock_box = {"now": demo_now}
    camera = camera_mod.MockCamera(seed=7)
    camera.start()
    written: List[Path] = []

    with tempfile.TemporaryDirectory(prefix="cardcam-demo-") as tmp:
        store = storage.PhotoStore(Path(tmp))
        controller = Controller(
            camera,
            store,
            clock=lambda: clock_box["now"],
            battery_reader=lambda: 76,
        )
        controller.state = state_machine.initial_state()

        # One scene, one seed: every live screenshot shares this raw frame.
        raw = camera.render(scene_time, config.PREVIEW_FRAME_SIZE)

        def snap_live(name: str, now: float) -> Path:
            frame = controller.preview_frame(raw)
            image = render.render_frame(
                controller.state,
                frame,
                controller.photos,
                controller.battery_pct,
                now=now,
            )
            return _save_png(image, out / name)

        written.append(snap_live("live_provia.png", demo_now))

        clock_box["now"] = demo_now
        controller.dispatch(input_mod.Action.FILM_2, demo_now)  # Velvia
        written.append(snap_live("film_toast.png", demo_now + 0.2))
        written.append(snap_live("live_velvia.png", demo_now + 2.0))

        clock_box["now"] = demo_now + 2.0
        controller.dispatch(input_mod.Action.FILM_6, demo_now + 2.0)  # Acros
        written.append(snap_live("live_acros.png", demo_now + 4.0))

        controller.dispatch(input_mod.Action.GRID, demo_now + 4.0)
        written.append(snap_live("live_grid.png", demo_now + 4.0))
        controller.dispatch(input_mod.Action.GRID, demo_now + 4.0)

        controller.dispatch(input_mod.Action.FILM_PICKER, demo_now + 4.0)
        written.append(snap_live("film_picker.png", demo_now + 4.0))
        controller.dispatch(input_mod.Action.FILM_PICKER, demo_now + 4.0)

        # Capture with Provia; the real controller path applies film + EXIF.
        clock_box["now"] = demo_now + 5.0
        controller.dispatch(input_mod.Action.FILM_1, demo_now + 5.0)
        camera.seek(scene_time)
        clock_box["now"] = demo_now + 6.0
        controller.dispatch(input_mod.Action.SHUTTER, demo_now + 6.0)
        written.append(snap_live("capture_flash.png", demo_now + 6.04))

        if controller.last_capture_rgb is not None:
            captured = _save_png(
                imaging.rgb_to_pil(controller.last_capture_rgb),
                out / config.DEMO_FULLSIZE,
            )
            written.append(captured)
        if controller.last_capture_path is not None and controller.last_capture_path.exists():
            jpg = out / config.DEMO_CAPTURE_JPG
            shutil.copyfile(controller.last_capture_path, jpg)
            written.append(jpg)

        # Review the just-saved file at a natural-looking timestamp.
        clock_box["now"] = demo_now + 8.0
        controller.dispatch(input_mod.Action.PREVIEW, demo_now + 8.0)
        review_image = controller.review_image()
        review_png = render.render_frame(
            controller.state,
            None,
            controller.photos,
            controller.battery_pct,
            review_image=review_image,
            now=demo_now + 8.2,
        )
        written.append(_save_png(review_png, out / "review.png"))

        clock_box["now"] = demo_now + 9.0
        controller.dispatch(input_mod.Action.DELETE, demo_now + 9.0)
        confirm_png = render.render_frame(
            controller.state,
            None,
            controller.photos,
            controller.battery_pct,
            review_image=controller.review_image(),
            now=demo_now + 9.4,
        )
        written.append(_save_png(confirm_png, out / "delete_confirm.png"))

        # A quick honest throughput measurement of the mock preview path.
        controller.state = state_machine.initial_state()
        camera.reset(seed=7)
        frames = 12
        started = time.perf_counter()
        for _ in range(frames):
            controller.render_current(time.monotonic())
        elapsed = time.perf_counter() - started
        fps = frames / elapsed if elapsed > 0 else 0.0

        # Contact sheet: 3x nearest-neighbour tiles, 3 columns.
        from tools.make_contact_sheet import build_contact_sheet

        ui_images = [out / name for name in config.DEMO_SCREENSHOTS]
        sheet = build_contact_sheet(ui_images, out / config.DEMO_CONTACT_SHEET)
        written.append(sheet)

    print(f"DEMO: mock camera (synthetic scene, seed 7) at {scene_time:.1f}s.")
    print(f"DEMO: mock live pipeline ~{fps:.1f} fps ({frames} frames, includes capture-free UI render).")
    for path in written:
        try:
            with Image.open(path) as image:
                print(f"  {path.name:20s} {image.width}x{image.height}  {path}")
        except OSError:
            print(f"  {path.name:20s} (written)")
    return written


__all__ = [
    "Controller",
    "open_camera",
    "open_panel",
    "run_demo",
    "run_interactive",
]
