"""A polyline as an array: how long it is, what lies along it, where it turns, and how it is smoothed.

Key functions: `checked_line`, anything a caller hands over as `(n, 2)` numbers; `run_along`,
`points_at` and `dense`, a line by length; `corners`, where it turns sharply; `thinned`, `simplified`
and `rounded`, the same line with less in it.

`polyline` measures and reshapes lists of points for maps. These work on whole arrays, and know a closed
line, one that ends on the point it began at, from an open one.

It draws nothing at random and knows no unit but the pixel.

Invariants: no function changes its input; an open line keeps its two ends to the last bit, and a
closed one stays closed.
"""

import itertools
import math

import numpy as np
import numpy.typing as npt

#: Points are set this near each other, in pixels, where a line is to be bent.
STEP_PX = 1.5
#: Two places along a line are one when they are nearer than this share of a step: a length is not the same to the last bit
#: on every machine or at every scale.
_SAME = 1e-6
#: How far a corner looks each way, in pixels.
CORNER_REACH_PX = 4.0
#: A corner turns over this many degrees between the reach before a point and the reach after it.
_CORNER_DEG = 40.0
#: A closed line has two corners at least, a third point, and its first point again.
_FEWEST_CLOSED = 4
_DIMS = 2
_TINY = 1e-9


def checked_line(line: npt.ArrayLike) -> np.ndarray:
    """A line as an array of its own, refused when it is not one.

    Args:
        line: Points, `(n, 2)`.

    Returns:
        A `float64` copy.

    Raises:
        ValueError: When it has another shape or a point that is not finite.
    """
    points = np.array(line, np.float64)
    if points.ndim != _DIMS or points.shape[1] != _DIMS:
        raise ValueError(f"a line is (n, 2) points, got an array of shape {points.shape}")
    if not np.isfinite(points).all():
        raise ValueError("a line has a point that is not finite")
    return points


def is_closed(line: np.ndarray) -> bool:
    """Whether a line ends on the point it began at."""
    return len(line) >= _FEWEST_CLOSED and np.array_equal(line[0], line[-1])


def run_along(line: np.ndarray) -> np.ndarray:
    """The length covered at each point of a line."""
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])


def points_at(line: np.ndarray, run: np.ndarray, where: np.ndarray) -> np.ndarray:
    """The points of a line at some lengths along it.

    Args:
        line: The line, `(n, 2)`.
        run: `run_along` of it.
        where: The lengths, `(m,)`. One before the start or past the end is that end.

    Returns:
        `(m, 2)` points.
    """
    return np.stack([np.interp(where, run, line[:, axis]) for axis in (0, 1)], axis=1)


def dense(line: np.ndarray, step: float = STEP_PX) -> np.ndarray:
    """A line with points set between its own, none further than a step from the next."""
    run = run_along(line)
    between = np.linspace(0.0, run[-1], _steps(run[-1], step) + 1)
    near = _SAME * step
    own = run[np.minimum(np.searchsorted(run, between - near), len(run) - 1)]
    return points_at(line, run, np.union1d(run, between[own > between + near]))


def even(line: np.ndarray, step: float) -> np.ndarray:
    """A line resampled at one spacing, at most `step`, its ends kept."""
    run = run_along(line)
    return points_at(line, run, np.linspace(0.0, run[-1], max(_steps(run[-1], step), 1) + 1))


def _steps(length: float, step: float) -> int:
    """How many steps go into a length, the last a short one; a last bit over a whole number is not one more."""
    return math.ceil(length / step - _SAME)


def corners(line: np.ndarray, *, closed: bool) -> list[int]:
    """The points at which a line turns sharply, in order; of several close together, the sharpest.

    Args:
        line: The line.
        closed: Whether to look across the point it begins and ends at.

    Returns:
        Their indices. An open line's ends are not corners.
    """
    run = run_along(line)
    total = run[-1]
    before, after = run - CORNER_REACH_PX, run + CORNER_REACH_PX
    if closed:
        before, after = before % total, after % total
    came, goes = line - points_at(line, run, before), points_at(line, run, after) - line
    cross = came[:, 0] * goes[:, 1] - came[:, 1] * goes[:, 0]
    turn = np.abs(np.degrees(np.arctan2(cross, (came * goes).sum(axis=1))))
    if not closed:
        turn[[0, -1]] = 0.0
    out: list[int] = []
    for i in np.argsort(-turn, kind="stable"):
        if turn[i] < _CORNER_DEG:
            break
        apart = np.abs(run[out] - run[i])
        if closed:
            apart = np.minimum(apart, total - apart)
        if (apart > CORNER_REACH_PX).all():
            out.append(int(i))
    return sorted(out)


def thinned(line: np.ndarray, tolerance: float) -> np.ndarray:
    """A line without the points that say nothing, and its straight pieces where they were.

    A point is left out where the piece drawn in its place comes near enough to it. `simplify` holds
    points against the piece carried on for ever, and so loses the tip of a line that turns back on
    itself.

    Source: `douglas-peucker` in docs/explanation/references.md.

    Args:
        line: The line.
        tolerance: The furthest a point that is left out may be from the line.

    Returns:
        Some of its points, the first and the last among them.
    """
    keep = np.zeros(len(line), bool)
    keep[[0, -1]] = True
    stack = [(0, len(line) - 1)]
    while stack:
        first, last = stack.pop()
        if last <= first + 1:
            continue
        away, step = line[first + 1 : last] - line[first], line[last] - line[first]
        along = np.clip(away @ step / max(float(step @ step), _TINY), 0.0, 1.0)
        off = np.hypot(*(away - along[:, None] * step).T)
        most = int(off.argmax())
        if off[most] > tolerance:
            keep[first + 1 + most] = True
            stack += [(first, first + 1 + most), (first + 1 + most, last)]
    return line[keep]


def simplified(line: np.ndarray, tolerance: float, *, closed: bool) -> np.ndarray:
    """A line without its details, and curves drawn through what is left, from corner to corner.

    Args:
        line: The line.
        tolerance: How far off the line a point has to stand to be kept.
        closed: Whether it is closed.

    Returns:
        The line, its corners where they were.
    """
    at = corners(line, closed=closed)
    cuts = sorted({0, *at, len(line) - 1})
    smooth = closed and not at
    curves = [
        _curve_through(line[a : b + 1], tolerance, closed=smooth)
        for a, b in itertools.pairwise(cuts)
    ]
    return np.concatenate([curves[0], *(curve[1:] for curve in curves[1:])])


def _curve_through(line: np.ndarray, tolerance: float, *, closed: bool) -> np.ndarray:
    """A curve through the points `thinned` keeps, at each the slope its two neighbours give.

    The slope is weighed by distance, so a short piece beside a long one does not loop.
    """
    kept = thinned(line, tolerance)
    if len(kept) < _FEWEST_CLOSED - 1:
        return line if closed else kept
    step = np.diff(kept, axis=0)
    long = np.maximum(np.hypot(*step.T), _TINY)[:, None]
    way = step / long
    ahead, behind = (way[:1], way[-1:]) if closed else (way[-1:], way[:1])
    first, last = (long[-1:], long[:1]) if closed else (long[:1], long[-1:])
    ways, spans = np.concatenate([behind, way, ahead]), np.concatenate([first, long, last])
    slope = (ways[:-1] * spans[1:] + ways[1:] * spans[:-1]) / (spans[:-1] + spans[1:])
    out = [kept[:1]]
    for i, size in enumerate(long[:, 0].tolist()):
        t = np.linspace(0.0, 1.0, math.ceil(size / STEP_PX) + 1)[1:, None]
        leaves, meets = slope[i] * size, slope[i + 1] * size
        bow = 3 * step[i] - 2 * leaves - meets
        out.append(kept[i] + leaves * t + bow * t**2 + (leaves + meets - 2 * step[i]) * t**3)
    out[-1][-1] = kept[-1]
    return np.concatenate(out)


def rounded(line: np.ndarray, corner_px: float, *, closed: bool) -> np.ndarray:
    """A line averaged over a corner's length, its ends held or its ring kept closed.

    Args:
        line: The line.
        corner_px: The length a corner is rounded over; a third of the line at most.
        closed: Whether it is closed.

    Returns:
        The line, evenly spaced.
    """
    out = even(line, min(STEP_PX, corner_px / 4))
    step = run_along(line)[-1] / (len(out) - 1)
    reach = min(round(corner_px / 2 / max(step, _TINY)), len(out) // 3)
    if reach < 1:
        return line
    if closed:
        padded = np.concatenate([out[-reach - 1 : -1], out, out[1 : reach + 1]])
    else:
        # The line turned half round about each end, so that the mean there is the end itself.
        head, tail = 2 * out[0] - out[reach:0:-1], 2 * out[-1] - out[-2 : -reach - 2 : -1]
        padded = np.concatenate([head, out, tail])
    weight = np.hanning(2 * reach + 3)[1:-1]
    weight /= weight.sum()
    out = np.stack([np.convolve(padded[:, axis], weight, "valid") for axis in (0, 1)], axis=1)
    out[0], out[-1] = (out[0], out[0]) if closed else (line[0], line[-1])
    return out
