"""Polyline geometry: simplify, smooth, clip, measure, cross and wobble a line.

Key types: `Point`, one point as an `(x, y)` pair of floats, and a polyline as a
list of them; `Box`, an axis-aligned box as `(x0, y0, x1, y1)`. The functions measure a line (`length`,
`cumulative_length`), reshape it (`simplify`, `smooth`,
`clip_line`, `eased`, `ease_along`, `deform_line`), and answer local questions
about it (`normal_at`, `normals`, `tangent_at`, `side`, `segments_cross`,
`meet`, `seg_gap`, `foot_on`).

It knows no units: a line is in whatever space its caller works in, world units
or pixels, and every tolerance is in that same space. It paints nothing, reads no
style and holds no state; `deform_line` draws only from the generator it is
handed.

Invariants: no function changes its input; `Point` is the one point alias and `Box` the
one box alias, and `maps` and `letters` import them from here.
"""

import itertools
import math
from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike

Point = tuple[float, float]
"""A point `(x, y)`, in the units of whatever holds it."""

Box = tuple[float, float, float, float]
"""An axis-aligned box `(x0, y0, x1, y1)`, in the units of whatever holds it."""

#: The fewest points a line needs to have one between its ends: a shorter line
#: has nothing to drop, cut or average and comes back as it was.
_FEWEST_WITH_A_MIDDLE = 3
#: A squared length or a cross product at or below this is treated as zero:
#: the segment is a point, or the two segments are parallel.
_DEGENERATE_AREA = 1e-12
#: A length at or below this is treated as zero: the segment has no direction.
_DEGENERATE_RUN = 1e-9
#: A line is an array of points with this many dimensions: rows of `(x, y)`.
_LINE_NDIM = 2
#: The fewest points a line needs to have a segment to displace.
_FEWEST_POINTS = 2
#: `deform_line` stops doubling once a line has more points than this.
_DEFORM_MAX_POINTS = 24000


def simplify(points: list[Point], eps: float) -> list[Point]:
    """Douglas-Peucker simplification, iterative so a long ring cannot recurse away.

    Source: `douglas-peucker` in docs/explanation/references.md.

    Args:
        points: The polyline, in any one unit.
        eps: Tolerance, in the same unit. Larger is more stylised.

    Returns:
        The kept subset; the first and last point are always kept.
    """
    if len(points) < _FEWEST_WITH_A_MIDDLE:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi <= lo + 1:
            continue
        ax, ay = points[lo]
        bx, by = points[hi]
        dx, dy = bx - ax, by - ay
        den = math.hypot(dx, dy)
        best, bi = -1.0, lo
        for i in range(lo + 1, hi):
            px, py = points[i]
            if den == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                d = abs(dy * px - dx * py + bx * ay - by * ax) / den
            if d > best:
                best, bi = d, i
        if best > eps:
            keep[bi] = True
            stack.append((lo, bi))
            stack.append((bi, hi))
    return [p for p, k in zip(points, keep, strict=True) if k]


def smooth(points: list[Point], passes: int = 2, *, closed: bool = False) -> list[Point]:
    """Chaikin corner cutting, which rounds a marching-squares staircase off.

    Source: `chaikin` in docs/explanation/references.md.

    Args:
        points: The polyline, in any one unit.
        passes: How many rounds of cutting.
        closed: Treat the polyline as a ring.

    Returns:
        The smoothed polyline.
    """
    out = list(points)
    for _ in range(passes):
        if len(out) < _FEWEST_WITH_A_MIDDLE:
            return out
        nxt: list[Point] = [] if closed else [out[0]]
        span = len(out) if closed else len(out) - 1
        for i in range(span):
            (ax, ay), (bx, by) = out[i], out[(i + 1) % len(out)]
            nxt.append((ax + 0.25 * (bx - ax), ay + 0.25 * (by - ay)))
            nxt.append((ax + 0.75 * (bx - ax), ay + 0.75 * (by - ay)))
        if not closed:
            nxt.append(out[-1])
        out = nxt
    return out


def clip_line(line: list[Point], box: tuple[float, float, float, float]) -> list[list[Point]]:
    """Split a polyline into its runs of points inside a rectangle.

    Points are kept or dropped whole: the line is not cut where it crosses the
    box's edge, and a run of one point is dropped.
    """
    xmin, ymin, xmax, ymax = box

    def inside(p: Point) -> bool:
        """Whether a point lies in the box, its edges included."""
        return xmin <= p[0] <= xmax and ymin <= p[1] <= ymax

    out: list[list[Point]] = []
    run: list[Point] = []
    for p in line:
        if inside(p):
            run.append(p)
        else:
            if len(run) > 1:
                out.append(run)
            run = []
    if len(run) > 1:
        out.append(run)
    return out


def normal_at(pts: list[Point], i: int) -> Point:
    """The unit left normal of a polyline at one of its points.

    Unlike `normals` it differences the points one either side and falls back
    to (0, 1) on a degenerate run; unlike `tangent_at` it is the normal, not the
    direction of travel; unlike `curves.unit_normal` it points left and is
    taken across a point's neighbours rather than along one segment.
    """
    a = pts[max(i - 1, 0)]
    b = pts[min(i + 1, len(pts) - 1)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    run = math.hypot(dx, dy)
    return (-dy / run, dx / run) if run > _DEGENERATE_RUN else (0.0, 1.0)


def eased(values: list[float], reach: int) -> list[float]:
    """A moving average over `reach` samples either side, ends held."""
    if reach < 1 or len(values) < _FEWEST_WITH_A_MIDDLE:
        return values
    out = []
    for i in range(len(values)):
        lo, hi = max(i - reach, 0), min(i + reach + 1, len(values))
        out.append(sum(values[lo:hi]) / (hi - lo))
    return out


def side(a: Point, b: Point, c: Point) -> float:
    """Cross product of ab and ac; its sign says which side of ab c lies."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_cross(a: Point, b: Point, c: Point, d: Point) -> bool:
    """True when segment ab properly crosses segment cd."""
    d1, d2 = side(c, d, a), side(c, d, b)
    d3, d4 = side(a, b, c), side(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def length(line: list[Point]) -> float:
    """How long a polyline is, end to end along itself."""
    return sum(math.dist(a, b) for a, b in itertools.pairwise(line))


def cumulative_length(line: Sequence[Point], scale: float = 1.0) -> list[float]:
    """The length covered at each point of a polyline, from zero at its first.

    Each step is divided by `scale` (floored at 1e-9), so a line drawn in display
    pixels with `scale` pixels per world unit gives world units; at the default of 1.0 it
    is the length in the line's own units, since dividing by one is exact.
    """
    out: list[float] = [0.0]
    for i in range(1, len(line)):
        out.append(out[-1] + math.dist(line[i - 1], line[i]) / max(scale, 1e-9))
    return out


def meet(a: Point, b: Point, c: Point, d: Point) -> Point | None:
    """Where two segments cross, or None when they do not."""
    rx, ry = b[0] - a[0], b[1] - a[1]
    sx, sy = d[0] - c[0], d[1] - c[1]
    den = rx * sy - ry * sx
    if abs(den) < _DEGENERATE_AREA:
        return None
    t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den
    u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
    if not (0.0 < t < 1.0 and 0.0 < u < 1.0):
        return None
    return (a[0] + rx * t, a[1] + ry * t)


def seg_gap(a: Point, b: Point, c: Point, d: Point) -> float:
    """The distance between two segments. Zero when they cross."""
    if meet(a, b, c, d) is not None:
        return 0.0
    return min(
        foot_on(a, [c, d])[0],
        foot_on(b, [c, d])[0],
        foot_on(c, [a, b])[0],
        foot_on(d, [a, b])[0],
    )


def foot_on(p: Point, poly: list[Point]) -> tuple[float, Point]:
    """The distance from a point to a polyline, and the point it lands on.

    Segments, not vertices. A track sampled every few pixels and a bracket
    sampled every one measure differently against the two, and it is the
    segment that is the road.
    """
    best = (float("inf"), poly[0])
    for i in range(len(poly) - 1):
        ax, ay = poly[i]
        bx, by = poly[i + 1]
        vx, vy = bx - ax, by - ay
        run = vx * vx + vy * vy
        if run <= _DEGENERATE_AREA:
            foot = (ax, ay)
        else:
            t = ((p[0] - ax) * vx + (p[1] - ay) * vy) / run
            t = 0.0 if t < 0.0 else min(t, 1.0)
            foot = (ax + t * vx, ay + t * vy)
        d = math.dist(p, foot)
        if d < best[0]:
            best = (d, foot)
    return best


def tangent_at(pts: list[tuple[float, float]], i: int) -> tuple[float, float]:
    """The unit direction of travel at one point, by central difference.

    Unlike `normal_at` it is the direction itself, not the normal turned from
    it, and it falls back to (1, 0) on a degenerate run.
    """
    a = pts[max(i - 1, 0)]
    b = pts[min(i + 1, len(pts) - 1)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    run = math.hypot(dx, dy)
    return (dx / run, dy / run) if run > _DEGENERATE_RUN else (1.0, 0.0)


def ease_along(push: list[float], cum: list[float], reach: float) -> list[float]:
    """A moving average of the displacement over `reach` of path either side.

    In path length rather than in samples, because the track is downsampled for
    display and a window counted in points is a different length of ground at
    each end of it.
    """
    if reach <= 0:
        return push
    out = [0.0] * len(push)
    lo = hi = 0
    total = 0.0
    for i, at in enumerate(cum):
        while hi < len(push) and cum[hi] <= at + reach:
            total += push[hi]
            hi += 1
        while cum[lo] < at - reach:
            total -= push[lo]
            lo += 1
        out[i] = total / max(hi - lo, 1)
    return out


def normals(pts: list[Point]) -> list[Point]:
    """A unit normal at every point of a run, from a smoothed tangent.

    Unlike `normal_at` it differences the points three either side, which
    smooths the normal along the run, and a zero run gives a zero normal rather
    than a fallback.
    """
    n = len(pts)
    out = []
    for i in range(n):
        a, b = pts[max(i - 3, 0)], pts[min(i + 3, n - 1)]
        run = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        out.append((-(b[1] - a[1]) / run, (b[0] - a[0]) / run))
    return out


def deform_line(
    line: ArrayLike,
    deform: tuple[np.random.Generator, float, int, float, float, float],
) -> np.ndarray:
    """The same recursive midpoint displacement, on an open polyline.

    `deform_ring` is the closed version and the only thing closure changes is
    that the last point joins the first. A leader, an underline and a span line
    are all open, and they all want the same thing a wood's edge wants: a
    different wobble frequency in different parts of the line, so no two
    instances of the same gesture are the same curve.

    The ends are left where they were, because a leader that misses its pin is
    not a hand-drawn leader, it is a wrong one.

    Source: `midpoint-displacement` in docs/explanation/references.md.

    Args:
        line: The polyline, `(n, 2)` in whatever units the caller works in.
        deform: `(rng, amount, depth, decay, cap, min_seg)`, the same tuple
            `deform_ring` is unpacked from. `rng` is the generator the
            displacements are drawn from; `amount` the first round's variance,
            as a share of a segment's length; `depth` how many rounds, each
            doubling the point count; `decay` what each round hands its
            children, before the randomisation; `cap` the largest one
            displacement may be, in the caller's units; `min_seg` stops it
            once the typical segment is shorter than this.

    Returns:
        The deformed line, `(m, 2)`, with the first and last points unmoved.
    """
    rng, amount, depth, decay, cap, min_seg = deform
    p = np.asarray(line, dtype=np.float64)
    if p.ndim != _LINE_NDIM or len(p) < _FEWEST_POINTS:
        return p
    var = np.full(max(len(p) - 1, 1), max(amount, 0.0))
    for _ in range(max(int(depth), 0)):
        n = len(p) - 1
        if n < 1 or len(p) > _DEFORM_MAX_POINTS:
            break
        a, b = p[:-1], p[1:]
        d = b - a
        seg = np.hypot(d[:, 0], d[:, 1])
        if float(np.median(seg)) < min_seg:
            break
        ln = np.maximum(seg, 1e-9)
        off = np.clip(rng.normal(0.0, 1.0, n) * var * seg, -cap, cap)
        mid = 0.5 * (a + b)
        mid[:, 0] -= d[:, 1] / ln * off
        mid[:, 1] += d[:, 0] / ln * off
        out = np.empty((2 * n + 1, 2))
        out[0::2] = p
        out[1::2] = mid
        p = out
        var = np.repeat(var, 2) * decay * rng.uniform(0.75, 1.25, 2 * n)
    return p
