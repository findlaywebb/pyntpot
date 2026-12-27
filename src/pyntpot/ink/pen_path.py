"""Many lines walked at once: every stroke's samples in one array, and noise along them.

Key names: `PenPath`, the samples of many strokes end to end; `pen_path`, which makes it;
`stray`, slow noise along each stroke.

It knows no pen and lays no ink. A picture of twenty thousand short strokes would spend its time
on calls if each were an array of its own: here a stroke costs a few samples of a long one.

Invariants: a stroke's samples and its noise depend only on the seed and the stroke, its points
rounded to a pixel, never on the others, nor on the scale it was brought back from; a stroke that repeats
an earlier one, so rounded, is told apart by its count.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.keyed import steady, uniform_at
from pyntpot.ink.noise import F32
from pyntpot.ink.polyline import Point

#: A path is rows of `(x, y)`.
_PLANE, _PAIR = 2, 2
#: Odd multipliers and a shift, which mix a stroke's points into a word of 64 bits.
_MIX = np.uint64(0xBF58476D1CE4E5B9)
_NTH = np.uint64(0x94D049BB133111EB)
_CHANNEL = np.uint64(0x9E3779B97F4A7C15)
_SHIFT = np.uint64(29)


@dataclass(frozen=True)
class PenPath:
    """The samples of many strokes, end to end.

    Attributes:
        x: Each sample's column, in render pixels.
        y: Each sample's row.
        t: How far along its stroke each sample is.
        own: The number of the stroke each sample belongs to.
        first: The place of each stroke's first sample.
        last: The place of each stroke's last sample.
        length: Each stroke's length.
        key: The word that names each stroke's noise.
    """

    x: np.ndarray
    y: np.ndarray
    t: np.ndarray
    own: np.ndarray
    first: np.ndarray
    last: np.ndarray
    length: np.ndarray
    key: np.ndarray


def pen_path(lines: Sequence[np.ndarray | Sequence[Point]], step_px: float) -> PenPath:
    """Every line sampled evenly, about `step_px` apart, two samples or more to each.

    Args:
        lines: The lines, at least one, each `(n, 2)` with a point or more.
        step_px: The most that two samples of a stroke lie apart.

    Returns:
        The samples, in the order of the lines.

    Raises:
        ValueError: When a line is not `(n, 2)`, or has a point that is not finite.
    """
    arrays = [_points(line) for line in lines]
    count = np.array([len(line) for line in arrays])
    points = np.concatenate(arrays)
    start = np.cumsum(count) - count
    # One running length over all the lines, a pixel between one and the next, so that one
    # interpolation reads them all and none reads across a gap.
    leg = np.append(0.0, np.hypot(*np.diff(points, axis=0).T))
    leg[start] = 1.0
    run = np.cumsum(leg)
    begins = run[start]
    length = run[start + count - 1] - begins
    samples = np.maximum(np.ceil(length / step_px).astype(np.intp) + 1, 2)
    first = np.cumsum(samples) - samples
    own = np.repeat(np.arange(len(arrays)), samples)
    t = (np.arange(len(own)) - first[own]) * (length / (samples - 1))[own]
    half = begins + length / 2
    middle = np.stack([np.interp(half, run, points[:, k]) for k in (0, 1)], axis=1)
    named = np.concatenate([points[start], points[start + count - 1], middle], axis=1)
    x, y = (np.interp(begins[own] + t, run, points[:, k]) for k in (0, 1))
    return PenPath(x, y, t, own, first, first + samples - 1, length, _keys(named))


def stray(path: PenPath, cell_px: float, channel: int, seed: int) -> np.ndarray:
    """Smooth noise along each stroke, from -1 to 1, a new value every `cell_px`.

    Args:
        path: The strokes.
        cell_px: How far along a stroke one value eases into the next.
        channel: Which of a stroke's noises this is; another number is another noise.
        seed: The seed.

    Returns:
        The noise at each sample, `float32`.
    """
    place = path.t / cell_px
    cell = np.floor(place)
    share = place - cell
    share *= share * (3 - 2 * share)
    with np.errstate(over="ignore"):
        at = path.key[path.own] + np.uint64(channel) * _CHANNEL + cell.astype(np.uint64)
        near, far = uniform_at(seed, at), uniform_at(seed, at + np.uint64(1))
    return (2 * (near + (far - near) * share) - 1).astype(F32)


def _points(line: np.ndarray | Sequence[Point]) -> np.ndarray:
    """A line's points as `float64`, or a refusal."""
    points = np.asarray(line, np.float64)
    if points.ndim != _PLANE or points.shape[1] != _PAIR:
        raise ValueError(f"a line has shape {points.shape}, and a line is (n, 2)")
    if not np.isfinite(points).all():
        raise ValueError("a line has a point that is not finite")
    return points


def _keys(named: np.ndarray) -> np.ndarray:
    """A word for each stroke, from the points that name it and how often it came before."""
    words = np.rint(steady(named)).astype(np.int64).astype(np.uint64)
    key = np.zeros(len(words), np.uint64)
    with np.errstate(over="ignore"):
        for column in words.T:
            key = (key ^ column) * _MIX
            key ^= key >> _SHIFT
        order = np.argsort(key, kind="stable")
        opens = np.append(True, np.diff(key[order]) != 0)
        place = np.arange(len(key))
        nth = np.empty(len(key), np.uint64)
        nth[order] = place - np.maximum.accumulate(np.where(opens, place, 0))
        return key + nth * _NTH
