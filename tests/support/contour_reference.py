"""The plain search `contour_distance` must equal bit for bit: one pass of the whole array per offset.

Key function: `reference_contour_distance`. It is the distance as it was first written, kept
whole and on its own (it imports nothing from `pyntpot.ink.effect_distance`), so a faster
search in the library is held to its every bit, the sign of a zero included. It is slow on a
wide radius and is for small arrays in tests only.
"""

import numpy as np

F32 = np.float32

#: The four neighbours a seed's contour crossing is looked for toward, as (row, column) steps.
_NEIGHBOURS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _shifted(plane: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """`plane` read at each pixel's neighbour `(dy, dx)` away, the edge repeated."""
    h, w = plane.shape
    padded = np.pad(plane, 1, mode="edge")
    return padded[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]


def _crossings(mask: np.ndarray, core: np.ndarray, tau: np.floating) -> np.ndarray:
    """Each pixel's signed offset to the contour along its nearest crossing, or inf."""
    best = np.full(mask.shape, np.inf, F32)
    for dy, dx in _NEIGHBOURS:
        other = _shifted(mask, dy, dx)
        across = _shifted(core, dy, dx) != core
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            frac = np.clip(np.abs((tau - mask) / (other - mask)), 0.0, 1.0)
        cand = np.where(across, np.where(core, -frac, frac), np.inf).astype(F32)
        best = np.where(np.abs(cand) < np.abs(best), cand, best)
    return best


def _slices(offset: int, size: int) -> tuple[slice, slice]:
    """The (source, destination) slices that move a plane by `offset` along one axis."""
    if offset >= 0:
        return slice(offset, None), slice(None, size - offset)
    return slice(None, size + offset), slice(-offset, None)


def _in_reach(dy: int, dx: int, reach: int, shape: tuple[int, int]) -> bool:
    """Whether the offset is searched: in the disc, not `(0, 0)`, and smaller than the array."""
    in_disc = (dy, dx) != (0, 0) and dy * dy + dx * dx <= reach * reach
    return in_disc and abs(dy) < shape[0] and abs(dx) < shape[1]


def reference_contour_distance(mask: np.ndarray, *, threshold: float, radius: float) -> np.ndarray:
    """The signed distance from each pixel centre to the contour, by the plain search.

    Args:
        mask: The line's density, float `(h, w)`; read as float32.
        threshold: The mask value at which a pixel counts as the line.
        radius: The farthest outside distance read.

    Returns:
        A float32 array of the mask's shape, as `contour_distance` documents it.
    """
    m = np.asarray(mask, F32)
    core = m >= threshold
    h, w = m.shape
    big = F32(radius + 2)
    crossing = _crossings(m, core, F32(threshold))
    seeded = np.isfinite(crossing)
    start = np.where(seeded, np.clip(crossing, -1.0, 1.0), big).astype(F32)
    best = start.copy()
    reach = int(np.ceil(radius)) + 1
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            if not _in_reach(dy, dx, reach, (h, w)):
                continue
            (sy, ty), (sx, tx) = _slices(dy, h), _slices(dx, w)
            step = F32(np.hypot(dy, dx))
            np.minimum(best[ty, tx], start[sy, sx] + step, out=best[ty, tx])
    best = np.where(core, np.minimum(best, 0.0), np.maximum(best, 0.0))
    return best.astype(F32, copy=False)
