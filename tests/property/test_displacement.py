"""Properties of the displacement field: a pure function of place, of one size, that cannot fold."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.ink.displacement import PEAK, displacement

SEEDS = st.integers(0, 2**62)


@settings(max_examples=30, deadline=None)
@given(seed=SEEDS, cell=st.floats(2.0, 400.0), scatter=st.integers(0, 2**31))
def test_a_place_is_pushed_the_same_whoever_else_is_asked(
    seed: int, cell: float, scatter: int
) -> None:
    """A point's displacement is bit for bit the same alone, in a crowd and in another order."""
    points = np.random.default_rng(scatter).uniform(-3000.0, 3000.0, (60, 2))
    every = displacement(points, cell, seed)
    assert np.array_equal(displacement(points[17:18], cell, seed)[0], every[17])
    assert np.array_equal(displacement(points[::-1], cell, seed)[::-1], every)
    assert np.abs(every).max() <= PEAK


@settings(max_examples=12, deadline=None)
@given(seed=SEEDS)
def test_its_size_is_one(seed: int) -> None:
    """Over a wide sheet each axis has a root mean square within a tenth of 1, about 0."""
    points = np.random.default_rng(1).uniform(-5000.0, 5000.0, (20_000, 2))
    every = displacement(points, 50.0, seed)
    assert np.abs(np.sqrt((every**2).mean(axis=0)) - 1).max() < 0.1
    assert np.abs(every.mean(axis=0)).max() < 0.1
    assert abs(np.corrcoef(every.T)[0, 1]) < 0.1


@settings(max_examples=20, deadline=None)
@given(seed=SEEDS, cell=st.floats(20.0, 200.0))
def test_a_fifteenth_of_a_cell_folds_nothing(seed: int, cell: float) -> None:
    """Moved by that much, every small square of a grid keeps an area of at least a third."""
    side = np.arange(0.0, 6 * cell, cell / 12)
    grid = np.stack(np.meshgrid(side, side), axis=-1)
    moved = grid + cell / 15 * displacement(grid.reshape(-1, 2), cell, seed).reshape(grid.shape)
    across, down = moved[:-1, 1:] - moved[:-1, :-1], moved[1:, :-1] - moved[:-1, :-1]
    area = across[..., 0] * down[..., 1] - across[..., 1] * down[..., 0]
    assert area.min() / (cell / 12) ** 2 > 1 / 3
