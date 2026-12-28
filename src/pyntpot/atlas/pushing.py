"""Discs that overlap moved until none does, each as near its own place as the others let it: a cartogram's discs.

Key function: `pushed_apart`.

It draws nothing, and changes no disc's size.

Invariants: the same discs are always moved the same way; none overlaps another or the edge of the box; what cannot be is refused.
"""

import math

import numpy as np

from pyntpot.ink import Box

#: How often every disc is pulled home and pushed off the others, and how often at the most they are then pushed only.
_ROUNDS, _LAST = 500, 10000
#: After how many of those last rounds a large disc gives way as far as a small one, which it may have shut in at an edge.
_ALIKE = 2000
#: How much of the way home a disc is pulled in the first round. It falls to nothing in the last.
_PULL = 0.08
#: How much of an overlap one push undoes. All are pushed at once, and with all of it they would swing to and fro.
_PUSH = 0.55
#: What overlap is none, in pixels.
_NONE_PX = 0.05
#: The angle between two that stand on one point, by their rows, which is never twice the same.
_GOLDEN = math.pi * (3 - math.sqrt(5))
#: How far off its place each begins, and how much further in than its edge it may be stopped, in pixels.
_ASIDE_PX = 1e-3


def pushed_apart(points: np.ndarray, radii: np.ndarray, box: Box, gap_px: float) -> np.ndarray:
    """The middles of discs moved until none overlaps another.

    Args:
        points: Where each would stand, `(n, 2)`.
        radii: How large each is.
        box: What they are kept in.
        gap_px: The paper left between two.

    Raises:
        ValueError: When the box has not room for them.
    """
    home = np.asarray(points, np.float64)
    turn = _GOLDEN * np.arange(len(home))
    aside = _ASIDE_PX * np.stack([np.cos(turn), np.sin(turn)], axis=1)
    now = home + aside
    low = np.asarray(box[:2]) + radii[:, None]
    high = np.asarray(box[2:]) - radii[:, None]
    if (low > high).any():
        raise ValueError("a disc is larger than the map")
    # Each is stopped a hair further in than the next: two at one point, or many in one line, would have no way to part.
    inset = np.minimum(np.abs(aside), (high - low) / 2)
    low, high = low + inset, high - inset
    full = f"the map has no room for {len(home)} discs of this size apart: make radius_px smaller, or leave the least out"
    # With half the gap round each, they and the paper between them are more than the box holds however they lie.
    if math.pi * np.sum((radii + gap_px / 2) ** 2) > np.prod(
        np.subtract(box[2:], box[:2]) + gap_px
    ):
        raise ValueError(full)
    apart = radii[:, None] + radii[None, :] + gap_px
    # The larger of two stands, and the smaller gives way: each is moved by the share of the other in their area.
    heavy = radii**2
    share = heavy[None, :] / np.maximum(heavy[:, None] + heavy[None, :], 1e-12)
    for n in range(_ROUNDS + _LAST):
        if n == _ROUNDS + _ALIKE:
            share = np.full_like(share, 0.5)
        if n < _ROUNDS:
            now = now + _PULL * (1 - n / _ROUNDS) * (home - now)
        off = now[:, None] - now[None]
        away = np.hypot(off[..., 0], off[..., 1])
        np.fill_diagonal(away, np.inf)
        over = np.maximum(apart - away, 0.0)
        if n >= _ROUNDS and over.max(initial=0.0) <= _NONE_PX:
            return now
        push = _PUSH * over * share / np.maximum(away, 1e-9)
        now = np.clip(now + (push[..., None] * off).sum(axis=1), low, high)
    raise ValueError(full)
