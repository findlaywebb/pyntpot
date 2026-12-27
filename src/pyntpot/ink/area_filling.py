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
from pyntpot.ink.noise import F32

#: How far a row strays from its place, and a path from its row, in brush widths.
_STRAY, _WOBBLE = 0.10, 0.07
#: How far a stroke stops short of the area's edge, in brush widths.
_SHORT_OF = 0.42
#: How far apart a path's points are, in brush widths, and the gap a stroke runs over.
_STEP, _OVER = 0.3, 0.5
#: How long a hand's wobble is, in brush widths.
_WAVE = 5.0
#: The fewest points of a path.
_FEWEST = 2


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
        pieces = _pieces(path, inside, width)
        paths += [piece[::-1] for piece in reversed(pieces)] if i % 2 else pieces
    return paths


#: The dimensions of an area.
_PLANE = 2


def _wave(count: int, rng: np.random.Generator) -> np.ndarray:
    """A slow, uneven wave from about -1 to 1 along a path."""
    knots = max(math.ceil(count * _STEP / _WAVE) + 2, _FEWEST)
    return np.interp(np.linspace(0, knots - 1, count), np.arange(knots), rng.uniform(-1, 1, knots))


def _pieces(path: np.ndarray, inside: np.ndarray, width: float) -> list[np.ndarray]:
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
            pieces.append(
                piece[0] + np.outer([-0.1, 0.1], reach / max(np.hypot(*reach), 1e-9) * width)
            )
    return pieces
