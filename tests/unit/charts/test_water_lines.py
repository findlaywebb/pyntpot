"""The lines that shade water: how far they are from the shore, what is a shore, and what they stop at."""

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Linear, Panel, Shapes
from pyntpot.charts.water_lines import distance_out
from pyntpot.ink import Pen

#: Ten pixels to one of its own.
PANEL = Panel((0, 0, 1000, 600), across=Linear(0, 100), up=Linear(0, 60))


def _square(left: float, foot: float, side: float) -> list[tuple[float, float]]:
    """A square's corners, in the panel's own measures."""
    return [
        (left, foot),
        (left + side, foot),
        (left + side, foot + side),
        (left, foot + side),
    ]


def _lined(shapes, count, holes=()) -> list[list[np.ndarray]]:
    """The water-lines of some shapes, the nearest to the shore first."""
    _, *lines = Shapes(PANEL, shapes, holes=holes, lined=count).drawn(COPPER_ENGRAVING).lines
    return [list(each.lines) for each in lines]


def test_the_lines_open_out_from_the_shore() -> None:
    """The first is 7 pixels in and the eighth 96, each further from the last than that was from its own."""
    out = [distance_out(n) for n in range(1, 9)]
    assert (out[0], out[-1]) == pytest.approx((7, 96), abs=0.2)
    assert np.diff(out, n=2).min() > 1


def test_a_line_is_as_far_from_the_shore_all_along() -> None:
    """In a square lake each is a square too, so far inside, but for its corners."""
    lines = _lined([_square(20, 10, 40)], 3)
    assert [len(some) for some in lines] == [1, 1, 1]
    for n, (line,) in enumerate(lines, start=1):
        x, y = line.T
        middle = (np.abs(x - 400) < 120) | (np.abs(y - 300) < 120)
        off = 200 - np.maximum(np.abs(x - 400), np.abs(y - 300))
        assert off[middle] == pytest.approx(distance_out(n), abs=1)


def test_an_island_has_lines_of_its_own() -> None:
    """They go round it outside its shore, on the water."""
    ((one, other),) = _lined([_square(20, 10, 40)], 1, holes=[_square(35, 25, 10)])
    island = min(one, other, key=lambda line: np.ptp(line[:, 0]))
    assert np.ptp(island[:, 0]) == pytest.approx(100 + 2 * distance_out(1), abs=2)


def test_the_panel_s_edge_is_no_shore() -> None:
    """A lake that goes off the panel has lines that run out at its edge, and none along it."""
    ((line,),) = _lined([_square(80, 10, 40)], 1)
    assert line[[0, -1], 0] == pytest.approx([1000, 1000])
    assert (line[:, 0] > 995).sum() < 12


def test_a_sea_past_the_panel_has_lines_only_round_the_land() -> None:
    """The one ring is about the island, though the sea's outline is not far off the page."""
    sea = [(-3, -3), (103, -3), (103, 63), (-3, 63)]
    ((ring,),) = _lined([sea], 1, holes=[_square(35, 25, 10)])
    assert np.ptp(ring[:, 0]) == pytest.approx(100 + 2 * distance_out(1), abs=2)


@pytest.mark.parametrize(
    "shape",
    [_square(200, 10, 40), [(-900, -900), (900, -900), (900, 900), (-900, 900)]],
    ids=["off-the-panel", "all-water"],
)
def test_water_with_no_shore_in_sight_is_not_lined(shape) -> None:
    """There is nothing for a line to follow."""
    assert _lined([shape], 2) == []


def test_a_narrow_lake_has_the_lines_there_is_room_for() -> None:
    """One 40 pixels across has a first and a second, 15 pixels in, and no third at 25."""
    lines = _lined([[(20, 10), (24, 10), (24, 50), (20, 50)]], 8)
    assert len(lines) == 2


@pytest.mark.parametrize(
    ("side", "lines"),
    [(18, 0), (28, 1), (40, 1), (60, 2)],
    ids=["pond", "tarn", "larger", "lake"],
)
def test_a_line_too_short_to_draw_is_left_out(side, lines) -> None:
    """A ring is kept from about 26 pixels long, or 35 where it is the second."""
    assert len(_lined([_square(20, 10, side / 10)], 2)) == lines


def test_the_shore_is_whole_and_the_lines_stop_and_grow_pale() -> None:
    """Only the shore runs on under a word, and each line has less ink than the last."""
    shore, *lines = Shapes(PANEL, [_square(20, 10, 40)], lined=8).drawn(COPPER_ENGRAVING).lines
    assert not shore.gives_way
    assert all(each.gives_way for each in lines)
    inks = [each.pen.ink for each in lines if isinstance(each.pen, Pen)]
    assert len(inks) == 8
    assert (np.diff(inks) < 0).all()


def test_a_shape_that_is_not_lined_gives_way_as_it_did() -> None:
    """It has its outline alone, which stops at words."""
    (shore,) = Shapes(PANEL, [_square(20, 10, 40)]).drawn(COPPER_ENGRAVING).lines
    assert shore.gives_way


def test_a_number_of_lines_under_nought_is_refused() -> None:
    """The message says what was given."""
    with pytest.raises(ValueError, match="lined is -1"):
        Shapes(PANEL, [_square(20, 10, 40)], lined=-1)
