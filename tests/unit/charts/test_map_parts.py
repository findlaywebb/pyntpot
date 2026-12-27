"""What a map has under its figures: paths and their names, shapes, and a bar for how far is far."""

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Linear, MapLines, MapShapes, Panel, ScaleBar

PANEL = Panel((0, 0, 100, 200), across=Linear(0, 10), up=Linear(0, 20))


def test_a_path_is_cut_at_the_panel_s_edge() -> None:
    """A coast that leaves the panel and comes back is two lines, each to the edge."""
    coast = [(5, 10), (15, 10), (15, 5), (5, 5)]
    lines = MapLines(PANEL, [coast]).drawn(COPPER_ENGRAVING).lines[0].lines
    assert [line.tolist() for line in lines] == [[[50, 100], [100, 100]], [[100, 150], [50, 150]]]


def test_a_shape_is_cut_and_the_cut_is_not_drawn() -> None:
    """A lake half off the panel is filled to its edge, and has no shore along it."""
    lake = [(8, 5), (12, 5), (12, 10), (8, 10)]
    drawn = MapShapes(PANEL, [lake], "#4f86a0").drawn(COPPER_ENGRAVING)
    assert drawn.colours[0].shapes[0][:, 0].max() == 100
    shore = np.concatenate(drawn.lines[0].lines)
    assert not any(np.ptp(line[:, 1]) and line[:, 0].min() == 100 for line in drawn.lines[0].lines)
    assert shore[:, 0].max() == 100


def test_a_path_gives_way_and_says_so() -> None:
    """A river stops at a word and at a pile, unless it is told not to."""
    river = [(0, 0), (10, 20)]
    asked = [
        MapLines(PANEL, [river], gives_way=way).drawn(COPPER_ENGRAVING) for way in (True, False)
    ]
    assert [part.lines[0].gives_way for part in asked] == [True, False]


@pytest.mark.parametrize("way", [1, -1], ids=["down-stream", "up-stream"])
def test_a_name_is_on_the_upper_side_and_reads_to_the_right(way) -> None:
    """Whichever way the river was traced its name runs left to right, over it."""
    wide = Panel((0, 0, 1000, 200), across=Linear(0, 100), up=Linear(0, 20))
    river = [(5, 10), (50, 10), (95, 10)][::way]
    (word,) = MapLines(wide, [river], ["Cunsey Beck"]).drawn(COPPER_ENGRAVING).words
    path = np.asarray(word.path)
    assert path[-1, 0] > path[0, 0]
    assert path[:, 1].max() < 98


def test_names_are_one_for_each_line() -> None:
    """The message gives both counts."""
    with pytest.raises(ValueError, match="lines has 1, names has 2"):
        MapLines(PANEL, [[(0, 0), (1, 1)]], ["Rothay", "Brathay"])


def test_a_scale_bar_is_as_long_as_its_length() -> None:
    """Four across on a panel of ten in a hundred pixels is forty, with its unit after it."""
    drawn = ScaleBar(PANEL, 4, "kilometres", at=(20, 220)).drawn(COPPER_ENGRAVING)
    points = np.concatenate(drawn.lines[0].lines)
    assert (points[:, 0].min(), points[:, 0].max()) == pytest.approx((20, 60), abs=0.5)
    assert [word.text for word in drawn.words] == ["0", "2", "4", "kilometres"]
