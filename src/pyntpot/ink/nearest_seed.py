"""Which of some marked pixels is nearest to each pixel of a plate, exactly.

Key function: `nearest_seed`.

It returns places and not distances, so a caller can carry anything a seed holds to every pixel.
`chamfer_distance` in `noise` is quicker to call and up to a twelfth out; the map's washes are
pinned to it, and it is not replaced by this.

Invariants: no seed is nearer than the one returned; of two as near, one is always chosen the same
way; the work grows with the plate and not with the number of seeds.
"""

import numpy as np

#: How many columns, and then how many rows, are worked through together.
_BAND = 512


def nearest_seed(seeds: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The row and the column of the nearest True pixel to each pixel.

    The nearest in its own column is found first, for every pixel. The squares of those
    distances are then parabolas along each row, and the lowest of them at a
    column says which of the columns to take. A row's parabolas are worked
    through a column at a time, for every row at once.

    Source: `distance-transform` in docs/explanation/references.md.

    Args:
        seeds: An `(h, w)` array of booleans.

    Returns:
        Two `(h, w)` arrays of `int32`.

    Raises:
        ValueError: When no pixel is True.
    """
    if not seeds.any():
        raise ValueError("there is no seed to be near")
    h, w = seeds.shape
    row, rows, columns = (np.empty((h, w), np.int32) for _ in range(3))
    # No column asks anything of another, nor any row, so a few at a time keep the work small.
    for left in range(0, w, _BAND):
        row[:, left : left + _BAND] = _nearest_in_column(seeds[:, left : left + _BAND])
    for top in range(0, h, _BAND):
        band = row[top : top + _BAND]
        lines = np.arange(len(band))[:, None]
        apart = np.where(band < 0, 10.0 * (h + w), band - (top + lines))
        column = _lowest_parabola((apart * apart).T).T
        rows[top : top + _BAND], columns[top : top + _BAND] = band[lines, column], column
    return rows, columns


def _nearest_in_column(seeds: np.ndarray) -> np.ndarray:
    """The row of the nearest seed in each pixel's own column, -1 in a column with none."""
    h = len(seeds)
    rows = np.arange(h, dtype=np.int32)[:, None]
    above = np.maximum.accumulate(np.where(seeds, rows, -1), axis=0)
    below = np.minimum.accumulate(np.where(seeds, rows, 2 * h)[::-1], axis=0)[::-1]
    up = np.where(above < 0, 2 * h, rows - above)
    nearest = np.where(up <= below - rows, above, below)
    return np.where(nearest < h, nearest, -1).astype(np.int32)


def _lowest_parabola(height: np.ndarray) -> np.ndarray:
    """Which parabola is lowest at each column, given each one's height at its own column.

    `height` is `(w, h)`, a column of the plate a row of the array, and so is the answer.
    """
    w, h = height.shape
    lines = np.arange(h)
    owner = np.zeros((w, h), np.int32)
    start = np.full((w + 1, h), np.inf)
    start[0] = -np.inf
    last = np.zeros(h, np.int64)
    lifted = height + np.arange(w, dtype=np.float64)[:, None] ** 2

    def meeting(q: int, held: np.ndarray, at: np.ndarray) -> np.ndarray:
        """Where parabola `q` comes under the one each line holds last."""
        return (lifted[q, at] - lifted[held, at]) / (2.0 * (q - held))

    for q in range(1, w):
        meets = meeting(q, owner[last, lines], lines)
        hidden = np.flatnonzero(meets <= start[last, lines])
        while hidden.size:
            last[hidden] -= 1
            meets[hidden] = meeting(q, owner[last[hidden], hidden], hidden)
            hidden = hidden[meets[hidden] <= start[last[hidden], hidden]]
        last += 1
        owner[last, lines], start[last, lines], start[last + 1, lines] = q, meets, np.inf
    last[:] = 0
    lowest = np.empty((w, h), np.int32)
    for q in range(w):
        while (passed := start[last + 1, lines] < q).any():
            last += passed
        lowest[q] = owner[last, lines]
    return lowest
