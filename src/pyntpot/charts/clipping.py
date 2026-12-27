"""Lines and shapes cut off at the edge of a box.

Key functions: `lines_within`, the pieces of lines that lie in a box; `shape_within`, an outline cut to it.

Invariants: a cut falls on the box's edge to within a rounding error; what lies inside is not moved.
"""

from collections.abc import Sequence

import numpy as np

from pyntpot.ink import Box

#: The fewest points of a line.
_ENDS = 2


def lines_within(lines: Sequence[np.ndarray], box: Box) -> list[np.ndarray]:
    """The pieces of some lines that lie inside a box, `(left, top, right, bottom)`."""
    return [piece for line in lines for piece in _pieces(np.asarray(line, np.float64), box)]


def _pieces(line: np.ndarray, box: Box) -> list[np.ndarray]:
    """One line's pieces, by where each of its segments enters the box and leaves it."""
    low, high = np.array(box[:2]), np.array(box[2:])
    starts, ways = line[:-1], np.diff(line, axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        first, last = (low - starts) / ways, (high - starts) / ways
    level = ways == 0
    outside = level & ((starts < low) | (starts > high))
    enter = np.where(level, np.where(outside, np.inf, -np.inf), np.minimum(first, last)).max(axis=1)
    leave = np.where(level, np.inf, np.maximum(first, last)).min(axis=1)
    enter, leave = np.maximum(enter, 0), np.minimum(leave, 1)
    out: list[np.ndarray] = []
    piece: list[np.ndarray] = []
    for n in range(len(ways)):
        if enter[n] < leave[n]:
            if not piece:
                piece = [starts[n] + enter[n] * ways[n]]
            piece.append(starts[n] + leave[n] * ways[n])
        if piece and not (enter[n] < leave[n] == 1):
            out.append(np.array(piece))
            piece = []
    if len(piece) >= _ENDS:
        out.append(np.array(piece))
    return out


def shape_within(ring: np.ndarray, box: Box) -> np.ndarray:
    """An outline cut to a box, one side at a time; empty when none of it is inside."""
    kept = np.asarray(ring, np.float64)
    for axis, edge, sign in ((0, box[0], 1), (1, box[1], 1), (0, box[2], -1), (1, box[3], -1)):
        if not len(kept):
            break
        after = np.roll(kept, -1, axis=0)
        depth, next_depth = sign * (kept[:, axis] - edge), sign * (after[:, axis] - edge)
        points: list[np.ndarray] = []
        for n, (a, b) in enumerate(zip(depth, next_depth, strict=True)):
            if a >= 0:
                points.append(kept[n, :])
            if (a >= 0) != (b >= 0):
                points.append(kept[n, :] + a / (a - b) * (after[n, :] - kept[n, :]))
        kept = np.array(points).reshape(-1, 2)
    return kept
