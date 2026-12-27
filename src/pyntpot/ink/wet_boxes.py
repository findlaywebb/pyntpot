"""Where a sheet is wet, and the arrays that a step over a wet part of it is worked in.

Key names: `wet_boxes`, the boxes that hold the wet parts of a grid; `Buffers`, arrays kept from step
to step; `Box`, two slices.

It moves no water.

Invariants: every wet cell is in one box, with some room about it; no two boxes share a wet cell.
"""

from collections.abc import Iterator

import numpy as np

from pyntpot.ink.noise import F32

#: The room about a wet box, in cells, and the gap over which two are worked apart.
_ROOM, _GAP = 8, 18
#: A piece is whole when it has been looked along both ways and not cut.
_AXES = 2

Box = tuple[slice, slice]


def wet_boxes(wet: np.ndarray) -> Iterator[Box]:
    """The wet parts of the grid, each in a box with some room, split where a gap is wide."""
    waiting = [(0, 0, wet, 0, 0)]
    while waiting:
        y, x, part, axis, uncut = waiting.pop()
        filled = np.flatnonzero(part.any(1 - axis))
        if not len(filled):
            continue
        cuts = np.flatnonzero(np.diff(filled) > _GAP)
        starts, ends = filled[np.r_[0, cuts + 1]], filled[np.r_[cuts, -1]] + 1
        uncut = uncut + 1 if len(starts) == 1 else 1
        for a, b in zip(starts, ends, strict=True):
            piece = part[a:b] if axis == 0 else part[:, a:b]
            top, left = (y + a, x) if axis == 0 else (y, x + a)
            if uncut > _AXES:
                yield _with_room(top, piece.shape[0]), _with_room(left, piece.shape[1])
            else:
                waiting.append((top, left, piece, 1 - axis, uncut))


def _with_room(start: int, length: int) -> slice:
    """A stretch with some room before and after it; a slice stops at the grid's end by itself."""
    return slice(int(max(start - _ROOM, 0)), int(start + length + _ROOM))


class Buffers:
    """Arrays kept from step to step, so that a step allocates none."""

    def __init__(self) -> None:
        """None yet."""
        self._kept: dict[tuple[str, tuple[int, ...], bool], np.ndarray] = {}

    def like(self, name: str, field: np.ndarray) -> np.ndarray:
        """A kept array of a field's shape, laid out in memory as it is."""
        turned = field.strides[0] < field.strides[1]
        key = name, field.shape, turned
        found = self._kept.get(key)
        if found is None:
            found = np.empty(field.shape, F32, order="F" if turned else "C")
            self._kept[key] = found
        return found
