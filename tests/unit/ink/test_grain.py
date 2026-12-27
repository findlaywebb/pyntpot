"""Grain with no lattice in it, and the tooth of a sheet."""

import numpy as np
import pytest

from pyntpot.ink.grain import grain, rank, tooth
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import value_noise
from pyntpot.ink.sheet import Sheet


def alike(field: np.ndarray, down: int, across: int) -> float:
    """How alike a field is to itself moved by some pixels: its autocorrelation."""
    moved = np.roll(field, (down, across), (0, 1))
    return float(((field - field.mean()) * (moved - field.mean())).mean() / field.var())


class TestGrain:
    """Noise of one size, with no direction."""

    def test_it_looks_the_same_whichever_way_it_is_turned(self) -> None:
        """At one distance grain is as alike along a row as along a diagonal, where lattice noise is not."""
        fine = grain((400, 400), 5.0, keyed_rng(1))
        blocks = value_noise(400, 400, 5.0, keyed_rng(1))
        # Four pixels along a row and three and three on a diagonal, 4.24, straddle the same distance.
        turned = [abs(alike(f, 0, 5) - alike(f, 3, 4)) for f in (fine, blocks)]
        assert turned[0] < 0.02 < turned[1]

    def test_its_mean_is_nothing_and_its_spread_one(self) -> None:
        """Whatever its size, a tone can be held against it."""
        for size in (0.8, 2.0, 6.0):
            field = grain((300, 300), size, keyed_rng(2))
            assert abs(field.mean()) < 0.02
            assert field.std() == pytest.approx(1, abs=0.01)
            assert field.dtype == np.float32

    def test_a_larger_grain_is_larger(self) -> None:
        """Two pixels away a grain of 4 pixels is still itself, and one of a pixel is not."""
        fine, coarse = (grain((300, 300), size, keyed_rng(3)) for size in (1.0, 4.0))
        assert abs(alike(fine, 0, 2)) < 0.1
        assert alike(coarse, 0, 2) > 0.4

    def test_a_rank_is_the_share_that_lies_lower(self) -> None:
        """A tone of a third held against the rank covers a third of the paper."""
        share = rank(grain((300, 300), 1.5, keyed_rng(4)))
        for tone in (0.1, 1 / 3, 0.5, 0.9):
            assert (share < tone).mean() == pytest.approx(tone, abs=0.02)


class TestTooth:
    """What a pen or a crayon catches on."""

    def test_it_is_the_sheets_own(self) -> None:
        """It repeats for a sheet of the same seed, and is another for another seed."""
        same = [tooth(Sheet(w=80, h=60, gran_px=4.0, seed=seed)) for seed in (3, 3, 4)]
        assert np.array_equal(same[0], same[1])
        assert not np.allclose(same[0], same[2])

    def test_it_follows_the_paper_and_its_scale(self) -> None:
        """It is high where the sheet is, and on a sheet of twice the scale its grain is larger."""
        one, two = (Sheet(w=300, h=300, gran_px=4.0, seed=3, scale=scale) for scale in (1.0, 2.0))
        fine = one.paper - np.roll(one.paper, 9, 1)
        assert np.corrcoef(tooth(one).ravel(), fine.ravel())[0, 1] > 0.1
        assert alike(tooth(two), 0, 2) > alike(tooth(one), 0, 2) + 0.2
