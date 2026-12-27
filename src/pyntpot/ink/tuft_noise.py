"""The unevenness of a hand and of its hairs: noise read at any place along each of many strokes.

Key names: `wander`, a noise along each stroke; `Weave`, a noise along each and across its hairs.

Every array has the strokes on its first axis, and each stroke draws from a generator of its own.
A lattice is a fixed number of cells long and is walked round again after the last of them, so a
stroke takes the same draws however finely it is sampled: a proof has fewer samples of the same
noise, and not another noise.

Invariants: values are in -1 to 1; a place is in cells; a stroke's noise is the same whichever
strokes it is worked with.
"""

from collections.abc import Sequence

import numpy as np

from pyntpot.ink.noise import F32

#: How many cells a lattice has along the stroke before it comes round again.
_CELLS = 64

type Generators = Sequence[np.random.Generator]


def wander(places: np.ndarray, rngs: Generators, cells: int = _CELLS) -> np.ndarray:
    """Smooth noise in -1 to 1 at each stroke's places, coming round again after `cells` cells.

    Args:
        places: Where it is read, in cells: `(strokes, places)`.
        rngs: Each stroke's generator.
        cells: The length of the lattice.
    """
    lattice = np.stack([rng.random(cells, F32) for rng in rngs]) * 2 - 1
    low, share = _between(places)
    each = np.arange(len(rngs))[:, None]
    a, b = lattice[each, low % cells], lattice[each, (low + 1) % cells]
    return a + (b - a) * share


class Weave:
    """Smooth noise over each stroke's length and its hairs, the hairs' places settled once."""

    def __init__(self, across: np.ndarray, cell: np.ndarray, rngs: Generators) -> None:
        """Draw the lattices and read them at each hair.

        Args:
            across: Each hair's place across its brush, in cells, from 0: `(strokes, hairs)`.
            cell: How long a cell is in each stroke, in pixels along it.
            rngs: Each stroke's generator.
        """
        low, share = _between(across)
        columns = low.max(axis=1) + 2
        lattice = np.zeros((len(rngs), _CELLS, int(columns.max())), F32)
        for own, rng, count in zip(lattice, rngs, columns.tolist(), strict=True):
            own[:, :count] = rng.random((_CELLS, count), F32) * 2 - 1
        low, share = low[:, None], share[:, None]
        near, far = (np.take_along_axis(lattice, low + beside, axis=2) for beside in (0, 1))
        self._hairs = near * (1 - share) + far * share
        self._cell = np.asarray(cell, np.float64)[:, None]

    def at(self, run: np.ndarray) -> np.ndarray:
        """The noise for every hair at distances along each stroke, `(strokes, steps, hairs)`."""
        low, share = _between(run / self._cell)
        each = np.arange(len(run))[:, None]
        a, b = self._hairs[each, low % _CELLS], self._hairs[each, (low + 1) % _CELLS]
        return a + (b - a) * share[..., None]


def _between(places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The lattice point under each place and the eased share of the way to the next."""
    low = np.floor(places).astype(np.int64)
    share = (places - low).astype(F32)
    return low, share * share * (3 - 2 * share)
