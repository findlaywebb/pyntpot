"""Tests for the toned papers: the pulp, the aged edge and the six by name."""

import dataclasses

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink import PAPERS, Canvas, Colour, PaperStyle, Sheet, paper_plate, rgb
from pyntpot.ink.paper_pulp import _dotted

from support.specks import speck_extents

W, H = 720, 480
#: A paper with nothing on it but what a test adds.
_BARE = PaperStyle(
    paper_hex=PAPERS["night"].paper_hex,
    paper_tooth=0.0,
    paper_worn=0.0,
    paper_vignette=0.0,
    paper_edge="aged",
)
_LUMINANCE = np.array([0.2126, 0.7152, 0.0722], np.float32)
#: Longer in pixels than any fleck: without its fibres a sheet has no speck so long.
_FIBRE = 8
#: The first and the last 60 pixels of a side.
_ENDS = (slice(0, 60), slice(-60, None))
NAMES = pytest.mark.parametrize("name", list(PAPERS))


def _plate(style: PaperStyle, scale: float = 1.0, seed: int = 5) -> np.ndarray:
    """A paper on a fresh sheet, 720 by 480 full-size pixels, seen at a scale."""
    w, h = round(W * scale), round(H * scale)
    return paper_plate(
        Sheet(w=w, h=h, gran_px=4, seed=seed, scale=scale), Canvas.pixels(w=w, h=h), style
    )


def _brought_down(plate: np.ndarray, scale: float) -> np.ndarray:
    """A plate's luminance averaged down to a scale."""
    size = (round(W * scale), round(H * scale))
    return np.asarray(Image.fromarray(plate @ _LUMINANCE).resize(size, Image.Resampling.BOX))


class TestPapers:
    """Each of the six is its own colour, and nowhere flat."""

    def test_the_six(self):
        """The names, in the order they are given."""
        assert list(PAPERS) == ["buff", "brown", "blue_grey", "night", "black", "cyanotype"]

    @NAMES
    def test_its_mean_is_its_colour(self, name: str):
        """Away from the edge a paper averages to its hex, within two levels of 255."""
        middle = _plate(PAPERS[name])[120:360, 180:540].mean(axis=(0, 1))
        assert np.abs(middle - rgb(PAPERS[name].paper_hex)).max() < 2 / 255

    @NAMES
    def test_no_part_of_it_is_flat(self, name: str):
        """Every square of 60 pixels away from the edge varies by two levels or more."""
        light = (_plate(PAPERS[name]) @ _LUMINANCE)[60:420, 60:660]
        squares = light.reshape(6, 60, 10, 60).std(axis=(1, 3))
        assert squares.min() > 2 / 255

    @NAMES
    def test_it_covers_with_body_colour(self, name: str):
        """Glazing is on, without which paint that covers only darkens."""
        assert PAPERS[name].km_glazing


class TestPulp:
    """`paper_pulp` shows what the sheet is made of."""

    def test_none_is_none(self):
        """At 0 the paper is the plain colour, to the last bit of it."""
        assert np.ptp(_plate(_BARE), axis=(0, 1)).max() < 1e-6

    def test_it_is_lighter_and_darker_than_the_sheet(self):
        """There are pixels well over the paper's own tone and pixels under it."""
        light = _plate(dataclasses.replace(_BARE, paper_pulp=0.34)) @ _LUMINANCE
        own = float(rgb(_BARE.paper_hex) @ _LUMINANCE)
        assert light.max() > own + 0.06
        assert light.min() < own - 0.03

    def test_more_shows_more(self):
        """Twice the amount varies nearly twice as much."""
        weak, strong = (
            float((_plate(dataclasses.replace(_BARE, paper_pulp=p)) @ _LUMINANCE).std())
            for p in (0.15, 0.3)
        )
        assert strong == pytest.approx(2 * weak, rel=0.15)

    def test_a_fibre_is_longer_than_a_fleck(self):
        """Among the palest hundredth, specks run on for 8 pixels or more, as no fleck does."""
        light = _plate(dataclasses.replace(_BARE, paper_pulp=0.34)) @ _LUMINANCE
        extents = np.array(speck_extents(light > np.quantile(light, 0.99)))
        assert (extents >= _FIBRE).sum() >= 20

    def test_the_sheets_generator_is_left_where_it_was(self):
        """The next field drawn from the sheet is the same with pulp and without."""
        after = []
        for amount in (0.0, 0.3):
            sheet = Sheet(w=90, h=60, gran_px=4, seed=11)
            style = PaperStyle(paper_pulp=amount)
            paper_plate(sheet, Canvas.pixels(w=90, h=60), style)
            after.append(sheet.noise(26.0))
        assert np.array_equal(after[0], after[1])

    def test_another_seed_is_another_sheet(self):
        """The fibres follow the sheet's seed."""
        style = dataclasses.replace(_BARE, paper_pulp=0.3)
        ones, others = (_plate(style, seed=seed) @ _LUMINANCE for seed in (5, 6))
        assert abs(np.corrcoef(ones.ravel(), others.ravel())[0, 1]) < 0.05

    @pytest.mark.parametrize("scale", [0.5, 0.25], ids=["half", "quarter"])
    def test_a_proof_has_the_prints_pulp(self, scale: float):
        """Its flecks and fibres lie where the print's do and are as strong, brought down."""
        style = dataclasses.replace(_BARE, paper_pulp=0.34)
        want, got = _brought_down(_plate(style), scale), _plate(style, scale) @ _LUMINANCE
        assert np.corrcoef(want.ravel(), got.ravel())[0, 1] > 0.97
        assert got.std() == pytest.approx(want.std(), rel=0.1)


class TestAgedEdge:
    """`paper_edge="aged"` ages a sheet from its edge, and not evenly."""

    @staticmethod
    def _aged(hex_s: str, *, worn: float = 0.0, tone: float = 0.3, seed: int = 5) -> np.ndarray:
        """How far a plain sheet of a colour is moved from it by its age."""
        style = dataclasses.replace(
            _BARE, paper_hex=Colour(hex_s), paper_worn=worn, paper_vignette=tone
        )
        return _plate(style, seed=seed) - rgb(hex_s)

    def test_a_cream_sheet_browns_and_a_dark_one_fades(self):
        """Both go toward tan: one darker at its edge, the other paler, and both redder for their blue."""
        cream, night = self._aged("#f3ead6"), self._aged("#262d42")
        rim = np.ones((H, W), bool)
        rim[40:-40, 40:-40] = False
        assert cream[rim].mean() < -0.01
        assert night[rim].mean() > 0.01
        assert cream[rim][:, 0].mean() > cream[rim][:, 2].mean()
        assert night[rim][:, 0].mean() > night[rim][:, 2].mean()

    def test_the_middle_is_nearly_left_alone(self):
        """A third of the way in from every side the sheet has moved under a level and a half of 255."""
        moved = np.abs(self._aged("#f3ead6", worn=1.0))
        assert moved[160:320, 160:560].max() < 1.5 / 255

    def test_the_edge_is_not_even(self):
        """Along the border one stretch has aged many times as much as another."""
        moved = np.abs(self._aged("#f3ead6")).mean(axis=2)
        side = moved[4:16].mean(axis=0).reshape(12, 60).mean(axis=1)
        assert side.max() > 4 * side.min()

    def test_the_corners_differ(self):
        """The oldest corner has twice the tone of the youngest."""
        moved = np.abs(self._aged("#f3ead6")).mean(axis=2)
        corners = [moved[a, b].mean() for a in _ENDS for b in _ENDS]
        assert max(corners) > 2 * min(corners)

    def test_the_rim_is_rubbed_paler_in_places(self):
        """`paper_worn` alone pales some of the outermost pixels, and none further in."""
        rubbed = self._aged("#806a5b", worn=0.5, tone=0.0).mean(axis=2)
        assert rubbed[0].max() > 0.05
        assert (rubbed[0] < 0.005).mean() > 0.2
        assert np.abs(rubbed[12:-12, 12:-12]).max() < 1e-6

    def test_it_reads_no_foxing_and_leaves_the_sheets_generator(self):
        """The strength of the foxing changes nothing, nor does the age the sheet's next field."""
        aged = dataclasses.replace(_BARE, paper_vignette=0.3)
        assert np.array_equal(_plate(aged), _plate(dataclasses.replace(aged, paper_foxing=0.9)))
        after = []
        for style in (aged, PaperStyle()):
            sheet = Sheet(w=90, h=60, gran_px=4, seed=11)
            paper_plate(sheet, Canvas.pixels(w=90, h=60), style)
            after.append(sheet.noise(26.0))
        assert np.array_equal(after[0], after[1])

    def test_a_proof_has_aged_as_the_print_has(self):
        """At a quarter the patches lie where the print's do and are as strong."""
        style = dataclasses.replace(_BARE, paper_vignette=0.3, paper_worn=0.5)
        want, got = _brought_down(_plate(style), 0.25), _plate(style, 0.25) @ _LUMINANCE
        assert np.corrcoef(want.ravel(), got.ravel())[0, 1] > 0.98
        assert got.std() == pytest.approx(want.std(), rel=0.1)


def test_noise_from_another_generator_leaves_the_sheets_own():
    """`Sheet.noise(rng=)` draws from the generator given, and the sheet's next field is its first."""
    drawn, untouched = (Sheet(w=60, h=40, gran_px=4, seed=2) for _ in range(2))
    own = drawn.noise(20.0, 2, np.random.default_rng(9))
    assert np.array_equal(own, untouched.noise(20.0, 2, np.random.default_rng(9)))
    assert np.array_equal(drawn.noise(20.0), untouched.noise(20.0))


def test_a_fibre_in_the_first_column_and_row_is_kept_whole():
    """A point at the middle of the plate's first pixel lays all its weight there, and one at its last pixel too."""
    ends = np.array([0.5, 4.5])
    laid = _dotted(ends, ends, np.array([1.0, 2.0]), (5, 5))
    assert laid[0, 0] == 1.0
    assert laid[4, 4] == 2.0
    assert laid.sum() == 3.0
