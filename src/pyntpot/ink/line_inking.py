"""Many strokes with one brush: the loop from lines to one density.

Key function: `ink_lines`, which stamps every line into one accumulator, each from a generator
of its own, and reads the ink back.

It joins no lines end to end and mixes no brushes: a drawing in two pens is two calls.

Invariants: a stroke's bristles depend only on the seed and the stroke, never on the other
strokes laid with it, save that a line repeating an earlier one, to the nearest pixel, is told
apart by its count.
"""

from collections import Counter
from collections.abc import Sequence

import numpy as np

from pyntpot.ink.brush import Brush, ink_aux
from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.noise import F32
from pyntpot.ink.pad import ink_density
from pyntpot.ink.polyline import Point
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.stamping import stamp

#: A line is named for its generator by its points rounded to this many render pixels.
_KEY_GRID_PX = 1.0


def ink_lines(
    lines: Sequence[np.ndarray | Sequence[Point]],
    brush: Brush,
    sheet: Sheet,
    *,
    seed: int = 0,
    widths: Sequence[np.ndarray | None] | None = None,
) -> np.ndarray:
    """Every line stroked with one brush, as one density.

    Strokes that cross are no blacker than one heavy stroke, because the ink is
    saturated once, over all of them.

    Taking a stroke out moves no bristle of the others, unless one of them was
    the same line to the nearest pixel. Their density may still
    shift, by a few hundredths: every brush of the brush sheet breaks along its
    stroke (`dir_dry`), and how hard it breaks is measured over all the ink laid.
    A brush with that turned off leaves the others as they were.

    Args:
        lines: The strokes, each `(n, 2)` points in render pixels.
        brush: The brush they are all drawn with.
        sheet: The paper's noise fields.
        seed: The seed every stroke's generator is keyed from.
        widths: A width multiplier along each stroke, sampled evenly from its
            start to its end, or None for a stroke that wants none.

    Returns:
        Density in 0 to 1, the size of the sheet.

    Raises:
        ValueError: When `widths` does not hold one profile a line.
    """
    profiles = [None] * len(lines) if widths is None else widths
    if len(profiles) != len(lines):
        raise ValueError(f"widths holds {len(profiles)} profiles, and there are {len(lines)} lines")
    acc = np.zeros((sheet.h, sheet.w), F32)
    aux = ink_aux((sheet.h, sheet.w), brush)
    seen: Counter[tuple[int, int]] = Counter()
    for line, profile in zip(lines, profiles, strict=True):
        points = np.asarray(line, np.float64)
        key = line_key(points, _KEY_GRID_PX)
        stamp(acc, points, brush, keyed_rng(seed, *key, seen[key]), aux, profile)
        seen[key] += 1
    return ink_density(acc, brush, sheet, aux)
