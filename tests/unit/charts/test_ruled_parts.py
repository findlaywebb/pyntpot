"""The grid, the axes, the border, the spans and the notes: where each line and each word is."""

import numpy as np
import pytest

from pyntpot.charts import (
    COPPER_ENGRAVING,
    Axis,
    Categories,
    Dial,
    Frame,
    Grid,
    Linear,
    Note,
    Panel,
    Paragraph,
    Spans,
    Title,
)
from pyntpot.ink import Pen
from pyntpot.letters import Setting, measure_setting


def _place(word: Setting) -> tuple[float, float]:
    """Where a word is set."""
    assert word.anchor is not None
    return word.anchor


PANEL = Panel((100, 100, 1100, 600), across=Linear(1800, 1900), up=Linear(0, 50))


def test_a_grid_s_lines_are_at_its_values() -> None:
    """Two upright lines and a level one, each from edge to edge."""
    lines = Grid(PANEL, across=[1820, 1850], up=[25]).drawn(COPPER_ENGRAVING).lines[0].lines
    assert sorted(line.tolist() for line in lines) == [
        [[100, 350], [1100, 350]],
        [[300, 100], [300, 600]],
        [[600, 100], [600, 600]],
    ]


def test_a_grid_with_nothing_said_is_at_round_values() -> None:
    """Eleven decades and eleven fives."""
    assert len(Grid(PANEL).drawn(COPPER_ENGRAVING).lines[0].lines) == 22


def test_strong_lines_have_a_wider_pen_and_are_ruled_once() -> None:
    """A value that is strong is not among the fine ones."""
    fine, strong = (
        Grid(PANEL, across=[1820, 1850], up=(), strong=([1850], ())).drawn(COPPER_ENGRAVING).lines
    )
    assert [len(fine.lines), len(strong.lines)] == [1, 1]
    assert isinstance(strong.pen, Pen)
    assert strong.pen.width_px > COPPER_ENGRAVING.pens.hair.width_px


@pytest.mark.parametrize(
    ("side", "tick"),
    [
        ("foot", [[600, 600], [600, 615]]),
        ("head", [[600, 100], [600, 85]]),
        ("left", [[100, 350], [85, 350]]),
        ("right", [[1100, 350], [1115, 350]]),
    ],
)
def test_a_tick_stands_out_from_its_side(side, tick) -> None:
    """The middle value's tick is 15 pixels long, half a figure's size, and points away from the panel."""
    at = [1850] if side in {"foot", "head"} else [25]
    drawn = Axis(PANEL, side, at=at).drawn(COPPER_ENGRAVING)
    assert drawn.lines[0].lines[0] == pytest.approx(np.array(tick))


def test_the_figures_are_the_values() -> None:
    """Each is lettered by the measure, and `texts` takes their place."""
    drawn = Axis(PANEL, "foot", at=[1800, 1900]).drawn(COPPER_ENGRAVING)
    assert [word.text for word in drawn.words] == ["1800", "1900"]
    named = Axis(PANEL, "foot", at=[1800], texts=["the Union"]).drawn(COPPER_ENGRAVING)
    assert [word.text for word in named.words] == ["the Union"]


def test_large_figures_are_larger() -> None:
    """The century is set larger than the decades."""
    words = Axis(PANEL, "right", at=[10, 50], large=[50]).drawn(COPPER_ENGRAVING).words
    sizes = {word.text: word.size for word in words}
    assert sizes["50"] > 30 > sizes["10"]


def test_long_names_along_a_foot_are_made_smaller_and_then_turned() -> None:
    """Names that would touch are shrunk, and ones that would still touch are set on end."""
    some, many = (["Threlkeld", "Grasmere"] * n for n in (4, 20))
    names = [[f"{name} {k}" for k, name in enumerate(group)] for group in (some, many)]
    shrunk, turned = (
        Axis(Panel(PANEL.box, across=Categories(each)), "foot").drawn(COPPER_ENGRAVING).words
        for each in names
    )
    assert all(word.anchor is not None and word.size < 30 for word in shrunk)
    assert all(word.path is not None for word in turned)


def test_a_frame_stands_round_its_panel() -> None:
    """The heavy line is 8 pixels off, so that the fine one is on the panel's edge."""
    assert Frame(PANEL).drawn(COPPER_ENGRAVING).borders == ((92, 92, 1108, 608),)


@pytest.mark.parametrize(
    ("side", "edge", "away"), [("left", 100, -1), ("right", 1100, 1)], ids=["left", "right"]
)
def test_the_name_of_an_upright_axis_is_off_its_own_side(side, edge, away) -> None:
    """The name is outside the panel and above its top, over the column of figures and not over the side."""
    panel = Panel((100, 200, 1100, 600), across=PANEL.across, up=PANEL.up)
    (name,) = [
        word
        for word in Axis(panel, side, name="Tons").drawn(COPPER_ENGRAVING).words
        if word.text == "Tons"
    ]
    x, y = _place(name)
    assert 20 < away * (x - edge) < 80
    assert 150 < y < 200


class TestSpans:
    """Boxes with names."""

    def test_a_box_runs_from_its_start_to_its_end_on_a_level_by_turns(self) -> None:
        """The first is at the top, the second under it, and the third level with the first."""
        strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
        boxes = Spans(strip, ["", "", ""], [0, 10, 20], [10, 20, 90]).boxes()
        assert [(box[0], box[2]) for box in boxes] == [(0, 100), (100, 200), (200, 900)]
        assert [box[1] for box in boxes] == pytest.approx([0, 100, 0])
        assert [box[3] for box in boxes] == pytest.approx([70, 170, 70])

    def test_a_name_that_does_not_fit_stands_clear(self) -> None:
        """A long name is in a long box and outside a short one, with no box under it."""
        strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
        part = Spans(strip, ["Rockingham", "Rockingham"], [0, 60], [40, 62])
        inside, outside = part.drawn(COPPER_ENGRAVING).words
        assert _place(inside)[0] == pytest.approx(200)
        wide = measure_setting(outside)[0]
        assert _place(outside)[0] - wide / 2 > 620
        assert outside.size < inside.size

    def test_a_name_with_no_room_beside_it_is_close_under_its_box(self) -> None:
        """Between two boxes with names of their own, the short one's is within its own height of the foot."""
        strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
        part = Spans(strip, ["Pitt", "Rockingham", "Fox"], [0, 49, 51], [49, 51, 100], levels=1)
        name = part.drawn(COPPER_ENGRAVING).words[1]
        top = _place(name)[1] - measure_setting(name)[1]
        assert _place(name)[0] == 500
        assert 170 < top < 170 + name.size

    def test_a_name_is_no_larger_in_a_longer_box(self) -> None:
        """Room to spare is left as room, so that a row of names is all of one size."""
        strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
        part = Spans(strip, ["Rockingham", "Rockingham"], [0, 35], [30, 100])
        shorter, longer = part.drawn(COPPER_ENGRAVING).words
        assert shorter.size == longer.size

    def test_a_span_is_cut_at_the_panel_and_left_open(self) -> None:
        """One that began before it has no line down its left, and one that goes on after it none down its right."""
        strip = Panel((0, 0, 1000, 170), across=Linear(0, 100))
        part = Spans(strip, ["", ""], [-20, 60], [30, 140])
        assert [(box[0], box[2]) for box in part.boxes()] == [(0, 300), (600, 1000)]
        lines = [line for each in part.drawn(COPPER_ENGRAVING).lines for line in each.lines]
        assert sorted(line[0, 0] for line in lines if line[0, 0] == line[1, 0]) == [300, 600]

    def test_a_span_wholly_off_the_panel_is_refused(self) -> None:
        """The message names the row and the panel's ends."""
        with pytest.raises(ValueError, match="row 1 runs from 120 to 130, and the panel from"):
            Spans(Panel((0, 0, 10, 10), across=Linear(0, 100)), ["a", "b"], [0, 120], [50, 130])


def test_a_grid_may_have_a_pen_of_its_own() -> None:
    """Its lines are ruled with the one named, and its strong ones with that one a little wider."""
    fine, strong = Grid(PANEL, strong=([1750], []), pen="outline").drawn(COPPER_ENGRAVING).lines
    assert fine.pen == "outline"
    assert isinstance(strong.pen, Pen)
    assert strong.pen.width_px > COPPER_ENGRAVING.pens.outline.width_px


class TestNote:
    """Words at a value."""

    def test_a_note_s_line_ends_at_its_value(self) -> None:
        """The line stops 12 pixels short of the point, on the way from the words."""
        drawn = Note(PANEL, "Peace", to=(1850, 25), off=(0, -200)).drawn(COPPER_ENGRAVING)
        assert drawn.lines[0].lines[0][-1] == pytest.approx((600, 338))
        assert drawn.words[0].anchor == (600, 150)

    @pytest.mark.parametrize(
        ("down", "rows"), [(-200, 2), (200, 0)], ids=["words-over", "words-under"]
    )
    def test_a_note_s_line_crosses_none_of_its_own_rows(self, down, rows) -> None:
        """From words over its value it leaves under the last row, and from words under it over the first."""
        drawn = Note(PANEL, "The\nPeace of\nAmiens", to=(1850, 25), off=(0, down)).drawn(
            COPPER_ENGRAVING
        )
        foot = 350 + down + rows * 1.06 * drawn.words[0].size
        begins = drawn.lines[0].lines[0][0, 1]
        assert (begins > foot) == (down < 0)

    def test_a_note_with_nowhere_to_go_is_at_its_value(self) -> None:
        """It has no line."""
        drawn = Note(PANEL, "Peace", to=(1850, 25)).drawn(COPPER_ENGRAVING)
        assert not drawn.lines
        assert drawn.words[0].anchor == (600, 350)

    @pytest.mark.parametrize(("off", "align"), [(90, "start"), (-90, "end")], ids=["right", "left"])
    def test_a_note_beside_its_value_reads_away_from_it(self, off, align) -> None:
        """Words to the right begin at the line, and words to the left end at it."""
        note = Note(PANEL, "Peace", to=(1850, 25), off=(off, 10))
        assert note.drawn(COPPER_ENGRAVING).words[0].align == align

    def test_a_note_may_be_about_a_wedge(self) -> None:
        """On a dial the value is a turn and an amount."""
        dial = Dial((500, 500), radius=100, most=4)
        assert Note(dial, "June", to=(0.25, 1)).drawn(COPPER_ENGRAVING).words[
            0
        ].anchor == pytest.approx((550, 500))


def test_a_title_s_rows_go_by_turns() -> None:
    """Capitals, then the running hand, then capitals, each under the last."""
    rows = Title("Chart\nof the\nTrade", (500, 100)).drawn(COPPER_ENGRAVING).words
    assert [row.small_caps for row in rows] == [True, False, True]
    assert [row.face for row in rows] == ["engraver-roman", "copperplate", "engraver-roman"]
    assert rows[0].anchor == (500, 100)
    assert _place(rows[2])[1] > _place(rows[1])[1] > 100


def test_the_grid_stops_at_one_oval_round_a_title() -> None:
    """The clearing holds every row, and is one shape for them all."""
    drawn = Title("Chart\nof the Trade\nof Bristol", (500, 300)).drawn(COPPER_ENGRAVING)
    (oval,) = drawn.clear
    wide = max(measure_setting(row)[0] for row in drawn.words)
    assert np.ptp(oval[:, 0]) > wide
    assert oval[:, 1].min() < 250
    assert oval[:, 1].max() > _place(drawn.words[2])[1]
    assert not Title("Chart", (500, 300), clearing="rows").drawn(COPPER_ENGRAVING).clear


def test_an_upright_axis_is_named_over_its_figures() -> None:
    """The name is over the column of figures, clear of the panel's own corner."""
    words = Axis(PANEL, "right", at=[0, 50], name="Tons").drawn(COPPER_ENGRAVING).words
    figure, name = words[1], words[2]
    assert name.text == "Tons"
    assert _place(name)[0] == pytest.approx(
        _place(figure)[0] + measure_setting(figure)[0] / 2, abs=1
    )
    assert _place(name)[1] < _place(figure)[1] - figure.size


def test_a_foot_is_named_under_its_figures() -> None:
    """The name is in the middle of the side, a row of letters clear of the figures over it."""
    *figures, name = (
        Axis(PANEL, "foot", at=[1800, 1900], name="Years").drawn(COPPER_ENGRAVING).words
    )
    assert name.text == "Years"
    x, y = _place(name)
    assert x == 600
    assert y - name.size > max(_place(figure)[1] for figure in figures)


def test_a_title_s_rows_may_be_of_different_sizes() -> None:
    """The first row is made half as large again, and the others are as they were."""
    usual, first = (
        Title("Windermere\nin 2024", (500, 300), rows=rows).drawn(COPPER_ENGRAVING).words
        for rows in ((), (1.5,))
    )
    assert first[0].size == pytest.approx(1.5 * usual[0].size)
    assert first[1].size == usual[1].size


def test_words_are_wrapped_at_their_width() -> None:
    """Every row is in the manner's face and no wider than was asked, and the later ones are moved in."""
    text = "Each bar is one spill of an hour or more from the works beside the lake"
    rows = Paragraph(text, (100, 200), 300, hang=1).drawn(COPPER_ENGRAVING).words
    assert len(rows) > 2
    assert all(measure_setting(row)[0] <= 300 for row in rows)
    assert {row.face for row in rows} == {COPPER_ENGRAVING.faces.words}
    assert _place(rows[1])[0] == _place(rows[0])[0] + rows[0].size


def test_a_note_s_line_has_clear_paper_beside_it() -> None:
    """A grid's line 5 pixels off the note's stops, so that the two are not taken for one."""
    (clear,) = Note(PANEL, "Peace", to=(1850, 25), off=(0, -200)).drawn(COPPER_ENGRAVING).clear
    assert np.ptp(clear[:, 0]) == pytest.approx(18)


def test_figures_told_to_turn_keep_their_size() -> None:
    """Over narrow columns names read up the page, as large as they would be over wide ones."""
    panel = Panel(PANEL.box, across=Categories([f"Threlkeld {n}" for n in range(40)]))
    words = Axis(panel, "head", turned="across").drawn(COPPER_ENGRAVING).words
    assert {word.size for word in words} == {COPPER_ENGRAVING.type_size()}
    assert all(word.path is not None for word in words)
