"""Bars: where each begins, ends and stands, and what a table is refused for."""

import numpy as np
import pytest

from pyntpot.charts import (
    COPPER_ENGRAVING,
    LITHOGRAPH,
    Bars,
    Categories,
    Curve,
    Dates,
    Linear,
    Panel,
)

PANEL = Panel((0, 0, 100, 200), across=Linear(0, 10), up=Linear(0, 20))
NAMED = Panel((0, 0, 100, 200), across=Categories(["a", "b"]), up=Linear(0, 20))


def test_a_bar_s_end_is_at_its_amount() -> None:
    """A bar 2 wide for an amount of 5 is 20 pixels wide and 50 tall, from the foot."""
    assert Bars(PANEL, [1], [5], wide=2).shapes()[0].tolist() == [
        [10, 150],
        [30, 150],
        [30, 200],
        [10, 200],
    ]


def test_a_bar_runs_to_the_next_and_the_last_closes() -> None:
    """With no width of their own two bars fill their stretches, however long, and the last row draws none."""
    shapes = Bars(PANEL, [0, 3, 4], [5, 10, 15]).shapes()
    assert [(ring[0, 0], ring[1, 0]) for ring in shapes] == [(0, 30), (30, 40)]


def test_a_missing_amount_is_no_bar() -> None:
    """None is a gap, and the bars about it stay where they are."""
    shapes = Bars(PANEL, [0, 2, 4], [5, None, 15], wide=1).shapes()
    assert [ring[0, 0] for ring in shapes] == [0, 40]


def test_bars_on_names_stand_in_the_middle_of_their_places() -> None:
    """A place is 50 wide, and a bar takes the middle half of it when it is told to."""
    shapes = Bars(NAMED, ["b"], [10], wide=0.5).shapes()
    assert [shapes[0][0, 0], shapes[0][1, 0]] == pytest.approx([62.5, 87.5])


def test_bars_lie_down_beside_names_up_the_side() -> None:
    """The first name is at the foot, and the amount runs to the right."""
    panel = Panel((0, 0, 200, 100), across=Linear(0, 20), up=Categories(["a", "b"]))
    ring = Bars(panel, ["a"], [10], wide=1).shapes()[0]
    assert (ring[:, 0].min(), ring[:, 0].max()) == (0, 100)
    assert (ring[:, 1].min(), ring[:, 1].max()) == (50, 100)


def test_a_bar_of_days_is_so_many_days_wide() -> None:
    """On a panel of a hundred days a bar 10 days wide is a tenth of it."""
    panel = Panel((0, 0, 100, 10), across=Dates("1854-01-01", "1854-04-11"))
    ring = Bars(panel, ["1854-01-11"], [1], wide=10).shapes()[0]
    assert [ring[0, 0], ring[1, 0]] == pytest.approx([10, 20])


def test_stacked_bars_stand_on_the_ones_under_them() -> None:
    """A foot of each bar's own is where it begins."""
    ring = Bars(PANEL, [0, 2], [10, 20], wide=1, foot=[5, 15]).shapes()[1]
    assert (ring[:, 1].min(), ring[:, 1].max()) == (0, 50)


def test_bars_stand_on_a_line() -> None:
    """The foot follows the line within a bar, and where the line has stopped it is the panel's."""
    line = Curve(PANEL, [0, 2, 4], [0, 10, 0])
    first, last = Bars(PANEL, [1, 6], [15, 15], wide=2, foot=line).shapes()
    assert first[2:] == pytest.approx(np.array([[30, 150], [20, 100], [10, 150]]), abs=1e-3)
    assert last[2:, 1].tolist() == [200, 200]


def test_a_line_s_last_value_holds_to_the_side_of_its_bar() -> None:
    """Values that stand at the middle of the bars are a foot for the whole of the first and the last."""
    line = Curve(PANEL, [1, 3], [4, 8])
    first, last = Bars(PANEL, [0, 2], [15, 15], wide=2, foot=line).shapes()
    assert first[-1, 1] == pytest.approx(160)
    assert last[2, 1] == pytest.approx(120)


def test_few_shading_lines_run_over_a_line_they_stand_on() -> None:
    """Of the lines on forty bars under one in ten ends more than 2 pixels past its foot, and none 9 past it."""
    panel = Panel((0, 0, 1600, 400), across=Linear(0, 40), up=Linear(0, 20))
    foot = Curve(panel, [0, 40], [5, 5])
    bars = Bars(panel, range(40), [15 + n % 5 for n in range(40)], wide=1, foot=foot)
    over = np.array([line[-1, 1] for line in bars.drawn(COPPER_ENGRAVING).lines[-1].lines]) - 300
    assert len(over) > 300
    assert (over > 0.5).mean() < 0.10
    assert over.max() < 9


def test_each_bar_may_have_a_colour() -> None:
    """Bars of one colour are filled together, in the order the colours come."""
    drawn = Bars(PANEL, [0, 1, 2], [5, 6, 7], wide=1, colour=["#112233", "#445566", "#112233"])
    colours = drawn.drawn(COPPER_ENGRAVING).colours
    assert [(each.colour, len(each.shapes)) for each in colours] == [("#112233", 2), ("#445566", 1)]


def test_only_a_manner_that_shades_rules_the_bars() -> None:
    """The engraver's plate has lines down each bar, inside it, and the lithograph has its outline alone."""
    bars = Bars(PANEL, [2], [15], wide=4)
    engraved, printed = bars.drawn(COPPER_ENGRAVING), bars.drawn(LITHOGRAPH)
    assert len(engraved.lines) == len(printed.lines) + 1
    ruled = np.concatenate(engraved.lines[-1].lines)
    assert ruled[:, 0].min() >= 19
    assert ruled[:, 0].max() <= 61
    assert ruled[:, 1].min() >= 50


def test_no_two_bars_are_ruled_alike() -> None:
    """Two bars of one amount and one width have their lines at other distances from their sides."""
    ruled = Bars(PANEL, [0, 5], [15, 15], wide=4).drawn(COPPER_ENGRAVING).lines[-1].lines
    first, second = (
        [line[0, 0] - left for line in ruled if left <= line[0, 0] < left + 41] for left in (0, 50)
    )
    assert first != second


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ({"at": [0, 1], "amounts": [5]}, "at has 2, amounts has 1"),
        (
            {"at": [0, 1], "amounts": [5, 25]},
            "row 1 of amounts is 25.0, and the panel runs from 0.0 to 20.0",
        ),
        ({"at": [0, 1], "amounts": [5, 6], "wide": 3}, "3 wide runs into the next at row 1, 1"),
        ({"at": [0, 1], "amounts": [5, 6], "colour": ["#112233"]}, "at has 2, colour has 1"),
    ],
    ids=["lengths", "off-the-panel", "overlap", "colours"],
)
def test_a_table_that_is_no_chart_is_refused(table, message) -> None:
    """The message names the row, the value and what it should have been."""
    with pytest.raises(ValueError, match=message):
        Bars(PANEL, **table)
