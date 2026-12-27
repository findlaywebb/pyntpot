"""Where water that ran back into a drying wash came to a stop.

Key function: `fronts`, how far each cell lies from such a line, by when each cell last dried.

What a backrun covers dries after what is round it, so the line where it stopped is a jump in the time
of drying. The grid is coarser than that line, which is the sharpest thing in a wash, and this is what
lets it be drawn at the paper's own size.

A jump that is steep for a few cells only is not taken for a front. A small patch that dried much later
than all that is round it is, and keeps a line about it.

It moves no water and lays no paint.
"""

import numpy as np

from pyntpot.ink.noise import F32, blur

#: How much later than its neighbours a cell dries for the line between to be a front, in drying
#: times, and how many cells off a neighbour is.
_LATER, _ROUND = 0.25, 2
#: How far along a front is looked for, in cells, and the share of that it has to fill: a jump with
#: no length to it is a place the paper dried late, and no line.
_ALONG, _FILLS = 8.0, 0.12


def fronts(last: np.ndarray, wetted: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """Which side of a front each cell lies on.

    Args:
        last: When each cell was last wet, in drying times.
        wetted: Whether a cell was ever wet.

    Returns:
        How much later than half way across the jump each cell dried, over 0 on the side that ran and
        under 0 beyond it; and whether there is a jump near it. `None` when there is none anywhere.
    """
    last = _calmed(np.where(wetted, last, _most(last)))
    late = _most(np.where(wetted, last, F32(-np.inf)))
    soon = -_most(np.where(wetted, -last, F32(-np.inf)))
    known = np.isfinite(late) & np.isfinite(soon)
    late, soon = np.where(known, late, F32(0)), np.where(known, soon, F32(0))
    jump = late - soon
    near = jump > _LATER
    near &= blur(near.astype(F32), _ALONG) > _FILLS
    if not near.any():
        return None
    middle = np.where(jump > 0, (late + soon) / 2, last)
    return np.where(wetted, last - middle, F32(-1)).astype(F32), near


def _calmed(field: np.ndarray) -> np.ndarray:
    """A field averaged over three cells down and across, which leaves no front round one cell."""
    for _ in range(2):
        wide = np.pad(field, ((1, 1), (0, 0)), mode="edge")
        field = ((wide[:-2] + wide[1:-1] + wide[2:]) * F32(1 / 3)).T
    return field


def _most(field: np.ndarray) -> np.ndarray:
    """The most of a field within `_ROUND` cells down and across."""
    for _ in range(2):
        wide = np.pad(field, ((_ROUND, _ROUND), (0, 0)), mode="edge")
        rows = field.shape[0]
        field = np.maximum.reduce([wide[at : at + rows] for at in range(2 * _ROUND + 1)]).T
    return field
