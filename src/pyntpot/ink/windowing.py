"""The part of a plate that a mask needs worked: a box round what it covers.

Key function: `window_round`, that box, as the rows and columns to cut any `(h, w)` array by.

A drawing has many small shapes on a large plate, and a wash worked over the whole plate for each is
mostly blank paper. `Sheet` gives the paper under a window.

It cuts nothing itself.

Invariant: everything the mask covers is inside, with the room asked for on every side that the plate
has it.
"""

import math

import numpy as np

Window = tuple[slice, slice]
"""Rows and columns of a plate."""


def window_round(mask: np.ndarray, room_px: float) -> Window | None:
    """The rows and columns a mask covers, and some room about them.

    Args:
        mask: `(h, w)`, over 0 where there is something.
        room_px: How far beyond that to go, in render pixels.

    Returns:
        The window, or None when the mask covers nothing.
    """
    room = math.ceil(room_px)
    down, across = (np.flatnonzero(mask.any(axis=axis)) for axis in (1, 0))
    if not down.size:
        return None
    rows, columns = (
        slice(max(int(at[0]) - room, 0), min(int(at[-1]) + room + 1, size))
        for at, size in zip((down, across), mask.shape, strict=True)
    )
    return rows, columns
