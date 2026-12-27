"""A full-size plate's noise at another size: what a proof's paper is made from.

Key functions: `proof_fbm` and `proof_fbm_aniso`, the fields `fbm` and `fbm_aniso` draw for a
full-size plate, sampled on a plate of another size.

A field drawn afresh for a small plate is another field, and every field drawn after it from the
same generator is another too. Here the lattice is drawn at the full size, so the generator is
left where the full-size plate leaves it, and what the small plate reads off it is averaged
over the full-size pixels each of its own covers.

It knows no sheet, and a plate at full size does not come here.

Invariants: a cell is in full-size pixels, whatever the plate's size; the fields are `float32`, in
0 to 1; the generator makes the draws the full-size field makes.
"""

import math

import numpy as np

_F32 = np.float32

#: How many samples are averaged for each lattice cell a pixel covers.
_SAMPLES = 2
#: The most samples a pixel takes each way of a stretched field, which is read a point at a time.
_MOST = 3


def proof_fbm(
    shape: tuple[int, int],
    full: tuple[int, int],
    cell: float,
    octaves: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """`fbm` of a full-size plate, seen on a plate of another size.

    Args:
        shape: The plate's rows and columns.
        full: The rows and columns of the plate at full size.
        cell: The coarsest feature size, in full-size pixels.
        octaves: How many halvings of `cell` are summed.
        rng: The generator the lattices are drawn from.

    Returns:
        The field, in 0 to 1.
    """
    finest = max(cell / 2 ** (octaves - 1), 1.0)
    samples = _sample_count(shape, full, finest)
    mean, point = np.zeros(shape, _F32), np.zeros(shape, _F32)
    for i in range(octaves):
        size = max(cell / 2**i, 1.0)
        rows, columns = (int(n / size) + 3 for n in full)
        lattice = rng.random((rows, columns)).astype(_F32)
        mean += _F32(0.5**i) * _seen(lattice, shape, full, size, samples)
        point += _F32(0.5**i) * _seen(lattice, shape, full, size, 1)
    return _stretched(mean, point)


def proof_fbm_aniso(
    shape: tuple[int, int],
    full: tuple[int, int],
    fibre: tuple[float, float, float],
    octaves: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """`fbm_aniso` of a full-size plate, seen on a plate of another size.

    Args:
        shape: The plate's rows and columns.
        full: The rows and columns of the plate at full size.
        fibre: The lattice's spacing across the fibre in full-size pixels, how
            much longer than wide a fibre is, and its angle in radians.
        octaves: How many halvings of the spacing are summed.
        rng: The generator the lattices are drawn from.

    Returns:
        The field, in 0 to 1.
    """
    cell, stretch, angle = fibre
    turn = (math.cos(angle), math.sin(angle), max(stretch, 1e-3))
    count = min(_sample_count(shape, full, max(cell / 2 ** (octaves - 1), 1.0)), _MOST)
    down, across = (_spots(n, m, count) for n, m in zip(shape, full, strict=True))
    corners = _turned(np.array([0.0, full[0] - 1.0]), np.array([0.0, full[1] - 1.0]), turn)
    middle = (_spots(shape[0], full[0], 1), _spots(shape[1], full[1], 1))
    mean, point = np.zeros(shape, _F32), np.zeros(shape, _F32)
    for i in range(octaves):
        size = max(cell / 2**i, 1.0)
        low = [math.floor(_F32(c.min()) / size) for c in corners]
        spans = [
            math.floor(_F32(c.max()) / size) - n + 3 for c, n in zip(corners, low, strict=True)
        ]
        lattice = rng.random((spans[1], spans[0])).astype(_F32)
        for y in range(count):
            for x in range(count):
                at = _turned(down[y::count], across[x::count], turn)
                mean += _F32(0.5**i / count**2) * _look_up(lattice, at, low, size)
        point += _F32(0.5**i) * _look_up(lattice, _turned(*middle, turn), low, size)
    return _stretched(mean, point)


def _sample_count(shape: tuple[int, int], full: tuple[int, int], finest: float) -> int:
    """How many samples a pixel takes each way, for its mean to see the finest lattice."""
    return max(math.ceil(_SAMPLES * full[0] / shape[0] / finest), 1) if full[0] > shape[0] else 1


def _spots(n: int, full: int, count: int) -> np.ndarray:
    """Where `n` pixels, each cut into `count`, lie among the `full` pixels of the full size."""
    step = full / n
    spots = (np.arange(n * count) + 0.5) * step / count - 0.5
    return np.clip(spots, 0.0, full - 1.0).astype(_F32)


def _eased(at: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The lattice point before each spot, and how far on to the next it is, eased."""
    before = np.floor(at)
    part = at - before
    return before.astype(np.int32), part * part * (3 - 2 * part)


def _seen(
    lattice: np.ndarray, shape: tuple[int, int], full: tuple[int, int], size: float, count: int
) -> np.ndarray:
    """The lattice read on a plate, each pixel the mean of `count` samples each way."""
    down, across = (_spots(n, m, count) / _F32(size) for n, m in zip(shape, full, strict=True))
    return _read(_read(lattice, down, count).T, across, count).T


def _read(lattice: np.ndarray, at: np.ndarray, count: int) -> np.ndarray:
    """The lattice's rows at each spot, every `count` of them averaged into one."""
    before, part = _eased(at)
    rows = lattice[before]
    rows += (lattice[before + 1] - rows) * part[:, None]
    return rows if count == 1 else rows.reshape(-1, count, rows.shape[1]).mean(1, dtype=_F32)


def _turned(
    down: np.ndarray, across: np.ndarray, turn: tuple[float, float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """A plate's rows and columns as places along the fibre, squashed, and across it."""
    cos, sin, stretch = turn
    y, x = down.astype(_F32)[:, None], across.astype(_F32)[None, :]
    return (x * cos + y * sin) / stretch, y * cos - x * sin


def _look_up(
    lattice: np.ndarray, at: tuple[np.ndarray, np.ndarray], low: list[int], size: float
) -> np.ndarray:
    """The lattice at places along and across the fibre."""
    (j, along), (i, over) = (_eased(place / size) for place in at)
    j -= low[0]
    i -= low[1]
    top = lattice[i, j] + (lattice[i, j + 1] - lattice[i, j]) * along
    low_row = lattice[i + 1, j] + (lattice[i + 1, j + 1] - lattice[i + 1, j]) * along
    return top + (low_row - top) * over


def _stretched(mean: np.ndarray, point: np.ndarray) -> np.ndarray:
    """The averaged field put on the scale of the one it averages, as single pixels of it show."""
    lo, hi = float(point.min()), float(point.max())
    return np.clip((mean - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
