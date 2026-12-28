"""The outline of a coverage mask: the rings that, filled, give it back.

Key function: `traced`, from a mask to closed lines.

A ring runs clockwise round what is covered and the other way round a hole, so it fills the same by
either fill rule.

It smooths nothing and draws nothing.

Invariants: every ring is closed; no ring crosses itself or another before it is simplified; what is
covered up to the mask's edge is closed along that edge.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.level_tracing import crossed
from pyntpot.ink.line_geometry import thinned

#: A pixel is inside where it is covered this much.
_LEVEL = 0.5
#: The fewest points of a ring that encloses anything, its first point counted again at its end.
_FEWEST = 4
_PLANE = 2


def traced(mask: np.ndarray, tolerance: float) -> list[np.ndarray]:
    """The outline of what a mask covers.

    Source: `marching-squares` in docs/explanation/references.md.

    Args:
        mask: The coverage, `(h, w)` in 0 to 1.
        tolerance: The furthest, in pixels, a point left out may stand off the line.

    Returns:
        A closed `(n, 2)` line for each edge there is, outer edges and holes, in pixels, y down.
        One that encloses nothing once it is simplified is left out.

    Raises:
        ValueError: When the mask is not `(h, w)` or not finite, or the tolerance is under 0.
    """
    checked("mask", mask)
    if mask.ndim != _PLANE:
        raise ValueError(f"mask has shape {mask.shape}, and a mask is (h, w)")
    if not 0 <= tolerance < math.inf:
        raise ValueError(f"the tolerance is a distance of 0 or more, got {tolerance}")
    onward, places = crossed(np.pad(mask.astype(np.float64), 1), _LEVEL, -0.5)
    rings = []
    while onward:
        start, at = onward.popitem()
        ring = [places[start], places[at]]
        while at != start:
            at = onward.pop(at)
            ring.append(places[at])
        kept = thinned(np.array(ring), tolerance)
        if len(kept) >= _FEWEST:
            rings.append(kept)
    return rings[::-1]
