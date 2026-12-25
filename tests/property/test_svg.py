"""Properties of the SVG reader: curves within tolerance, equal spellings, no crash on noise."""

import math
import string
from itertools import pairwise

import pytest
from fontTools.misc.transform import Identity
from hypothesis import given
from hypothesis import strategies as st

from pyntpot.ink.flatten import arc, cubic
from pyntpot.ink.polyline import Point, foot_on
from pyntpot.ink.svg_grammar import path_data
from pyntpot.ink.svg_outline import OUTLINES, LinePen

from support.properties import UNTIMED

COORD = st.integers(-200, 200).map(float)
POINT = st.tuples(COORD, COORD)
TOLERANCE = st.sampled_from([0.05, 0.3, 2.0])
RADIUS = st.integers(1, 200).map(float)


def drawn(d: str, tolerance: float = 0.1) -> list[list[Point]]:
    """A path's lines, in its own units."""
    pen = LinePen(Identity, tolerance)
    OUTLINES["path"]({"d": d}, pen)
    return pen.lines()


def bezier(ps: tuple[Point, ...], t: float) -> Point:
    """A point of a Bezier curve, by de Casteljau's construction."""
    pts = list(ps)
    while len(pts) > 1:
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in pairwise(pts)]
    return pts[0]


class TestFlattening:
    """No point of a curve is further than the tolerance from its segments."""

    @UNTIMED
    @given(ps=st.tuples(POINT, POINT, POINT, POINT), tolerance=TOLERANCE)
    def test_a_cubic_stays_in_tolerance(self, ps: tuple[Point, ...], tolerance: float) -> None:
        """Every sampled point of a cubic is within the tolerance of the line."""
        line = [ps[0], *cubic(*ps, tolerance)]
        assert line[-1] == ps[3]
        for i in range(41):
            assert foot_on(bezier(ps, i / 40), line)[0] <= tolerance * (1 + 1e-9)

    @UNTIMED
    @given(
        ends=st.tuples(POINT, POINT),
        radii=st.tuples(RADIUS, RADIUS),
        turn=st.integers(-180, 180),
        flags=st.tuples(st.booleans(), st.booleans()),
        tolerance=TOLERANCE,
    )
    def test_an_arc_stays_in_tolerance(
        self,
        ends: tuple[Point, Point],
        radii: tuple[float, float],
        turn: int,
        flags: tuple[bool, bool],
        tolerance: float,
    ) -> None:
        """A coarse arc is within its tolerance of the same arc cut a thousand times finer."""
        large, sweep = flags
        coarse = [ends[0], *arc(ends, radii, turn, tolerance, large=large, sweep=sweep)]
        fine = arc(ends, radii, turn, tolerance / 1000, large=large, sweep=sweep)
        for point in fine[:: max(len(fine) // 60, 1)]:
            assert foot_on(point, coarse)[0] <= tolerance * 1.01


class TestSpellings:
    """Two spellings of one path draw one line."""

    @UNTIMED
    @given(start=POINT, steps=st.lists(st.tuples(POINT, POINT, POINT), min_size=1, max_size=5))
    def test_relative_and_absolute_curves_agree(
        self, start: Point, steps: list[tuple[Point, Point, Point]]
    ) -> None:
        """A path of `c` steps is the path of `C` steps to the same whole-number points."""
        relative = absolute = f"M {start[0]} {start[1]}"
        at = start
        for step in steps:
            relative += "c" + " ".join(f"{x} {y}" for x, y in step)
            absolute += "C" + " ".join(f"{at[0] + x} {at[1] + y}" for x, y in step)
            at = (at[0] + step[2][0], at[1] + step[2][1])
        assert drawn(relative) == drawn(absolute)

    @UNTIMED
    @given(ps=st.lists(POINT, min_size=2, max_size=8), closed=st.booleans())
    def test_a_poly_is_the_path_through_its_points(self, ps: list[Point], closed: bool) -> None:
        """`polyline` and `polygon` draw what `M`, `L` and `Z` do."""
        pen = LinePen(Identity, 0.1)
        points = " ".join(f"{x},{y}" for x, y in ps)
        OUTLINES["polygon" if closed else "polyline"]({"points": points}, pen)
        assert pen.lines() == drawn(f"M {points} {'Z' if closed else ''}")


class TestNoise:
    """Path data of any kind draws finite lines or raises `ValueError`."""

    @UNTIMED
    @given(
        text=st.text(alphabet="MmLlHhVvCcSsQqTtAaZz0123456789.-+eE, \n" + string.punctuation[:4])
        | st.lists(st.sampled_from([*"MLHVCSQTAZmlhvcsqtaz", *"0011", "9e307", "-3.5", "1e-320"]))
        .map(" ".join)
        .map("M 0 0 ".__add__)
    )
    def test_any_text_is_read_or_refused(self, text: str) -> None:
        """No other exception leaves the reader, and no point is infinite."""
        try:
            lines = drawn(text, 1.0)
        except ValueError:
            return
        assert all(math.isfinite(v) for line in lines for point in line for v in point)
        assert all(len(line) >= 2 for line in lines)

    @UNTIMED
    @given(values=st.lists(st.floats(allow_nan=False, allow_infinity=False), min_size=1))
    def test_every_number_survives_being_written_out(self, values: list[float]) -> None:
        """Checked path data holds each number exactly."""
        text = "M 0 0 H " + " ".join(repr(v) for v in values)
        assert [float(v) for v in path_data(text).split()[4:]] == pytest.approx(
            values, rel=0, abs=0
        )
