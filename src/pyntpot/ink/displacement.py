"""How far each place on a plate is pushed: one smooth field that every loose line is drawn by.

Key function: `displacement`, two random but smooth numbers for each point it is asked about.

A hand strays slowly over a long line and trembles over a short one, and paper stretches over a
whole sheet. Each is this field at another cell. It is a function of place and seed alone and is
kept nowhere, so any points may be asked about, in any order and any number of times.

It moves nothing: the caller scales what it returns and adds it on.

Invariants: a point's displacement depends on no other point; its root mean square over the plate is
1 on each axis; neither axis passes `PEAK`.
"""

import math

import numpy as np

from pyntpot.ink.keyed import uniform_at

#: The most either axis can be. A cubic B-spline over values spread evenly from -1 to 1 has a root
#: mean square of `(151 / 315) / sqrt(3)` in two dimensions, and this scales that to 1.
PEAK = math.sqrt(3) * 315 / 151
#: Cells are counted modulo this many each way: the field repeats after two million cells.
_CELLS = np.int64(1 << 21)
#: How many cells a cubic B-spline reads, each way.
_TAPS = 4


def displacement(points: np.ndarray, cell_px: float, seed: int) -> np.ndarray:
    """The field at each point.

    Source: `value-noise` in docs/explanation/references.md.

    Args:
        points: The places, `(n, 2)`, all finite.
        cell_px: How far apart the field's own values stand, over 0: it turns about once in two
            or three of these.
        seed: Another seed is another field.

    Returns:
        `(n, 2)` numbers whose root mean square is 1 on each axis.
    """
    at = np.asarray(points, np.float64) / cell_px
    corner = np.floor(at)
    f = at - corner
    taps = [(1 - f) ** 3, 3 * f**3 - 6 * f**2 + 4, -3 * f**3 + 3 * f**2 + 3 * f + 1, f**3]
    share = np.stack(taps, axis=-1) / 6
    cell = corner.astype(np.int64) - 1
    out = np.zeros_like(at)
    for i in range(_TAPS):
        column = (cell[:, 0] + i) % _CELLS
        for j in range(_TAPS):
            place = 2 * (column * _CELLS + (cell[:, 1] + j) % _CELLS)
            weight = share[:, 0, i] * share[:, 1, j]
            for axis in (0, 1):
                out[:, axis] += weight * (2 * uniform_at(seed, place + axis) - 1)
    return out * PEAK
