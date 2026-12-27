"""The ink of many strokes laid at once, in the order they would be laid one by one.

Key names: `Laid`, some strokes' ink, worked out and not yet laid; `lay_in_order`, which lays it; `blots`,
the set-down blot of each of many strokes.

An accumulator is a sum of rounded sums, so its last bits depend on the order. Strokes worked out
together are put back in their own order here, with a stroke's four corners in the order
`pyntpot.ink.deposit.deposit` lays them and its blot after them.

It draws nothing and works out no weights.

Invariants: every accumulator ends with the bits `deposit` and `pool` would leave.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.batch_fields import Lengths
from pyntpot.ink.brush import Brush
from pyntpot.ink.deposit import blot, blot_share, corners
from pyntpot.ink.noise import F32
from pyntpot.ink.stroke import Lay


@dataclass(frozen=True)
class Laid:
    """Some strokes' ink, before it is laid.

    Attributes:
        order: Each stroke's place among all those laid with it.
        counts: How many samples along each are its own.
        at: The pixel each corner of each sample falls on, `(strokes, 4, samples, tip)`, as a place in
            the flat accumulator.
        inks: What it adds to each accumulator, the same shape.
        blots: The pixels of each stroke's blot and what it adds there, `(strokes, pixels)`, or None.
    """

    order: np.ndarray
    counts: np.ndarray
    at: np.ndarray
    inks: list[np.ndarray]
    blots: tuple[np.ndarray, np.ndarray] | None


def split_corners(
    pos: tuple[np.ndarray, np.ndarray], weights: Sequence[np.ndarray], shape: tuple[int, int]
) -> tuple[np.ndarray, list[np.ndarray]]:
    """Each sample's four pixels and what it gives each, the corners on an axis after the strokes'."""
    k, *rest = pos[0].shape
    at = np.empty((k, 4, *rest), np.intp)
    inks = [np.empty((k, 4, *rest), g.dtype) for g in weights]
    for nth, (iy, ix, wx, wy, keep) in enumerate(corners(pos, shape)):
        at[:, nth] = iy * shape[1] + ix
        for ink, g in zip(inks, weights, strict=True):
            ink[:, nth] = g * wx * wy * keep
    return at, inks


def lay_in_order(targets: Sequence[np.ndarray], groups: Sequence[Laid]) -> None:
    """Lay every stroke of every group, in the strokes' order.

    Args:
        targets: The accumulators, the ink's first, each added to in place.
        groups: The strokes, each in one group.
    """
    places = np.concatenate([g.order for g in groups])
    own = np.concatenate([4 * g.counts * g.at.shape[3] for g in groups])
    blotted = np.concatenate(
        [np.full(len(g.order), g.blots[0].shape[1] if g.blots else 0) for g in groups]
    )
    sizes = np.empty(len(places), np.intp)
    sizes[places] = own + blotted
    starts = np.cumsum(sizes) - sizes
    at = np.empty(int(sizes.sum()), np.intp)
    kinds = [np.result_type(*(g.inks[n].dtype for g in groups)) for n in range(len(targets))]
    # A blot is the ink's alone: the other accumulators are given none of it.
    inks = [np.zeros(len(at), kind) for kind in kinds]
    for g in groups:
        across = g.at.shape[3]
        for n, (start, count) in enumerate(
            zip(starts[g.order].tolist(), g.counts.tolist(), strict=True)
        ):
            stop = start + 4 * count * across
            at[start:stop] = g.at[n, :, :count].ravel()
            for ink, each in zip(inks, g.inks, strict=True):
                ink[start:stop] = each[n, :, :count].ravel()
            if g.blots:
                end = stop + g.blots[0].shape[1]
                at[stop:end], inks[0][stop:end] = g.blots[0][n], g.blots[1][n]
    for target, ink in zip(targets, inks, strict=True):
        np.add.at(target.reshape(-1), at, ink)


def blots(
    lay: Lay,
    pos: tuple[np.ndarray, np.ndarray],
    live: np.ndarray,
    down: np.ndarray,
    around: tuple[Brush, Lengths, tuple[int, int]],
) -> tuple[np.ndarray, np.ndarray]:
    """The blot each stroke leaves where it is set down, as `pyntpot.ink.deposit.pool` lays it.

    Args:
        lay: The strokes, laid out.
        pos: Where each sample lands.
        live: Which samples lay ink.
        down: Which strokes are set down on the paper; the others leave none.
        around: The brush, how many samples are each stroke's own, and the accumulator's shape.

    Returns:
        The pixels as places in the flat accumulator, and the ink on each, `(strokes, pixels)`.
    """
    b, _, (h, w) = around
    span, whole = blot(b)
    away = np.arange(-span, span + 1)
    # `rint` and `round` both go to the even one of two.
    rows, cols = (
        np.rint(line[:, 0]).astype(np.intp)[:, None] + away for line in (lay.tr.y, lay.tr.x)
    )
    on = ((rows >= 0) & (rows < h))[:, :, None] & ((cols >= 0) & (cols < w))[:, None, :]
    on &= down[:, None, None]
    share = blot_share(_covers(lay, pos, live, on, (rows, cols), around[1]), b.width)
    ink = np.where(on, whole * share, F32(0.0))
    at = np.clip(rows, 0, h - 1)[:, :, None] * w + np.clip(cols, 0, w - 1)[:, None, :]
    return at.reshape(len(at), -1), ink.reshape(len(at), -1)


def _covers(
    lay: Lay,
    pos: tuple[np.ndarray, np.ndarray],
    live: np.ndarray,
    on: np.ndarray,
    window: tuple[np.ndarray, np.ndarray],
    lengths: Lengths,
) -> np.ndarray:
    """`pyntpot.ink.deposit.nib_cover` for many strokes, over windows of one size.

    A window that hangs over the edge is not cut: its pixels off the paper are left at 0.
    """
    k, side, _ = on.shape
    # The first and last pixel of each window that is on the paper, down and across.
    edges = [(_first(line), side - 1 - _first(line[:, ::-1])) for line in (on.any(2), on.any(1))]
    (y0, y1), (x0, x1) = (
        (places[np.arange(k), first].astype(np.float64), places[np.arange(k), last] + 1.0)
        for places, (first, last) in zip(window, edges, strict=True)
    )
    sx, sy = lay.tr.x[:, 0].astype(np.float64), lay.tr.y[:, 0].astype(np.float64)
    reach = np.array(
        [
            # As `nib_cover` has it: numpy's own can differ in the last bit.
            math.hypot(*far)
            for far in zip(
                np.maximum(sx - x0 + 1, x1 - sx).tolist(),
                np.maximum(sy - y0 + 1, y1 - sy).tolist(),
                strict=True,
            )
        ]
    )
    reach = reach + np.abs(lay.off).max(axis=(1, 2)).astype(np.float64)
    set_down = (lay.tr.t <= reach[:, None]) & (
        np.arange(lay.tr.t.shape[1]) < lengths.counts[:, None]
    )
    px, py = pos
    x0, x1, y0, y1 = (edge[:, None, None] for edge in (x0, x1, y0, y1))
    near = live & set_down[:, :, None] & on.any(axis=(1, 2))[:, None, None]
    near &= (px > x0 - 1) & (px < x1) & (py > y0 - 1) & (py < y1)
    who, sample, _ = near.nonzero()
    along = np.asarray(lay.tr.total) / np.maximum(lengths.counts - 1, 1)
    across = lay.ink.width / max(lay.smp.m_hi - 1, 1)
    g = (along.astype(across.dtype)[:, None] * across)[who, sample]
    # A pixel's margin all round, so every corner of a sample the mask keeps lands inside.
    qx = px[near].astype(np.float64) - (window[1][who, 0] - 1)
    qy = py[near].astype(np.float64) - (window[0][who, 0] - 1)
    fx, fy = np.floor(qx), np.floor(qy)
    ax, ay = qx - fx, qy - fy
    wide = side + 2
    at = (who * wide + fy.astype(np.intp)) * wide + fx.astype(np.intp)
    places = np.concatenate((at, at + 1, at + wide, at + wide + 1))
    shares = np.concatenate(
        (g * (1 - ax) * (1 - ay), g * ax * (1 - ay), g * (1 - ax) * ay, g * ax * ay)
    )
    cover = np.bincount(places, shares, minlength=k * wide * wide).reshape(k, wide, wide)
    return np.where(on, np.minimum(cover[:, 1:-1, 1:-1], 1.0), 0.0).astype(F32)


def _first(line: np.ndarray) -> np.ndarray:
    """The place of the first True in each row, or 0."""
    return line.argmax(axis=1)
