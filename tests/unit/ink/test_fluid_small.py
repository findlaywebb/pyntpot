"""Tests for `fluid_modulate` on a plate too small for its usual grid."""

import numpy as np
import pytest

from pyntpot.ink import Sheet, WashStyle, fluid_modulate


def _passed(h: int, w: int, grid: int = 4) -> np.ndarray:
    """A flat wash after the fluid pass."""
    dens = np.full((h, w), 0.5, np.float32)
    sheet = Sheet(w=w, h=h, gran_px=3, seed=3)
    colour = np.array([0.2, 0.2, 0.5], np.float32)
    fluid_modulate([(dens, colour)], np.ones((h, w), np.float32), sheet, WashStyle(fluid_grid=grid))
    return dens


@pytest.mark.parametrize(
    ("h", "w"), [(2, 5), (7, 7), (24, 24), (31, 31), (24, 300), (300, 24)], ids=str
)
def test_a_small_plate_is_modulated(h, w):
    """A plate with fewer than eight cells a side takes finer ones, and the pass still tells."""
    dens = _passed(h, w)
    assert np.isfinite(dens).all()
    assert dens.std() > 0.004


def test_a_single_pixel_is_left_alone():
    """One pixel has nothing to flow to and keeps its density."""
    assert _passed(1, 1) == pytest.approx(0.5)


@pytest.mark.parametrize(
    ("size", "grid", "level"),
    [((32, 32), 4, 0.008595049), ((33, 47), 4, 0.009463709), ((48, 60), 6, 0.007890441)],
    ids=["32", "33-by-47", "a-grid-of-6"],
)
def test_a_plate_of_eight_cells_is_as_it_was(size, grid, level):
    """A plate that had its eight cells keeps the grid it was given."""
    assert _passed(*size, grid).std() == pytest.approx(level, rel=1e-6)
