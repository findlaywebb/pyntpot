"""The line that the engraved maps share: fuller on a run, finer in a turn, and lifted."""

from itertools import pairwise

import numpy as np
import pytest

from support.examples import load_script
from support.pictures import PICTURES_DIR


@pytest.fixture(scope="module")
def swelled():
    """The kit's way of cutting a line."""
    return load_script(PICTURES_DIR / "engraved_map_kit.py", "engraved_map_kit_read")["swelled"]


def _corner() -> np.ndarray:
    """A long level run that turns down the page sharply."""
    return np.array([(0.0, 0.0), (1500.0, 0.0), (1500.0, 1500.0)])


def test_a_line_is_finer_in_a_turn_than_on_its_runs(swelled):
    """The widths about a right angle are well under those on the straight either side of it."""
    cuts, widths = swelled([_corner()], seed=1)
    at, wide = np.concatenate(cuts), np.concatenate(widths)
    turn = np.hypot(*(at - (1500, 0)).T)
    assert np.median(wide[turn < 12]) < 0.6 * np.median(wide[turn > 200])


def test_the_cuts_cover_the_line_with_no_gap(swelled):
    """The line is lifted at least once, and each cut begins before the last one ends."""
    cuts, _ = swelled([_corner()], seed=1)
    assert len(cuts) > 1
    for last, following in pairwise(cuts):
        assert np.hypot(*(last - following[0]).T).min() < 6
    assert np.hypot(*(cuts[-1][-1] - (1500, 1500))) < 6


def test_every_cut_has_a_width_for_each_of_its_points(swelled):
    """Widths come one array a cut, and none is under nought."""
    cuts, widths = swelled([_corner()], seed=2)
    assert [len(cut) for cut in cuts] == [len(wide) for wide in widths]
    assert min(float(wide.min()) for wide in widths) > 0
