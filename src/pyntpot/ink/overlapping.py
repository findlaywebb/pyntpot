"""What a thing in front takes from what lies behind it.

Key functions: `taken`, how much of each pixel is lost to what is in front; `runs_under`, whether a
line goes in beneath it or only along its edge; `near_line`, the pixels a stroke may lay ink on.

A painter who has a petal to lay over a stem draws the stem up to the petal and stops. How exactly the
two meet is the hand's: a hair of paper between them, or the one run in a little under the other.

It paints nothing and does not know what is in front of what.

Invariant: with nothing in front, nothing is taken.
"""

import math

import numpy as np
from PIL import Image, ImageDraw

from pyntpot.ink.line_geometry import dense
from pyntpot.ink.noise import F32, chamfer_distance
from pyntpot.ink.windowing import Window

#: A pixel is covered where more than this of it is.
_COVERED = 0.5


def taken(in_front: np.ndarray, gap: float) -> np.ndarray:
    """How much of each pixel is not left for what is behind.

    Args:
        in_front: What covers it, `(h, w)` in 0 to 1.
        gap: How far short of that the thing behind stops, in render pixels. Under 0, it runs that
            far in under it.

    Returns:
        A `float32` array the shape of `in_front`: 0 where all of what is behind shows, 1 where
        none does.
    """
    if not gap or not in_front.any():
        return in_front
    # The distances run from middle to middle, so the first pixel past an edge is 1 from it.
    if gap < 0:
        depth = chamfer_distance(in_front <= _COVERED)
        return in_front * np.clip(depth + F32(gap), 0.0, 1.0)
    away = chamfer_distance(in_front > _COVERED)
    return np.maximum(in_front, np.clip(F32(gap + 1.0) - away, 0.0, 1.0))


def runs_under(line: np.ndarray, in_front: np.ndarray, deeper: float) -> bool:
    """Whether a line goes further in beneath what is in front than the edge of it.

    Args:
        line: The line, in the array's own pixels. What lies off the array is not read.
        in_front: What might cover it, `(h, w)` in 0 to 1.
        deeper: How far in is still the edge, in the same: half the line's own width, so that a line
            two shapes share along a border is not taken for one that goes beneath either.
    """
    h, w = in_front.shape
    x, y = np.floor(dense(line)).astype(int).T
    on = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    x, y = x[on], y[on]
    if not (in_front[y, x] > _COVERED).any():
        return False
    room = int(deeper) + 2
    rows = slice(max(int(y.min()) - room, 0), int(y.max()) + room + 1)
    columns = slice(max(int(x.min()) - room, 0), int(x.max()) + room + 1)
    depth = chamfer_distance(in_front[rows, columns] <= _COVERED)
    return bool((depth[y - rows.start, x - columns.start] > deeper).any())


def near_line(line: np.ndarray, reach: float, shape: tuple[int, int]) -> tuple[Window, np.ndarray]:
    """The pixels within reach of a line.

    Args:
        line: The line in render pixels, some of it on the plate.
        reach: How far off is near, in the same.
        shape: The plate's rows and columns.

    Returns:
        A window round them, and a mask the size of it.
    """
    room = math.ceil(reach) + 1
    left, top = (max(int(at) - room, 0) for at in np.floor(line.min(axis=0)))
    right, bottom = (int(at) + room for at in np.ceil(line.max(axis=0)))
    window = slice(top, min(bottom, shape[0])), slice(left, min(right, shape[1]))
    rows, columns = (one.stop - one.start for one in window)
    image = Image.new("1", (columns, rows))
    draw = ImageDraw.Draw(image)
    points = [(x - left, y - top) for x, y in line.tolist()]
    draw.line(points, fill=1, width=math.ceil(2 * reach), joint="curve")
    for x, y in (points[0], points[-1]):
        draw.circle((x, y), reach, fill=1)
    return window, np.asarray(image)
