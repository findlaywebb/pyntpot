"""Pastel and chalk: powder rubbed off a stick by the paper, and smeared with a finger.

Key function: `pastel`, a density for `composite`, from where the stick went and how hard it pressed.

A stick leaves its powder on the high places of a sheet, thick on a few of them and thin on most,
with a little dust fallen between. So a tone in pastel is not an even veil: it is how much of the
paper the powder hides, and a glow handed in as `pressure` fades by coming apart into grains, with
the paper dark between them. A finger drags the powder one way and presses it into the hollows,
and misses a place here and there, where the stroke can still be seen.

It lays no pigment and draws no stroke: `cover` is a mask from `filled`, `Brush` or any other. Pale
pastel on dark paper wants a pigment that covers (`Pigment.covers`) and a paper of `PAPERS`.

Invariants: the arrays given are not changed; nothing is laid where the cover or the pressure is 0,
beyond the reach of dust and finger; the sheet's own generator is left where it was; a proof has the
print's tone, and its patches where the print has them.
"""

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur, smoothstep
from pyntpot.ink.sheet import Sheet

#: What the stick's thickness follows, coarse to fine. The paper's tooth is its height over a blur
#: of the first radius and its felt the rest of its height over one of the second, in pixels.
_TOOTH_PX, _FELT_PX = 2.0, 24.0
#: The cells and octaves of the powder's own specks, of the lumps a stick lays it in, and of the
#: uneven weight of a hand or a finger.
_SPECK, _LUMP, _WEIGHT = (2.2, 2), (14.0, 4), (45.0, 5)
#: How much each of the tooth, the specks, the lumps and the felt counts.
_SHARES = (1.0, 0.8, 1.1, 0.5)
#: The powder at full pressure, in thicknesses that hide two thirds, and how fast it grows to that.
_THICK, _GROWTH = 2.2, 1.5
#: How unevenly it lies: the spread of the thickness's logarithm at no pressure, and what full takes off.
_SPREAD, _EVENED = 1.0, 0.3
#: The density that hides a share of the paper is that share to this power: a pigment that covers
#: hides three tenths of it at a density of 0.1. Fitted to the body colours over `PAPERS["night"]`.
_HIDING = 2.2
#: The share of the powder near a pixel that falls on it as dust, and how near, in pixels.
_DUST, _DUST_PX = 0.5, 3.0
#: More powder than this does not come off on a finger, or fall as dust, in proportion.
_LOOSE = 1.5
#: The steps of a finger's drag, in pixels: each averages three places in line, so all four reach 80.
_DRAG = (27.0, 9.0, 3.0, 1.0)
#: How far a finger spreads the powder to its sides, and the cell of the ridges it leaves.
_ASIDE_PX, _RIDGE = 2.0, (9.0, 3)
#: How much a rubbed tone follows the hollows, the specks, the finger's ridges and its weight.
_WORKED = (-0.35, 0.25, 0.35, 0.30)
#: Half the variance of its logarithm, which leaves as much powder on the paper as there was.
_HALF_WORKED = sum(share**2 for share in _WORKED) / 2
#: Where a finger misses, in spreads of its weight, how gradually, and how much of the stroke stays.
_MISSED, _MISSED_STEP, _LEFT = 1.1, 1.2, 0.8


def pastel(
    cover: np.ndarray,
    sheet: Sheet,
    *,
    pressure: float | np.ndarray,
    rub: float | np.ndarray = 0.0,
    rub_angle: float = 0.5,
    seed: int = 0,
) -> np.ndarray:
    """A mark in pastel or chalk, as a density.

    Args:
        cover: Where the stick went, `(h, w)` in 0 to 1; more than 1 counts as 1. A
            soft edge is a lighter touch, so it breaks into grains.
        sheet: The paper it catches on.
        pressure: How hard it pressed, 0 to 1, one number or one a pixel: 0.15 is
            scattered grains that hide about a tenth of the paper, 0.3 is over a third, 0.5
            two thirds and 1 nearly all, in Chinese white; titanium white hides more. Draw a
            light's shape here, not in `cover` and not as an opacity.
        rub: How far a finger has smeared it, 0 to 1, one number or one a pixel. At 1
            there is still grain, and a stroke left here and there. Spread out, the same
            powder hides a little more of the paper.
        rub_angle: The way the finger went, in radians from the horizontal, y down.
        seed: Another seed lays the powder in other places. Give each colour laid
            over another its own; the paper's tooth is the same for all.

    Returns:
        A density, `(h, w)` in 0 to 1, for a layer of `composite`.

    Raises:
        ValueError: When an array is not the sheet's shape, or a value is not in 0
            to 1; a cover may be more.
    """
    shape, k = (sheet.h, sheet.w), sheet.scale
    touch = np.minimum(checked("cover", cover, shape), F32(1.0)) * _share(
        "pressure", pressure, shape
    )
    rubbed = _share("rub", rub, shape)
    rng = keyed_rng(sheet.seed, "pastel", seed)
    low = blur(sheet.paper, _TOOTH_PX * k)
    tooth, felt = _even(sheet.paper - low), _even(low - blur(sheet.paper, _FELT_PX * k))
    speck, lump = (_even(sheet.noise(*cell, rng)) for cell in (_SPECK, _LUMP))
    lie = _even(_mixed(_SHARES, (tooth, speck, lump, felt)))
    spread = _SPREAD - _EVENED * touch
    thick = _THICK * touch**_GROWTH * np.exp(spread * lie - 0.3 * spread**2)
    if rubbed.any():
        weight, ridge = (_even(sheet.noise(*cell, rng)) for cell in (_WEIGHT, _RIDGE))
        dragged = blur(_dragged(np.minimum(thick, 2 * _LOOSE), rub_angle, k), _ASIDE_PX * k)
        ridge = _even(_dragged(ridge, rub_angle, k))
        dragged *= np.exp(_mixed(_WORKED, (tooth, speck, ridge, weight)) - _HALF_WORKED)
        missed = smoothstep(weight + 0.6 * lump - _MISSED, _MISSED_STEP)
        thick += rubbed * (1.0 - _LEFT * missed) * (dragged - thick)
    thick += _DUST * blur(np.minimum(thick, _LOOSE), _DUST_PX * k)
    return ((1.0 - np.exp(-np.maximum(thick, 0.0))) ** _HIDING).astype(F32)


def _share(name: str, value: float | np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """A number or an array as an array of the sheet's shape, refused outside 0 to 1."""
    field = checked(name, np.asarray(value, F32), shape)
    if (field > 1).any():
        raise ValueError(f"{name} has a value over 1")
    return np.broadcast_to(field, shape)


def _even(field: np.ndarray) -> np.ndarray:
    """A field about 0 with a spread of 1; one that is flat is 0 everywhere."""
    spread = float(field.std())
    return (field - field.mean()) / F32(spread) if spread > 0 else np.zeros_like(field)


def _mixed(shares: tuple[float, ...], fields: tuple[np.ndarray, ...]) -> np.ndarray:
    """The sum of the fields, each in its share."""
    total = np.zeros_like(fields[0])
    for share, field in zip(shares, fields, strict=True):
        total += F32(share) * field
    return total


def _dragged(field: np.ndarray, angle: float, k: float) -> np.ndarray:
    """A field smeared both ways along a line, by a few averages of three places on it."""
    for step in _DRAG:
        x, y = step * k * np.cos(angle), step * k * np.sin(angle)
        field = (field + _shifted(field, x, y) + _shifted(field, -x, -y)) / F32(3)
    return field


def _shifted(field: np.ndarray, x: float, y: float) -> np.ndarray:
    """The field as it stands this far to the right and down, its edges carried on."""
    for by, axis in ((y, 0), (x, 1)):
        whole = int(np.floor(by))
        at = np.arange(field.shape[axis]) + whole
        near, far = (field.take(at + i, axis=axis, mode="clip") for i in (0, 1))
        field = near + F32(by - whole) * (far - near)
    return field
