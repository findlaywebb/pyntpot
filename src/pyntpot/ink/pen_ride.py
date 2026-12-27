"""The pen along its strokes: how wide, how dark and how dry it is at every sample.

Key names: `Ride`, those three; `pen_ride`, which works them out from a `Pen`; `begun`, how much
of a stroke, and no dot, each stroke is; `steps`, the way from each sample to the next.

It lays nothing. Where a stroke goes is the caller's, in a `PenPath`. Everything here is at full
size, whatever the sheet's scale.

Invariants: a stroke's own width and dryness depend on the seed and the stroke; how full the
pen is follows from the strokes before it in the order they are given, and a pen with a
`dip_px` of 0 is full for all of them; a stroke of no length is as wide as the pen.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.noise import F32
from pyntpot.ink.pen import Pen
from pyntpot.ink.pen_path import PenPath, stray

#: The paces of the noises along a stroke, in pixels, each with its share: the width's, the
#: ink's and the dryness's.
_WIDTH_STRAY = ((38.0, 1.0), (9.0, 0.5))
_INK_STRAY = ((22.0, 0.1),)
_DRY_STRAY = ((85.0, 0.8), (19.0, 0.5))
#: How much of the dryness noise is wet, and what is left is multiplied by.
_WET, _DRIER = 0.15, 1.5
#: How far from either end the hand is at full speed.
_RUN_PX = 60.0
#: How many of its widths long a stroke is when it is all stroke and no dot.
_STROKE_WIDTHS = 2.0
#: The most of a stroke its taper takes, and the powers a taper and a load fall by.
_TAPER, _TAPER_POWER, _LOAD_POWER = 0.45, 0.7, 1.5
#: How dry a pen is when its load is spent, for each share it drains.
_SPENT = 0.9
#: The blob's reach: a share of the width and a little more, in pixels.
_BLOB_WIDTHS, _BLOB_PX = 0.9, 0.6
#: A length under this is none.
_NONE = 1e-6


@dataclass(frozen=True)
class Ride:
    """The pen at each sample of a `PenPath`: half its width, how dark and how dry it is."""

    half: np.ndarray
    ink: np.ndarray
    dry: np.ndarray


def pen_ride(
    path: PenPath, pen: Pen, seed: int, widths: Sequence[np.ndarray | None] | None
) -> Ride:
    """How wide, how dark and how dry the pen is at every sample.

    Args:
        path: The strokes.
        pen: The pen.
        seed: The seed of every stroke's noise.
        widths: A width multiplier along each stroke, or None for one that wants none.

    Returns:
        The three, each `float32` and a value a sample.
    """
    t, left = path.t, path.length[path.own] - path.t
    # A dot has no way to be pulled and no end to lift from: all that comes in with length.
    real = begun(path, pen)[path.own]
    wide = 1 + pen.vary * _strayed(path, _WIDTH_STRAY, 1, seed)
    wide *= 1 + real * pen.swell * _pull(path, pen)
    running = np.clip(np.minimum(t, left) / _RUN_PX, 0, 1)
    wide *= 1 - real * pen.speed * running
    wide *= 1 + real * pen.blob * np.exp(-((t / (_BLOB_WIDTHS * pen.width_px + _BLOB_PX)) ** 2))
    taper = np.maximum(np.minimum(pen.lift_px, _TAPER * path.length), _NONE)[path.own]
    wide *= 1 - real * (1 - pen.lift_to) * (1 - np.clip(left / taper, 0, 1) ** _TAPER_POWER)
    spent = _spent(path, pen)
    wide *= 1 - pen.drain / 2 * spent
    if widths is not None:
        wide *= _profiled(path, widths)
    ink = pen.ink * (1 + _strayed(path, _INK_STRAY, 3, seed)) * (1 - pen.drain * spent)
    dry = _DRIER * np.clip(_strayed(path, _DRY_STRAY, 4, seed) - _WET, 0, 1)
    dry += _SPENT * pen.drain * spent + pen.speed / 2 * running
    half = np.maximum(wide * pen.width_px / 2, 0)
    return Ride(half.astype(F32), np.clip(ink, 0, 1).astype(F32), dry.astype(F32))


def begun(path: PenPath, pen: Pen) -> np.ndarray:
    """How much of a stroke each stroke is: 0 for a dot, 1 from two of the pen's widths long."""
    return np.minimum(path.length / (_STROKE_WIDTHS * pen.width_px), 1.0)


def steps(path: PenPath) -> tuple[np.ndarray, np.ndarray]:
    """The way from each sample to the next of its stroke, across and down; none from the last."""
    dx, dy = np.diff(path.x, append=0.0), np.diff(path.y, append=0.0)
    dx[path.last] = dy[path.last] = 0.0
    return dx, dy


def _strayed(
    path: PenPath, paces: tuple[tuple[float, float], ...], channel: int, seed: int
) -> np.ndarray:
    """The sum of a few noises along each stroke, each at its pace and share."""
    total = np.zeros(len(path.t), F32)
    for k, (pace, share) in enumerate(paces):
        total += F32(share) * stray(path, pace, channel + k, seed)
    return total


def _pull(path: PenPath, pen: Pen) -> np.ndarray:
    """How far each sample goes the way the pen is pulled: 1 with it, -1 against it."""
    dx, dy = steps(path)
    # The last sample of a stroke goes the way of the one before it.
    dx[path.last], dy[path.last] = dx[path.last - 1], dy[path.last - 1]
    way = math.radians(pen.pull_deg)
    return (dx * math.cos(way) + dy * math.sin(way)) / np.maximum(np.hypot(dx, dy), _NONE)


def _spent(path: PenPath, pen: Pen) -> np.ndarray:
    """The share of its load the pen has spent at each sample, dipped between strokes."""
    if pen.dip_px == 0:
        return np.zeros(len(path.t))
    before, used = [], 0.0
    for length in path.length.tolist():
        used = 0.0 if used >= pen.dip_px else used
        before.append(used)
        used += length
    drawn = np.array(before)[path.own] + path.t
    return np.minimum(drawn / pen.dip_px, 1.0) ** _LOAD_POWER


def _profiled(path: PenPath, widths: Sequence[np.ndarray | None]) -> np.ndarray:
    """Each stroke's own width multiplier, read at its samples."""
    out = np.ones(len(path.t))
    for k, profile in enumerate(widths):
        if profile is not None:
            here = slice(path.first[k], path.last[k] + 1)
            places = np.linspace(0.0, path.length[k], len(profile))
            out[here] = np.interp(path.t[here], places, profile)
    return out
