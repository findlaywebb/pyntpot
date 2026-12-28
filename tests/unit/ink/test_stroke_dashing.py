"""Dashed strokes: which lines are drawn for each dash, with a pen's round point and with a brush."""

import math

import pytest

from pyntpot.ink import Colour, Pen, Shape, brush_from_id
from pyntpot.ink.placing import placed
from pyntpot.ink.stroke_dashing import inked_lines

from support.svg import read_body

BRUSH = brush_from_id("MAJ6-e", 2.0)[0]
NIB = Pen(width_px=4.0)


def ruled(cap="butt", dashes=(10.0, 20.0), start=0.0, length=100.0):
    """A level line 4 pixels wide."""
    return Shape(
        lines=[[(0.0, 5.0), (length, 5.0)]],
        stroke=Colour("#000000"),
        stroke_width=4.0,
        dashes=dashes,
        dash_start=start,
        cap=cap,
    )


def spans(shape, point=None, scale=1.0):
    """Where each line that is drawn starts and stops, across."""
    lines = inked_lines(shape, point, scale=scale)
    return [(round(line[0][0], 6), round(line[-1][0], 6)) for line in lines]


class TestSpans:
    """Where a dash is, by its cap and by what draws it."""

    @pytest.mark.parametrize(
        ("shape", "point", "found"),
        [
            (ruled(dashes=()), None, [(0, 100)]),
            (ruled(), None, [(0, 10), (30, 40), (60, 70), (90, 100)]),
            (ruled(start=5), None, [(0, 5), (25, 35), (55, 65), (85, 95)]),
            (ruled(start=-5), None, [(5, 15), (35, 45), (65, 75), (95, 100)]),
            (ruled("round"), None, [(0, 12), (28, 42), (58, 72), (88, 100)]),
            (ruled("square"), None, [(0, 12), (28, 42), (58, 72), (88, 100)]),
            (ruled(), NIB, [(2, 8), (32, 38), (62, 68), (92, 98)]),
            (ruled("round"), NIB, [(0, 10), (30, 40), (60, 70), (90, 100)]),
            (ruled("round"), BRUSH, [(0, 12), (28, 42), (58, 72), (88, 100)]),
            (ruled("round", (0.0, 25.0)), NIB, [(0, 0), (25, 25), (50, 50), (75, 75), (100, 100)]),
            (ruled("butt", (0.0, 25.0)), NIB, []),
            (ruled("butt", (0.0, 5.0, 10.0, 15.0)), None, [(5, 15), (35, 45), (65, 75), (95, 100)]),
            (
                ruled("butt", (1.0, 24.0), start=-9.5),
                BRUSH,
                [(8.75, 11.25), (33.75, 36.25), (58.75, 61.25), (83.75, 86.25)],
            ),
            (ruled(dashes=(30.0,)), None, [(0, 30), (60, 90)]),
        ],
        ids=[
            "whole",
            "butt",
            "begun",
            "held off",
            "round",
            "square",
            "nib",
            "round nib",
            "round brush",
            "dots",
            "no dots",
            "a dash of nothing",
            "least of a brush",
            "one length",
        ],
    )
    def test_where_each_dash_is(self, shape, point, found):
        """Every line starts and stops at its pinned place."""
        assert spans(shape, point) == found

    def test_dashes_that_meet_are_one(self):
        """Caps wider than a gap close it: the short gaps go and the long ones stay."""
        shape = ruled("square", (10.0, 3.0, 10.0, 27.0))
        assert spans(shape) == [(0, 25), (48, 75), (98, 100)]

    @pytest.mark.parametrize(
        "dashes", [(10.0, 4.0), (10.0, 0.0), (5.0, 1.0, 8.0, 2.0)], ids=["just", "no gap", "two"]
    )
    def test_dashes_that_all_meet_are_the_line(self, dashes):
        """With no gap left the line is whole, at whatever place it started."""
        assert spans(ruled("round", dashes, start=3.0)) == [(0, 100)]

    def test_the_last_dash_may_meet_the_first_of_the_next(self):
        """The gap that closes is the pattern's last, and the one before it stays."""
        shape = ruled("round", (10.0, 20.0, 10.0, 3.0))
        assert spans(shape) == [(0, 12), (28, 55), (71, 98)]

    def test_the_dashes_between_those_that_meet_stay(self):
        """Of three dashes the last runs into the first of the next round, and the second is drawn."""
        shape = ruled("round", (10.0, 20.0, 10.0, 20.0, 10.0, 3.0))
        assert spans(shape) == [(0, 12), (28, 42), (58, 85)]

    @pytest.mark.parametrize(("cap", "found"), [("butt", (0, 0)), ("round", (-2, 2))])
    def test_a_line_of_no_length_reaches_as_far_as_its_cap(self, cap, found):
        """A brush draws a level line across a round dot, and is given a butt one as it is."""
        assert spans(ruled(cap, dashes=(), length=0.0), BRUSH) == [found]

    def test_a_proof_has_the_same_dashes(self):
        """At half the scale a full-size nib reaches half as many render pixels."""
        half = placed([ruled("butt")], scale=0.5)[0]
        assert (half.dashes, half.stroke_width) == ((5.0, 10.0), 2.0)
        assert spans(half, NIB, scale=0.5) == [(1, 4), (16, 19), (31, 34), (46, 49)]


class TestReading:
    """Dashes as an SVG file has them."""

    @pytest.mark.parametrize(
        ("attributes", "dashes", "start", "cap"),
        [
            ("", (), 0.0, "butt"),
            ('stroke-dasharray="4 2"', (4, 2), 0.0, "butt"),
            ('stroke-dasharray=" 4, 2px ,1 " stroke-dashoffset="-3"', (4, 2, 1), -3.0, "butt"),
            ('style="stroke-dasharray:0 5;stroke-linecap:round"', (0, 5), 0.0, "round"),
            ('stroke-dasharray="0 0" stroke-dashoffset="2"', (), 0.0, "butt"),
            ('stroke-linecap="square" stroke-dasharray="none"', (), 0.0, "square"),
        ],
    )
    def test_the_pattern(self, tmp_path, attributes, dashes, start, cap):
        """Each comes to its pinned lengths, start and cap; all zeros is a whole line."""
        (shape,) = read_body(tmp_path, f'<path d="M 0 0 h 9" stroke="red" {attributes}/>')
        assert (shape.dashes, shape.dash_start, shape.cap) == (dashes, start, cap)

    def test_lengths_are_scaled_as_the_width_is(self, tmp_path):
        """Under a stretch of 2 by 8 all of them are 4 times as long."""
        (shape,) = read_body(
            tmp_path,
            '<g transform="scale(2 8)" stroke="red" stroke-dasharray="3 1" stroke-dashoffset="1">'
            '<path d="M 0 0 h 9"/></g>',
        )
        assert shape.stroke_width == pytest.approx(4)
        assert shape.dashes == pytest.approx((12, 4))
        assert shape.dash_start == pytest.approx(4)
        assert math.isclose(shape.lines[0][1][0], 18)


class TestOpacity:
    """How opaque a fill and a stroke come to be."""

    @pytest.mark.parametrize(
        ("attributes", "fill", "stroke"),
        [
            ("", 1.0, 1.0),
            ('opacity="0.5"', 0.5, 0.5),
            ('opacity="50%" fill-opacity=".5" stroke-opacity="2"', 0.25, 0.5),
            ('style="opacity:.5" stroke="#ff000033"', 0.5, 0.1),
            ('fill="rgba(0, 0, 0, 0.2)"', 0.2, 1.0),
            ('fill="rgb(0 0 0 / 20%)" opacity="0.5"', 0.1, 0.5),
            ('fill="hsla(120, 100%, 50%, 1)"', 1.0, 1.0),
            ('fill="rgba(0, 0, 0, 255)"', 1.0, 1.0),
        ],
    )
    def test_every_opacity_counts(self, tmp_path, attributes, fill, stroke):
        """A shape's own, its paint's and its colour's are multiplied, each held to 0 to 1."""
        given = attributes if "stroke=" in attributes else f'stroke="red" {attributes}'
        (shape,) = read_body(tmp_path, f'<path d="M 0 0 h 9 v 9" {given}/>')
        assert (shape.fill_opacity, shape.stroke_opacity) == pytest.approx((fill, stroke))

    def test_a_groups_comes_down_to_each_shape(self, tmp_path):
        """Half of half is a quarter; `inherit` is not needed."""
        (shape,) = read_body(
            tmp_path, '<g opacity=".5"><g opacity=".5"><path d="M 0 0 h 9 v 9"/></g></g>'
        )
        assert shape.fill_opacity == 0.25

    def test_what_cannot_be_seen_is_not_there(self, tmp_path):
        """A fill and a stroke at 0 are no fill and no stroke, and a shape of neither is left out."""
        (line,) = read_body(tmp_path, '<path d="M 0 0 h 9" stroke="red" fill-opacity="0"/>')
        assert (line.fill, line.stroke) == (None, "#ff0000")
        assert read_body(tmp_path, '<path d="M 0 0 h 9 v 9" stroke="red" opacity="0"/>') == []
