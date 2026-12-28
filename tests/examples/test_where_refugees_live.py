"""On the map of refugees every band can be seen for as wide as its people are many."""

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from pyntpot.ink import filled

from support.examples import load_script
from support.pictures import PICTURES_DIR

#: How far each side of a band's middle is looked at, in pixels, and how much its width may be out by.
REACH, STRAY = 90, 1.6


@pytest.fixture(scope="module")
def refugees() -> Any:
    """The picture's script, loaded once."""
    return SimpleNamespace(**load_script(PICTURES_DIR / "where_refugees_live.py", "refugees_read"))


def _seen(cover: np.ndarray, stretch: Any, place: int) -> float:
    """Return how wide the colour is across a band at one of its places, with whatever it runs into."""
    along = stretch.middle[place + 1] - stretch.middle[place - 1]
    across = np.array([-along[1], along[0]]) / np.hypot(*along)
    columns, rows = (stretch.middle[place] + np.arange(-REACH, REACH, 0.25)[:, None] * across).T
    on = cover[rows.astype(int), columns.astype(int)] > 0.5
    bare = np.flatnonzero(~on)
    middle = len(on) // 2
    return float(bare[bare > middle].min() - bare[bare < middle].max() - 1) * 0.25


def test_every_band_ends_clear_of_the_others_from_its_country(refugees) -> None:
    """Near its end each of the 50 bands has bare map on both sides, and is as wide as its number."""
    out = {}
    for start, tree in refugees.band_trees(refugees.people()[0]).items():
        cover = filled(tree.shape(), w=refugees.W, h=refugees.H)
        whole = {band.way for band in tree.bands}
        for stretch in tree.stretches:
            if stretch.way in whole:
                out[start, stretch.way[-1]] = _seen(cover, stretch, -4) - stretch.width
    assert len(out) == 50
    assert {pair: off for pair, off in out.items() if abs(off) > STRAY} == {}
