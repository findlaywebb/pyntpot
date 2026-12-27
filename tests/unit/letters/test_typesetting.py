"""Setting text: paragraphs wrapped to a width, and lines made of pieces."""

import itertools
from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pyntpot.letters import Setting, measure_setting, mixed_line, paragraph

TEXT = "The blue wedges measured from the centre of the circle represent area for area the deaths"
FIRST = Setting("Exports of ", 24, anchor=(300, 60), align="middle", face="engraver-roman")


def words(text: str = TEXT, **how: object) -> Setting:
    """A text of 20 pixels in the engraver's italic, from (50, 100)."""
    return Setting(text, 20, **{"anchor": (50.0, 100.0), "face": "engraver-italic", **how})  # ty: ignore[invalid-argument-type]


def place(setting: Setting) -> tuple[float, float]:
    """Where a row is anchored."""
    assert setting.anchor is not None
    x, y = setting.anchor
    return float(x), float(y)


class TestParagraph:
    """A text wrapped to a width."""

    def test_rows_are_as_full_as_they_go(self) -> None:
        """No row is wider than the paragraph, and none could have taken the next row's first word."""
        rows = paragraph(words(), 300)
        assert len(rows) == 3
        assert " ".join(row.text for row in rows) == TEXT
        for row in rows:
            assert measure_setting(row)[0] <= 300
        for row, after in itertools.pairwise(rows):
            longer = replace(row, text=f"{row.text} {after.text.split()[0]}")
            assert measure_setting(longer)[0] > 300

    def test_rows_go_down_by_the_leading(self) -> None:
        """The first baseline is the anchor's, and each is `leading` type sizes below the last."""
        assert [place(row) for row in paragraph(words(), 300, leading=1.5)] == [
            (50, 100),
            (50, 130),
            (50, 160),
        ]

    def test_a_hang_moves_in_every_row_but_the_first(self) -> None:
        """A newline starts a paragraph, whose own first row is flush."""
        rows = paragraph(words("one two three\nfour five six"), 70, hang=1.5)
        firsts = [row for row in rows if row.text.startswith(("one", "four"))]
        assert [place(row)[0] for row in firsts] == [50, 50]
        others = [row for row in rows if row not in firsts]
        assert others
        assert {place(row)[0] for row in others} == {80}
        assert all(measure_setting(row)[0] <= 40 for row in others if " " in row.text)

    def test_an_indent_moves_in_the_first(self) -> None:
        """The first row starts in and has that much less room."""
        rows = paragraph(words(), 300, indent=2)
        assert [place(row)[0] for row in rows[:2]] == [90, 50]
        assert measure_setting(rows[0])[0] <= 260

    @pytest.mark.parametrize(("align", "share"), [("middle", 0.5), ("end", 1.0)])
    def test_rows_are_held_by_their_middle_or_their_end(self, align: str, share: float) -> None:
        """Each row is about the anchor, or ends at it, whatever its width."""
        rows = paragraph(words(align=align), 300)
        assert {row.align for row in rows} == {"start"}
        for row in rows:
            assert place(row)[0] + share * measure_setting(row)[0] == pytest.approx(50)

    def test_a_blank_line_is_a_gap(self) -> None:
        """Two newlines leave a row's room and lay nothing in it."""
        rows = paragraph(words("one\n\ntwo"), 300, leading=1)
        assert [(row.text, place(row)[1]) for row in rows] == [("one", 100), ("two", 140)]

    def test_a_word_too_wide_has_a_row_to_itself(self) -> None:
        """Nothing is broken and nothing is lost."""
        rows = paragraph(words("at Grasmere we"), 30)
        assert [row.text for row in rows] == ["at", "Grasmere", "we"]

    def test_a_word_space_leaves_room_for_fewer_words(self) -> None:
        """The rows are wrapped by the width the words are written at."""
        near, wide = (paragraph(words(word_space=w), 300) for w in (0, 1))
        assert len(wide) > len(near)
        assert all(measure_setting(row)[0] <= 300 for row in wide)

    def test_every_row_is_the_pattern_s(self) -> None:
        """All but the text and the place is carried to each."""
        pattern = words(tracking=0.05, word_space=0.2, ink="#334455", slant=0.1)
        for row in paragraph(pattern, 300):
            assert replace(row, text=pattern.text, anchor=pattern.anchor) == pattern

    @settings(max_examples=60, deadline=None)
    @given(
        text=st.lists(st.text("aegm", min_size=1, max_size=9), max_size=14).map(" ".join),
        width=st.integers(5, 400),
    )
    def test_any_text_keeps_its_words(self, text: str, width: int) -> None:
        """For any words and width, all are there in order, and a row too wide is one word."""
        rows = paragraph(words(text), width)
        assert " ".join(row.text for row in rows) == text
        for row in rows:
            assert measure_setting(row)[0] <= width or " " not in row.text

    @pytest.mark.parametrize(
        ("pattern", "how", "says"),
        [
            (Setting("a", 20, path=[(0, 0), (9, 0)]), {}, "on an anchor"),
            (words(lines=("a",)), {}, "no lines"),
            (words(), {"width": 0}, "over 0"),
            (words(), {"leading": 0}, "over 0"),
            (words(align="middle"), {"hang": 1}, "flush left"),
            (words(align="end"), {"indent": 1}, "flush left"),
        ],
        ids=["path", "lines", "width", "leading", "hang", "indent"],
    )
    def test_what_is_no_paragraph_is_refused(
        self, pattern: Setting, how: dict[str, float], says: str
    ) -> None:
        """The message says what is wrong with it."""
        with pytest.raises(ValueError, match=says):
            paragraph(pattern, **{"width": 300, **how})


class TestMixedLine:
    """Pieces set end to end."""

    def test_the_whole_line_is_held_where_the_first_piece_is(self) -> None:
        """Three pieces of three sizes meet end to end, and their middle is on the anchor."""
        line = mixed_line(
            [
                FIRST,
                replace(FIRST, text="Denmark", size=30, small_caps=True),
                replace(FIRST, text=" in 1780", face="engraver-italic"),
            ]
        )
        ends = [place(piece)[0] + measure_setting(piece)[0] for piece in line]
        for end, piece in zip(ends, line[1:], strict=False):
            assert place(piece)[0] == pytest.approx(end)
        assert (place(line[0])[0] + ends[-1]) / 2 == pytest.approx(300)
        assert {place(piece)[1] for piece in line} == {60}
        assert {piece.align for piece in line} == {"start"}

    def test_a_space_between_letterspaced_pieces_is_kept(self) -> None:
        """Each piece is followed by its own letters' spacing, but not the last."""
        first = replace(FIRST, align="end", tracking=0.5, text="ab")
        one, two = mixed_line([first, replace(first, text="cd")])
        assert place(two)[0] - place(one)[0] == pytest.approx(measure_setting(one)[0] + 12)
        assert place(two)[0] + measure_setting(two)[0] == pytest.approx(300)

    def test_no_pieces_are_no_line(self) -> None:
        """Nothing given is nothing back."""
        assert mixed_line([]) == ()

    @pytest.mark.parametrize(
        ("pieces", "says"),
        [
            ([FIRST, replace(FIRST, lines=("a", "b"))], "no lines"),
            ([replace(FIRST, anchor=None, path=[(0, 0), (9, 0)])], "from an anchor"),
            ([FIRST, replace(FIRST, anchor=None, path=[(0, 0), (9, 0)])], "from an anchor"),
        ],
        ids=["lines", "first-on-a-path", "later-on-a-path"],
    )
    def test_a_piece_that_is_no_piece_is_refused(self, pieces: list[Setting], says: str) -> None:
        """A block of rows and a text on a path are not part of a line."""
        with pytest.raises(ValueError, match=says):
            mixed_line(pieces)
