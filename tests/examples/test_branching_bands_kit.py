"""The bands that share a trunk are as wide as their numbers, before they part and after."""

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from support.examples import load_script
from support.pictures import PICTURES_DIR

#: Where the bands of the tests go by, in pixels.
PLACES = {
    "start": np.array([20.0, 150.0]),
    "fork": np.array([150.0, 150.0]),
    "north": np.array([280.0, 60.0]),
    "south": np.array([280.0, 240.0]),
}
SIZE = (300, 300)


@pytest.fixture(scope="module")
def kit() -> Any:
    """The helper, loaded once."""
    return SimpleNamespace(**load_script(PICTURES_DIR / "branching_bands_kit.py", "bands_kit_read"))


def _tree(kit: Any, north: float, south: float) -> Any:
    """Return two bands that fork, each one pixel wide for one of its amount."""
    bands = [
        kit.Band(("start", "fork", "south"), south),
        kit.Band(("start", "fork", "north"), north),
    ]
    return kit.BandTree(bands, PLACES, 1.0)


def _across(kit: Any, tree: Any, column: int) -> int:
    """Return how many pixels of a column the bands cover."""
    shape = np.concatenate(tree.shape())
    ys = shape[np.abs(shape[:, 0] - column) < 1.0, 1]
    return round(float(np.ptp(ys)))


def test_a_trunk_is_as_wide_as_all_that_go_by_it(kit) -> None:
    """Bands of 30 and 12 are one of 42 before they part, and its stretch says so."""
    tree = _tree(kit, 30, 12)
    assert {each.way[-1]: each.amount for each in tree.stretches} == {
        "fork": 42,
        "north": 30,
        "south": 12,
    }
    assert _across(kit, tree, 60) == pytest.approx(42, abs=1)


def test_bands_do_not_cross_where_they_part(kit) -> None:
    """The band that goes up the page leaves from the trunk's upper side, in whichever order they are given."""
    tree = _tree(kit, 30, 12)
    first = {each.way[-1]: each.middle[0, 1] for each in tree.stretches}
    assert first["north"] == pytest.approx(150 - 6, abs=0.2)
    assert first["south"] == pytest.approx(150 + 15, abs=0.2)


def test_a_band_ends_where_it_is_going(kit) -> None:
    """The middle of each band comes to its own place."""
    ends = {each.way[-1]: each.middle[-1] for each in _tree(kit, 30, 12).stretches}
    assert ends["north"] == pytest.approx(PLACES["north"])
    assert ends["south"] == pytest.approx(PLACES["south"])


def test_an_outline_is_parted_where_another_shape_lies_over_it(kit) -> None:
    """A line that runs under a box is in the open on both sides of it and hidden between."""
    line = np.array([(10.0, 50.0), (290.0, 50.0)])
    box = np.array([(100.0, 20.0), (200.0, 20.0), (200.0, 80.0), (100.0, 80.0)])
    seen, hidden = kit.parted(line, [box], SIZE)
    assert [round(float(np.ptp(each[:, 0]))) for each in seen] == pytest.approx([90, 90], abs=3)
    assert [round(float(np.ptp(each[:, 0]))) for each in hidden] == pytest.approx([100], abs=3)
