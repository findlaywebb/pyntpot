"""Tests for the lines of a plank and a grade wiped by hand."""

import math

import numpy as np
import pytest

from pyntpot.ink import Sheet, bokashi, wood_grain

W, H = 360, 240
#: Two planks: how each is asked for, its mean, and its value at three places on each of four rows.
PLANKS = [
    (
        {"seed": 3},
        0.267994,
        [
            0.68434,
            0.70411,
            0.09157,
            0.52381,
            0.33358,
            0.22649,
            0.0657,
            0.36951,
            0.18829,
            0.33207,
            0.32077,
            0.33634,
        ],
    ),
    (
        {"seed": 11, "knots": 2, "line_px": 11.0, "angle": 0.4},
        0.255186,
        [
            0.12934,
            0.18577,
            0.10979,
            0.64328,
            0.5874,
            0.58315,
            0.44594,
            0.71258,
            0.28504,
            0.21979,
            0.07521,
            0.21504,
        ],
    ),
]


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """A sheet of plain paper."""
    return Sheet(w=W, h=H, gran_px=4, seed=5)


class TestWoodGrain:
    """The lines of a plank."""

    @pytest.mark.parametrize("angle", [0.0, math.pi / 2], ids=["across", "down"])
    def test_the_lines_run_the_way_the_plank_lies(self, sheet, angle):
        """It changes over four times as fast across the lines as along them."""
        plank = wood_grain(sheet, angle=angle, knots=0)
        down, across = (np.abs(np.diff(plank, axis=axis)).mean() for axis in (0, 1))
        fast, slow = (down, across) if angle == 0 else (across, down)
        assert fast > 4 * slow
        assert plank.min() >= 0
        assert plank.max() <= 1
        assert np.ptp(plank) > 0.6
        assert plank.dtype == np.float32

    def test_lines_are_as_far_apart_as_asked_and_unevenly(self, sheet):
        """Down the page there is a dark edge to every line, about so many, no two gaps alike."""
        plank = wood_grain(sheet, line_px=12.0, knots=0)
        counts, spreads = [], []
        for column in range(0, W, 40):
            ends = np.flatnonzero(np.diff(plank[:, column]) < -0.1)
            ends = ends[np.diff(ends, prepend=-9) > 2]
            counts.append(len(ends))
            spreads.append(np.diff(ends).std() / np.diff(ends).mean())
        assert 0.6 * H / 12 < np.mean(counts) < 1.5 * H / 12
        assert np.mean(spreads) > 0.2

    def test_a_knot_bends_the_lines(self, sheet):
        """With knots the lines slope more, and the plank is otherwise another seed's no more."""
        straight, knotted = (wood_grain(sheet, knots=n, seed=3) for n in (0, 4))
        slopes = [np.abs(np.diff(p, axis=1)).mean() for p in (straight, knotted)]
        assert slopes[1] > slopes[0]
        assert not np.allclose(wood_grain(sheet, seed=1), wood_grain(sheet, seed=2))
        assert (wood_grain(sheet, seed=1) == wood_grain(sheet, seed=1)).all()

    @pytest.mark.parametrize("scale", [0.5, 0.25, 2.0], ids=["half", "quarter", "twice"])
    def test_a_sheet_of_another_scale_has_the_prints_own_plank(self, scale):
        """Every one of 12 seeds is the full-size plank brought to that size, and none another plank."""
        for seed in range(12):
            whole, other = (
                wood_grain(
                    Sheet(w=round(240 * k), h=round(200 * k), gran_px=4, seed=5, scale=k), seed=seed
                )
                for k in (1.0, scale)
            )
            large, small = (whole, other) if scale < 1 else (other, whole)
            rows, columns = small.shape
            n = large.shape[0] // rows
            brought = large.reshape(rows, n, columns, n).mean(axis=(1, 3))
            assert np.corrcoef(brought.ravel(), small.ravel())[0, 1] > 0.9, seed
            assert small.mean() == pytest.approx(brought.mean(), rel=0.03)

    @pytest.mark.parametrize(("how", "mean", "along"), PLANKS, ids=["plain", "turned"])
    def test_a_plank_at_full_size_is_pinned(self, sheet, how, mean, along):
        """Prints are cut to a plank picked by eye, so a seed goes on giving the plank it gave."""
        plank = wood_grain(sheet, **how)
        assert plank.mean() == pytest.approx(mean, abs=1e-4)
        assert plank[30::60, ::120].ravel() == pytest.approx(along, abs=1e-3)

    def test_what_is_refused(self, sheet):
        """A width of nothing, and fewer than no knots."""
        with pytest.raises(ValueError, match="line_px"):
            wood_grain(sheet, line_px=0)
        with pytest.raises(ValueError, match="knots"):
            wood_grain(sheet, knots=-1)


class TestBokashi:
    """A grade wiped by hand."""

    def test_it_falls_from_dark_to_pale(self, sheet):
        """Full before the one place and `low` past the other, it falls all the way between."""
        grade = bokashi(sheet, (0, 40), (0, 200), low=0.2)
        assert (grade[:40] == 1).all()
        assert grade[201:] == pytest.approx(0.2, abs=1e-6)
        rows = grade[40:200:20].mean(axis=1)
        assert (np.diff(rows) < 0).all()
        assert grade[120].mean() == pytest.approx(0.6, abs=0.08)

    def test_it_goes_any_way(self, sheet):
        """From the right to the left, it is the columns that fade."""
        grade = bokashi(sheet, (300, 0), (60, 0))
        assert grade[:, 300:].min() == 1
        assert grade[:, :60].max() == 0
        assert (np.diff(grade[:, 60:300:40].mean(axis=0)) > 0).all()

    def test_its_streaks_lie_along_the_wipe(self, sheet):
        """With the fall itself taken out, neighbours along the wipe are more alike than those down it."""
        grade = bokashi(sheet, (0, 0), (0, H))[80:160]
        left = grade - grade.mean(axis=1, keepdims=True)
        along = (left[:, 6:] * left[:, :-6]).mean() / left.var()
        down = (left[6:] * left[:-6]).mean() / left.var()
        assert left.std() > 0.01
        assert along > down + 0.05

    def test_another_seed_is_another_wipe(self, sheet):
        """One seed gives one grade, and two give two."""
        one, again, two = (bokashi(sheet, (0, 0), (0, H), seed=s) for s in (1, 1, 2))
        assert (one == again).all()
        assert not np.allclose(one, two)

    def test_what_is_refused(self, sheet):
        """A grade from a place to itself, and more left than there was."""
        with pytest.raises(ValueError, match="from one place to another"):
            bokashi(sheet, (5, 5), (5, 5))
        with pytest.raises(ValueError, match="low is 0 to 1"):
            bokashi(sheet, (0, 0), (0, 9), low=1.5)
        with pytest.raises(ValueError, match="low has a value under 0"):
            bokashi(sheet, (0, 0), (0, 9), low=-0.1)
