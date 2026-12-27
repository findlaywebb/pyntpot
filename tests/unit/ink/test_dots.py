"""A dot: a line of no length whose ends are round or square, read, painted and written."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from pyntpot.ink import (
    Colour,
    Handling,
    Looseness,
    Pen,
    Recipe,
    Shape,
    Variation,
    brush_from_id,
    paint_by_recipe,
    paint_drawing,
    write_svg,
)
from pyntpot.ink.stroke_dashing import inked_lines

from support.svg import read_body

W, H = 100, 100
AT = (50.0, 40.0)
DOT = Shape(lines=[[AT, AT]], stroke=Colour("#203050"), stroke_width=10.0, cap="round")
LOOSE = Looseness(sway_px=1.0, tremor_px=0.4, shift_px=1.0, ends_px=2.0, pull_px=40, again=1.0)


def ink_of(picture: np.ndarray, bare: np.ndarray) -> tuple[float, float, float]:
    """Where the middle of what was painted is, and how many pixels it covers."""
    ys, xs = np.nonzero(np.abs(picture - bare).max(axis=2) > 0.15)
    return float(xs.mean()), float(ys.mean()), len(xs)


class TestReading:
    """What the reader keeps of a line that goes nowhere."""

    @pytest.mark.parametrize("cap", ["round", "square"])
    @pytest.mark.parametrize(
        "element",
        [
            '<path d="M50 40h0"',
            '<path d="M50 40z"',
            '<path d="M50 40C50 40 50 40 50 40"',
            '<path d="M50 40A9 9 0 0 0 50 40"',
            '<line x1="50" y1="40" x2="50" y2="40"',
            '<polyline points="50 40 50 40"',
            '<polygon points="50 40"',
        ],
        ids=["h", "z", "C", "A", "line", "polyline", "polygon"],
    )
    def test_a_line_of_no_length_is_a_dot(self, tmp_path: Path, element: str, cap: str) -> None:
        """Whatever draws it, it is its one point twice over where it has a cap to be seen by."""
        (dot,) = read_body(tmp_path, f'{element} stroke="red" stroke-linecap="{cap}"/>')
        assert dot.lines == [[AT, AT]]
        assert dot.cap == cap

    @pytest.mark.parametrize(
        "body",
        [
            '<path d="M50 40h0" stroke="red"/>',
            '<path d="M50 40h0" stroke-linecap="round"/>',
            '<path d="M50 40" stroke="red" stroke-linecap="round"/>',
            '<path d="M50 40h0" stroke="red" stroke-linecap="round" stroke-dasharray="6"/>',
            '<circle cx="50" cy="40" stroke="red" stroke-linecap="round"/>',
            '<rect x="50" y="40" stroke="red" stroke-linecap="round"/>',
        ],
        ids=["a butt cap", "no stroke", "a moveto alone", "dashes", "no radius", "no size"],
    )
    def test_what_shows_nothing_is_left_out(self, tmp_path: Path, body: str) -> None:
        """A dot has a cap, a stroke and something that drew it, and is not cut to dashes."""
        assert read_body(tmp_path, body) == []

    def test_dots_stand_among_lines(self, tmp_path: Path) -> None:
        """In the order they are drawn in, and a gradient that fills the shape is measured by them."""
        ramp = '<linearGradient id="r"><stop/><stop offset="1" stop-color="red"/></linearGradient>'
        body = '<path d="M9 9V29H29zM50 40zM60 60" fill="url(#r)" stroke="red" stroke-linecap="round"/>'
        (shape,) = read_body(tmp_path, ramp + body)
        assert [len(line) for line in shape.lines] == [4, 2]
        assert shape.gradient is not None


class TestPainting:
    """What each thing that draws a stroke makes of a dot."""

    @pytest.mark.parametrize("cap", ["round", "square"])
    @pytest.mark.parametrize("pen", ["MAJ6-e", "RIV6-a"])
    def test_plainly(self, pen: str, cap: str) -> None:
        """A dot about as wide as its stroke lies where it is said to."""
        bare = paint_drawing([], w=W, h=H)
        x, y, much = ink_of(paint_drawing([replace(DOT, cap=cap)], w=W, h=H, pen=pen), bare)
        assert (x, y) == pytest.approx(AT, abs=2)
        assert 25 < much < 150

    @pytest.mark.parametrize("brush", ["pointed", "ruling", "pencil", "crayon", "MAJ6-e"])
    @pytest.mark.parametrize(
        ("said", "whole"),
        [
            ({}, {}),
            ({"loose_line": LOOSE}, {}),
            ({"vary": Variation(turn_deg=20, scale=0.1, bend_deg=20, form=0.05)}, {}),
            ({}, {"warp_px": 3.0}),
        ],
        ids=["as it is", "loosely", "varied", "warped"],
    )
    def test_by_a_recipe(self, brush: str, said: dict[str, Any], whole: dict[str, Any]) -> None:
        """The same, with any pen or brush, however it is moved."""
        recipe = Recipe(parts={"*": Handling(brush=brush, **said)}, **whole)
        bare = paint_by_recipe([], recipe, w=W, h=H)
        x, y, much = ink_of(paint_by_recipe([DOT], recipe, w=W, h=H), bare)
        assert (x, y) == pytest.approx(AT, abs=6)
        assert 20 < much < 180

    def test_as_a_line_as_long_as_it_is_wide(self) -> None:
        """A brush and a caller's function are given a level line, and a wet pen, round itself, a point."""
        level = [[(45, 40), (55, 40)]]
        narrow = replace(DOT, stroke_width=1.0)
        brush, _ = brush_from_id("MAJ6-e", 5.0)
        given = [inked_lines(DOT, point) for point in (None, brush, Pen(width_px=10.0))]
        assert [np.array(lines).tolist() for lines in given[:2]] == [np.array(level).tolist()] * 2
        assert np.ptp(given[2][0], axis=0).tolist() == [0, 0]
        assert inked_lines(narrow, brush)[0].tolist() == [[48.75, 40], [51.25, 40]]

    def test_a_dot_with_a_flat_end_is_as_it_was(self) -> None:
        """A shape made with one is left to what draws it, as every line without dashes is."""
        (line,) = inked_lines(replace(DOT, cap="butt"), None)
        assert line.tolist() == [[*AT], [*AT]]


@pytest.mark.parametrize("cap", ["round", "square"])
def test_a_dot_is_written_and_read_back(tmp_path: Path, cap: str) -> None:
    """Alone, and between lines."""
    lines = [[(5.0, 5.0), (9.0, 5.0)], [AT, AT], [(5.0, 9.0), (9.0, 9.0), (9.0, 12.0), (5.0, 9.0)]]
    shapes = [replace(DOT, cap=cap), replace(DOT, cap=cap, lines=lines)]
    path = tmp_path / "dots.svg"
    write_svg(shapes, path, w=W, h=H)
    body = path.read_text().split("\n", 1)[1].removesuffix("</svg>\n")
    assert read_body(tmp_path, body) == shapes
