"""Water-lining: fading brush lines that follow a shore out into the water.

Key names: `water_lining`, the ink layer of one body of water's lines, or `None` when the style
draws none; `line_distances`, how far from the shore each line lies; `shore_lines`, the lines
traced as brush paths, each with its number out from the shore.

A water-line is a contour of the distance from the shore, traced over the lakes and the sea
together, so two lakes are never lined into each other and a lake open to the sea has no shore
at the mouth. The distance is smoothed first, so a line rounds the shore's small corners more the
further out it lies. A line is drawn only where there is open water beyond it: it stops, with
the brush's own lift, where a bay or a channel narrows on it. Each line is a thinner stroke than
the last and the ink fades with the distance, in the ink of the style's water-line brush.

It does not line a river drawn as a stroke, which has no filled water to line, and it lays no
wash. The card's edge is not a shore, so a line runs off it. It draws no number from the job's
dither generator.

Invariants: with `basemap.water_lines` at 0 nothing is computed and nothing is laid; the lines
of a shore are a pure function of the water's coverage and the style.
"""

from itertools import pairwise

import numpy as np

from pyntpot.ink.brush import brush_from_id
from pyntpot.ink.compositing import PigmentLayer
from pyntpot.ink.noise import F32, blur, chamfer_distance
from pyntpot.ink.pad import InkPad
from pyntpot.ink.polyline import length, simplify, smooth
from pyntpot.ink.sheet import rgb
from pyntpot.maps.contours import marching_squares
from pyntpot.maps.painter.job import PaintJob, PlateStack
from pyntpot.maps.style_groups import BasemapStyle

#: The distance is traced on a grid this many display pixels a cell.
_CELL_PX = 2.0
#: The distance is smoothed by this share of the first gap before it is traced.
_SMOOTH_FRAC = 0.6
#: A line is drawn where the water a gap further on is deeper by at least this share of the gap.
_OPEN_FRAC = 0.75
#: A piece of a line shorter than this, in display pixels, is not drawn.
_SHORTEST_PX = 26.0
#: The first line's share of its brush's ink, and how much of its width and of that ink the last
#: line has lost.
_INK = 0.8
_THINNED = 0.35
_FADED = 0.75
#: A traced line is simplified to this tolerance in display pixels, then rounded.
_EPS_PX = 0.5
#: A line needs two points.
_MIN_POINTS = 2


def line_distances(style: BasemapStyle) -> list[float]:
    """How far from the shore each water-line lies, in display pixels, nearest first.

    The first lies `water_line_gap_px` out, and each gap after it is `water_line_growth` times
    the one before.
    """
    gaps = [style.water_line_gap_px * style.water_line_growth**k for k in range(style.water_lines)]
    return [float(d) for d in np.cumsum(gaps)]


def _grid(size: int, step: int) -> np.ndarray:
    """The pixels sampled along one axis: every `step`-th, and the last, so a line meets the edge."""
    return np.append(np.arange(0, size - 1, step), size - 1)


def _reached(field: np.ndarray, cells: int) -> np.ndarray:
    """The greatest value within `cells` of each cell, each way."""
    out = field
    for axis in (0, 1):
        pad = [(cells, cells) if a == axis else (0, 0) for a in (0, 1)]
        padded = np.pad(out, pad, mode="edge")
        out = np.lib.stride_tricks.sliding_window_view(padded, 2 * cells + 1, axis).max(axis=-1)
    return out


def _runs(line: np.ndarray, keep: np.ndarray) -> list[np.ndarray]:
    """The stretches of a traced line whose points are kept, a ring's joined across its start."""
    if keep.all():
        return [line]
    if np.array_equal(line[0], line[-1]):
        # Start a ring just after a dropped point, so no stretch is cut at the ring's own start.
        at = int(np.flatnonzero(~keep)[0])
        line = np.roll(line[:-1], -at, axis=0)
        keep = np.roll(keep[:-1], -at)
    marks = np.flatnonzero(np.diff(np.concatenate(([0], keep.astype(int), [0]))))
    return [line[a:b] for a, b in marks.reshape(-1, 2)]


def shore_lines(
    water: np.ndarray, distances: list[float], scale: float
) -> list[tuple[int, np.ndarray]]:
    """The water-lines of every shore, as brush paths.

    Args:
        water: Where the plate is wet, `(rows, columns)`.
        distances: How far from the shore each line lies, in display pixels, nearest first.
        scale: Render pixels per display pixel.

    Returns:
        Each line's number, 0 for the nearest the shore, and its points in render pixels.
    """
    if not distances or water.all() or not water.any():
        return []
    step = max(round(_CELL_PX * scale), 1)
    field = blur(chamfer_distance(~water), _SMOOTH_FRAC * distances[0] * scale)
    rows, cols = _grid(water.shape[0], step), _grid(water.shape[1], step)
    coarse = field[np.ix_(rows, cols)]
    grid = coarse.tolist()
    found: list[tuple[int, np.ndarray]] = []
    deepest = float(coarse.max())
    for k, (inner, d) in enumerate(pairwise([0.0, *distances])):
        if d * scale > deepest:
            break
        gap = (d - inner) * scale
        cells = max(round(gap / step), 1)
        open_water = _reached(coarse, cells) - d * scale >= _OPEN_FRAC * cells * step
        for traced in marching_squares(grid, d * scale):
            line = np.asarray(traced, np.float64)
            at = np.rint(line).astype(int)
            for run in _runs(line, open_water[at[:, 1], at[:, 0]]):
                if len(run) < _MIN_POINTS:
                    continue
                points = [
                    (float(x), float(y))
                    for x, y in zip(
                        np.interp(run[:, 0], np.arange(len(cols)), cols),
                        np.interp(run[:, 1], np.arange(len(rows)), rows),
                        strict=True,
                    )
                ]
                if length(points) >= _SHORTEST_PX * scale:
                    drawn = smooth(simplify(points, _EPS_PX * scale), passes=2)
                    found.append((k, np.asarray(drawn)))
    return found


def water_lining(job: PaintJob, stack: PlateStack, cover: np.ndarray) -> PigmentLayer | None:
    """One body of water's lines as an ink layer, to lay over its wash.

    Args:
        job: The job, whose basemap style says how many lines, how far apart and in what brush.
        stack: The stack, once `paint_water` has filled its water.
        cover: The coverage of the water the lines are for, the lakes' or the sea's.

    Returns:
        The layer, or `None` when the style draws no lines or this water is too narrow for one.
    """
    style = job.style.basemap
    distances = line_distances(style)
    if not distances or not cover.any():
        return None
    share = np.linspace(0.0, 1.0, len(distances)) if len(distances) > 1 else np.zeros(1)
    brushes = [
        brush_from_id(
            style.water_line_brush,
            style.water_line_width_px * (1.0 - _THINNED * float(s)),
            scale=job.scale,
            style=job.style.brush,
        )
        for s in share
    ]
    pad = InkPad(job.shape, brushes[0][0], job.style.brush)
    lines = shore_lines(stack.water, distances, job.scale)
    pad.lay([(brushes[k][0], line) for k, line in lines], job.style.brush.ink_seed)
    if not pad.any():
        return None
    far = np.asarray(distances) * job.scale
    fade = np.interp(chamfer_distance(~stack.water), far, _INK * (1.0 - _FADED * share))
    density = pad.read(brushes[0][0], job.sheet) * cover * fade.astype(F32)
    return (density, rgb(brushes[0][1])) if density.any() else None
