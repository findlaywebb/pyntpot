"""The strokes of a drawing inked, each stopped at what lies in front of it.

Key functions: `inked_strokes`, a density at a time; `ink_order`, the pigments they come to, the furthest
back first.

A stroke is inked whole and what is hidden of it is then taken away, so it reaches the thing in front
at its full width and in its full strength, as a line does that was stopped there. Strokes of one pigment
and one brush or pen are inked in one go, as `ink_lines` would have them, save where two that lie together
stop at different things.

It moves no line and lays no fill.

Invariants: a stroke is hidden by the shapes after its own and never by its own; one that only
follows an edge, as a border two shapes share does, is not cut.
"""

import dataclasses
from collections.abc import Iterator, Sequence

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.colour_thinning import as_thin_wash
from pyntpot.ink.handling import LayStroke
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.noise import F32
from pyntpot.ink.overlapping import near_line, runs_under, taken
from pyntpot.ink.part_laying import part_seed, point_of
from pyntpot.ink.pen import Pen
from pyntpot.ink.recipe_geometry import PaintedPart
from pyntpot.ink.shapes import Shape, line_arrays, with_lines
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.stroke_dashing import inked_lines
from pyntpot.ink.windowing import Window

#: Strokes whose widths round to one of these, in full-size pixels, are drawn together.
_WIDTH_STEP = 0.1
#: How far past its own width a stroke may lay ink, in full-size pixels.
_SPLAY_PX = 4.0


@dataclasses.dataclass
class _Batch:
    """Strokes to ink in one go, the nearest first, and how much of each shows.

    Attributes:
        parts: The strokes. They have one pigment, one brush or pen and one opacity.
        near: Where any of them lies.
        left: The share of a stroke that shows there.
    """

    parts: list[PaintedPart]
    near: np.ndarray
    left: np.ndarray

    def takes(self, window: Window, near: np.ndarray, left: np.ndarray) -> bool:
        """Whether another stroke can be cut with these, each showing as much of itself as it is to."""
        return not (self.near[window] & near & (self.left[window] != left)).any()

    def add(self, part: PaintedPart, window: Window, near: np.ndarray, left: np.ndarray) -> None:
        """Take a stroke in."""
        self.parts.append(part)
        self.near[window] |= near
        np.copyto(self.left[window], left, where=near)


@dataclasses.dataclass
class _Alike:
    """The strokes of one pigment, one brush or pen and one opacity.

    Attributes:
        whole: Those that nothing hides, the nearest first.
        cut: The rest.
    """

    whole: list[PaintedPart] = dataclasses.field(default_factory=list)
    cut: list[_Batch] = dataclasses.field(default_factory=list)


def ink_order(parts: Sequence[PaintedPart]) -> list[str]:
    """The pigments the strokes of a drawing are laid in, the one furthest back first."""
    return list(dict.fromkeys(_ink_of(part) for part in parts if not part.fill))


def inked_strokes(
    parts: Sequence[PaintedPart], sheet: Sheet, *, seed: int
) -> Iterator[tuple[str, np.ndarray]]:
    """Every stroke of a drawing.

    Args:
        parts: The drawing's fills and strokes in render pixels, back to front.
        sheet: The paper it is drawn on.
        seed: What every stroke is drawn from.

    Yields:
        A pigment's name, and a density of it over the plate. One pigment may come more than once.
    """
    in_front = np.zeros((sheet.h, sheet.w), F32)
    drawn: dict[object, _Alike] = {}
    for part in reversed(parts):
        if part.front is not None:
            _set_down(part.front, in_front)
        if part.fill:
            continue
        if isinstance(part.how.stroke, str):
            _sort_in(part, in_front, drawn.setdefault(_likeness(part, sheet), _Alike()), sheet)
        else:
            yield _ink_of(part), _by_function(part, part.how.stroke, in_front, sheet, seed)
    for alike in drawn.values():
        if alike.whole:
            yield _ink_of(alike.whole[0]), _inked(alike.whole, sheet, seed)
        for batch in alike.cut:
            yield _ink_of(batch.parts[0]), _inked(batch.parts, sheet, seed) * batch.left


def _set_down(front: Shape, in_front: np.ndarray) -> None:
    """Add a shape to what is in front."""
    lines = line_arrays(front)
    points = np.concatenate(lines)
    size = np.array(in_front.shape[::-1])
    low, high = (
        np.clip(ends, 0, size) for ends in (points.min(axis=0) - 1, points.max(axis=0) + 2)
    )
    (left, top), (right, bottom) = low.astype(int).tolist(), high.astype(int).tolist()
    if left < right and top < bottom:
        there = with_lines(front, [line - (left, top) for line in lines])
        part = in_front[top:bottom, left:right]
        np.maximum(part, there.mask(w=right - left, h=bottom - top), out=part)


def _sort_in(part: PaintedPart, in_front: np.ndarray, alike: _Alike, sheet: Sheet) -> None:
    """Put a stroke's lines with those they are inked with, and say how much of each shows."""
    point = _point(part, sheet)
    wide = (point.width if isinstance(point, Brush) else point.width_px) * sheet.scale
    whole = []
    for line in line_arrays(part.shape):
        if not runs_under(line, in_front, max(wide / 2, sheet.scale)):
            whole.append(line)
            continue
        gap = part.how.line_gap_px * sheet.scale
        window, near = near_line(line, wide + _SPLAY_PX * sheet.scale + abs(gap), in_front.shape)
        left = 1 - taken(in_front[window], gap)
        if left[near].any():
            one = dataclasses.replace(part, shape=with_lines(part.shape, [line]))
            _batch_for(alike.cut, window, near, left, in_front.shape).add(one, window, near, left)
    if whole:
        alike.whole.append(dataclasses.replace(part, shape=with_lines(part.shape, whole)))


def _batch_for(
    batches: list[_Batch],
    window: Window,
    near: np.ndarray,
    left: np.ndarray,
    plate: tuple[int, int],
) -> _Batch:
    """The first batch that takes a stroke, or a new one."""
    for batch in batches:
        if batch.takes(window, near, left):
            return batch
    batches.append(_Batch([], np.zeros(plate, bool), np.ones(plate, F32)))
    return batches[-1]


def _by_function(
    part: PaintedPart, lay: LayStroke, in_front: np.ndarray, sheet: Sheet, seed: int
) -> np.ndarray:
    """A stroke that a caller's function lays, and what is hidden of it taken away."""
    lines = inked_lines(part.shape, None)
    width = part.shape.stroke_width / sheet.scale * part.how.width
    density = lay(lines, width, sheet, part_seed(part.shape, sheet, seed))
    edge = max(width / 2, 1.0) * sheet.scale
    if any(runs_under(line, in_front, edge) for line in line_arrays(part.shape)):
        density = density * (1 - taken(in_front, part.how.line_gap_px * sheet.scale))
    return density * F32(_strength_of(part))


def _inked(nearest_first: Sequence[PaintedPart], sheet: Sheet, seed: int) -> np.ndarray:
    """Strokes that are alike, inked in one go, back to front as a pen's load runs on through them."""
    first = nearest_first[0]
    point = _point(first, sheet)
    lines = [
        line
        for part in reversed(nearest_first)
        for line in inked_lines(part.shape, point, scale=sheet.scale)
    ]
    return ink_lines(lines, point, sheet, seed=seed) * F32(_strength_of(first))


def _likeness(part: PaintedPart, sheet: Sheet) -> object:
    """What two strokes have in common that are inked together."""
    how = part.how
    # A name is made as wide as the stroke; a brush or a pen has a width of its own.
    named = isinstance(how.brush, str)
    size = round(_line_width(part, sheet) / _WIDTH_STEP) if named else how.width
    # A brush may hold an array, and is told by which it is.
    point = id(how.brush) if isinstance(how.brush, Brush) else how.brush
    return _ink_of(part), point, size, _strength_of(part)


def _line_width(part: PaintedPart, sheet: Sheet) -> float:
    """How wide the drawing and its recipe have a stroke, in full-size pixels."""
    return part.shape.stroke_width / sheet.scale * part.how.width


def _point(part: PaintedPart, sheet: Sheet) -> Brush | Pen:
    """What a stroke is drawn with."""
    return point_of(part.how, part.shape.stroke_width / sheet.scale)


def _ink_of(part: PaintedPart) -> str:
    """The pigment of a stroke: the one its recipe names, or the one its own colour is a thin wash of."""
    if part.how.ink is not None or part.shape.stroke is None:
        return part.how.ink or ""
    return as_thin_wash(part.shape.stroke)[0]


def _strength_of(part: PaintedPart) -> float:
    """How strongly a stroke is inked: as opaque as it is, and as pale where its colour is its own."""
    if part.how.ink is not None or part.shape.stroke is None:
        return part.shape.stroke_opacity
    return part.shape.stroke_opacity * as_thin_wash(part.shape.stroke)[1]
