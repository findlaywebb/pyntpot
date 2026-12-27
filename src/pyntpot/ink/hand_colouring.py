"""Colour put on by hand over a printed line: near its outline, and not on it.

Key functions: `misfit`, a coverage mask as a colourist fills it, for any wash or tint; and
`hand_colour`, one laid as a wash.

They draw no outline. Two shapes that touch miss each other as well, so that they overlap in one
place and leave a sliver of paper in another: colour each in a call of its own, with a seed of its own.

Invariants: no edge of a misfit moves more than `miss_px` across and as much down, past its shift;
with neither, the mask comes back as it was; the input is never changed.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, fbm
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tinting import across
from pyntpot.ink.washing import WashOptions, wash

#: How far apart the misses are, in pixels, and the share of the whole each is: the arm's and the
#: brush tip's.
_MISSES = ((120.0, 0.8), (26.0, 0.2))
#: How much darker a hand's wash is where the colour ran to, as a share, and how much paler where
#: it came from.
_RAN = 0.2
#: The colour that gathers at a hand wash's edge, as a share of its body.
_POOLED = 0.35
#: A flat wash put on quickly over a print: little granulation, a thin rim.
_FLAT_WASH = WashOptions(wobble=1.0, dry=1.0, rim_px=5.0, gran=0.12, tooth=0.12, uneven=0.22)
#: A mask has rows and columns.
_PLANE = 2


def misfit(
    cover: np.ndarray,
    *,
    miss_px: float = 3.0,
    shift_px: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    seed: int = 0,
) -> np.ndarray:
    """A coverage mask as a colourist fills it: over its line here, short of it there.

    Args:
        cover: The shape, `(h, w)`: 1 inside and 0 outside.
        miss_px: The most an edge strays, across and down.
        shift_px: How far the whole lies off, across and down, as a second stone lies off the first.
        scale: What every length is multiplied by, the misses' own included: the `scale` of the sheet
            the mask is for.
        seed: The seed. Give shapes that touch different ones.

    Returns:
        The mask, `float32`.

    Raises:
        ValueError: When the mask is not `(h, w)`, or a value is not finite or is under 0, or when
            the scale is not over 0.
    """
    checked("cover", cover)
    checked("miss_px", miss_px)
    if cover.ndim != _PLANE:
        raise ValueError(f"cover has shape {cover.shape}, and a mask is (h, w)")
    if not 0 < scale < math.inf:
        raise ValueError(f"scale is {scale}, and has to be over 0")
    if not all(math.isfinite(shift) for shift in shift_px):
        raise ValueError(f"shift_px is finite, got {shift_px}")
    h, w = cover.shape
    rng = keyed_rng(seed, "misfit")
    row, column = np.indices(cover.shape, F32)
    places = []
    for axis, shift in ((column, shift_px[0]), (row, shift_px[1])):
        strays = np.zeros(cover.shape, F32)
        for cell, share in _MISSES:
            strays += F32(share) * (2 * fbm(h, w, cell * scale, 2, rng) - 1)
        places.append(axis - F32(shift * scale) + F32(miss_px * scale) * strays)
    return _sampled(cover.astype(F32), *places)


def _sampled(field: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """A field read between its pixels, and 0 past its edges."""
    h, w = field.shape
    bare = np.pad(field, 1)
    x, y = np.clip(x + 1, 0, w + 1), np.clip(y + 1, 0, h + 1)
    left = np.minimum(x.astype(np.intp), w)
    top = np.minimum(y.astype(np.intp), h)
    right, down = (x - left).astype(F32), (y - top).astype(F32)
    upper = bare[top, left] * (1 - right) + bare[top, left + 1] * right
    lower = bare[top + 1, left] * (1 - right) + bare[top + 1, left + 1] * right
    return (upper * (1 - down) + lower * down).astype(F32)


def hand_colour(
    cover: np.ndarray,
    sheet: Sheet,
    *,
    body: float = 0.35,
    miss_px: float = 3.0,
    runs: float = math.pi / 2,
    seed: int = 0,
) -> np.ndarray:
    """A shape coloured by hand: a flat wash that misses its outline and is darker at one end.

    Args:
        cover: The shape, `(h, w)`: 1 inside and 0 outside.
        sheet: The paper. Its `scale` is what `miss_px` is multiplied by.
        body: The wash's density, halfway along.
        miss_px: The most an edge strays, across and down.
        runs: The way the wet colour ran, in radians from the page's horizontal with y down: it is a
            fifth darker at that end and a fifth paler at the other. The usual way is down.
        seed: The seed. Give shapes that touch different ones.

    Returns:
        Density in 0 to 1, the size of the sheet. For a wash with settings of its own, give `misfit`'s
        mask to `wash`.

    Raises:
        ValueError: When `misfit` or `wash` refuses what it is given.
    """
    filled = misfit(cover, miss_px=miss_px, scale=sheet.scale, seed=seed)
    strength = body * (1 + _RAN * across(filled, runs))
    return wash(filled, sheet, body=strength, pool=_POOLED * strength, options=_FLAT_WASH)
