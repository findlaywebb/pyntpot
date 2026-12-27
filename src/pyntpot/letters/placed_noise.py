"""Noise read at a place: what makes a letter stray, and its ink uneven, the same at any scale.

Key functions: `noise_along`, at places on a line; `noise_at`, at points; `noise_grid`, on every
crossing of some rows and columns, which is much the quickest for a picture.

Each value is a function of the seed and the place alone. A field drawn for an array, as
`ink.noise.fbm` is, changes when the array's corner or its resolution does; this does not, so a word
painted alone, beside another or on a proof is uneven in the same way.

It draws from no generator and knows no letters.

Invariants: values are in -1 to 1 and smooth, with features about one cell across; two seeds give two
fields that have nothing to do with each other.
"""

import numpy as np

from pyntpot.ink.keyed import uniform_at
from pyntpot.ink.noise import F32

#: Added to a place, in cells, so that the lattice index of any place on a page is over 0.
_OFFSET = 4096
#: The lattice's rows are this many indices apart.
_ROW = 1 << 20


def noise_along(seed: int, at: np.ndarray, cell: float) -> np.ndarray:
    """Noise at places along a line, in -1 to 1.

    Args:
        seed: Which field.
        at: The places, any shape.
        cell: The size of a feature, in the places' own unit.
    """
    before, part = _split(at, cell)
    first, second = uniform_at(seed, before), uniform_at(seed, before + 1)
    return (first + (second - first) * part) * 2 - 1


def noise_at(seed: int, x: np.ndarray, y: np.ndarray, cell: float) -> np.ndarray:
    """Noise at points, in -1 to 1.

    Args:
        seed: Which field.
        x: The points' x.
        y: The points' y, the shape of `x`.
        cell: The size of a feature, in the points' own unit.
    """
    (column, across), (row, down) = _split(x, cell), _split(y, cell)
    rows = []
    for below in (0, 1):
        index = column + (row + below) * _ROW
        first, second = uniform_at(seed, index), uniform_at(seed, index + 1)
        rows.append(first + (second - first) * across)
    return (rows[0] + (rows[1] - rows[0]) * down) * 2 - 1


def noise_grid(seed: int, down: np.ndarray, across: np.ndarray, cell: float) -> np.ndarray:
    """Noise where each row crosses each column, in -1 to 1: `noise_at`, for a whole window.

    Args:
        seed: Which field.
        down: The rows' places, rising.
        across: The columns' places, rising.
        cell: The size of a feature, in the places' own unit.

    Returns:
        A `float32` array, a row for each of `down` and a column for each of `across`.
    """
    (column, along), (row, over) = _split(across, cell), _split(down, cell)
    left, top = int(column[0]), int(row[0])
    corners = np.arange(top, int(row[-1]) + 2)[:, None] * _ROW + np.arange(left, column[-1] + 2)
    lattice = uniform_at(seed, corners).astype(F32) * 2 - 1
    # Rows first: there are far fewer lattice columns than columns.
    rows = lattice[row - top]
    rows += (lattice[row - top + 1] - rows) * over.astype(F32)[:, None]
    first = rows[:, column - left]
    return first + (rows[:, column - left + 1] - first) * along.astype(F32)


def _split(at: np.ndarray, cell: float) -> tuple[np.ndarray, np.ndarray]:
    """The lattice point before each place, and how far on to the next it is, eased."""
    places = np.asarray(at, np.float64) / cell + _OFFSET
    before = np.floor(places)
    part = places - before
    return before.astype(np.int64), part * part * (3 - 2 * part)
