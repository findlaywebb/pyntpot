"""Slow unevenness: how a hand's colour and a plate's ink vary over a hand's breadth.

Key functions: `slow_noise`, soft lumps of a size, anywhere on a sheet; `wander`, the same along a line.

Invariants: the lumps lie at the same places of the picture at every `scale` of the sheet, and in a window of it
as on the whole.
"""

from dataclasses import dataclass

import numpy as np

from pyntpot.ink.keyed import keyed_rng

#: Lattice cells past the edge of what is asked for, so that every place has a neighbour.
_SPARE = 4


@dataclass(frozen=True)
class Window:
    """A part of a sheet, in render pixels, and how many of those a full-size pixel is.

    Attributes:
        top: Its first row on the sheet.
        left: Its first column.
        h: How many rows it has.
        w: How many columns.
        scale: The sheet's.
    """

    top: int
    left: int
    h: int
    w: int
    scale: float

    @property
    def rows(self) -> slice:
        """The rows of the sheet it is."""
        return slice(self.top, self.top + self.h)

    @property
    def columns(self) -> slice:
        """The columns of the sheet it is."""
        return slice(self.left, self.left + self.w)

    def places(self) -> tuple[np.ndarray, np.ndarray]:
        """Each row's and each column's place on the picture, in full-size pixels."""
        down = (np.arange(self.h, dtype=np.float32) + self.top + 0.5) / self.scale
        across = (np.arange(self.w, dtype=np.float32) + self.left + 0.5) / self.scale
        return down, across


def slow_noise(window: Window, cell: tuple[float, float], seed: int, name: str) -> np.ndarray:
    """Soft lumps from 0 to 1, `cell` full-size pixels down and across, over a window of a sheet."""
    down, across = (
        place / np.float32(size) for place, size in zip(window.places(), cell, strict=True)
    )
    shape = (int(down[-1]) + _SPARE, int(across[-1]) + _SPARE)
    # One row of the lattice a stream, so that a picture that is wider or taller has the same lumps.
    lattice = np.stack(
        [keyed_rng(seed, name, n).random(shape[1], dtype=np.float32) for n in range(shape[0])]
    )
    row, part = _cells(down)
    rows = lattice[row] + (lattice[row + 1] - lattice[row]) * part[:, None]
    column, part = _cells(across)
    return rows[:, column] + (rows[:, column + 1] - rows[:, column]) * part


def _cells(places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Which cell each place is in, and how far through it, eased at both ends."""
    cell = np.floor(places).astype(np.intp)
    share = places - cell
    return cell, share * share * (3 - 2 * share)


def wander(rng: np.random.Generator, count: int, cell: float) -> np.ndarray:
    """A slow wander along some evenly spaced points, about -1 to 1, coming round every `cell` of them or so."""
    knots = rng.normal(0, 0.6, int(count / cell) + _SPARE)
    cells, share = _cells(np.arange(count) / cell)
    return knots[cells] * (1 - share) + knots[cells + 1] * share
