"""Many strokes with one brush or one pen: the loop from lines to one density.

Key function: `ink_lines`. With a `Brush` it stamps every line into one accumulator, each from a
generator of its own, and reads the ink back; with a `Pen` it hands them to
`pyntpot.ink.pen_inking`.

It joins no lines end to end and mixes no tools: a drawing in two pens is two calls.

Invariants: a stroke's bristles, or its pen's width and gaps, depend only on the seed and the
stroke, never on the other strokes laid with it, save that a line repeating an earlier one, to
the nearest pixel, is told apart by its count; on a sheet of another `scale` they are the same.
"""

from collections import Counter
from collections.abc import Iterator, Sequence

import numpy as np

from pyntpot.ink.brush import Brush, ink_aux, scaled_brush
from pyntpot.ink.keyed import keyed_rng, steady_key
from pyntpot.ink.noise import F32
from pyntpot.ink.pad import ink_density
from pyntpot.ink.pen import Pen
from pyntpot.ink.pen_inking import pen_density
from pyntpot.ink.polyline import Point
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.stamping_batch import Stroke, stamp_many

#: A line is named for its generator by its points rounded to this many full-size pixels.
_KEY_GRID_PX = 1.0


def ink_lines(
    lines: Sequence[np.ndarray | Sequence[Point]],
    brush: Brush | Pen,
    sheet: Sheet,
    *,
    seed: int = 0,
    widths: Sequence[np.ndarray | None] | None = None,
) -> np.ndarray:
    """Every line stroked with one brush or pen, as one density.

    Strokes in ink that cross are no blacker than one heavy stroke, because the ink is
    saturated once, over all of them. A `Pen` that is `dry` is a pencil or a crayon, and
    goes darker where it goes over itself.

    On a proof, a sheet with a `scale` under 1, a line is where it is on the print. A pointed pen's is
    as dark, within 6%. What a brush, a pencil or a crayon leaves is not in proportion to its width, so
    down to half size its line may be a quarter darker or paler, and below that further off. A brush
    under about 2 render pixels wide comes out darker: one of 2 pixels lays half as much ink again at
    a third of the size, and nearly twice as much at a quarter.

    A line of no length is a dot as wide as the pen. A brush lays nothing for a line
    under 2.5 render pixels long.

    Taking a stroke out moves no bristle of the others, unless one of them was
    the same line to the nearest pixel. Their density may still
    shift, by a few hundredths: every brush of the brush sheet breaks along its
    stroke (`dir_dry`), and how hard it breaks is measured over all the ink laid.
    A brush with that turned off leaves the others as they were. A pen's load runs on from one
    stroke to the next in the order given, so taking one out leaves the later ones as wide and as dark
    as a pen that much fuller; one with a `dip_px` of 0 leaves them as they were.

    Args:
        lines: The strokes, each `(n, 2)` points in render pixels.
        brush: The brush or the pen they are all drawn with. Its lengths are at full size, and are
            multiplied by the sheet's `scale`.
        sheet: The paper's noise fields.
        seed: The seed every stroke's own randomness is keyed from.
        widths: A width multiplier along each stroke, sampled evenly from its
            start to its end, or None for a stroke that wants none.

    Returns:
        Density in 0 to 1, the size of the sheet.

    Raises:
        ValueError: When `widths` does not hold one profile a line, or a pen is given a line that is
            not `(n, 2)` finite points.
    """
    profiles = [None] * len(lines) if widths is None else widths
    if len(profiles) != len(lines):
        raise ValueError(f"widths holds {len(profiles)} profiles, and there are {len(lines)} lines")
    if isinstance(brush, Pen):
        return pen_density(lines, brush, sheet, seed=seed, widths=profiles)
    brush = scaled_brush(brush, sheet.scale)
    acc = np.zeros((sheet.h, sheet.w), F32)
    aux = ink_aux((sheet.h, sheet.w), brush)
    stamp_many(acc, _strokes(lines, profiles, sheet.scale, seed), brush, aux)
    return ink_density(acc, brush, sheet, aux)


def _strokes(
    lines: Sequence[np.ndarray | Sequence[Point]],
    profiles: Sequence[np.ndarray | None],
    scale: float,
    seed: int,
) -> Iterator[Stroke]:
    """Each line with a generator named by its own points, and by how many like it came before."""
    seen: Counter[tuple[int, int]] = Counter()
    for line, profile in zip(lines, profiles, strict=True):
        points = np.asarray(line, np.float64)
        key = steady_key(points / scale, _KEY_GRID_PX)
        yield points, keyed_rng(seed, *key, seen[key]), profile
        seen[key] += 1
