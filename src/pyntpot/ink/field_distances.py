"""How far each pixel of a plate is from an edge or a line, and which way a field rises.

Key functions: `edge_distance`, how far inside or outside a mask's edge; `line_distances`, how
far along a line and to which side of it, as `LineDistances`; `rise_angle`, the way up a field.

They turn a shape into the fields a mark is given: a tone that falls from an edge, a wash that
changes along a stem, strokes of `hatch` that follow a form. They paint nothing and know no
sheet: every length is in the plate's own pixels. On a proof, divide a distance by the sheet's
scale to have it in full-size pixels.

Invariants: a pixel spans from its index to the next, so the first one's middle is at (0.5, 0.5)
and y runs down; every field is `float32` and finite, but for `rise_angle` where nothing rises.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.field_shaping import blurred, slopes
from pyntpot.ink.nearest_seed import nearest_seed
from pyntpot.ink.noise import F32

#: The mask's edge is where it crosses this.
_EDGE = 0.5
#: How many samples of a line are taken for each pixel of its length.
_SAMPLES = 2
#: How far a pixel's own place on a line may lie from the sample nearest it, in pixels.
_REACH = 0.5 / _SAMPLES
#: How many samples on or back each pixel tries, in turn, for a nearer one than its first.
_STEPS = (16, -16, 8, -8, 4, -4, 2, -2, 1, -1)
#: Two legs whose ways add to less than this turn straight back, and have no way between them.
_TURNED_BACK = 1e-9


def edge_distance(mask: np.ndarray) -> np.ndarray:
    """How far each pixel is from a mask's edge: over 0 inside it and under 0 outside.

    The edge is where the mask crosses one half, found between pixels, so it is
    placed as finely as the mask's own soft edge says, and a blurred mask has one
    too. On a disc the distance is right within 0.7 of a pixel, and for 99 pixels in
    100 within 0.4; beyond a sharp corner it may be a pixel out.

    It works on every pixel it is given, a few seconds and about 200 MB for a plate 3,000
    pixels square. Hand it a small shape cut out with the margin you need.

    Source: `distance-transform` in docs/explanation/references.md.
    Source: `antialiased-distance` in docs/explanation/references.md.

    Args:
        mask: An `(h, w)` coverage mask in 0 to 1. The plate's border is not an edge.

    Returns:
        The distance in pixels, an `(h, w)` array.

    Raises:
        ValueError: When the mask never crosses one half, and so has no edge.
    """
    inside, places, edge = _edge_of(mask)
    seeds = np.zeros(inside.shape, bool)
    seeds[places] = True
    near = nearest_seed(seeds)
    which = np.zeros(inside.shape, np.int32)
    which[places] = np.arange(len(edge))
    away = np.empty(inside.shape, F32)
    across = np.arange(inside.shape[1])
    for y, (row, column) in enumerate(zip(*near, strict=True)):
        down, right = edge[which[row, column]].T
        away[y] = np.hypot(y - down, across - right)
    return np.negative(away, out=away, where=~inside)


def _edge_of(mask: np.ndarray) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray], np.ndarray]:
    """Which pixels are inside a mask, which lie beside its edge, and the point of the edge by each.

    The pixels beside it are their rows and their columns, and the points are `(n, 2)`, down and right.
    """
    cover = np.clip(np.asarray(mask, np.float64), 0.0, 1.0)
    inside = cover >= _EDGE
    beside = np.zeros(inside.shape, bool)
    for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])):
        crossed = inside[a] != inside[b]
        beside[a] |= crossed
        beside[b] |= crossed
    if not beside.any():
        raise ValueError("the mask has no edge: it is nowhere both over and under one half")
    rows, columns = np.nonzero(beside)
    down, right = _to_the_edge(cover, rows, columns)
    return inside, (rows, columns), np.c_[rows + down, columns + right]


def _to_the_edge(
    cover: np.ndarray, rows: np.ndarray, columns: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """How far down and right of some pixels beside a mask's edge the edge itself lies."""
    padded = np.pad(cover, 1, mode="edge")
    here = padded[rows + 1, columns + 1]
    slopes, steepest = [], []
    for down, right in ((1, 0), (0, 1)):
        after = padded[rows + 1 + down, columns + 1 + right] - here
        before = here - padded[rows + 1 - down, columns + 1 - right]
        slopes.append((after + before) / 2)
        steepest.append(np.maximum(np.abs(after), np.abs(before)))
    # An edge one pixel wide is as steep as its steeper side: the mean of the two halves it.
    step = np.clip((_EDGE - here) / np.hypot(*steepest), -1.0, 1.0)
    length = np.hypot(*slopes)
    length[length == 0] = 1.0
    return step * slopes[0] / length, step * slopes[1] / length


@dataclass(frozen=True)
class LineDistances:
    """Where each pixel of a plate lies by a line.

    Attributes:
        along: How far along the line its nearest point is, in pixels from the start.
        off: How far from the line the pixel is, in pixels: over 0 on the right of
            the way the line runs, as the plate is looked at, and under 0 on the left.
    """

    along: np.ndarray
    off: np.ndarray


def line_distances(line: np.ndarray, *, w: int, h: int, closed: bool = False) -> LineDistances:
    """How far along a line each pixel is, and how far to which side.

    Beyond an end `along` stays at that end and `off` is the distance to it. Where two
    parts of a line are as near, a pixel belongs to one of them, and `along` jumps
    between it and its neighbour.

    Source: `distance-transform` in docs/explanation/references.md.

    Args:
        line: An `(n, 2)` array of x and y, in pixels. A part off the plate
            counts toward `along`, but no pixel is measured from it.
        w: The plate's width in pixels.
        h: The plate's height in pixels.
        closed: Whether the last point joins the first.

    Returns:
        Both fields, each `(h, w)`, right within a quarter of a pixel. Where two parts
        of the line are within a pixel of being as near, the further may be taken.

    Raises:
        ValueError: When the line is not `(n, 2)`, has a point that is not finite, has
            no length, or is all off the plate.
    """
    points, along, tangents = _sampled(_checked_line(line, closed=closed))
    nearest = _nearest_sample(points, (h, w), closed=closed)
    y, x = np.ogrid[:h, :w]
    right, down = x + 0.5 - points[nearest, 0], y + 0.5 - points[nearest, 1]
    ahead = right * tangents[nearest, 0] + down * tangents[nearest, 1]
    aside = down * tangents[nearest, 0] - right * tangents[nearest, 1]
    place = np.clip(along[nearest] + np.clip(ahead, -_REACH, _REACH), 0.0, along[-1])
    past = ahead - (place - along[nearest])
    off = np.copysign(np.hypot(aside, past), aside)
    return LineDistances(place.astype(F32), off.astype(F32))


def _nearest_sample(points: np.ndarray, shape: tuple[int, int], *, closed: bool) -> np.ndarray:
    """Which of a line's samples is nearest to each pixel's middle, as an array of a shape."""
    h, w = shape
    columns, rows = np.floor(points).astype(np.int64).T
    on = (columns >= 0) & (columns < w) & (rows >= 0) & (rows < h)
    if not on.any():
        raise ValueError("the line is all off the plate")
    held = np.full(shape, -1, np.int32)
    held[rows[on], columns[on]] = np.flatnonzero(on)
    nearest = held[nearest_seed(held >= 0)]
    y, x = np.ogrid[:h, :w]

    def square(which: np.ndarray) -> np.ndarray:
        """The square of each pixel's distance from the sample it is given."""
        return (x + 0.5 - points[which, 0]) ** 2 + (y + 0.5 - points[which, 1]) ** 2

    # The pixel a sample lies in stands for it so far, and is up to a pixel out: step along
    # the line to the sample that is nearest itself.
    least, last = square(nearest), len(points) - 1
    for step in _STEPS:
        tried = (nearest + step) % last if closed else np.clip(nearest + step, 0, last)
        apart = square(tried)
        nearer = apart < least
        nearest[nearer], least[nearer] = tried[nearer], apart[nearer]
    return nearest


def _checked_line(line: np.ndarray, *, closed: bool) -> np.ndarray:
    """The line's points with no two in one place, joined up when it is closed."""
    points = np.asarray(line, np.float64)
    if points.shape[1:] != (2,) or len(points) < 1:
        raise ValueError(f"a line is points of x and y, got {points.shape}")
    if not np.isfinite(points).all():
        raise ValueError("the line has a point that is not finite")
    if closed:
        points = np.concatenate([points, points[:1]])
    moved = np.append(True, np.any(np.diff(points, axis=0) != 0, axis=1))
    points = points[moved]
    if len(points) == 1:
        raise ValueError("the line has no length")
    return points


def _sampled(points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points along a line, how far along each is, and the way the line runs there."""
    legs = np.diff(points, axis=0)
    lengths = np.hypot(legs[:, 0], legs[:, 1])
    ends = np.append(0.0, np.cumsum(lengths))
    even = np.linspace(0.0, ends[-1], max(math.ceil(ends[-1] * _SAMPLES), 1) + 1)
    along = np.unique(np.concatenate([even, ends]))
    before = np.searchsorted(ends, along, side="left").clip(1, len(legs)) - 1
    after = np.searchsorted(ends, along, side="right").clip(1, len(legs)) - 1
    # At a corner the way is midway between its two legs, so each side of it stays one side.
    ways = legs / lengths[:, None]
    way = ways[before] + ways[after]
    length = np.hypot(way[:, 0], way[:, 1])[:, None]
    way = np.where(length > _TURNED_BACK, way / np.maximum(length, _TURNED_BACK), ways[after])
    at = np.stack([np.interp(along, ends, points[:, i]) for i in (0, 1)], axis=1)
    return at, along, way


def rise_angle(field: np.ndarray, *, radius_px: float = 2.0) -> np.ndarray:
    """The way a field rises at each pixel, as the angle `hatch` takes.

    Strokes along it run up the field, as hachures do. A quarter turn more,
    `rise_angle(field) + np.pi / 2`, and they follow its contours, as the shading of a round
    form does. Of `edge_distance` it points away from the nearest edge, inward.

    Args:
        field: An `(h, w)` array.
        radius_px: How far the field is smoothed first, in pixels, so that strokes
            follow its form and not its grain.

    Returns:
        The angle in radians from the plate's horizontal, y down, and NaN where the
        field is flat, where `hatch` draws nothing.
    """
    down, right = slopes(blurred(field, radius_px))
    return np.where(np.hypot(down, right) > 0, np.arctan2(down, right), np.nan).astype(F32)
