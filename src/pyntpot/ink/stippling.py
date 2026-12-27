"""Stipple: tone made of dots, more of them where it is darker.

Key function: `stipple`, which turns a tone into dots, each a line of one point, as `ink_lines`
takes with a `Pen`.

It inks nothing and chooses no pen. The dots are all alike: a tone whose dots grow as well is
`tint`'s.

Invariants: no dot lies nearer to an earlier one than the spacing where it lies; none lies where
the tone is 0; the dots are a pure function of the arguments.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.placed_points import PlacedPoints

#: Places tried, for each square of the nearest spacing.
_TRIES = 6
#: A tone has rows and columns.
_PLANE = 2


def stipple(
    tone: np.ndarray, *, spacing_px: tuple[float, float] = (2.5, 12.0), seed: int = 0
) -> list[np.ndarray]:
    """Dots that shade a plate, as many as it is dark.

    The dots are placed at random, each kept if none lies too near, so they show no rows. Their
    number follows the tone: half the tone is half the dots.

    Source: `poisson-disc` in docs/explanation/references.md.

    Args:
        tone: How dark each pixel is, `(h, w)` in 0 to 1. No dot lies where it is 0.
        spacing_px: The least that two dots lie apart at a tone of 1, and at the palest tone, in the tone's
            own pixels. Between, it is the first over the square root of the tone.
        seed: The seed the places are drawn from.

    Returns:
        One `(1, 2)` array of x and y a dot, in the order they were placed.

    Raises:
        ValueError: When the tone is not `(h, w)`, is outside 0 to 1 or is not finite; or when the
            spacings are not over 0 or not in order.
    """
    if tone.ndim != _PLANE:
        raise ValueError(f"tone has shape {tone.shape}, and a tone is (h, w)")
    checked("tone", tone)
    if tone.max(initial=0.0) > 1:
        raise ValueError("tone goes over 1")
    near, far = spacing_px
    if not 0 < near <= far < math.inf:
        raise ValueError(f"spacing_px is (nearest, farthest), both over 0, got {spacing_px}")
    h, w = tone.shape
    rng = np.random.default_rng(seed)
    places = rng.random((math.ceil(_TRIES * h * w / near**2), 2)) * (w, h)
    dark = tone[places[:, 1].astype(np.intp), places[:, 0].astype(np.intp)].astype(np.float64)
    gap = np.minimum(near / np.sqrt(np.maximum(dark, (near / far) ** 2)), far)
    # Where the dots are far apart most places would be refused: try only as many as could fit.
    tried = (dark > 0) & (rng.random(len(places)) < (near / gap) ** 2)
    placed = PlacedPoints((h, w), near)
    dots = []
    for (x, y), apart in zip(places[tried].tolist(), gap[tried].tolist(), strict=True):
        if not placed.near(x, y, apart):
            placed.add([(x, y)])
            dots.append(np.array([[x, y]]))
    return dots
