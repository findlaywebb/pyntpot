"""A stroke cut to its dashes, as whatever it is drawn with needs them.

Key name: `inked_lines`, the lines to draw for one shape's stroke.

A pen's round point reaches half its width past the end of a line and a brush's bristles do not, so the
same dash is a shorter line for the one than for the other.

It draws nothing.

A dot, which is a line of no length with a round or square cap, is the dash of nothing in it: a level line
as long as the stroke is wide for whatever ends where its line does.

Invariant: a shape with no dashes and no dots keeps its lines as they are.
"""

import itertools

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.drawn_lines import dashes
from pyntpot.ink.pen import Pen
from pyntpot.ink.shapes import Shape, line_arrays

#: A brush lays nothing along a line shorter than this, in render pixels.
_LEAST_BRUSHED_PX = 2.5


def inked_lines(shape: Shape, point: Brush | Pen | None, *, scale: float = 1.0) -> list[np.ndarray]:
    """The lines a shape's stroke is drawn along.

    Args:
        shape: The shape, in render pixels.
        point: What it is drawn with, its width at full size; None for something that ends just
            where its line does.
        scale: Render pixels to one at full size.

    Returns:
        The shape's lines, or each dash of them: none, for dashes of no length with a `"butt"` cap.
    """
    lines = line_arrays(shape)
    wet = isinstance(point, Pen) and not point.dry
    reach = point.width_px * scale / 2 if isinstance(point, Pen) and wet else 0.0
    grown = (0.0 if shape.cap == "butt" else shape.stroke_width / 2) - reach
    least = _LEAST_BRUSHED_PX if isinstance(point, Brush) else 0.0
    if not shape.dashes:
        half = 0.0 if shape.cap == "butt" else max(grown, least / 2)
        return [
            _level(line, half) if half > 0 and not np.ptp(line, axis=0).any() else line
            for line in lines
        ]
    marks = _marks(shape, grown, least)
    if not marks:
        return []
    whole = sum(_pattern(shape))
    first, last = marks[0], marks[-1]
    if last[1] >= first[0] + whole:
        # The last runs into the first of the next time round.
        if len(marks) == 1:
            return lines
        marks = [*marks[1:-1], (last[0], first[1] + whole)]
    ends = [*(start for start, _ in marks[1:]), marks[0][0] + whole]
    cut = [
        length
        for (start, stop), after in zip(marks, ends, strict=True)
        for length in (stop - start, after - stop)
    ]
    return dashes(lines, pattern_px=cut, start_px=shape.dash_start - marks[0][0], vary=0.0)


def _level(dot: np.ndarray, half: float) -> np.ndarray:
    """A level line this far to either side of a dot, for SVG gives a dot no direction of its own."""
    return dot[0] + np.array([[-half, 0.0], [half, 0.0]])


def _pattern(shape: Shape) -> tuple[float, ...]:
    """A dash, a gap and so on: an odd number of them taken twice over, as SVG has it."""
    return shape.dashes if len(shape.dashes) % 2 == 0 else shape.dashes * 2


def _marks(shape: Shape, grown: float, least: float) -> list[tuple[float, float]]:
    """Where each line starts and stops in one round of the pattern, those that meet made one.

    Args:
        shape: The shape.
        grown: How much further than its dash a line goes at either end; under 0 is less far.
        least: The shortest line there may be.
    """
    marks: list[tuple[float, float]] = []
    at = 0.0
    for dash, gap in itertools.batched(_pattern(shape), 2, strict=True):
        if dash or shape.cap != "butt":
            half = max(dash / 2 + grown, least / 2)
            start, stop = at + dash / 2 - half, at + dash / 2 + half
            if marks and start <= marks[-1][1]:
                start = marks.pop()[0]
            marks.append((start, stop))
        at += dash + gap
    return marks
