"""Tests for the hand's glyph streams: each glyph draws from a generator of its own."""

import functools
from typing import override

import pytest

from pyntpot.ink.polyline import Point
from pyntpot.letters.font import Glyph, OutlineFont
from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle

#: A straight synthetic line a name could be written along, in display pixels.
LINE = tuple((10.0 + 8.0 * i, 60.0) for i in range(30))

#: A sloping line, so a name along it is turned off the horizontal.
SLOPE = tuple((10.0 + 8.0 * i, 60.0 + 3.0 * i) for i in range(30))

#: One name along a line and one wrapped flat block, the two ways a setting is written.
SETTINGS = {
    "along": Setting("Grasmere", 14.0, path=LINE),
    "flat": Setting("Newlands Valley", 14.0, anchor=(100.0, 60.0), lines=("Newlands", "Valley")),
}


class _OneGlyphAltered(OutlineFont):
    """The vendored face with one extra stroke on one character, and nothing else changed."""

    def __init__(self, altered: str) -> None:
        """Open the vendored face and remember which character is altered."""
        super().__init__()
        self.altered = altered

    @override
    def glyph(self, ch: str) -> Glyph:
        """The face's own glyph, with a short extra stroke when it is the altered one."""
        got = super().glyph(ch)
        if ch != self.altered:
            return got
        return Glyph(ch, got.advance, [*got.paths, [(0.1, 0.1), (0.2, 0.3), (0.3, 0.2)]])


@pytest.fixture(scope="module")
def hand() -> Hand:
    """The default hand, opened once: its face is loaded and never changes."""
    return Hand(FaceStyle(), HandStyle())


@functools.cache
def _altered_font(altered: str) -> OutlineFont:
    """The altered face, opened once and kept, as `letters.font.load` keeps the real one."""
    return _OneGlyphAltered(altered)


def _altered_hand(altered: str) -> Hand:
    """A hand of its own whose face has one character altered."""
    opened = Hand(FaceStyle(), HandStyle())
    opened.font = _altered_font(altered)
    return opened


def _by_glyph(hand: Hand, setting: Setting, marks: list[Mark]) -> list[tuple[str, list[Mark]]]:
    """The marks of one written setting, grouped a glyph, in the order written."""
    out: list[tuple[str, list[Mark]]] = []
    at = 0
    for row in setting.lines or (setting.text,):
        for ch, _pen_x, _adv, paths in hand.font.run(row, setting.size, setting.tracking):
            out.append((ch, marks[at : at + len(paths)]))
            at += len(paths)
    assert at == len(marks)
    return out


class TestAGlyphHasItsOwnStream:
    """A glyph's draws are its own, so changing one glyph moves that glyph only."""

    @pytest.mark.parametrize("how", ["along", "flat"], ids=["along", "flat"])
    def test_an_altered_glyph_leaves_every_other_glyph_where_it_was(
        self, hand: Hand, how: str
    ) -> None:
        """An extra stroke on `a` leaves the marks of every other glyph identical."""
        setting = SETTINGS[how]
        altered = _altered_hand("a")
        plain = _by_glyph(hand, setting, hand.write(setting, hand.generator(7)))
        changed = _by_glyph(altered, setting, altered.write(setting, altered.generator(7)))
        assert [ch for ch, _marks in plain] == [ch for ch, _marks in changed]
        for (ch, before), (_ch, after) in zip(plain, changed, strict=True):
            if ch == "a":
                assert after[: len(before)] == before
                assert len(after) == len(before) + 1
            else:
                assert after == before

    @pytest.mark.parametrize("how", ["along", "flat"], ids=["along", "flat"])
    def test_an_altered_glyph_leaves_the_generator_where_it_was(self, hand: Hand, how: str) -> None:
        """What the caller draws after a name does not depend on the name's glyphs."""
        altered = _altered_hand("a")
        one, two = hand.generator(7), altered.generator(7)
        hand.write(SETTINGS[how], one)
        altered.write(SETTINGS[how], two)
        assert one.normal() == two.normal()

    @pytest.mark.parametrize(
        ("how", "count", "first", "last"),
        [
            ("along", 14, (16.0432218, 59.2946947), (54.6154075, 56.4550144)),
            ("flat", 26, (100.9297662, 59.8287769), (129.4205756, 73.3185283)),
        ],
        ids=["along", "flat"],
    )
    def test_the_first_and_last_points_of_a_name_are_pinned(
        self, hand: Hand, how: str, count: int, first: Point, last: Point
    ) -> None:
        """Seed 7 writes each setting with the pinned pen tilt, first point and last point."""
        marks = hand.write(SETTINGS[how], hand.generator(7))
        assert len(marks) == count
        assert marks[0].pen == pytest.approx(-0.1257856582)
        assert marks[0].pts[0] == pytest.approx(first)
        assert marks[-1].pts[-1] == pytest.approx(last)

    @pytest.mark.parametrize(
        ("setting", "longest", "middle", "last_middle"),
        [
            (
                Setting("Grasmere", 14.0, path=SLOPE, tracking=0.1),
                5,
                (27.8677243, 60.8582831),
                (62.9781971, 74.4064504),
            ),
            (
                Setting(
                    "Newlands Valley",
                    14.0,
                    anchor=(100.0, 60.0),
                    lines=("Newlands", "Valley"),
                    align="end",
                    tracking=0.1,
                ),
                8,
                (74.5363922, 53.4806552),
                (97.6961352, 73.1825587),
            ),
        ],
        ids=["along a slope", "flat, tracked, flush right"],
    )
    def test_the_middle_of_a_wandered_stroke_is_pinned(
        self, hand: Hand, setting: Setting, longest: int, middle: Point, last_middle: Point
    ) -> None:
        """Seed 7 puts the middle point of the longest stroke and of the last stroke where pinned."""
        marks = hand.write(setting, hand.generator(7))
        assert max(range(len(marks)), key=lambda i: len(marks[i].pts)) == longest
        assert marks[longest].pts[len(marks[longest].pts) // 2] == pytest.approx(middle)
        assert marks[-1].pts[len(marks[-1].pts) // 2] == pytest.approx(last_middle)

    def test_a_name_along_a_line_is_written_past_its_space(self, hand: Hand) -> None:
        """Wind Hill along a line has the marks of both words, the second after the first."""
        whole = hand.write(Setting("Wind Hill", 14.0, path=LINE), hand.generator(7))
        first = hand.write(Setting("Wind", 14.0, path=LINE), hand.generator(7))
        assert len(whole) > len(first)
        assert max(x for x, _y in whole[-1].pts) > max(x for m in first for x, _y in m.pts) + 14.0

    def test_a_repeated_letter_is_drawn_differently_each_time(self, hand: Hand) -> None:
        """The two `e`s of Grasmere, each moved to its own pen position, are not the same strokes."""
        setting = Setting("Grasmere", 14.0, anchor=(0.0, 0.0), align="start")
        glyphs = _by_glyph(hand, setting, hand.write(setting, hand.generator(7)))
        runs = hand.font.run(setting.text, setting.size)
        shapes = [
            [[(round(x - pen_x, 6), round(y, 6)) for x, y in mark.pts] for mark in marks]
            for (ch, marks), (_ch, pen_x, _adv, _paths) in zip(glyphs, runs, strict=True)
            if ch == "e"
        ]
        assert len(shapes) == 2
        assert shapes[0] != shapes[1]

    def test_the_same_letters_on_two_rows_are_drawn_differently(self, hand: Hand) -> None:
        """Two rows of the same letters differ by more than the leading between them."""
        setting = Setting("Lyn Lyn", 14.0, anchor=(0.0, 0.0), align="start", lines=("Lyn", "Lyn"))
        marks = hand.write(setting, hand.generator(7))
        half = len(marks) // 2
        gaps = {
            round(low.pts[0][1] - high.pts[0][1], 6)
            for high, low in zip(marks[:half], marks[half:], strict=True)
        }
        assert len(gaps) > 1

    def test_a_tracked_name_keeps_each_glyphs_own_shape(self, hand: Hand) -> None:
        """Tracking moves the glyphs apart and changes no glyph's own strokes."""
        tight = Setting("Grasmere", 14.0, path=LINE)
        loose = Setting("Grasmere", 14.0, path=LINE, tracking=0.2)
        shapes = []
        for setting in (tight, loose):
            glyphs = _by_glyph(hand, setting, hand.write(setting, hand.generator(7)))
            runs = hand.font.run(setting.text, setting.size, setting.tracking)
            shapes.append(
                [
                    [[(round(x - pen_x, 6), round(y, 6)) for x, y in mark.pts] for mark in marks]
                    for (_c, marks), (_ch, pen_x, _adv, _paths) in zip(glyphs, runs, strict=True)
                ]
            )
        assert shapes[0] == shapes[1]
