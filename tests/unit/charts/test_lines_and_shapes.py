"""What a map has under its figures: paths and their names, shapes, and a bar for how far is far."""

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Linear, Lines, Panel, ScaleBar, Shapes
from pyntpot.letters import Setting, measure_setting

PANEL = Panel((0, 0, 100, 200), across=Linear(0, 10), up=Linear(0, 20))


def test_a_path_is_cut_at_the_panel_s_edge() -> None:
    """A coast that leaves the panel and comes back is two lines, each to the edge."""
    coast = [(5, 10), (15, 10), (15, 5), (5, 5)]
    lines = Lines(PANEL, [coast]).drawn(COPPER_ENGRAVING).lines[0].lines
    assert [line.tolist() for line in lines] == [[[50, 100], [100, 100]], [[100, 150], [50, 150]]]


def test_a_shape_is_cut_and_the_cut_is_not_drawn() -> None:
    """A lake half off the panel is filled to its edge, and has no shore along it."""
    lake = [(8, 5), (12, 5), (12, 10), (8, 10)]
    drawn = Shapes(PANEL, [lake], "#4f86a0").drawn(COPPER_ENGRAVING)
    assert drawn.colours[0].shapes[0][:, 0].max() == 100
    shore = np.concatenate(drawn.lines[0].lines)
    assert not any(np.ptp(line[:, 1]) and line[:, 0].min() == 100 for line in drawn.lines[0].lines)
    assert shore[:, 0].max() == 100


def test_a_path_gives_way_and_says_so() -> None:
    """A river stops at a word and at a pile, unless it is told not to."""
    river = [(0, 0), (10, 20)]
    asked = [Lines(PANEL, [river], gives_way=way).drawn(COPPER_ENGRAVING) for way in (True, False)]
    assert [part.lines[0].gives_way for part in asked] == [True, False]


@pytest.mark.parametrize("way", [1, -1], ids=["down-stream", "up-stream"])
def test_a_name_is_on_the_upper_side_and_reads_to_the_right(way) -> None:
    """Whichever way the river was traced its name runs left to right, over it."""
    wide = Panel((0, 0, 1000, 200), across=Linear(0, 100), up=Linear(0, 20))
    river = [(5, 10), (50, 10), (95, 10)][::way]
    (word,) = Lines(wide, [river], ["Cunsey Beck"]).drawn(COPPER_ENGRAVING).words
    path = np.asarray(word.path)
    assert path[-1, 0] > path[0, 0]
    assert path[:, 1].max() < 98


def test_names_are_one_for_each_line() -> None:
    """The message gives both counts."""
    with pytest.raises(ValueError, match="lines has 1, names has 2"):
        Lines(PANEL, [[(0, 0), (1, 1)]], ["Rothay", "Brathay"])


def test_a_scale_bar_is_as_long_as_its_length() -> None:
    """Four across on a panel of ten in a hundred pixels is forty, with its unit after it."""
    drawn = ScaleBar(PANEL, 4, "kilometres", at=(20, 220)).drawn(COPPER_ENGRAVING)
    points = np.concatenate(drawn.lines[0].lines)
    assert (points[:, 0].min(), points[:, 0].max()) == pytest.approx((20, 60), abs=0.5)
    assert [word.text for word in drawn.words] == ["0", "2", "4", "kilometres"]


def test_a_scale_bar_s_unit_is_level_with_the_bar() -> None:
    """The middle of its small letters is the middle of the bar, and it is clear of the bar's end."""
    drawn = ScaleBar(PANEL, 4, "km", at=(20, 220)).drawn(COPPER_ENGRAVING)
    down, unit = np.concatenate(drawn.lines[0].lines)[:, 1], drawn.words[-1]
    assert unit.anchor is not None
    assert unit.anchor[0] > 60
    assert unit.anchor[1] - 0.3 * unit.size == pytest.approx((down.min() + down.max()) / 2, abs=3)


@pytest.mark.parametrize(
    ("length", "cells"), [(0, 2), (4, 0), (np.inf, 2)], ids=["no-length", "no-cells", "no-end"]
)
def test_a_scale_bar_of_nothing_is_refused(length, cells) -> None:
    """One unit in one cell is the least of a bar that is drawn."""
    assert len(ScaleBar(PANEL, 1, "km", (0, 0), cells=1).drawn(COPPER_ENGRAVING).words) == 3
    with pytest.raises(ValueError, match="length is over 0"):
        ScaleBar(PANEL, length, "km", (0, 0), cells=cells)


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        ([[(1, 1), (2, 2)], [(1, 1), (None, 2), (3, 3)]], "row 1 of line 1"),
        ([[(1, 1), (np.inf, 2)]], "row 1 of line 0"),
        ([[(1, 1), (2, 2)], [(1, 1)]], "line 1 has 1 point"),
        ([[]], "line 0 has 0 points"),
    ],
    ids=["a-gap", "without-end", "a-point", "empty"],
)
def test_a_line_that_would_be_dropped_is_refused(lines, message) -> None:
    """A gap would cut a piece out of it without a word: the message says where it is."""
    with pytest.raises(ValueError, match=message):
        Lines(PANEL, lines)


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"shapes": [[(1, 1), (2, None), (3, 3), (4, 1)]]}, "row 1 of shape 0"),
        ({"shapes": [[(1, 1), (2, 2)]]}, "shape 0 has 2 points"),
        ({"holes": [[(1, 1), (np.nan, 2), (3, 3)]]}, "row 1 of hole 0"),
        ({"strength": -1}, "strength is -1"),
        ({"strength": np.nan}, "strength is nan"),
    ],
    ids=["a-gap", "a-line", "a-gap-in-a-hole", "under-nought", "no-strength"],
)
def test_a_shape_that_would_be_drawn_wrong_is_refused(given, message) -> None:
    """A corner that is missing would leave a shape of another size, and too few would leave none."""
    with pytest.raises(ValueError, match=message):
        Shapes(**({"on": PANEL, "shapes": [[(1, 1), (5, 1), (5, 5)]]} | given))


@pytest.mark.parametrize("strength", [0, 0.5, 1.5])
def test_a_shape_is_as_strong_as_it_is_told(strength) -> None:
    """Paler than the manner's own colour, stronger, or none."""
    (colour,) = (
        Shapes(PANEL, [[(1, 1), (5, 1), (5, 5)]], strength=strength).drawn(COPPER_ENGRAVING).colours
    )
    assert colour.strength == strength


def test_a_few_lines_may_be_named_by_their_numbers() -> None:
    """Of three lines the middle one has a name, and a number with no line is refused."""
    wide = Panel((0, 0, 1000, 200), across=Linear(0, 100), up=Linear(0, 20))
    lines = [[(5, y), (95, y)] for y in (5, 10, 15)]
    (word,) = Lines(wide, lines, {1: "the first"}).drawn(COPPER_ENGRAVING).words
    assert len(Lines(wide, lines, {0: "a", 2: "b"}).drawn(COPPER_ENGRAVING).words) == 2
    assert 80 < np.asarray(word.path)[:, 1].mean() < 100
    with pytest.raises(ValueError, match="for line 3, and the lines are 0 to 2"):
        Lines(wide, lines, {3: "the last"})


def test_a_name_longer_than_its_line_is_set_smaller() -> None:
    """On a line four fifths as long as the name it fits, and on one a third as long it is refused."""
    name = "Cunsey Beck"
    wide = Panel((0, 0, 1000, 200), across=Linear(0, 1000), up=Linear(0, 20))
    usual = COPPER_ENGRAVING.type_size()
    long = measure_setting(Setting(name, usual, anchor=(0, 0), face=COPPER_ENGRAVING.faces.words))[
        0
    ]
    (word,) = Lines(wide, [[(5, 10), (5 + 0.8 * long, 10)]], [name]).drawn(COPPER_ENGRAVING).words
    assert word.size == pytest.approx(0.8 * usual)
    with pytest.raises(ValueError, match="put it beside the line with a Note"):
        Lines(wide, [[(5, 10), (5 + 0.3 * long, 10)]], [name]).drawn(COPPER_ENGRAVING)
