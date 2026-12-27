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

    def test_it_has_no_lattice_in_it(self) -> None:
        """Its spread is the same at every pixel of a cell, where lattice noise peaks at the nodes."""
        spreads = []
        for field in (
            grain((400, 400), 4.0, keyed_rng(1)),
            value_noise(400, 400, 4.0, keyed_rng(1)),
        ):
            places = [field[i::4, j::4].std() for i in range(4) for j in range(4)]
            spreads.append(max(places) / min(places))
        assert spreads[0] < 1.05
        assert spreads[1] > 1.5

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

    def test_a_proofs_tooth_is_the_sheets_brought_down(self) -> None:
        """At half the size each pixel is about the mean of the four it covers."""
        full, half = (
            tooth(Sheet(w=n, h=n, gran_px=4.0, seed=3, scale=n / 300)) for n in (300, 150)
        )
        brought_down = full.reshape(150, 2, 150, 2).mean((1, 3))
        assert np.corrcoef(brought_down.ravel(), half.ravel())[0, 1] > 0.98
        assert half.std() == pytest.approx(brought_down.std(), rel=0.05)

    def test_it_is_worked_out_once_for_a_paper_and_again_for_another(self) -> None:
        """It is kept on the sheet, not to be written to, until the paper or the seed is changed."""
        sheet = Sheet(w=80, h=60, gran_px=4.0, seed=3)
        first = tooth(sheet)
        assert tooth(sheet) is first
        assert not first.flags.writeable
        sheet.paper = 1 - sheet.paper
        turned = tooth(sheet)
        assert not np.allclose(turned, first)
        sheet.seed = 4
        assert not np.allclose(tooth(sheet), turned)

    def test_a_window_of_a_sheet_has_a_tooth_of_its_own_size(self) -> None:
        """And making it leaves the sheet's as it was."""
        sheet = Sheet(w=80, h=60, gran_px=4.0, seed=3)
        whole = tooth(sheet)
        assert tooth(sheet._window(slice(10, 40), slice(20, 70))).shape == (30, 50)
        assert tooth(sheet) is whole
