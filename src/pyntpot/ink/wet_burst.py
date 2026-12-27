"""Colour let into a wet wash, in the moment it touches the water.

Key function: `burst`, which carries newly laid pigment about in the water that was there before it.
A drop slackens the skin of the water it falls on, and the film is stirred into small eddies that
draw the colour out, further in that moment than in all the time it then takes to dry. So a drop let
into a wet wash has fingers, and one laid on dry paper stays where it was put.

It moves only what is new: the wash that was there, and the water, are for `pyntpot.ink.wet_flow`.

Source: `thin-film` in docs/explanation/references.md.

Invariants: no pigment is made or lost; nothing goes under 0; nothing is carried where the paper is
dry; what is evenly laid over an evenly wet place stays even.
"""

import numpy as np

from pyntpot.ink.noise import F32

#: How far colour is carried, in cells, by a pigment of the lowest rating and of the highest.
_SHORT, _LONG = 5.0, 20.0
#: How many legs the way back to where a cell's colour came from is traced in.
_LEGS = 8


def burst(laid: np.ndarray, wet: np.ndarray, stir: np.ndarray, diffusion: float) -> np.ndarray:
    """New pigment after the wet it was let into has carried it about.

    Args:
        laid: How much was laid on each cell.
        wet: How wet each cell was before, 0 to 1.
        stir: The stream function of the eddies: water runs along its contours, faster where they
            lie close.
        diffusion: The pigment's rating, 0 to 1.

    Returns:
        What each cell holds after, with the same total.
    """
    total = float(laid.sum())
    if min(laid.shape) < _LEAST or not total:
        return laid
    # Water that runs along the contours of a field gathers nowhere, so an even wash stays even.
    across, down = np.gradient(stir * wet)
    leg = F32((_SHORT + (_LONG - _SHORT) * diffusion) / _LEGS)
    rows, columns = np.indices(laid.shape, dtype=F32)
    y, x = rows, columns
    for _ in range(_LEGS):
        y, x = y + leg * _read(down, y, x), x - leg * _read(across, y, x)
    held = _read(laid, y, x)
    return held * F32(total / max(float(held.sum()), 1e-9))


#: The fewest cells a side that have a slope.
_LEAST = 2


def _read(field: np.ndarray, y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """A field between its cells, held to its edges."""
    h, w = field.shape
    y, x = np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)
    top, left = np.minimum(y.astype(np.int32), h - 2), np.minimum(x.astype(np.int32), w - 2)
    down, along = y - top, x - left
    upper = field[top, left] * (1 - along) + field[top, left + 1] * along
    lower = field[top + 1, left] * (1 - along) + field[top + 1, left + 1] * along
    return (upper * (1 - down) + lower * down).astype(F32)
