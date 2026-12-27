"""How a bar is shaded: lines ruled along it, closer on the side away from the light.

Key functions: `shading_lines`, the lines of one bar; `thinned_strengths`, how strong the colour is on each of a row of
bars, where a brush was fuller for some than for others; `shaded_side`, the pen for the side away from the light.

Invariants: each is drawn from the bar's own place, so a table is always shaded the same, and a bar added at the
end changes none before it.
"""

from dataclasses import replace

import numpy as np

from pyntpot.charts.manner import Manner
from pyntpot.ink import Pen
from pyntpot.ink.keyed import keyed_rng

#: How far from the lit side the first line is and from the dark side the last, as shares of the bar's width.
_FIRST, _LAST = 0.10, 0.985
#: How much closer the lines are at the dark side.
_CLOSER = 1.6
#: A bar shorter than this has no room for a line, in pixels.
_SHORT_PX = 3.0
#: Over this a run of bars was done with a full brush.
_FULL = 0.8


def shading_lines(ring: np.ndarray, spacing_px: float, *, level: bool) -> list[np.ndarray]:
    """The lines ruled down one bar, no bar's like another's.

    Some bars are ruled closer than others by a third, and a line stops short of the foot here and runs over
    it there.

    Args:
        ring: The bar: the two corners of its end, then its foot from the far side back, as points along the
            foot and out from it.
        spacing_px: How far apart the lines are, about.
        level: Whether the foot is a ruled one, which no line runs over, as it does a curve.
    """
    begin, end, top = ring[0, 0], ring[1, 0], ring[0, 1]
    feet = ring[2:][::-1]
    down = 1.0 if feet[:, 1].mean() > top else -1.0
    rng = keyed_rng(0, "shading", round(float(begin) * 8), round(float(top) * 8))
    count = max(round((end - begin) / (spacing_px * rng.uniform(0.80, 1.28))), 2)
    stops = rng.choice([-1.0, 2.0, 9.0, 17.0, -7.0], p=[0.34, 0.26, 0.14, 0.08, 0.18])
    began = rng.choice([0.0, 4.0, 9.0], p=[0.7, 0.2, 0.1])
    share = 1 - (1 - np.linspace(_FIRST, _LAST, count)) ** _CLOSER
    along = np.clip(begin + share * (end - begin) + rng.normal(0, 0.45, count), begin, end)
    first = top + down * (
        np.abs(rng.normal(0, 1.6, count)) + 1 + began * rng.uniform(0.6, 1.2, count)
    )
    last = np.interp(along, feet[:, 0], feet[:, 1])
    last -= down * (stops * rng.uniform(0.6, 1.3, count) - rng.uniform(-1.5, 2.5, count))
    if level:
        last = np.minimum(down * last, down * feet[0, 1] + 1) * down
    lean = rng.normal(0, 0.5, count)
    return [
        np.array([[a, b], [a + c, d]])
        for a, b, c, d in zip(along, first, lean, last, strict=True)
        if down * (d - b) > _SHORT_PX
    ]


def thinned_strengths(count: int) -> list[float]:
    """How strong the colour is on each of a row of bars: now and then two or three were done with a thinner brush."""
    rng = keyed_rng(0, "thinned")
    strengths: list[float] = []
    while len(strengths) < count:
        thin = bool(strengths) and strengths[-1] > _FULL
        some = rng.uniform(0.45, 0.68) if thin else rng.uniform(0.86, 1.16)
        strengths += [float(some)] * int(rng.integers(2, 4) if thin else rng.integers(3, 8))
    return strengths[:count]


def shaded_side(manner: Manner) -> Pen:
    """The pen for a bar's side away from the light: between an outline's and a heavy line's."""
    outline = manner.pens.outline
    return replace(outline, width_px=0.5 * (outline.width_px + manner.pens.heavy.width_px))
