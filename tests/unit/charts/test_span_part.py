"""The spans: where each box is, which of its sides are drawn, and where its name goes."""

import pytest

from pyntpot.charts import COPPER_ENGRAVING, Dates, Linear, Panel, Spans
from pyntpot.letters import Setting, measure_setting

STRIP = Panel((0, 0, 100, 100), across=Linear(0, 100))


def _place(word: Setting) -> tuple[float, float]:
    """Where a word is set."""
    assert word.anchor is not None
    return word.anchor


def test_a_box_runs_from_its_start_to_its_end_on_a_level_by_turns() -> None:
    """The first is at the top, the second under it, and the third level with the first."""
    strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
    boxes = Spans(strip, ["", "", ""], [0, 10, 20], [10, 20, 90]).boxes()
    assert [(box[0], box[2]) for box in boxes] == [(0, 100), (100, 200), (200, 900)]
    assert [box[1] for box in boxes] == pytest.approx([0, 100, 0])
    assert [box[3] for box in boxes] == pytest.approx([70, 170, 70])


def test_a_name_that_does_not_fit_stands_clear() -> None:
    """A long name is in a long box and outside a short one, with no box under it."""
    strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
    part = Spans(strip, ["Rockingham", "Rockingham"], [0, 60], [40, 62])
    inside, outside = part.drawn(COPPER_ENGRAVING).words
    assert _place(inside)[0] == pytest.approx(200)
    wide = measure_setting(outside)[0]
    assert _place(outside)[0] - wide / 2 > 620
    assert outside.size < inside.size


def test_a_name_with_no_room_beside_it_is_close_under_its_box() -> None:
    """Between two boxes with names of their own, the short one's is within its own height of the foot."""
    strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
    part = Spans(strip, ["Pitt", "Rockingham", "Fox"], [0, 49, 51], [49, 51, 100], levels=1)
    name = part.drawn(COPPER_ENGRAVING).words[1]
    top = _place(name)[1] - measure_setting(name)[1]
    assert _place(name)[0] == 500
    assert 170 < top < 170 + name.size


def test_a_name_is_no_larger_in_a_longer_box() -> None:
    """Room to spare is left as room, so that a row of names is all of one size."""
    strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
    part = Spans(strip, ["Rockingham", "Rockingham"], [0, 35], [30, 100])
    shorter, longer = part.drawn(COPPER_ENGRAVING).words
    assert shorter.size == longer.size


def test_a_span_is_cut_at_the_panel_and_left_open() -> None:
    """One that began before it has no line down its left, and one that goes on after it none down its right."""
    strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
    part = Spans(strip, ["", ""], [-20, 60], [30, 140])
    assert [(box[0], box[2]) for box in part.boxes()] == [(0, 300), (600, 1000)]
    lines = [line for each in part.drawn(COPPER_ENGRAVING).lines for line in each.lines]
    assert sorted(line[0, 0] for line in lines if line[0, 0] == line[1, 0]) == [300, 600]


@pytest.mark.parametrize(
    ("across", "starts", "ends", "box", "open_side"),
    [
        (Linear(0, 100), [10, 60], [30, None], (60, 100), 100),
        (Dates("2000-01-01", "2000-04-10"), ["2000-02-20"], [""], (50, 100), 100),
        (Dates("2000-04-10", "2000-01-01"), ["2000-02-20"], [None], (0, 50), 0),
        (Linear(100, 0), [90, 40], [70, None], (60, 100), 100),
    ],
    ids=["numbers", "dates", "dates-counting-down", "years-ago"],
)
def test_a_span_with_no_end_still_runs(across, starts, ends, box, open_side) -> None:
    """It goes to the edge of the panel, the way time goes there, and is left open as one that runs past it is."""
    part = Spans(Panel((0, 0, 100, 100), across=across), [""] * len(starts), starts, ends)
    left, _, right, _ = part.boxes()[-1]
    assert (left, right) == pytest.approx(box)
    upright = [
        line[0, 0]
        for each in part.drawn(COPPER_ENGRAVING).lines
        for line in each.lines
        if line[0, 0] == line[1, 0]
    ]
    assert open_side not in upright
    assert len(upright) == 2 * len(starts) - 1


@pytest.mark.parametrize("ends", [[30, 20, 40], [30, 20, None]], ids=["ended", "still-running"])
def test_a_span_over_another_on_its_level_is_refused(ends) -> None:
    """One would hide the other, so the message names both; a level more and each has its own."""
    strip = Panel((0, 0, 100, 100), across=Linear(0, 100))
    with pytest.raises(ValueError, match="Spans: rows 0 and 2 are on one level"):
        Spans(strip, ["a", "b", "c"], [0, 10, 25], ends)
    assert len(Spans(strip, ["a", "b", "c"], [0, 10, 25], ends, levels=3).boxes()) == 3


def test_no_spans_are_refused() -> None:
    """An empty table is a mistake upstream, and would leave an empty strip."""
    with pytest.raises(ValueError, match="Spans: starts is empty"):
        Spans(STRIP, [], [], [])


def test_a_span_with_no_start_is_refused() -> None:
    """Nothing says where it stands, so the message names its row."""
    strip = Panel((0, 0, 100, 100), across=Linear(0, 100))
    with pytest.raises(ValueError, match="Spans: row 1 of starts is missing"):
        Spans(strip, ["a", "b"], [0, None], [10, 20])


def test_a_span_with_no_end_that_starts_past_the_panel_is_refused() -> None:
    """It still runs, but nowhere on the panel."""
    strip = Panel((0, 0, 100, 100), across=Linear(0, 100))
    with pytest.raises(ValueError, match=r"row 1 runs from 120\.0 with no end"):
        Spans(strip, ["a", "b"], [0, 120.0], [10, None])


def test_a_span_wholly_off_the_panel_is_refused() -> None:
    """The message names the row and the panel's ends."""
    with pytest.raises(ValueError, match="row 1 runs from 120 to 130, and the panel from"):
        Spans(Panel((0, 0, 10, 10), across=Linear(0, 100)), ["a", "b"], [0, 120], [50, 130])


def test_the_levels_share_the_panel_s_height() -> None:
    """On a panel well down the page the first box is at its head and the last at its foot."""
    boxes = Spans(Panel((0, 400, 100, 570), Linear(0, 100)), ["", ""], [0, 5], [9, 9]).boxes()
    assert [box[1] for box in boxes] == pytest.approx([400, 500])
    assert [box[3] for box in boxes] == pytest.approx([470, 570])


def test_the_colours_are_taken_in_turn() -> None:
    """Of two for three spans the first has the first and the third."""
    part = Spans(STRIP, ["", "", ""], [0, 10, 20], [10, 20, 30], ["#112233", "#445566"])
    colours = part.drawn(COPPER_ENGRAVING).colours
    assert [(each.colour, len(each.shapes)) for each in colours] == [("#112233", 2), ("#445566", 1)]


def test_a_span_as_long_as_the_panel_is_closed() -> None:
    """It begins and ends on it, so both of its sides are drawn."""
    lines = Spans(STRIP, [""], [0], [100]).drawn(COPPER_ENGRAVING).lines
    upright = [line[0, 0] for each in lines for line in each.lines if line[0, 0] == line[1, 0]]
    assert upright == [0, 100]


def test_every_span_has_one_of_each() -> None:
    """Two names and two ends with one start are refused, and the message counts them."""
    with pytest.raises(ValueError, match=r"Spans: .* names has 2, starts has 1, ends has 2"):
        Spans(STRIP, ["a", "b"], [0], [5, 9])
