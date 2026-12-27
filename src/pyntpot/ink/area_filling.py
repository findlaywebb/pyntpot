"""An area filled the way a hand fills it: overlapping strokes that follow a direction.

Key function: `fill_paths`, the paths of the strokes. What a brush does along one is the brush's.

It paints nothing.

Invariants: a path keeps inside the area it was made for, but for what a hand's wobble takes it out
by; the paths come in the order they are painted; the same seed gives the same paths.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, chamfer_distance

#: How far a row strays from its place, and a path from its row, in brush widths.
_STRAY, _WOBBLE = 0.10, 0.07
#: How far a stroke stops short of the area's edge, in brush widths.
_SHORT_OF = 0.42
#: How far apart a path's points are, in brush widths, and the gap a stroke runs over.
_STEP, _OVER = 0.3, 0.5
#: How long a hand's wobble is, in brush widths.
_WAVE = 5.0
#: The fewest points of a path, and half the length of a dab, in brush widths.
_FEWEST, _DAB = 2, 0.1
#: The dimensions of an area.
_PLANE = 2


def fill_paths(
    cover: np.ndarray,
    *,
    width_px: float,
    angle: float = 0.0,
    overlap: float = 0.2,
    scale: float = 1.0,
    seed: int = 0,
) -> list[np.ndarray]:
    """The strokes a hand would fill an area with, there and back, one row after the next.

    What falls between two rows is gone over at the end, with a stroke along its middle: a piece of the area no
    row touches, however small, and a part of one that lies further than a brush's width from every stroke.

    Args:
        cover: The area, `(h, w)`; what is over 0.5 is in it.
        width_px: The width of the brush, in full-size pixels.
        angle: The direction of the strokes, in radians, clockwise from the right.
        overlap: How much of its width a stroke shares with the last one. The less, the more slivers
            of paper are left between them.
        scale: The sheet's scale.
        seed: What the hand's unsteadiness is drawn from.

    Returns:
        Paths of `(n, 2)` render pixels, x first and y down, in the order they are painted.

    Raises:
        ValueError: When `width_px` or `scale` is not over 0, `overlap` is not in 0 to under 1, `angle`
            is not finite, or `cover` is not two-dimensional.
    """
    if not (0 < width_px < math.inf and 0 < scale < math.inf):
        raise ValueError(f"width_px and scale are over 0, got {width_px} and {scale}")
    if not 0 <= overlap < 1:
        raise ValueError(f"overlap is 0 to under 1, got {overlap}")
    if not math.isfinite(angle):
        raise ValueError(f"angle is finite, got {angle}")
    area = np.asarray(checked("cover", np.asarray(cover)))
    if area.ndim != _PLANE:
        raise ValueError(f"cover has {area.ndim} dimensions, and an area has 2")
    inside = area > F32(0.5)
    if not inside.any():
        return []
    width = width_px * scale
    along = np.array([math.cos(angle), math.sin(angle)])
    down = np.array([-along[1], along[0]])
    y, x = np.nonzero(inside)
    points = np.stack([x, y], 1) + 0.5
    places, rows = points @ along, points @ down
    apart = width * (1 - overlap)
    count = max(math.ceil((rows.max() - rows.min() - width) / apart) + 1, 1)
    first = (rows.max() + rows.min() - (count - 1) * apart) / 2
    steps = np.arange(places.min(), places.max() + 1, width * _STEP)
    paths = []
    for i in range(count):
        rng = keyed_rng(seed, "fill", i)
        across = first + (i + rng.uniform(-_STRAY, _STRAY)) * apart
        wave = _wave(len(steps), rng) * width * _WOBBLE
        path = steps[:, None] * along + (across + wave)[:, None] * down
        pieces = _pieces(path, inside, along, width)
        paths += [piece[::-1] for piece in reversed(pieces)] if i % 2 else pieces
    return paths + _gone_over(inside, paths, along, width)


def _gone_over(
    inside: np.ndarray, paths: list[np.ndarray], along: np.ndarray, width: float
) -> list[np.ndarray]:
    """A stroke for each part of an area that some paths have missed."""
    touched = np.zeros(inside.shape, bool)
    _touch(touched, paths)
    numbers = _numbered(inside)
    added = [
        _down_the_middle(places, along, width)
        for places in _places(numbers, ~np.isin(numbers, numbers[touched]))
    ]
    _touch(touched, added)
    while True:
        far = chamfer_distance(touched)
        if not (inside & (far > width)).any():
            return added
        left = _numbered(inside & (far > width / 2))
        missed = _places(left, np.isin(left, left[inside & (far > width)]))
        again = [_down_the_middle(places, along, width) for places in missed]
        _touch(touched, again)
        added += again


def _touch(touched: np.ndarray, paths: list[np.ndarray]) -> None:
    """Mark the pixels some paths pass through, half a pixel at a time."""
    h, w = touched.shape
    for path in paths:
        run = np.append(0.0, np.cumsum(np.hypot(*np.diff(path, axis=0).T)))
        at = np.arange(0, run[-1] + 0.5, 0.5)
        column, row = (np.interp(at, run, line).astype(np.intp) for line in path.T)
        on = (column >= 0) & (column < w) & (row >= 0) & (row < h)
        touched[row[on], column[on]] = True


def _numbered(area: np.ndarray) -> np.ndarray:
    """A number for each connected piece of an area, the same at all its pixels, and 0 outside."""
    numbers = np.where(area, np.arange(1, area.size + 1).reshape(area.shape), 0)
    while True:
        across = _shared_in_runs(numbers, area)
        both = _shared_in_runs(across.T, area.T).T
        if np.array_equal(both, numbers):
            return numbers
        numbers = both


def _shared_in_runs(numbers: np.ndarray, area: np.ndarray) -> np.ndarray:
    """Each run of a row inside or outside an area given the least number in it."""
    starts = np.ones(area.shape, bool)
    starts[:, 1:] = area[:, 1:] != area[:, :-1]
    first = np.flatnonzero(starts)
    least = np.minimum.reduceat(numbers.ravel(), first)
    return np.repeat(least, np.diff(first, append=area.size)).reshape(area.shape)


def _places(numbers: np.ndarray, chosen: np.ndarray) -> list[np.ndarray]:
    """The middles of the pixels of each piece that is chosen, as `(n, 2)` of x and y, a piece at a time."""
    row, column = np.nonzero(chosen & (numbers > 0))
    order = np.argsort(numbers[row, column], kind="stable")
    row, column = row[order], column[order]
    ends = np.flatnonzero(np.diff(numbers[row, column])) + 1
    points = np.stack([column, row], axis=1) + 0.5
    return [piece for piece in np.split(points, ends) if len(piece)]


def _down_the_middle(places: np.ndarray, along: np.ndarray, width: float) -> np.ndarray:
    """A path through the middle of some pixels, the way the strokes run."""
    at, across = places @ along, places @ [-along[1], along[0]]
    step = np.floor((at - at.min()) / (width * _STEP)).astype(np.intp)
    points = []
    for here in np.unique(step):
        held = np.flatnonzero(step == here)
        # The pixel nearest the middle, which may itself be bare.
        off = np.hypot(across[held] - across[held].mean(), at[held] - at[held].mean())
        points.append(places[held[np.argmin(off)]])
    short = 1 if len(points) > _FEWEST + 1 else 0
    path = np.array(points[short : len(points) - short])
    return path if len(path) >= _FEWEST else _dab(path[0], along, width)


def _dab(point: np.ndarray, way: np.ndarray, width: float) -> np.ndarray:
    """The shortest stroke, about a point."""
    return point + np.outer([-_DAB, _DAB], way * width)


def _wave(count: int, rng: np.random.Generator) -> np.ndarray:
    """A slow, uneven wave from about -1 to 1 along a path."""
    knots = max(math.ceil(count * _STEP / _WAVE) + 2, _FEWEST)
    return np.interp(np.linspace(0, knots - 1, count), np.arange(knots), rng.uniform(-1, 1, knots))


def _pieces(
    path: np.ndarray, inside: np.ndarray, along: np.ndarray, width: float
) -> list[np.ndarray]:
    """The parts of a path that lie in an area, each drawn in from the area's edge."""
    h, w = inside.shape
    column, row = np.floor(path).astype(int).T
    on = (column >= 0) & (column < w) & (row >= 0) & (row < h)
    on[on] = inside[row[on], column[on]]
    held = np.flatnonzero(on)
    if not len(held):
        return []
    gap = max(round(_OVER / _STEP), 1)
    runs = np.split(held, np.flatnonzero(np.diff(held) > gap) + 1)
    short = min(round(_SHORT_OF / _STEP), 1)
    pieces = []
    for run in runs:
        trimmed = run[short : len(run) - short] if len(run) > 2 * short + 1 else run
        piece = path[trimmed[0] : trimmed[-1] + 1]
        if len(piece) >= _FEWEST:
            pieces.append(piece)
        else:
            reach = path[min(trimmed[0] + 1, len(path) - 1)] - path[max(trimmed[0] - 1, 0)]
            size = np.hypot(*reach)
            pieces.append(_dab(piece[0], reach / size if size > 0 else along, width))
    return pieces
