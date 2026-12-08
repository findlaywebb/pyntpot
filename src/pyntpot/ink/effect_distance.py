"""The signed sub-pixel distance from a line's edge, and the ring coverage built on it.

Key names: `contour_distance`, the Euclidean distance in pixels from each pixel centre to the
line's contour (the mask at its threshold), and `ring_coverage`, the box-filtered coverage of a
ring beyond that contour. Both are private to `ink`: the casing, the pen casing and the reserve
call them, and a caller of `ink` never needs a distance field.

It is pure numpy, draws no random number and has no scipy. It does not blur, threshold or
dilate a mask for a caller, and it does not measure inside the line. Its cost grows with the
square of the radius: times the pixels that touch the contour where those are few, as on a
plate of lines, and times every pixel otherwise.

Invariants: the distance is at most 0 wherever `mask >= threshold` and at least 0 elsewhere,
bit for bit; outside the line it is within 0.4 px of the exact distance for a threshold from
0.2 to 0.5, wherever the nearest contour point lies on the array; a mask with no pixel at the
threshold gives `radius + 2` everywhere, and an all-line mask gives 0 everywhere.
"""

import math

import numpy as np

from pyntpot.ink.noise import F32

#: The most of an array's pixels that can touch the contour for the search to run from those
#: pixels alone, as a fraction. Past it, moving the whole array once per offset is the cheaper.
_SPARSE_SEEDS = 0.1

#: The four neighbours a seed's contour crossing is looked for toward, as (row, column) steps.
_NEIGHBOURS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _shifted(plane: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """`plane` read at each pixel's neighbour `(dy, dx)` away, the edge repeated."""
    h, w = plane.shape
    padded = np.pad(plane, 1, mode="edge")
    return padded[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]


def _crossings(mask: np.ndarray, core: np.ndarray, tau: np.floating) -> np.ndarray:
    """Each pixel's signed offset to the contour along its nearest crossing, or inf.

    Where a pixel and a 4-neighbour lie on opposite sides of the threshold, the contour is put
    where the mask, linearly interpolated between the two, equals the threshold. The offset is
    that distance from the pixel, negative inside the line and positive outside, within 1.
    """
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


def _offsets(reach: int, shape: tuple[int, int]) -> list[tuple[int, int, np.floating]]:
    """The search's `(dy, dx, step length)` offsets, row by row, in the order they are tried.

    An offset is searched when it lies in the disc of radius `reach`, is not `(0, 0)` and is
    smaller than the array along both axes.
    """
    h, w = shape
    found = []
    for dy in range(max(-reach, 1 - h), min(reach, h - 1) + 1):
        span = min(math.isqrt(reach * reach - dy * dy), w - 1)
        found += [(dy, dx, F32(np.hypot(dy, dx))) for dx in range(-span, span + 1) if dy or dx]
    return found


def _search_every_pixel(
    start: np.ndarray, offsets: list[tuple[int, int, np.floating]]
) -> np.ndarray:
    """The least of each pixel's `start` and every `start + step` an offset away, on the array.

    The whole array is moved once per offset, so the cost is the array's size times the
    offsets, whatever the mask holds.
    """
    h, w = start.shape
    best = start.copy()
    for dy, dx, step in offsets:
        (sy, ty), (sx, tx) = _slices(dy, h), _slices(dx, w)
        np.minimum(best[ty, tx], start[sy, sx] + step, out=best[ty, tx])
    return best


def _search_from_seeds(
    start: np.ndarray, seeded: np.ndarray, offsets: list[tuple[int, int, np.floating]], reach: int
) -> np.ndarray:
    """`_search_every_pixel`'s result, bit for bit, reading only the seeded pixels.

    A pixel that is not a seed starts at the cap, above every seed, so its `start + step`
    lowers nothing and only the seeds need moving: each offset lowers the pixels that far from
    a seed, in the same order of offsets, so every pixel meets the same values in the same
    order. The cost is the seeds times the offsets. The array is worked on with a margin of
    `reach` round it, so a seed's step past an edge lands in the margin and is dropped.
    """
    h, w = start.shape
    wide = w + 2 * reach
    padded = np.full((h + 2 * reach, wide), np.inf, F32)
    padded[reach : reach + h, reach : reach + w] = start
    flat = padded.reshape(-1)
    rows, columns = np.nonzero(seeded)
    at = (rows + reach) * wide + columns + reach
    value = start[rows, columns]
    moved = np.empty_like(value)
    for dy, dx, step in offsets:
        target = at - (dy * wide + dx)
        np.add(value, step, out=moved)
        flat[target] = np.minimum(flat[target], moved)
    return padded[reach : reach + h, reach : reach + w]


def contour_distance(mask: np.ndarray, *, threshold: float, radius: float) -> np.ndarray:
    """The signed distance in pixels from each pixel centre to the line's contour.

    The contour is where the mask crosses `threshold`, placed by linear interpolation between
    neighbouring pixels, and the distance to it is the minimum, over every pixel within
    `ceil(radius) + 1` of that pixel, of the pixel's offset plus the straight-line step between
    them. The cost grows with the square of `radius`, times the pixels beside the contour
    where they are at most a tenth of the array and times the whole array otherwise; the
    result is the same to the bit either way.

    Args:
        mask: The line's density, float `(h, w)`; read as float32.
        threshold: The mask value at which a pixel counts as the line.
        radius: The farthest outside distance the caller reads; the result is accurate for
            outside distances up to it, and capped at `radius + 2` beyond.

    Returns:
        A float32 array of the mask's shape. Outside the line (`mask < threshold`) it is the
        distance, from 0 to `radius + 2`. Inside (`mask >= threshold`) only the sign is
        claimed: the value is 0 or negative. A mask with no pixel at `threshold` gives
        `radius + 2` everywhere; a mask with no pixel below it gives 0 everywhere.
    """
    m = np.asarray(mask, F32)
    core = m >= threshold
    big = F32(radius + 2)
    crossing = _crossings(m, core, F32(threshold))
    seeded = np.isfinite(crossing)
    start = np.where(seeded, np.clip(crossing, -1.0, 1.0), big).astype(F32)
    reach = int(np.ceil(radius)) + 1
    offsets = _offsets(reach, m.shape)
    if offsets and np.count_nonzero(seeded) <= _SPARSE_SEEDS * m.size:
        best = _search_from_seeds(start, seeded, offsets, reach)
    else:
        best = _search_every_pixel(start, offsets)
    best = np.where(core, np.minimum(best, 0.0), np.maximum(best, 0.0))
    return best.astype(F32, copy=False)


def ring_coverage(distance: np.ndarray, width_px: float) -> np.ndarray:
    """The box-filtered coverage of the ring `[0, width_px]` beyond the contour.

    Args:
        distance: A `contour_distance` result.
        width_px: The ring's width, from the line's edge, at least 0.

    Returns:
        `clip(width_px + 0.5 - d, 0, 1) * clip(d + 0.5, 0, 1)`: 1 where the pixel lies wholly
        in the ring, 0 where it lies wholly outside, and the covered fraction between.
    """
    outer = np.clip(F32(width_px) + F32(0.5) - distance, 0.0, 1.0)
    inner = np.clip(distance + F32(0.5), 0.0, 1.0)
    return (outer * inner).astype(F32, copy=False)
