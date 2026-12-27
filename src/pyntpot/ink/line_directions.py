"""Which way the lines of a drawing run, at every pixel of a part.

Key function: `directions_along`, an angle for each pixel, for `hatch` to run by.

An engraver's strokes go with the form: along a wing they run as its veins do, and round a petal as
its edge does. The drawing's own lines say which way that is.

It draws nothing.

Invariant: a line drawn from its other end gives the same directions, for a direction has no sense.
"""

from collections.abc import Sequence

import numpy as np
from PIL import Image

from pyntpot.ink.line_geometry import even
from pyntpot.ink.noise import F32

#: The angles are worked out on a grid of at most this many cells each way, and eased between.
_CELLS = 40
#: The most places read off the lines.
_MOST_PLACES = 2400
#: How far apart they are read, as a share of the plate's longer side.
_STEP_SHARE = 1 / 150


def directions_along(lines: Sequence[np.ndarray], cover: np.ndarray) -> np.ndarray | None:
    """The way the lines run, at every pixel: the nearest line's, eased from one to the next.

    Args:
        lines: The lines, `(n, 2)` render pixels each.
        cover: The part to be drawn on, `(h, w)`. A line is read only where it is on the part.

    Returns:
        `(h, w)` angles in radians, y down, or None when no line is on the part.
    """
    h, w = cover.shape
    step = max(max(h, w) * _STEP_SHARE, 1.0)
    runs = [even(line, step) for line in lines if len(line) > 1]
    if not runs:
        return None
    way = np.concatenate([np.diff(run, axis=0) for run in runs])
    at = np.concatenate([(run[1:] + run[:-1]) / 2 for run in runs])
    on = _touching(at, cover) & (np.hypot(*way.T) > 0)
    if not on.any():
        return None
    thin = slice(None, None, max(int(on.sum()) // _MOST_PLACES, 1))
    at, way = at[on][thin].astype(F32), way[on][thin]
    # Twice the angle, so that the two senses of a line are one direction and can be averaged.
    angle = 2 * np.arctan2(way[:, 1], way[:, 0])
    weight = _nearness(at, (h, w))
    sine, cosine = (_grown(weight @ of(angle).astype(F32), (h, w)) for of in (np.sin, np.cos))
    return np.arctan2(sine, cosine) / 2


def _touching(at: np.ndarray, cover: np.ndarray) -> np.ndarray:
    """Which places are on the part, or right beside it."""
    h, w = cover.shape
    x, y = np.floor(at).astype(int).T
    near = np.zeros(len(at), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            inside = (x + dx >= 0) & (x + dx < w) & (y + dy >= 0) & (y + dy < h)
            near[inside] |= cover[(y + dy)[inside], (x + dx)[inside]] > 0
    return near


def _nearness(at: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """How much each place counts at each cell of a coarse grid, `(rows, columns, places)`.

    It falls by the fourth power of the distance, so the nearest line has its way close to it.
    """
    h, w = shape
    rows, columns = min(h, _CELLS), min(w, _CELLS)
    down = (np.arange(rows, dtype=F32) + F32(0.5)) * F32(h / rows)
    across = (np.arange(columns, dtype=F32) + F32(0.5)) * F32(w / columns)
    far = (across[None, :, None] - at[:, 0]) ** 2 + (down[:, None, None] - at[:, 1]) ** 2
    return 1 / (far / F32(max(h / rows, w / columns) ** 2) + 1) ** 2


def _grown(coarse: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """A coarse field at the plate's own size."""
    size = (shape[1], shape[0])
    return np.asarray(Image.fromarray(coarse, "F").resize(size, Image.Resampling.BILINEAR), F32)
