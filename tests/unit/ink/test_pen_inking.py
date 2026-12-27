"""Lines laid with a pen: how wide, how dark, and what the paper does to them."""

import math
from collections.abc import Callable
from dataclasses import replace
from itertools import pairwise
from typing import Any

import numpy as np
import pytest

from pyntpot.ink.brush import brush_from_id
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.pen import Pen
from pyntpot.ink.sheet import Sheet

H, W = 120, 240
LEVEL = np.array([[20.0, 60.0], [220.0, 60.0]])
Makes = Callable[[float], Pen]
KINDS = {"pointed": Pen.pointed, "ruling": Pen.ruling, "pencil": Pen.pencil, "crayon": Pen.crayon}
every_kind = pytest.mark.parametrize("kind", KINDS.values(), ids=KINDS)


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One sheet for every stroke here."""
    return Sheet(w=W, h=H, gran_px=4.0, seed=3)


def level(down: float) -> np.ndarray:
    """The level line, moved down the sheet."""
    return LEVEL + np.array([0.0, down])


def across(laid: np.ndarray, start: int, stop: int) -> float:
    """The mean width of a level line between two columns, as density summed down each."""
    return float(laid[:, start:stop].sum(0).mean())


class TestShape:
    """How wide a line is, and where."""

    @pytest.mark.parametrize("width", [0.8, 1.5, 4.0, 8.0])
    def test_a_plain_line_is_its_width(self, sheet: Sheet, width: float) -> None:
        """A pen that does nothing to its line covers its length times its width, within a twentieth."""
        assert across(ink_lines([LEVEL], Pen(width_px=width), sheet), 30, 210) == pytest.approx(
            width, rel=0.05
        )

    def test_a_line_is_as_wide_on_the_slant(self, sheet: Sheet) -> None:
        """At 45 degrees a line lays as much ink for its length as a level one."""
        slant = np.array([[60.0, 10.0], [160.0, 110.0]])
        laid = ink_lines([slant], Pen(width_px=3.0), sheet).sum()
        assert laid == pytest.approx(3.0 * 100 * math.sqrt(2) + 9 * math.pi / 4, rel=0.05)

    @every_kind
    def test_a_line_of_no_length_is_a_dot(self, sheet: Sheet, kind: Makes) -> None:
        """With every pen it is a disc as wide as the pen, with no blob and no taper."""
        dots = [np.array([[x, y]]) for x in range(20, 230, 20) for y in range(20, 110, 20)]
        pen = replace(kind(4.0), vary=0.0, ink=1.0, dip_px=0.0)
        reach = (ink_lines(dots, pen, sheet) > 0.02).sum() / len(dots)
        assert reach == pytest.approx(2.5**2 * math.pi, rel=0.15)
        assert ink_lines(dots, replace(pen, dry=False, ragged_px=0), sheet).sum() / len(
            dots
        ) == pytest.approx(4 * math.pi, rel=0.1)

    def test_a_brush_lays_no_dot(self, sheet: Sheet) -> None:
        """A brush leaves out a path under 2.5 pixels, which is why a dot takes a pen."""
        assert not ink_lines(
            [np.array([[40.0, 40.0]])], brush_from_id("MAJ6-a", 3.0)[0], sheet
        ).any()

    def test_a_line_swells_on_the_pull(self, sheet: Sheet) -> None:
        """Drawn down it is wider than drawn up, by the swell either way."""
        pen = Pen(width_px=4.0, swell=0.4, pull_deg=90.0)
        down = np.array([[60.0, 10.0], [60.0, 110.0]])
        wide, narrow = (
            float(ink_lines([line], pen, sheet)[30:90].sum(1).mean()) for line in (down, down[::-1])
        )
        assert wide == pytest.approx(5.6, rel=0.05)
        assert narrow == pytest.approx(2.4, rel=0.05)

    def test_a_line_starts_heavy_and_lifts_thin(self, sheet: Sheet) -> None:
        """The blob is at the start and the taper at the end, whichever way the line runs."""
        pen = Pen(width_px=3.0, blob=0.6, lift_px=30.0, lift_to=0.2)
        for line, first, last in (
            (LEVEL, (20, 23), (214, 219)),
            (LEVEL[::-1], (217, 220), (21, 26)),
        ):
            laid = ink_lines([line], pen, sheet)
            assert across(laid, *first) > 1.2 * across(laid, 100, 140) > 2 * across(laid, *last)

    def test_a_fast_hand_draws_a_thinner_line(self, sheet: Sheet) -> None:
        """In mid-stroke the line has lost its share, and near its ends less."""
        laid = ink_lines([LEVEL], Pen(width_px=4.0, speed=0.5), sheet)
        assert across(laid, 100, 140) == pytest.approx(2.0, rel=0.1)
        assert across(laid, 24, 30) > 3.4

    def test_widths_multiply_the_pens_own(self, sheet: Sheet) -> None:
        """A profile runs from a stroke's start to its end, and a stroke with None keeps the pen's width."""
        lines = [level(-30), level(30)]
        laid = ink_lines(lines, Pen(width_px=4.0), sheet, widths=[np.array([0.5, 1.5]), None])
        assert across(laid[:60], 25, 35) == pytest.approx(2.2, abs=0.3)
        assert across(laid[:60], 205, 215) == pytest.approx(5.8, abs=0.4)
        assert across(laid[60:], 30, 210) == pytest.approx(4.0, rel=0.03)


class TestInk:
    """What crosses, what adds, what skips and what runs out."""

    @every_kind
    def test_no_line_is_a_bare_density(self, sheet: Sheet, kind: Makes) -> None:
        """Along the middle of any pen's line the density varies."""
        laid = ink_lines([LEVEL], kind(3.0), sheet)[60, 40:200]
        assert laid.std() > 0.01
        assert laid.mean() > 0.3

    def test_ink_crossing_ink_is_no_darker_and_pencil_is(self, sheet: Sheet) -> None:
        """A crossing in ink is the darker of its two lines; in pencil it is the two together."""
        for pen, darker in ((Pen(width_px=3.0, ink=0.6), False), (Pen.pencil(3.0), True)):
            once, twice = (ink_lines([LEVEL] * times, pen, sheet) for times in (1, 2))
            assert (twice[60, 40:200].mean() > 1.15 * once[60, 40:200].mean()) == darker
            assert twice.max() <= 1

    def test_a_dry_stroke_is_as_dark_however_it_is_cut(self, sheet: Sheet) -> None:
        """A pencil's line in one piece and as a run of a hundred points is the same line."""
        pen = Pen(width_px=5.0, dry=True, ink=0.6)
        cut = np.stack([np.linspace(20, 220, 101), np.full(101, 60.0)], axis=1)
        one, many = (ink_lines([line], pen, sheet) for line in (LEVEL, cut))
        assert np.allclose(one, many, atol=1e-3)

    def test_a_broader_step_is_no_darker(self, sheet: Sheet) -> None:
        """Pens either side of the width at which samples lie further apart press as hard."""
        fine, broad = (
            ink_lines([LEVEL], Pen(width_px=w, dry=True, ink=0.6), sheet)[60, 40:200].mean()
            for w in (3.99, 4.01)
        )
        assert fine == pytest.approx(broad, rel=0.02)

    def test_a_pen_that_skips_leaves_gaps(self, sheet: Sheet) -> None:
        """A dry stretch of a thin line has bare paper in it, and a pen that never skips has none."""
        lines = [level(k) for k in range(-50, 51, 5)]
        pen = Pen(width_px=1.4, ink=1.0)
        middles = list(range(10, 111, 5))
        full, broken = (
            ink_lines(lines, replace(pen, skip=skip), sheet)[middles, 30:210] for skip in (0.0, 0.8)
        )
        assert full.min() > 0.9
        assert 0.005 < (broken < 0.3).mean() < 0.2

    def test_the_load_runs_out_and_is_dipped_between_strokes(self, sheet: Sheet) -> None:
        """Strokes pale until the pen has drawn its dip, and the next one is as dark as the first."""
        pen = Pen(width_px=3.0, dip_px=500.0, drain=0.5)
        lines = [level(k) for k in (-40, -20, 0, 20)]
        laid = ink_lines(lines, pen, sheet)
        dark = [float(laid[y, 40:200].mean()) for y in (20, 40, 60, 80)]
        assert dark[0] > dark[1] + 0.05 > dark[2] + 0.1
        assert dark[3] == pytest.approx(dark[0], abs=0.05)

    def test_with_no_load_a_stroke_does_not_depend_on_the_others(self, sheet: Sheet) -> None:
        """A pen that is always full lays each line as if alone."""
        pen = replace(Pen.pointed(2.0), dip_px=0.0)
        both = ink_lines([level(-30), level(20)], pen, sheet)
        assert np.array_equal(both[60:], ink_lines([level(20)], pen, sheet)[60:])

    def test_a_repeated_line_is_another_stroke(self, sheet: Sheet) -> None:
        """Drawn twice, a line strays differently the second time, and a second drawing repeats both."""
        pen = Pen(width_px=4.0, vary=0.4)
        once, twice = ink_lines([LEVEL], pen, sheet), ink_lines([LEVEL] * 2, pen, sheet)
        assert not np.array_equal(once, twice)
        assert np.array_equal(twice, ink_lines([LEVEL] * 2, pen, sheet))
        assert not np.array_equal(once, ink_lines([LEVEL], pen, sheet, seed=1))


class TestScale:
    """A sheet of another scale: the same strokes, larger or smaller."""

    @every_kind
    def test_a_sheet_twice_the_scale_is_the_same_drawing(self, sheet: Sheet, kind: Makes) -> None:
        """Brought down to size, a line at twice the scale has its widths in the same places."""
        large = Sheet(w=2 * W, h=2 * H, gran_px=4.0, seed=3, scale=2.0)
        pen = replace(kind(6.0), skip=0.0, vary=0.4)
        small = ink_lines([LEVEL], pen, sheet).sum(0)[24:216]
        twice = ink_lines([2 * LEVEL], pen, large).sum(0).reshape(W, 2).sum(1)[24:216] / 4
        assert twice.mean() == pytest.approx(small.mean(), rel=0.1)
        one, two = (np.convolve(run, np.ones(9) / 9, "valid") for run in (small, twice))
        assert np.corrcoef(one, two)[0, 1] > 0.8

    @every_kind
    @pytest.mark.parametrize("scale", [0.2, 0.5])
    def test_a_proof_lays_as_much(self, sheet: Sheet, kind: Makes, scale: float) -> None:
        """At a fifth and at half the size lines have the full-size ones' ink: within 5%, or a quarter when dry."""
        proof = Sheet(w=int(W * scale), h=int(H * scale), gran_px=4.0, seed=3, scale=scale)
        lines = [level(k) for k in (-40, -20, 0, 20, 40)]
        full = ink_lines(lines, kind(2.0), sheet).sum()
        small = ink_lines([line * scale for line in lines], kind(2.0), proof).sum()
        assert small / scale**2 == pytest.approx(full, rel=0.25 if kind(2.0).dry else 0.05)

    @pytest.mark.parametrize("scale", [0.5, 2.0])
    def test_a_brush_follows_it_too(self, sheet: Sheet, scale: float) -> None:
        """A brush's line covers the scale squared times the paper."""
        brush = brush_from_id("MAJ6-a", 6.0)[0]
        size = (int(W * scale), int(H * scale))
        other = Sheet(w=size[0], h=size[1], gran_px=4.0, seed=3, scale=scale)
        laid = [ink_lines([LEVEL * s.scale], brush, s).sum() for s in (sheet, other)]
        assert laid[1] == pytest.approx(scale**2 * laid[0], rel=0.15)


class TestEdges:
    """Lines that are nowhere, off the sheet or no lines."""

    def test_nothing_is_laid_for_nothing(self, sheet: Sheet) -> None:
        """No lines, a line with no points and one off the sheet lay nothing and raise nothing."""
        pen = Pen.pointed(2.0)
        for lines in ([], [np.zeros((0, 2))], [level(900)], [LEVEL - 900]):
            assert not ink_lines(lines, pen, sheet).any()

    def test_a_line_along_an_edge_covers_it(self, sheet: Sheet) -> None:
        """Half a line drawn down the middle of the outermost pixels is on the sheet, on all four sides."""
        right, foot = W - 1.0, H - 1.0
        box = [(0.0, 0.0), (right, 0.0), (right, foot), (0.0, foot), (0.0, 0.0)]
        laid = ink_lines([np.array(side) for side in pairwise(box)], Pen(width_px=3.0), sheet)
        for edge in (laid[0], laid[-1], laid[:, 0], laid[:, -1]):
            assert edge.min() > 0.85
        assert laid[3:-3, 3:-3].max() == 0

    def test_a_line_across_the_edge_is_cut_there(self, sheet: Sheet) -> None:
        """What is on the sheet is what a wider one would have in the same place."""
        line = np.array([[-40.0, -6.0], [80.0, 40.0]])
        wide = Sheet(w=W, h=H + 40, gran_px=4.0, seed=3)
        pen = Pen(width_px=5.0)
        assert np.array_equal(ink_lines([line], pen, sheet), ink_lines([line], pen, wide)[:H])

    @pytest.mark.parametrize(
        ("line", "says"),
        [([1.0, 2.0, 3.0], "shape"), ([[1.0, 2.0, 3.0]], "shape"), ([[1.0, math.nan]], "finite")],
        ids=["flat", "three", "nan"],
    )
    def test_a_line_that_is_none_is_refused(self, sheet: Sheet, line: list[Any], says: str) -> None:
        """The message says what is wrong with it."""
        with pytest.raises(ValueError, match=says):
            ink_lines([line], Pen.pointed(1.0), sheet)

    def test_a_profile_a_line_is_asked_for(self, sheet: Sheet) -> None:
        """Too few widths are refused with a pen as with a brush."""
        with pytest.raises(ValueError, match="2 lines"):
            ink_lines([LEVEL, LEVEL], Pen.pointed(1.0), sheet, widths=[None])
