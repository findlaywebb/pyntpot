"""Strokes laid with a pen: from lines to a density, all of them in one pass.

Key function: `pen_density`, which `ink_lines` calls when it is given a `Pen`. How wide, how dark
and how dry each stroke is along its length is `pyntpot.ink.pen_ride`'s; here each is
laid, a short segment at a time.

It moves no line: a stroke is laid where it is given, in render pixels. The pen is worked out at
full size, on the lines over the sheet's `scale`, so the same picture at another scale is the same
strokes. Bristles are `pyntpot.ink.stamping`'s.

Invariants: ink that crosses ink is no darker than the darker of the two; graphite and wax add
up, and one stroke of either is as dark however finely it is sampled; a line of no length is
a disc of the pen's full width.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.grain import rank, tooth
from pyntpot.ink.noise import F32
from pyntpot.ink.pen import Pen
from pyntpot.ink.pen_path import PenPath, pen_path
from pyntpot.ink.pen_ride import Ride, begun, pen_ride, steps
from pyntpot.ink.polyline import Point
from pyntpot.ink.sheet import Sheet

#: The distance between samples, for a pen under `_BROAD_PX` wide and for a broader one.
_STEP_PX, _BROAD_STEP_PX, _BROAD_PX = 1.0, 1.5, 4.0
#: The pixels tested at once, so that a long picture is laid in little memory.
_BLOCK = 300_000
#: The tooth is held to this many spreads where it moves an edge.
_ROUGHEST = 1.2
#: How a skip opens, against the dryness and the tooth.
_SKIP_DRY, _SKIP_FROM, _SKIP_SLOPE, _SKIP_DEPTH = 2.0, 0.9, 0.9, 1.5
#: A line wider than this fills its own skips, and how readily.
_FINE_PX, _FILLS = 1.5, 0.35
#: Half the soft edge of a line of ink, and of a pencil's or a crayon's, in pixels.
_EDGE_PX, _SOFT_PX = 0.5, 0.35
#: How pressure takes hold of the tooth: how fast it builds, how sharply it covers, and the
#: share that is grey all through.
_BUILD, _GRIP, _GRIP_FROM, _GREY = 2.1, 1.9, 0.5, 0.2


@dataclass(frozen=True)
class _Segments:
    """The strokes cut into short segments, and the dots, which are segments of no length.

    Attributes:
        x: Where each starts.
        y: The same, its row.
        dx: How far it goes.
        dy: The same, down.
        size: Its length.
        half: Half the pen's width at its start.
        grows: What half the width gains by its end.
        ink: The density it lays.
        dry: How dry the pen is.
        dot: How much of a dot it is, 0 for a segment of a stroke.
    """

    x: np.ndarray
    y: np.ndarray
    dx: np.ndarray
    dy: np.ndarray
    size: np.ndarray
    half: np.ndarray
    grows: np.ndarray
    ink: np.ndarray
    dry: np.ndarray
    dot: np.ndarray


@dataclass(frozen=True)
class _Met:
    """The pixels some segments pass over, one entry for each segment and pixel that meet.

    Attributes:
        at: The pixel's place in the flattened sheet.
        seg: The segment's number.
        along: How far along the segment's line the pixel lies.
        off: How far it is from the nearest point of the segment.
        half: Half the pen's width at that point.
    """

    at: np.ndarray
    seg: np.ndarray
    along: np.ndarray
    off: np.ndarray
    half: np.ndarray


def pen_density(
    lines: Sequence[np.ndarray | Sequence[Point]],
    pen: Pen,
    sheet: Sheet,
    *,
    seed: int = 0,
    widths: Sequence[np.ndarray | None] | None = None,
) -> np.ndarray:
    """Every line stroked with one pen, as one density.

    Args:
        lines: The strokes, each `(n, 2)` points in render pixels. One with no points is left out.
        pen: The pen, at full size.
        sheet: The paper the pen catches on, and the scale the pen is laid at.
        seed: The seed of every stroke's own noise.
        widths: A width multiplier along each stroke, or None for one that wants none.

    Returns:
        Density in 0 to 1, the size of the sheet.
    """
    drawn = [k for k, line in enumerate(lines) if len(line)]
    laid = np.zeros(sheet.h * sheet.w, F32)
    if not drawn:
        return laid.reshape(sheet.h, sheet.w)
    scale = sheet.scale
    step = _STEP_PX if pen.width_px * scale < _BROAD_PX else _BROAD_STEP_PX
    path = pen_path([np.asarray(lines[k], np.float64) / scale for k in drawn], step / scale)
    ride = pen_ride(path, pen, seed, None if widths is None else [widths[k] for k in drawn])
    cut = _cut(path, ride, pen, scale)
    ragged = pen.ragged_px * scale / 2
    high = tooth(sheet).ravel()
    margin = _SOFT_PX if pen.dry else _EDGE_PX + ragged * _ROUGHEST
    covered = np.zeros_like(laid)
    for met in _meetings(cut, margin, (sheet.h, sheet.w)):
        if pen.dry:
            np.add.at(laid, met.at, _pressed(cut, met))
            np.maximum.at(covered, met.at, np.minimum(2 * met.half, 1))
        else:
            np.maximum.at(laid, met.at, _inked(cut, met, high[met.at], (ragged, pen.skip, scale)))
    if pen.dry:
        # A line under a pixel wide marks its own width of the pixel, as hard as a wider one would.
        laid = covered * _caught(laid, high)
    return np.clip(laid, 0.0, 1.0).reshape(sheet.h, sheet.w)


def _cut(path: PenPath, ride: Ride, pen: Pen, scale: float) -> _Segments:
    """The strokes as segments, in render pixels: one from each sample to the next, and a dot in a short stroke."""
    dx, dy = steps(path)
    x, y = path.x.copy(), path.y.copy()
    grows = np.diff(ride.half, append=F32(0))
    grows[path.last] = 0
    # A stroke's last sample begins no segment, so it is where its dot is kept, at its middle.
    middle = (path.first + path.last + 1) // 2
    x[path.last], y[path.last] = path.x[middle], path.y[middle]
    dot = np.zeros(len(x), F32)
    dot[path.last] = 1 - begun(path, pen)
    size = np.hypot(dx, dy)
    live = np.flatnonzero((ride.half + np.maximum(grows, 0) > 0) & ((size > 0) | (dot > 0)))
    lengths = (x, y, dx, dy, size, ride.half, grows)
    return _Segments(
        *(column[live] * scale for column in lengths),
        *(column[live] for column in (ride.ink, ride.dry, dot)),
    )


def _meetings(cut: _Segments, margin: float, shape: tuple[int, int]) -> Iterator[_Met]:
    """The pixels within reach of each segment, a block at a time."""
    h, w = shape
    cx = np.rint(cut.x + cut.dx / 2).astype(np.int64)
    cy = np.rint(cut.y + cut.dy / 2).astype(np.int64)
    widest = cut.half + np.maximum(cut.grows, 0)
    reach = np.ceil(widest + margin + cut.size / 2 + 0.5).astype(np.int64)
    seen = (cx + reach >= 0) & (cx - reach < w) & (cy + reach >= 0) & (cy - reach < h)
    for far in np.unique(reach[seen]):
        side = np.arange(-far, far + 1)
        oy, ox = (o.ravel() for o in np.meshgrid(side, side, indexing="ij"))
        chosen = np.flatnonzero(seen & (reach == far))
        many = max(_BLOCK // len(ox), 1)
        for start in range(0, len(chosen), many):
            seg = chosen[start : start + many]
            yield _meet(cut, seg, (cx[seg][:, None] + ox, cy[seg][:, None] + oy), margin, shape)


def _meet(
    cut: _Segments,
    seg: np.ndarray,
    window: tuple[np.ndarray, np.ndarray],
    margin: float,
    shape: tuple[int, int],
) -> _Met:
    """Which pixels of each segment's window it passes over, and how near."""
    px, py = window
    h, w = shape
    dx, dy = cut.dx[seg][:, None].astype(F32), cut.dy[seg][:, None].astype(F32)
    size = np.maximum(cut.size[seg][:, None], 1e-6).astype(F32)
    qx = (px - cut.x[seg][:, None]).astype(F32)
    qy = (py - cut.y[seg][:, None]).astype(F32)
    along = (qx * dx + qy * dy) / size
    share = np.clip(along / size, 0, 1)
    half = cut.half[seg][:, None] + cut.grows[seg][:, None] * share
    off = np.hypot(qx - share * dx, qy - share * dy)
    near = (off < half + F32(margin)) & (px >= 0) & (px < w) & (py >= 0) & (py < h)
    row, col = np.nonzero(near)
    at = py[row, col] * w + px[row, col]
    return _Met(at, seg[row], along[row, col], off[row, col], half[row, col])


def _inked(
    cut: _Segments, met: _Met, high: np.ndarray, nib: tuple[float, float, float]
) -> np.ndarray:
    """The ink each segment lays on each pixel it passes over.

    `nib` is half how far the tooth pushes an edge, how readily the pen skips, and the scale.
    """
    ragged, skip, scale = nib
    rough = ragged * np.clip(high, -_ROUGHEST, _ROUGHEST) * np.minimum(met.half, 1)
    # A line under a pixel wide covers no pixel whole, so its most is its width.
    cover = np.clip(met.half + _EDGE_PX - met.off + rough, 0, np.minimum(1, 2 * met.half))
    fills = 1 + _FILLS * np.maximum(2 * met.half / scale - _FINE_PX, 0) ** 1.5
    gap = np.clip((_SKIP_DRY * cut.dry[met.seg] - high - _SKIP_FROM) * _SKIP_SLOPE, 0, 1)
    gate = np.clip(1 - _SKIP_DEPTH * skip * gap / fills, 0, 1)
    # And a dot under a pixel across covers less of one than a line does.
    round_off = 1 - cut.dot[met.seg] * (1 - np.minimum(1, 2 * met.half))
    return (cover * round_off * cut.ink[met.seg] * gate).astype(F32)


def _pressed(cut: _Segments, met: _Met) -> np.ndarray:
    """The pressure each segment of a pencil's or crayon's stroke puts on each pixel.

    It is the length of the segment within the pen's reach of the pixel, over that reach
    twice. Summed over a stroke, that is the length of the path from which the pen touches the
    pixel, so it does not depend on how the path is cut. A dot presses all at once.
    """
    size = cut.size[met.seg].astype(F32)
    reach = met.half + F32(_SOFT_PX)
    past = np.maximum(np.maximum(-met.along, met.along - size), 0)
    across = met.off**2 - past**2
    root = np.sqrt(np.maximum(reach**2 - across, 0))
    inside = np.minimum(size, met.along + root) - np.maximum(0, met.along - root)
    stroke = np.maximum(inside, 0) / (2 * reach)
    dot = cut.dot[met.seg] * np.clip(met.half + _EDGE_PX - met.off, 0, 1)
    dot *= np.minimum(2 * met.half, 1)
    return ((stroke + dot) * cut.ink[met.seg]).astype(F32)


def _caught(pressure: np.ndarray, high: np.ndarray) -> np.ndarray:
    """What graphite or wax leaves: the tooth's high places first, the rest as it is pressed."""
    press = 1 - np.exp(-F32(_BUILD) * pressure)
    grip = np.clip((press - rank(-high)) * _GRIP + _GRIP_FROM, 0, 1)
    return (((1 - _GREY) * grip + _GREY * press) * press**0.8).astype(F32)
