"""Bars: where each begins, ends and stands, and what a table is refused for."""

import logging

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


def test_a_last_amount_that_only_closes_is_told_of(caplog) -> None:
    """A figure that is not drawn is named in the log, and a last row with none, or a width, says nothing."""
    with caplog.at_level(logging.WARNING, logger="pyntpot.charts"):
        Bars(PANEL, [0, 3, 4], [5, 10, None])
        Bars(PANEL, [0, 3, 4], [5, 10, 15], wide=1)
        assert not caplog.messages
        Bars(PANEL, [0, 3, 4], [5, 10, 15])
    (told,) = caplog.messages
    assert "row 2" in told
    assert "15" in told


def test_a_bar_past_the_panel_is_cut_at_its_edge() -> None:
    """One that begins on the panel and runs on past either end of it stops there."""
    ending = Bars(PANEL, [9], [5], wide=3).shapes()[0]
    down = Panel(PANEL.box, across=Linear(10, 0), up=PANEL.up)
    beginning = Bars(down, [9], [5], wide=3).shapes()[0]
    assert (ending[0, 0], ending[1, 0]) == pytest.approx((90, 100))
    assert (beginning[0, 0], beginning[1, 0]) == pytest.approx((0, 10), abs=1e-6)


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
        ({"at": [4, 0, 1], "amounts": [5, 6, 7], "wide": 2}, "2 wide runs into .* at row 2, 1"),
        ({"at": [0, 1], "amounts": [5, 6], "colour": ["#112233"]}, "at has 2, colour has 1"),
        ({"at": [0, None, 4], "amounts": [5, 6, 7]}, "row 1 of at is missing"),
        ({"at": [0, None, 4], "amounts": [5, 6, 7], "wide": 1}, "row 1 of at is missing"),
        ({"at": [0, 2, 2, 4], "amounts": [5, 6, 7, 8]}, "rows 1 and 2 of at are both 2"),
        ({"at": [0, 4, 2], "amounts": [5, 6, 7]}, "row 2 of at, 2, turns back"),
        ({"at": [3], "amounts": [5]}, "one row has no next"),
        ({"at": [0, 1], "amounts": [5, 6], "wide": 0}, "wide is over 0, got 0"),
        ({"at": [0, 1], "amounts": [5, 6], "wide": float("nan")}, "wide is over 0, got nan"),
        ({"at": [0, 10], "amounts": [5, 6], "wide": 1}, "row 1, at 10, is 0 pixels wide"),
        ({"at": [0, 1, 1.03, 2], "amounts": [5, 6, 7, 8]}, r"row 1, at 1\.0, is 0\.3 pixels wide"),
        ({"at": [0, 1], "amounts": [5, 6], "foot": [1]}, "at has 2, foot has 1"),
        ({"at": [0, 1], "amounts": [5, 6], "foot": [1, 2, 3]}, "at has 2, foot has 3"),
        ({"at": [0, 1], "amounts": [5, 6], "foot": [1, 30]}, r"row 1 of foot is 30\.0"),
        ({"at": [0, 1], "amounts": [5, 6], "foot": 30}, r"foot is 30\.0"),
        ({"at": [0, 1], "amounts": [5, 6], "foot": [1, None]}, "row 1 of foot is missing"),
        ({"at": [], "amounts": []}, "Bars: at is empty"),
        ({"at": [], "amounts": [], "wide": 1}, "Bars: at is empty"),
    ],
    ids=[
        "lengths",
        "off-the-panel",
        "overlap",
        "overlap-in-any-order",
        "colours",
        "no-place",
        "no-place-with-a-width",
        "a-place-twice",
        "turns-back",
        "one-row",
        "no-width",
        "width-unknown",
        "at-the-panel-s-end",
        "too-thin",
        "short-foot",
        "long-foot",
        "foot-off-the-panel",
        "one-foot-off-the-panel",
        "no-foot",
        "no-rows",
        "no-rows-with-a-width",
    ],
)
def test_a_table_that_is_no_chart_is_refused(table, message) -> None:
    """The message names the row, the value and what it should have been."""
    with pytest.raises(ValueError, match=message):
        Bars(PANEL, **table)


def test_bars_that_lie_down_stand_on_no_line() -> None:
    """A line's level is read across the panel, and these run up it."""
    panel = Panel((0, 0, 200, 100), across=Linear(0, 20), up=Categories(["a", "b"]))
    line = Curve(PANEL, [0, 10], [5, 5])
    with pytest.raises(ValueError, match="not on a Curve"):
        Bars(panel, ["a"], [10], foot=line)


def test_a_row_with_no_amount_needs_no_foot() -> None:
    """Where there is no bar nothing is asked of what it would stand on."""
    assert len(Bars(PANEL, [0, 1], [5, None], wide=1, foot=[2, float("nan")]).shapes()) == 1


def test_a_line_with_no_run_is_no_foot() -> None:
    """Bars over a line of values that all stand alone are on the panel's foot."""
    line = Curve(PANEL, [0, 1, 2], [5, None, 5])
    assert Bars(PANEL, [0], [15], wide=2, foot=line).shapes()[0][2:, 1].tolist() == [200, 200]


class TestDays:
    """Bars on a measure of dates."""

    def test_more_days_than_half_pixels_are_refused(self) -> None:
        """Six years of days on a thousand pixels would all be too thin to draw, and the first is named."""
        days = np.arange("2019-01-01", "2025-01-01", dtype="datetime64[D]")
        panel = Panel((0, 0, 1000, 100), across=Dates("2019-01-01", "2025-01-01"))
        with pytest.raises(ValueError, match=r"row 0, at 2019-01-01, is 0\.46 pixels wide"):
            Bars(panel, days, np.full(len(days), 0.5), wide=1)

    def test_no_month_is_left_out_for_its_length(self) -> None:
        """Where a month of 28 days is too thin and one of 31 is not, the first that is too thin is named."""
        months = np.arange("1860-01", "2025-01", dtype="datetime64[M]")
        panel = Panel((0, 0, 1000, 100), across=Dates("1860-01-01", "2025-01-01"))
        with pytest.raises(ValueError, match=r"row 1, at 1860-02, is 0\.48 pixels wide"):
            Bars(panel, months, np.full(len(months), 0.5))

    @pytest.mark.parametrize("wide", [0.4, 0.5])
    def test_under_half_a_day_is_no_width(self, wide) -> None:
        """A bar is whole days wide, and one that rounds to none is refused."""
        panel = Panel((0, 0, 100, 10), across=Dates("1854-01-01", "1854-04-11"))
        with pytest.raises(ValueError, match=f"wide is {wide} days, .* 1 or more"):
            Bars(panel, ["1854-01-11"], [1], wide=wide)
