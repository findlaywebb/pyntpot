"""A drawing's own colour as a painter would mix it: which pigment, and how much water.

Key function: `as_thin_wash`, a pigment's name and the strength it is laid at.

`PigmentRegistry.nearest` compares a colour with each pigment at full strength, so that a pale pink is
nearest to some pale brown. Here each pigment may be thinned as well, and the pink is a little rose.

It paints nothing, and mixes no two pigments.

Invariants: the strength is 0 to 1; white is a strength of 0, which is bare paper; a pigment that covers
is passed over, as `nearest` passes over it.
"""

import numpy as np

from pyntpot.ink.colour import Colour
from pyntpot.ink.pigment_registry import PIGMENT_REGISTRY


def as_thin_wash(colour: Colour) -> tuple[str, float]:
    """The pigment that comes nearest to a colour once it is thinned, and how strong it is then.

    A wash at a strength is taken to darken white paper by that share of what the whole pigment does,
    in red, green and blue alike.

    Args:
        colour: The colour.

    Returns:
        The pigment's name, the first in the registry's order where two come as near, and its
        strength.
    """
    want = 1 - np.array(colour.rgb, float)
    washes = [pigment for pigment in PIGMENT_REGISTRY.pigments if not pigment.covers]
    whole = 1 - np.array([pigment.colour.rgb for pigment in washes], float)
    strength = np.clip(whole @ want / (whole**2).sum(axis=1), 0.0, 1.0)
    off = np.hypot.reduce(strength[:, None] * whole - want, axis=1)
    best = int(off.argmin())
    return washes[best].name, float(strength[best])
