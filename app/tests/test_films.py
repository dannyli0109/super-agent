"""Film-engine tests: LUT correctness, colour science, cache, golden chart."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pytest

from cardcam import films

DATA_DIR = Path(__file__).parent / "data"
GOLDEN_PATH = DATA_DIR / "film_golden.json"


@pytest.fixture(scope="module")
def chart() -> np.ndarray:
    return films.synthetic_color_chart(patch_size=24).astype(np.float32) / 255.0


def test_profiles_are_complete_and_distinct() -> None:
    assert len(films.FILMS) >= 8
    assert len({film.key for film in films.FILMS}) == len(films.FILMS)
    assert tuple(film.key for film in films.FILMS) == films.FILM_KEYS
    for film in films.FILMS:
        assert film.name
        assert film.lines
        assert film.description
        assert film.grain >= 0.0
        assert film.vignette >= 0.0
        assert len(film.matrix) == 3
        assert film.tone[0][0] == 0.0 and film.tone[-1][0] == 1.0
    assert len({film.name for film in films.FILMS}) == len(films.FILMS)


def test_lut_shape_type_range_and_finiteness() -> None:
    for film in films.FILMS:
        lut = films.get_lut(film)
        assert lut.shape == (films.LUT_SIZE, films.LUT_SIZE, films.LUT_SIZE, 3)
        assert lut.dtype == np.float32
        assert np.isfinite(lut).all()
        assert float(lut.min()) >= 0.0
        assert float(lut.max()) <= 1.0


def test_lut_generation_is_fast() -> None:
    films.clear_lut_cache()
    started = time.perf_counter()
    films.build_lut("nostalgic_neg")
    elapsed = time.perf_counter() - started
    assert elapsed < 2.0, f"LUT generation took {elapsed:.3f}s"


def test_trilinear_interpolation_matches_direct_affine() -> None:
    """A sampled affine transform must interpolate exactly (within fp error)."""
    size = 11
    axis = np.linspace(0.0, 1.0, size, dtype=np.float32)
    rr, gg, bb = np.meshgrid(axis, axis, axis, indexing="ij")
    grid = np.stack((rr, gg, bb), axis=-1)
    lut = (0.8 * grid + 0.1).astype(np.float32)

    rng = np.random.default_rng(4)
    points = rng.random((500, 3), dtype=np.float32)
    expected = 0.8 * points + 0.1
    got = films.apply_lut(points, lut)
    assert np.allclose(got, expected, atol=1e-6)


def test_trilinear_result_is_close_to_direct_profile_evaluation() -> None:
    rng = np.random.default_rng(5)
    points = rng.random((800, 3), dtype=np.float32)
    for key in ("provia", "velvia", "classic_chrome", "acros"):
        direct = films.evaluate_profile(points, key)
        through_lut = films.apply_lut(points, films.get_lut(key))
        assert float(np.abs(direct - through_lut).max()) < 0.035


def test_saturation_hierarchy_on_colour_chart() -> None:
    velvia = films.chart_saturation("velvia")
    provia = films.chart_saturation("provia")
    astia = films.chart_saturation("astia")
    chrome = films.chart_saturation("classic_chrome")
    assert velvia > provia > astia > chrome
    assert velvia - chrome > 0.15


def test_acros_is_exactly_neutral() -> None:
    chart = films.synthetic_color_chart(12).astype(np.float32) / 255.0
    out = films.apply_film_float(chart, "acros", grain_seed=7, use_vignette=True)
    assert np.array_equal(out[..., 0], out[..., 1])
    assert np.array_equal(out[..., 1], out[..., 2])


def test_tone_curves_are_monotonic_and_bounded() -> None:
    x = np.linspace(0.0, 1.0, 2048, dtype=np.float32)
    for film in films.FILMS:
        y = films.pchip_curve(film.tone, x)
        assert np.all(np.diff(y) >= -1e-6), film.key
        assert float(y.min()) >= 0.0 and float(y.max()) <= 1.0


def test_output_stays_in_gamut(chart: np.ndarray) -> None:
    rng = np.random.default_rng(9)
    points = rng.random((256, 3), dtype=np.float32)
    for film in films.FILMS:
        for image in (chart, points):
            out = films.apply_film_float(image, film, grain_seed=3, use_vignette=True)
            assert np.isfinite(out).all()
            assert float(out.min()) >= 0.0
            assert float(out.max()) <= 1.0
        assert films.apply_film(films.synthetic_color_chart(4), film).dtype == np.uint8


def test_golden_colour_chart_for_all_profiles() -> None:
    payload = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    assert payload["lut_size"] == films.LUT_SIZE
    tolerance = float(payload["tolerance"])
    assert len(payload["patches"]) == 24
    assert len(payload["patches"][0]["films"]) == len(films.FILMS)

    for patch in payload["patches"]:
        name = patch["name"]
        rgb = np.asarray(patch["rgb"], dtype=np.float32) / 255.0
        for film in films.FILMS:
            expected = np.asarray(patch["films"][film.key], dtype=np.float32)
            actual = films.apply_film_float(
                rgb, film, grain_seed=None, use_vignette=False
            ) * 255.0
            assert np.allclose(actual, expected, atol=tolerance), (
                f"{film.key} {name}: {actual} vs {expected}"
            )


def test_grain_is_deterministic_for_a_seed() -> None:
    chart = films.synthetic_color_chart(8).astype(np.float32) / 255.0
    a = films.apply_film_float(chart, "acros", grain_seed=11)
    b = films.apply_film_float(chart, "acros", grain_seed=11)
    c = films.apply_film_float(chart, "acros", grain_seed=12)
    no_grain = films.apply_film_float(chart, "acros", grain_seed=None)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)
    assert not np.array_equal(a, no_grain)
    assert np.array_equal(a[..., 0], a[..., 1])


def test_lut_cache_is_used_and_clearable() -> None:
    films.clear_lut_cache()
    assert films.lut_cache_info()["size"] == 0
    first = films.get_lut("provia")
    second = films.get_lut("provia")
    assert first is second
    assert films.lut_cache_info()["size"] == 1
    films.get_lut("velvia")
    assert films.lut_cache_info()["size"] == 2
    films.clear_lut_cache()
    assert films.lut_cache_info()["size"] == 0


def test_synthetic_colour_chart_shape_and_names() -> None:
    assert len(films.COLOR_CHART_PATCHES) == 24
    names = [name for name, _ in films.COLOR_CHART_PATCHES]
    for required in ("dark_skin", "blue_sky", "foliage", "red"):
        assert required in names
    chart = films.synthetic_color_chart(patch_size=10)
    assert chart.shape == (40, 60, 3)
    assert chart.dtype == np.uint8
    assert len(films.color_chart_pixels()) == 24


def test_invalid_film_key_raises() -> None:
    with pytest.raises(KeyError):
        films.get_profile("not_a_film")
