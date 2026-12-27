"""Lines, the space between two, and the shapes and paths of a map."""

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Areas, Between, Line, Linear, Panel, Paths

PANEL = Panel((0, 0, 100, 200), across=Linear(0, 10), up=Linear(0, 20))


def test_a_line_goes_through_its_values() -> None:
    """Its points are the values' own pixels."""
    assert Line(PANEL, [0, 5, 10], [0, 10, 5]).runs()[0].tolist() == [
        [0, 200],
        [50, 100],
        [100, 150],
    ]


def test_a_missing_value_breaks_the_line() -> None:
    """None is a gap and not a nought, and a value alone between two gaps is no line."""
    runs = Line(PANEL, [0, 1, 2, 3, 4, 5, 6], [1, 2, None, 3, float("nan"), 4, 5]).runs()
    assert [run[:, 0].tolist() for run in runs] == [[0, 10], [50, 60]]


def test_a_line_has_no_level_where_it_is_not() -> None:
    """Between its values it is straight, and past its end or in a gap it is nowhere."""
    level = Line(PANEL, [0, 2, 4, 6, 8], [0, 10, None, 10, 20]).level_at(np.array([10, 30, 70, 90]))
    assert level[[0, 2]].tolist() == [150, 50]
    assert np.isnan(level[[1, 3]]).all()


def test_a_line_that_turns_back_is_refused() -> None:
    """A line runs one way across, and the message says what takes others."""
    with pytest.raises(ValueError, match="Paths takes lines that turn back"):
        Line(PANEL, [0, 2, 1], [0, 1, 2])


def test_a_value_off_the_panel_is_named() -> None:
    """The message has the row, the value and the panel's ends."""
    with pytest.raises(
        ValueError, match=r"row 1 of up is 30\.0, and the panel runs from 0\.0 to 20\.0"
    ):
        Line(PANEL, [0, 1], [0, 30])


class TestBetween:
    """The space between two lines."""

    def test_the_colour_changes_where_they_cross(self) -> None:
        """Two lines that cross at the middle leave a triangle each, which meet at the crossing."""
        over, under = Between(Line(PANEL, [0, 10], [20, 0]), Line(PANEL, [0, 10], [0, 20])).spaces()
        assert (len(over), len(under)) == (1, 1)
        assert (over[0][:, 0].min(), over[0][:, 0].max()) == (0, 50)
        assert (under[0][:, 0].min(), under[0][:, 0].max()) == (50, 100)

    def test_a_value_is_a_level_line(self) -> None:
        """The space down to 5 stops there."""
        over, under = Between(Line(PANEL, [0, 10], [10, 10]), 5).spaces()
        assert not under
        assert (over[0][:, 1].min(), over[0][:, 1].max()) == (100, 150)

    def test_there_is_no_space_past_a_line_s_end(self) -> None:
        """Where one of the two has stopped there is nothing between them."""
        over, _ = Between(Line(PANEL, [0, 4], [10, 10]), Line(PANEL, [2, 10], [5, 5])).spaces()
        assert (over[0][:, 0].min(), over[0][:, 0].max()) == (20, 40)

    def test_the_sheet_decides_which_is_on_top(self) -> None:
        """Two panels that share a box may measure different things: the higher on the page is on top."""
        pounds = Panel(PANEL.box, across=PANEL.across, up=Linear(0, 2000))
        over, under = Between(
            Line(PANEL, [0, 10], [15, 15]), Line(pounds, [0, 10], [500, 500])
        ).spaces()
        assert len(over) == 1
        assert not under

    def test_each_side_has_its_colour(self) -> None:
        """Bare paper is asked for with an empty colour."""
        part = Between(Line(PANEL, [0, 10], [20, 0]), 10, "#112233", "")
        assert [each.colour for each in part.drawn(COPPER_ENGRAVING).colours] == ["#112233"]


def test_a_path_is_cut_at_the_panel_s_edge() -> None:
    """A coast that leaves the panel and comes back is two lines, each to the edge."""
    coast = [(5, 10), (15, 10), (15, 5), (5, 5)]
    lines = Paths(PANEL, [coast]).drawn(COPPER_ENGRAVING).lines[0].lines
    assert [line.tolist() for line in lines] == [[[50, 100], [100, 100]], [[100, 150], [50, 150]]]


def test_a_shape_is_cut_and_the_cut_is_not_drawn() -> None:
    """A lake half off the panel is filled to its edge, and has no shore along it."""
    lake = [(8, 5), (12, 5), (12, 10), (8, 10)]
    drawn = Areas(PANEL, [lake], "#4f86a0").drawn(COPPER_ENGRAVING)
    assert drawn.colours[0].shapes[0][:, 0].max() == 100
    shore = np.concatenate(drawn.lines[0].lines)
    assert not any(np.ptp(line[:, 1]) and line[:, 0].min() == 100 for line in drawn.lines[0].lines)
    assert shore[:, 0].max() == 100
