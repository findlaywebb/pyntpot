"""A line of outlines strayed from as a hand strays from it: no two letters alike.

Key function: `wandered`, which moves every point of a line's letters by one smooth warp.

The warp runs along the whole line and not letter by letter, so where two letters of a cursive
touch they are moved together and still touch. Along the line the baseline rises and falls, the
letters grow and shrink, lean and stand, crowd and spread, and each is a little out of its own shape.

It does not choose how far a hand strays (an `InkingStyle` does) and lays no ink.

Invariants: a point's new place depends on its own place on the line, the type size and the seed, so
writing more after it moves nothing; at an amount of 0 the line comes back as it was.
"""

import numpy as np

from pyntpot.letters.glyph_run import GlyphRun, RunGlyph, RunWord
from pyntpot.letters.placed_noise import noise_along, noise_at

#: How far apart a contour's points are before it is moved, in em units.
_STEP = 0.05

#: Each way a line strays: how far, and over what length, both in em units.
_BASELINE = (0.024, 5.0)
_BASELINE_QUICK = (0.012, 1.7)
_HEIGHT = (0.055, 1.1)
_LEAN = (0.055, 2.3)
_PACE = (0.030, 0.9)
_SHAPE = (0.014, 0.28)


def wandered(run: GlyphRun, size: float, seed: int, amount: float) -> GlyphRun:
    """The line as this hand writes it, this time.

    Args:
        run: The line, in pixels.
        size: Its type size, in the same pixels.
        seed: Which time.
        amount: How far it strays: 0 not at all, 1 as quick handwriting does.

    Returns:
        The line with every contour moved. Its words start and end where they did.
    """
    if amount <= 0:
        return run
    words = tuple(
        RunWord(
            tuple(
                RunGlyph(
                    tuple(_moved(ring / size, seed, amount) * size for ring in glyph.contours),
                    glyph.centre,
                )
                for glyph in word.glyphs
            ),
            word.start,
            word.end,
        )
        for word in run.words
    )
    return GlyphRun(words, run.width)


def _moved(ring: np.ndarray, seed: int, amount: float) -> np.ndarray:
    """One contour moved, in em units."""
    x, y = _cut_finer(ring).T

    def stray(way: tuple[float, float], field: int) -> np.ndarray:
        """How far each point strays one way."""
        return amount * way[0] * noise_along(seed + field, x, way[1])

    far, cell = _SHAPE
    up = y * (1 + stray(_HEIGHT, 1)) + stray(_BASELINE, 2) + stray(_BASELINE_QUICK, 3)
    along = x + y * stray(_LEAN, 4) + stray(_PACE, 5)
    return np.stack(
        [
            along + amount * far * noise_at(seed + 6, x, y, cell),
            up + amount * far * noise_at(seed + 7, x, y, cell),
        ],
        1,
    )


def _cut_finer(ring: np.ndarray) -> np.ndarray:
    """A closed contour with no two neighbouring points over a step apart."""
    steps = np.diff(ring, axis=0, append=ring[:1])
    counts = np.maximum(np.ceil(np.hypot(*steps.T) / _STEP).astype(int), 1)
    segment = np.repeat(np.arange(len(ring)), counts)
    part = np.arange(len(segment)) - np.repeat(np.cumsum(counts) - counts, counts)
    return ring[segment] + steps[segment] * (part / counts[segment])[:, None]
