"""Tests for `nearest_seed` on plates larger than the bands it is worked through in, and for what it costs."""

import tracemalloc

import numpy as np
import pytest

from pyntpot.ink import edge_distance, filled
from pyntpot.ink.nearest_seed import nearest_seed


@pytest.mark.parametrize(("h", "w"), [(1100, 60), (60, 1100)], ids=["tall", "wide"])
def test_a_plate_of_several_bands_is_exact(h: int, w: int):
    """On a plate over 1,000 pixels long every pixel is as near its seed as any seed is."""
    rng = np.random.default_rng(3)
    seeds = np.zeros((h, w), bool)
    seeds[rng.integers(0, h, 25), rng.integers(0, w, 25)] = True
    y, x = np.mgrid[0:h, 0:w]
    row, column = nearest_seed(seeds)
    assert seeds[row, column].all()
    nearest = np.min([(y - r) ** 2 + (x - c) ** 2 for r, c in np.argwhere(seeds)], axis=0)
    assert np.array_equal((y - row) ** 2 + (x - column) ** 2, nearest)


def test_an_edges_distance_takes_little_room():
    """At 1,200 pixels square it holds under 45 bytes a pixel at its most, where float64 plates took 71."""
    n = 1200
    turn = np.linspace(0, 2 * np.pi, 90)
    mask = filled([n / 2 + n / 3 * np.c_[np.cos(turn), np.sin(turn)]], w=n, h=n)
    tracemalloc.start()
    try:
        edge_distance(mask)
        most = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert most / n**2 < 45
