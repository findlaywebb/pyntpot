"""The unevenness of a hand and of its hairs: noise read at any place along a stroke.

Key names: `wander`, a noise along the stroke; `Weave`, a noise along it and across its hairs.

A lattice is a fixed number of cells long and is walked round again after the last of them, so a
stroke takes the same draws from its generator however finely it is sampled: a proof has fewer
samples of the same noise, and not another noise.

Invariants: values are in -1 to 1; a place is in cells.
"""

import numpy as np

from pyntpot.ink.noise import F32

#: How many cells a lattice has along the stroke before it comes round again.
_CELLS = 64


def wander(places: np.ndarray, rng: np.random.Generator, cells: int = _CELLS) -> np.ndarray:
    """Smooth noise in -1 to 1 at each place, in cells, coming round again after `cells` of them."""
    lattice = rng.random(cells, F32) * 2 - 1
    low, share = _between(places)
    a, b = lattice[low % cells], lattice[(low + 1) % cells]
    return a + (b - a) * share


class Weave:
    """Smooth noise over a stroke's length and its hairs, the hairs' places settled once."""

    def __init__(self, across: np.ndarray, cell: float, rng: np.random.Generator) -> None:
        """Draw the lattice and read it at each hair.

        Args:
            across: Each hair's place across the brush, in cells, from 0.
            cell: How long a cell is, in pixels along the stroke.
            rng: The generator the lattice is drawn from.
        """
        low, share = _between(across)
        lattice = rng.random((_CELLS, int(low.max()) + 2), F32) * 2 - 1
        self._hairs = lattice[:, low] * (1 - share) + lattice[:, low + 1] * share
        self._cell = cell

    def at(self, run: np.ndarray) -> np.ndarray:
        """The noise for every hair at each distance along the stroke, `(len(run), hairs)`."""
        low, share = _between(run / self._cell)
        a, b = self._hairs[low % _CELLS], self._hairs[(low + 1) % _CELLS]
        return a + (b - a) * share[:, None]


def _between(places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The lattice point under each place and the eased share of the way to the next."""
    low = np.floor(places).astype(np.int64)
    share = (places - low).astype(F32)
    return low, share * share * (3 - 2 * share)
