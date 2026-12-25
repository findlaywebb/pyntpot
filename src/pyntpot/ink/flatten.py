"""Curves as straight segments: a cubic Bezier and an elliptical arc within a tolerance.

Key functions: `cubic` and `arc`, each returning the points after a curve's start, the last
of them the curve's own end; `MAX_POINTS`, the most points either will make.

Each cuts its curve evenly in the parameter, into as few pieces as hold the bound: a chord
over a step `s` stands off its curve by at most `s * s / 8` times the curve's largest second
derivative. It knows no units, and the tolerance is in the curve's own. It fits no curve
through points (`pyntpot.ink.curves` does) and thins no line (`pyntpot.ink.polyline` does).

Invariants: no point of the curve is further than the tolerance from the segments returned;
the last point is the end given, exactly.
"""

import math

from pyntpot.ink.polyline import Point

MAX_POINTS = 1_000_000
"""The most points one curve is cut into: a curve that needs more is refused."""

_QUARTER = math.pi / 2


def cubic(p0: Point, p1: Point, p2: Point, p3: Point, tolerance: float) -> list[Point]:
    """The points after `p0` of a cubic Bezier, ending on `p3`.

    Args:
        p0: The curve's start.
        p1: The first control point.
        p2: The second control point.
        p3: The curve's end.
        tolerance: The furthest the curve may stand off the segments, above 0.

    Returns:
        At least one point; the last is `p3`.

    Raises:
        ValueError: When the curve needs more than `MAX_POINTS` points, or is not finite.
    """
    bend = 6 * max(
        math.hypot(p0[0] - 2 * p1[0] + p2[0], p0[1] - 2 * p1[1] + p2[1]),
        math.hypot(p1[0] - 2 * p2[0] + p3[0], p1[1] - 2 * p2[1] + p3[1]),
    )
    n = _pieces(bend, tolerance)
    out: list[Point] = []
    for i in range(1, n):
        t = i / n
        u = 1 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        out.append(
            (
                a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1],
            )
        )
    return [*out, p3]


def arc(
    ends: tuple[Point, Point],
    radii: tuple[float, float],
    rotation: float,
    tolerance: float,
    *,
    large: bool,
    sweep: bool,
) -> list[Point]:
    """The points after the start of an elliptical arc, given as SVG gives one.

    An arc with a zero radius is the straight line to its end, one that ends where it
    starts is nothing, and radii too small to reach are scaled up until they do.

    Args:
        ends: The arc's start and end.
        radii: The ellipse's two radii; their signs are ignored.
        rotation: The turn of the ellipse's first axis, in degrees from x towards y.
        tolerance: The furthest the arc may stand off the segments, above 0.
        large: Take the longer way round.
        sweep: Turn from x towards y: clockwise where y runs down.

    Returns:
        The points; the last is the arc's end. Empty when the two ends are one point.

    Raises:
        ValueError: When the arc needs more than `MAX_POINTS` points, or is not finite.
    """
    start, end = ends
    if start == end:
        return []
    rx, ry = abs(radii[0]), abs(radii[1])
    if rx == 0 or ry == 0:
        return [end]
    cos, sin = math.cos(math.radians(rotation)), math.sin(math.radians(rotation))
    # The start as seen from the chord's middle, on the ellipse's own axes and in its radii:
    # there the ellipse is the unit circle and the end is the same vector reversed.
    hx, hy = (start[0] - end[0]) / 2, (start[1] - end[1]) / 2
    ux, uy = (cos * hx + sin * hy) / rx, (cos * hy - sin * hx) / ry
    half = math.hypot(ux, uy)
    if half == 0:  # radii so long that the arc is its chord
        return [end]
    if half > 1:
        rx, ry, ux, uy = rx * half, ry * half, ux / half, uy / half
        half = 1.0
    # The centre stands off the chord's middle at a right angle to it.
    off = math.sqrt(max(1 - half * half, 0.0)) / half * (-1 if large == sweep else 1)
    cx, cy = off * uy, -off * ux
    first = math.atan2(uy - cy, ux - cx)
    turn = (math.atan2(-uy - cy, -ux - cx) - first) % math.tau
    if not sweep:
        turn -= math.tau
    n = max(_pieces(max(rx, ry) * turn * turn, tolerance), math.ceil(abs(turn) / _QUARTER - 1e-9))
    mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
    out: list[Point] = []
    for i in range(1, n):
        angle = first + turn * i / n
        x, y = rx * (cx + math.cos(angle)), ry * (cy + math.sin(angle))
        out.append((mx + cos * x - sin * y, my + sin * x + cos * y))
    return [*out, end]


def _pieces(bend: float, tolerance: float) -> int:
    """How many even pieces keep a curve of this largest second derivative in tolerance."""
    pieces = math.sqrt(bend / (8 * tolerance))
    if not pieces <= MAX_POINTS:
        raise ValueError(f"a curve needs more than {MAX_POINTS} points at this tolerance")
    return max(math.ceil(pieces), 1)
