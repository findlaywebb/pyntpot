"""Tests for `pastel`: powder in grains, dust between them, and a finger's smear."""

import numpy as np
import pytest

from pyntpot.ink import PAPERS, Canvas, Sheet, composite, paper_plate, pastel, pigment, rgb
from pyntpot.ink.noise import blur

W, H = 480, 360
ALL = np.ones((H, W), np.float32)
#: The left half of the sheet.
HALF = np.zeros((H, W), np.float32)
HALF[:, : W // 2] = 1.0


def _sheet(scale: float = 1.0) -> Sheet:
    """A fresh sheet, 480 by 360 full-size pixels, seen at a scale."""
    return Sheet(w=round(W * scale), h=round(H * scale), gran_px=4, seed=5, scale=scale)


def _alike(one: np.ndarray, other: np.ndarray) -> float:
    """How closely two fields go together, -1 to 1."""
    return float(np.corrcoef(one.ravel(), other.ravel())[0, 1])


def _tooth(sheet: Sheet) -> np.ndarray:
    """The paper's height over its own blur."""
    return sheet.paper - blur(sheet.paper, 2.0)


class TestPressure:
    """How much of the paper the powder hides."""

    @pytest.mark.parametrize(
        ("pressure", "mean"),
        [(0.0, 0.0), (0.15, 0.043), (0.3, 0.187), (0.5, 0.412), (0.75, 0.640), (1.0, 0.792)],
        ids=["none", "a-touch", "light", "middling", "firm", "full"],
    )
    def test_it_is_thicker_the_harder_it_presses(self, pressure: float, mean: float):
        """The mean density at each pressure, from nothing to nearly solid."""
        dens = pastel(ALL, _sheet(), pressure=pressure)
        assert float(dens.mean()) == pytest.approx(mean, abs=0.01)

    def test_a_tone_is_grains_of_every_strength(self):
        """Half of a light tone is neither bare nor solid, and its grain is both fine and coarse."""
        dens = pastel(ALL, _sheet(), pressure=0.4)
        assert ((dens > 0.1) & (dens < 0.7)).mean() > 0.45
        assert (dens - blur(dens, 1.5)).std() > 0.09
        assert blur(dens, 6.0).std() > 0.09

    def test_the_paper_is_dark_between_the_grains(self):
        """In white over night the darkest tenth has under an eighth of the light, and the palest nearly all."""
        sheet, canvas, night = _sheet(), Canvas.pixels(w=W, h=H), PAPERS["night"]
        paper, white = paper_plate(sheet, canvas, night), pigment("chinese_white")
        covering = white.transparency or 0.0
        dens = pastel(ALL, sheet, pressure=0.3)
        bare, drawn, solid = (
            composite([(laid, rgb(white.colour), covering)], paper, night).mean(axis=2)
            for laid in (0 * ALL, dens, ALL)
        )
        light = (drawn - bare) / (solid - bare)
        assert np.quantile(light, 0.1) < 1 / 8
        assert np.quantile(light, 0.97) > 0.85
        assert 0.3 < float(light.mean()) < 0.5

    def test_the_high_places_catch_it(self):
        """The powder goes with the paper's tooth."""
        sheet = _sheet()
        assert _alike(pastel(ALL, sheet, pressure=0.4), _tooth(sheet)) > 0.4

    def test_a_field_of_pressure_is_read_at_each_pixel(self):
        """Pressure on one half is the cover's own half, to the last bit."""
        by_cover = pastel(HALF, _sheet(), pressure=0.6)
        assert np.array_equal(by_cover, pastel(ALL, _sheet(), pressure=0.6 * HALF))

    def test_dust_falls_beside_a_mark_and_no_further(self):
        """There is a little powder just off the edge, and none 16 pixels away."""
        beside = pastel(HALF, _sheet(), pressure=0.6)[:, W // 2 :]
        assert 0.005 < beside[:, :4].mean() < 0.05
        assert not beside[:, 16:].any()


class TestRub:
    """What a finger does to it."""

    @pytest.mark.parametrize("turned", [False, True], ids=["across-the-page", "down-the-page"])
    def test_it_is_smeared_one_way(self, turned: bool):
        """Places 20 pixels apart are alike along the finger's way, and far less so across it."""
        angle = np.pi / 2 if turned else 0.0
        dens = pastel(ALL, _sheet(), pressure=0.4, rub=1.0, rub_angle=angle)
        level, upright = _alike(dens[:, 20:], dens[:, :-20]), _alike(dens[20:], dens[:-20])
        along, across = (upright, level) if turned else (level, upright)
        assert along > 0.35
        assert along > 2 * across

    def test_the_angle_turns_down_the_page(self):
        """At a quarter of pi the smear runs down to the right and not up to it."""
        dens = pastel(ALL, _sheet(), pressure=0.4, rub=1.0, rub_angle=np.pi / 4)
        assert _alike(dens[14:, 14:], dens[:-14, :-14]) > 2 * _alike(
            dens[14:, :-14], dens[:-14, 14:]
        )

    def test_it_is_pressed_into_the_hollows(self):
        """Grain is left, and goes against the tooth where the stick's goes with it."""
        sheet = _sheet()
        rubbed = pastel(ALL, sheet, pressure=0.4, rub=1.0)
        assert _alike(rubbed - blur(rubbed, 2.0), _tooth(sheet)) < -0.2

    def test_a_stroke_is_left_here_and_there(self):
        """Rubbed all over, some squares still have the stroke's own grain and most do not."""
        plain, rubbed = (pastel(ALL, _sheet(), pressure=0.4, rub=rub) for rub in (0.0, 1.0))
        squares = [np.s_[y : y + 40, x : x + 40] for y in range(0, H, 40) for x in range(0, W, 40)]
        fine, left = plain - blur(plain, 3.0), rubbed - blur(rubbed, 3.0)
        alike = [_alike(fine[square], left[square]) for square in squares]
        assert max(alike) > 0.6
        assert np.median(alike) < 0.3

    def test_it_carries_the_powder_off_the_mark(self):
        """A finger drawn across an edge takes powder 20 pixels over it, and none 90."""
        over = pastel(HALF, _sheet(), pressure=0.6, rub=1.0, rub_angle=0.0)[:, W // 2 :]
        assert over[:, 18:22].mean() > 0.05
        assert not over[:, 90:].any()

    def test_a_field_of_rub_leaves_the_rest_alone(self):
        """Away from where it was rubbed the mark is the stick's own, to within rounding."""
        plain = pastel(ALL, _sheet(), pressure=0.4)
        part = pastel(ALL, _sheet(), pressure=0.4, rub=HALF)
        moved = np.abs(plain - part)
        assert moved[:, W // 2 + 16 :].max() < 1e-5
        assert moved[:, : W // 2].mean() > 0.05


class TestItsPlaces:
    """What the powder's places depend on, and what is left alone."""

    def test_another_seed_lies_elsewhere(self):
        """Two seeds share the paper's tooth and little else."""
        one, other = (pastel(ALL, _sheet(), pressure=0.4, seed=seed) for seed in (0, 1))
        assert 0.2 < _alike(one, other) < 0.6

    def test_nothing_given_is_changed(self):
        """The cover, the pressure and the sheet's next field are as they were."""
        sheet, cover, pressure = _sheet(), HALF.copy(), HALF * np.float32(0.5)
        kept = pressure.copy()
        pastel(cover, sheet, pressure=pressure, rub=0.5)
        assert np.array_equal(cover, HALF)
        assert np.array_equal(pressure, kept)
        assert np.array_equal(sheet.noise(26.0), _sheet().noise(26.0))

    @pytest.mark.parametrize("rub", [0.0, 1.0], ids=["plain", "rubbed"])
    @pytest.mark.parametrize("scale", [0.5, 0.25], ids=["half", "quarter"])
    def test_a_proof_has_the_prints_tone(self, scale: float, rub: float):
        """Its mean is the print's, and its patches lie where the print's do."""
        full, step = pastel(ALL, _sheet(), pressure=0.4, rub=rub), round(1 / scale)
        want = full.reshape(H // step, step, W // step, step).mean(axis=(1, 3))
        got = pastel(np.ones(want.shape, np.float32), _sheet(scale), pressure=0.4, rub=rub)
        assert float(got.mean()) == pytest.approx(float(want.mean()), abs=0.02)
        assert _alike(got, want) > 0.9

    def test_paper_with_no_tooth_still_takes_it(self):
        """On a sheet that is flat the powder has only its own grain, and every value is finite."""
        sheet = _sheet()
        sheet.paper = np.full_like(sheet.paper, 0.5)
        dens = pastel(ALL, sheet, pressure=0.4)
        assert np.isfinite(dens).all()
        assert dens.std() > 0.1


class TestRefusals:
    """What it will not take."""

    def test_a_cover_over_one_is_one(self):
        """A mask that overshoots presses no harder than a full one."""
        assert np.array_equal(
            pastel(3 * HALF, _sheet(), pressure=0.5), pastel(HALF, _sheet(), pressure=0.5)
        )

    @pytest.mark.parametrize(
        ("pressure", "said"),
        [(1.2, "over 1"), (-0.1, "under 0"), (np.nan, "not finite")],
        ids=["over", "under", "not-a-number"],
    )
    def test_a_pressure_that_means_nothing_is_refused(self, pressure: float, said: str):
        """The message names the pressure and what is wrong with it."""
        with pytest.raises(ValueError, match=f"pressure has a value .*{said}"):
            pastel(ALL, _sheet(), pressure=pressure)

    @pytest.mark.parametrize(
        ("rub", "said"),
        [(2 * ALL, "rub has a value over 1"), (ALL[:9], "rub has shape")],
        ids=["over", "shape"],
    )
    def test_a_rub_that_means_nothing_is_refused(self, rub: np.ndarray, said: str):
        """The message names the rub and what is wrong with it."""
        with pytest.raises(ValueError, match=said):
            pastel(ALL, _sheet(), pressure=0.5, rub=rub)
