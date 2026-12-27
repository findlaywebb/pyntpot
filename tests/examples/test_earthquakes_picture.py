"""The earthquakes' sheet has a dab for every earthquake in the table, of the size and colour its key gives.

The literals were counted from the Survey's own answers, not worked out by the picture.
"""

from types import SimpleNamespace

import numpy as np
import pytest

from pyntpot.ink import Sheet

from support.examples import load_script
from support.pictures import PICTURES_DIR


@pytest.fixture(scope="module")
def picture() -> SimpleNamespace:
    """The picture's script, which is not painted here."""
    return SimpleNamespace(**load_script(PICTURES_DIR / "earthquakes.py", "earthquakes_read"))


def test_every_earthquake_is_on_the_map_in_its_band_of_depth(picture: SimpleNamespace) -> None:
    """The three colours have 18,826, 3,306 and 1,425 earthquakes, and the story's number is their sum."""
    quakes = picture.read(picture.the_map())
    assert np.bincount(quakes.band).tolist() == [18_826, 3_306, 1_425]
    assert "23,557" in picture.STORY


def test_no_nuclear_test_is_shown_as_an_earthquake(picture: SimpleNamespace) -> None:
    """Hermosa and Darwin, which the catalogue calls earthquakes, are not in the table."""
    with np.load(picture.TABLE, allow_pickle=False) as held:
        at, year = held["at"], held["year"]
    for lng, lat, when in ((-116.03, 37.10, 1985), (-116.50, 37.26, 1986)):
        assert not ((np.abs(at - (lng, lat)).max(axis=1) < 0.05) & (year == when)).any()


def test_a_dab_is_twice_as_wide_for_a_whole_magnitude(picture: SimpleNamespace) -> None:
    """The key's rule holds over the range of the table."""
    assert picture.half_width(9.0) == pytest.approx(4 * picture.half_width(7.0))


def test_no_small_dab_is_lost(picture: SimpleNamespace) -> None:
    """Forty of the smallest, dabbed on a sheet of their own, all leave paint where they stand."""
    at = np.stack([np.arange(40) * 20.0 + 10, np.full(40, 20.0)], 1)
    smallest = picture.Quakes(at, np.full(40, float(picture.half_width(5.5))), np.zeros(40, int))
    layers = picture.dabbed(smallest, Sheet(w=800, h=40, gran_px=4.0, seed=1, damp=0.0), 1)
    laid = np.max([layer[0] for layer in layers], axis=0)
    assert min(laid[18:23, int(x) - 2 : int(x) + 3].max() for x in at[:, 0]) > 0.5
