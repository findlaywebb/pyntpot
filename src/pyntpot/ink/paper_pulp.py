"""What a sheet of dyed paper is made of: flecks, blotches and stray fibres, lighter and darker.

Key function: `lay_pulp`, which works them into a paper already painted, in place.

A cream rag is nearly one colour, and its tooth is all there is to see. A toned or a dark paper is
not: the pulp takes the dye unevenly and a few of its fibres not at all, and a flat dark field is
what gives a painted one away. It lays no edge and no stain, and reads no style:
`paper_plate` calls it when `PaperStyle.paper_pulp` is over 0.

Invariants: everything is drawn from a generator of its own, keyed by the sheet's seed, so the
sheet's own is left where it was; every length here is full-size, so a proof has the print's fibres
where the print has them; the paper's mean colour moves by under a hundredth.
"""

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32
from pyntpot.ink.sheet import Sheet

#: The cells of the flecks, the blotches and the dye's unevenness, and the octaves of each.
_FLECK, _BLOTCH, _DYE = (1.7, 2), (9.0, 3), (3.0, 2)
#: How much of the grain is the paper's own height, the flecks and the blotches.
_SHARES = (0.45, 0.75, 0.45)
#: Added to the paper for a fleck, and the most taken away: what shows on a sheet near black.
_LIFT, _DEEPEST = 0.05, -0.1
#: Fibres to a million full-size pixels.
_FIBRES = 5200
#: A fibre's least length in pixels, and the shape and scale of the gamma its length is drawn from.
_LENGTH = (3.0, 1.6, 3.2)
#: How far a fibre turns, in radians a pixel, as one standard deviation.
_BEND = 0.09
#: How far apart the points of a fibre are laid, in pixels of the plate.
_STEP = 2 / 3
#: How much paler than the paper an undyed fibre is.
_PALE = 0.30


def lay_pulp(img: np.ndarray, sheet: Sheet, amount: float) -> None:
    """Work flecks, blotches and fibres into a paper, in place.

    Args:
        img: The paper, an `(h, w, 3)` array in 0 to 1, nearly one colour.
        sheet: The sheet it is painted on, for its size, scale, seed and tooth.
        amount: How strongly the pulp shows: about 0.2 on a pale sheet and 0.35 on a dark
            one, where 0 is none.
    """
    pale = np.minimum(img.mean(axis=(0, 1)) + F32(_PALE), F32(1.0))
    rng = keyed_rng(sheet.seed, "pulp")
    fleck, blotch, dye = (
        sheet.noise(cell, octaves, rng) - F32(0.5) for cell, octaves in (_FLECK, _BLOTCH, _DYE)
    )
    tooth = sheet.paper - F32(0.5)
    grain = sum(share * field for share, field in zip(_SHARES, (tooth, fleck, blotch), strict=True))
    lift = (amount * grain).astype(F32)[..., None]
    img *= 1.0 + lift
    img += _LIFT * np.maximum(lift, F32(_DEEPEST))
    img *= 1.0 + F32(amount / 3) * dye[..., None] * np.array([1.0, 0.0, -1.0], F32)
    fibres = amount * _fibres(sheet)[..., None]
    img += np.maximum(fibres, 0.0) * (pale - img)
    img *= 1.0 - np.maximum(-fibres, 0.0)


def _fibres(sheet: Sheet) -> np.ndarray:
    """The fibres as one field, over 0 where one is paler than the paper and under 0 where darker."""
    k = sheet.scale
    h, w = sheet.h, sheet.w
    rng = keyed_rng(sheet.seed, "fibres")
    n = round(_FIBRES * h * w / k**2 / 1e6)
    least, shape, spread = _LENGTH
    length = least + rng.gamma(shape, spread, n)
    angle, bend = rng.uniform(0, np.pi, n), rng.normal(0, _BEND, n)
    x, y = rng.uniform(0, w / k, n), rng.uniform(0, h / k, n)
    tone = rng.choice((-1, 1), n) * rng.uniform(0.1, 1.0, n) ** 1.6
    # On a magnified sheet the points come closer, so that a fibre has no gaps.
    step = _STEP / max(k, 1.0)
    along = np.arange(int(length.max(initial=0.0) / step) + 1) * step
    on = along[None] < length[:, None]
    way = angle[:, None] + bend[:, None] * along[None]
    across = (x[:, None] + np.cumsum(np.cos(way), axis=1) * step)[on] * k
    down = (y[:, None] + np.cumsum(np.sin(way), axis=1) * step)[on] * k
    # A point is a step long and a pixel wide at full size, whatever that comes to here.
    weight = np.repeat(tone[:, None], len(along), axis=1)[on] * step * k**2
    return np.clip(_dotted(across, down, weight, (h, w)), -1.0, 1.0).astype(F32)


def _dotted(x: np.ndarray, y: np.ndarray, weight: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Weights laid at points between pixels, each shared among the four pixels round it."""
    h, w = shape
    column, row = np.floor(x - 0.5).astype(np.int64), np.floor(y - 0.5).astype(np.int64)
    right, down = x - 0.5 - column, y - 0.5 - row
    total = np.zeros(h * w)
    for i, tall in ((0, 1 - down), (1, down)):
        for j, wide in ((0, 1 - right), (1, right)):
            at_row, at_column = row + i, column + j
            inside = (at_row >= 0) & (at_row < h) & (at_column >= 0) & (at_column < w)
            place = at_row[inside] * w + at_column[inside]
            total += np.bincount(place, (weight * tall * wide)[inside], h * w)
    return total.reshape(shape)
