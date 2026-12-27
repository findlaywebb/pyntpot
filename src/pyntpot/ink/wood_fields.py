"""What a printer's block and his hand leave in a flat colour: the plank's grain, and a graded wipe.

Key functions: `wood_grain`, the lines of a cherry plank, for an `Impression` to print with; and
`bokashi`, the grade a printer wipes into the colour on a block, for the `tone` of `print_block`.

Both return a field the size of the sheet, in 0 to 1. They print nothing.

Invariants: each is a pure function of its arguments and the sheet's size and scale; the lines of a
plank never cross; a grade is 1 before the place where it is dark and `low` past the place where it
is pale, and its streaks lie across the way it fades.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.grain import resized
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, fbm_aniso, smoothstep
from pyntpot.ink.polyline import Point
from pyntpot.ink.proof_noise import proof_fbm_aniso
from pyntpot.ink.sheet import Sheet

#: How far the lines of a plank wander, in line widths, over long lengths and over short ones, with
#: the cell of each wander in full-size pixels and how much longer it is along the plank.
_WANDER = ((9.0, 260.0, 7.0), (1.6, 60.0, 9.0))
#: A year's wood is pale for most of its width and then dark, and stops at once.
_LATE, _STOP = 0.45, 0.1
#: How wide a year is, against the middling one: the least and the most.
_YEARS = (0.45, 1.9)
#: How wide a knot is, in line widths, and how much longer than wide it is.
_KNOT, _KNOT_LONG = (5.0, 11.0), 3.4
#: The share of the grain that is pores, and the cell and stretch of one.
_PORES, _PORE = 0.2, (2.4, 16.0)
#: How far the edge of a wipe strays, as a share of the grade, and the cell and stretch of that.
_STRAY, _STRAY_CELL = 0.22, (150.0, 3.0)
#: The streaks a damp cloth leaves, as a share of the tone, and their cells and stretch.
_STREAK, _STREAK_CELL = 0.22, (7.0, 16.0)


def wood_grain(
    sheet: Sheet, *, line_px: float = 8.0, knots: int = 1, angle: float = 0.0, seed: int = 0
) -> np.ndarray:
    """The lines of a plank, as they show in a flat colour printed from it.

    Args:
        sheet: The paper.
        line_px: How far apart the lines lie, in the middling run.
        knots: How many knots the lines bend round.
        angle: The way the plank lies, in radians from the page's horizontal, y down.
        seed: Another seed is another plank. Blocks cut from one plank share a seed. A proof has the print's
            plank, and takes as long as the print to make it.

    Returns:
        A field, `(h, w)` in 0 to 1: high where the wood is hard and prints pale.

    Raises:
        ValueError: When `line_px` is not over 0, or `knots` is under 0.
    """
    if not 0 < line_px < math.inf:
        raise ValueError(f"line_px is over 0, got {line_px}")
    if knots < 0:
        raise ValueError(f"knots is 0 or more, got {knots}")
    rng = keyed_rng(seed, "plank")
    # A proof's plank is the print's, worked out at full size and averaged. On a sheet that is larger than full
    # size only the run of the lines is, and they are cut as finely as the sheet is.
    shape, whole = (sheet.h, sheet.w), sheet._full
    lines = _lines(whole, (line_px, knots, angle), rng)
    first, last = float(lines.min()), float(lines.max())
    larger = sheet.scale > 1
    if larger:
        lines = resized(lines, shape)
    years = rng.uniform(*_YEARS, max(int(last - first), 1) + 2)
    edges = np.concatenate([[0.0], np.cumsum(years)])
    count = np.interp(
        (lines - first) * F32(edges[-1] / (last - first + 1)), edges, range(len(edges))
    )
    part = (count % 1.0).astype(F32)
    late = np.clip((part - F32(1 - _LATE - _STOP)) / F32(_LATE), 0, 1) * np.clip(
        (1 - part) / F32(_STOP), 0, 1
    )
    strength = rng.uniform(0.35, 1.0, len(edges) + 1)[count.astype(np.intp)].astype(F32)
    if larger:
        pores = streaks(sheet, (*_PORE, angle), 2, rng)
    else:
        pores = fbm_aniso(whole, _PORE[0], 2, rng, _PORE[1], angle)
    plank = np.clip((1 - F32(_PORES)) * late * strength + F32(_PORES) * pores, 0, 1)
    return plank if plank.shape == shape else resized(plank, shape)


def _lines(
    shape: tuple[int, int], how: tuple[float, int, float], rng: np.random.Generator
) -> np.ndarray:
    """How many lines of a plank lie before each pixel at full size: evenly apart, wandering, bent round knots.

    `how` is how far apart they lie, how many knots there are and the way the plank lies.
    """
    line_px, knots, angle = how
    row, column = np.arange(shape[0], dtype=F32)[:, None], np.arange(shape[1], dtype=F32)[None, :]
    cos, sin = F32(math.cos(angle)), F32(math.sin(angle))
    along, across = column * cos + row * sin, row * cos - column * sin
    lines = across / F32(line_px)
    for far, cell, stretch in _WANDER:
        lines += F32(far) * (fbm_aniso(shape, cell, 2, rng, stretch, angle) - F32(0.5))
    for _ in range(knots):
        x, y = rng.uniform((along.min(), across.min()), (along.max(), across.max()))
        wide = rng.uniform(*_KNOT)
        up = (across - F32(y)) / F32(line_px * wide)
        far = np.hypot((along - F32(x)) / F32(line_px * wide * _KNOT_LONG), up)
        lines += F32(0.45 * wide) * np.tanh(4 * up) * np.exp(-(far**2))
    return lines


def bokashi(
    sheet: Sheet, dark: Point, pale: Point, *, low: float = 0.0, seed: int = 0
) -> np.ndarray:
    """A colour graded by hand: brushed on full at one side of a damp block and wiped away.

    Args:
        sheet: The paper.
        dark: A place, in the sheet's pixels, up to which the colour is full.
        pale: A place past which it is `low`. The grade runs straight from one to the other.
        low: What is left of the colour there, 0 to 1.
        seed: Another seed is another wipe.

    Returns:
        A field, `(h, w)` in `low` to 1, a little streaked across the way it fades, as the cloth
        went. Give it to `print_block` as its `tone`, times the tone of the whole.

    Raises:
        ValueError: When the two places are one, or `low` is not in 0 to 1.
    """
    checked("low", low)
    if low > 1:
        raise ValueError(f"low is 0 to 1, got {low}")
    (x0, y0), (x1, y1) = dark, pale
    far = math.hypot(x1 - x0, y1 - y0)
    if not 0 < far < math.inf:
        raise ValueError(f"a grade goes from one place to another, got {dark} and {pale}")
    rng = keyed_rng(seed, "bokashi")
    row, column = np.ogrid[0 : sheet.h, 0 : sheet.w]
    gone = ((column - x0) * (x1 - x0) + (row - y0) * (y1 - y0)) / far**2
    wiped = math.atan2(x0 - x1, y1 - y0)
    gone = np.clip(gone, 0, 1).astype(F32)
    stray = streaks(sheet, (*_STRAY_CELL, wiped), 2, rng) - F32(0.5)
    gone += F32(4 * _STRAY) * stray * gone * (1 - gone)
    full = 1 - smoothstep(gone - F32(0.5), 1.0)
    cloth = 2 * streaks(sheet, (*_STREAK_CELL, wiped), 3, rng) - 1
    full += F32(_STREAK) * cloth * full * (1 - full) * 2
    return F32(low) + F32(1 - low) * np.clip(full, 0, 1)


def streaks(
    sheet: Sheet, fibre: tuple[float, float, float], octaves: int, rng: np.random.Generator
) -> np.ndarray:
    """Noise drawn out one way, in 0 to 1: how wide in full-size pixels, how much longer, and which way."""
    shape = (sheet.h, sheet.w)
    if sheet.scale == 1:
        return fbm_aniso(shape, fibre[0], octaves, rng, fibre[1], fibre[2])
    full = (max(round(sheet.h / sheet.scale), 1), max(round(sheet.w / sheet.scale), 1))
    return proof_fbm_aniso(shape, full, fibre, octaves, rng)
