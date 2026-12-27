"""Properties of `nearest_seed`: the place it gives holds a seed, and none is nearer."""

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from pyntpot.ink.nearest_seed import nearest_seed

from support.properties import UNTIMED


@st.composite
def seeds(draw: st.DrawFn) -> np.ndarray:
    """Some marked pixels, at least one."""
    shape = draw(st.tuples(st.integers(1, 14), st.integers(1, 14)))
    marked = draw(hnp.arrays(np.bool_, shape))
    marked[draw(st.integers(0, shape[0] - 1)), draw(st.integers(0, shape[1] - 1))] = True
    return marked


@UNTIMED
@given(marked=seeds())
def test_no_seed_is_nearer_than_the_one_given(marked: np.ndarray):
    """Against every seed in turn, the distance to the place given is the least."""
    rows, columns = nearest_seed(marked)
    assert marked[rows, columns].all()
    y, x = np.mgrid[: marked.shape[0], : marked.shape[1]]
    every = [(y - row) ** 2 + (x - column) ** 2 for row, column in np.argwhere(marked)]
    least = np.min(every, axis=0)
    assert np.array_equal((y - rows) ** 2 + (x - columns) ** 2, least)


def test_a_plate_with_no_seed_is_refused():
    """Nothing is near when nothing is there."""
    with pytest.raises(ValueError, match="no seed"):
        nearest_seed(np.zeros((4, 4), bool))
