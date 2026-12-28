"""Ruled lines over an area: what is drawn where there is no number.

Key function: `hatched`, which a key of the caller's own takes its sample from.

It draws nothing.

Invariants: the lines of two areas side by side are in line with one another; none goes outside the area.
"""

import math
from collections.abc import Sequence

import numpy as np

from pyntpot.charts import Inked

#: How far apart the lines are, in pixels, and their slope in degrees.
_APART_PX, _SLOPE_DEG = 9.0, -45.0
_ANGLE = math.radians(_SLOPE_DEG)
#: Along the lines, and square to them.
_ALONG = np.array([math.cos(_ANGLE), math.sin(_ANGLE)])
_ASIDE = np.array([-math.sin(_ANGLE), math.cos(_ANGLE)])


def hatched(
    rings: Sequence[np.ndarray], bare: Sequence[np.ndarray] = (), *, gives_way: bool = True
) -> Inked:
    """Ruled lines over an area, as `Shaded` rules a country with no number.

    `charts.Drawn(lines=[atlas.hatched([box], gives_way=False)])` is the sample of a key that a caller makes.

    Args:
        rings: Its outlines and its holes, in full-size pixels.
        bare: The outlines and the holes of what is left out of it, such as a lake that is partly in it.
        gives_way: Whether the lines stop where a word or a key stands.
    """
    area, out = _Edges(rings), _Edges(bare)
    lines = []
    for level in area.levels():
        own = area.meets(level)
        cuts = np.concatenate([own, out.meets(level)])
        order = np.argsort(cuts, kind="stable")
        of_area = order < len(own)
        inside = np.cumsum(of_area) % 2 == 1
        outside = np.cumsum(~of_area) % 2 == 0
        ends = cuts[order]
        lines += [
            np.stack([_ALONG * x + _ASIDE * level for x in (ends[n], ends[n + 1])])
            for n in np.flatnonzero((inside & outside)[:-1])
            if ends[n + 1] > ends[n]
        ]
    return Inked(lines, "hair", "ruled", gives_way=gives_way)


class _Edges:
    """The sides of some rings, measured along the lines and square to them."""

    def __init__(self, rings: Sequence[np.ndarray]) -> None:
        turn = np.stack([_ALONG, _ASIDE], axis=1)
        given = [np.asarray(ring, np.float64) @ turn for ring in rings]
        self.starts = np.concatenate([*given, np.zeros((0, 2))])
        self.ends = np.concatenate(
            [*(np.roll(ring, -1, axis=0) for ring in given), np.zeros((0, 2))]
        )

    def levels(self) -> np.ndarray:
        """Where the lines are that some side may meet."""
        if not len(self.starts):
            return np.zeros(0)
        low, high = self.starts[:, 1].min() / _APART_PX, self.starts[:, 1].max() / _APART_PX
        return _APART_PX * np.arange(math.ceil(low), math.floor(high) + 1)

    def meets(self, level: float) -> np.ndarray:
        """Where the sides meet a line, along it and in order."""
        over = (self.starts[:, 1] <= level) != (self.ends[:, 1] <= level)
        a, b = self.starts[over], self.ends[over]
        return np.sort(a[:, 0] + (level - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0]))
