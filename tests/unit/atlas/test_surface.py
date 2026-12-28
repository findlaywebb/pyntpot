"""A number for every place: what is read between the cells, round the Earth, at a pole and past an edge."""

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyntpot.atlas import Surface

from support.table_columns import TableColumn

WHOLE = (-180.0, -90.0, 180.0, 90.0)


def test_it_goes_evenly_from_one_cell_to_the_next() -> None:
    """Halfway between the middles of four cells is their mean, and a middle has its own number."""
    surface = Surface.over((0, 50, 2, 52), [[1, 2], [3, 6]])
    assert surface.at([(1, 51), (0.5, 51.5), (1.5, 50.5)]).tolist() == [3, 1, 6]


@given(st.floats(-180, 180), st.floats(-90, 90))
def test_a_plane_is_read_back(lng: float, lat: float) -> None:
    """A surface that is its own latitude has that everywhere between its first row and its last, whichever way its rows go."""
    lats = np.linspace(-90, 90, 19)
    for rows in (lats, lats[::-1]):
        values = np.repeat(rows[:, None], 12, axis=1)
        surface = Surface(values, np.arange(-180, 180, 30), rows)
        assert surface.at([(lng, lat)])[0] == pytest.approx(lat, abs=1e-4)


def test_it_goes_round_the_earth() -> None:
    """Between its last column and its first it is read across 180 degrees, by either name of a longitude."""
    surface = Surface.over(WHOLE, np.tile([10.0, 0, 0, 20], (2, 1)))
    assert surface.at([(180, 0), (-180, 0), (540, 0)]).tolist() == [15, 15, 15]


def test_a_pole_has_the_numbers_beside_it() -> None:
    """Past the middle of the last row there is no hole at the pole."""
    surface = Surface.over(WHOLE, [[7.0] * 4, [1.0] * 4])
    assert surface.at([(0, 90), (0, -90)]).tolist() == [7, 1]


def test_past_its_edge_it_has_no_number() -> None:
    """Off a surface of a part of the Earth, and beside a gap in it, the answer is NaN and not 0."""
    surface = Surface.over((0, 50, 3, 52), [[1, 2, np.nan], [3, 6, 1]])
    assert np.isnan(surface.at([(-20, 51), (1, 60), (2.2, 51), (np.nan, 51)])).all()


@pytest.mark.parametrize("kept", [np.asanyarray, TableColumn], ids=["an array", "a data file's"])
def test_a_masked_cell_has_no_number(kept) -> None:
    """A cell that a mask covers is a gap, and what the file has under it, here -9999, is never read."""
    values = np.ma.array([[1, 2, -9999], [3, 6, 1]], mask=[[0, 0, 1], [0, 0, 0]])
    surface = Surface.over((0, 50, 3, 52), kept(values))
    assert np.isnan(surface.at([(2.2, 51), (2.5, 51.5)])).all()
    assert surface.at([(1, 51)]) == [3]


@pytest.mark.parametrize(
    ("values", "lngs", "lats", "message"),
    [
        (np.zeros((2, 3)), [0, 1], [0, 1], "there are 2 latitudes and 2 longitudes"),
        (np.zeros((2, 2)), [1, 0], [0, 1], "longitudes rise"),
        (np.zeros((2, 2)), [0, 360], [0, 1], "once round at the most"),
        (np.zeros((3, 2)), [0, 1], [0, 1, 0], "latitudes go one way"),
        (np.zeros((2, 2)), [0, 1], [0, 91], "from pole to pole"),
        (np.zeros(4), [0, 1], [0, 1], "a latitude for each row"),
    ],
    ids=["columns", "east-to-west", "round-again", "to-and-fro", "past-the-pole", "flat"],
)
def test_an_array_whose_places_cannot_be_told_is_refused(values, lngs, lats, message) -> None:
    """The message says what a row or a column needs."""
    with pytest.raises(ValueError, match=message):
        Surface(values, lngs, lats)
