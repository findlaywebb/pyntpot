"""How much one SVG drawing may ask for, so that a small file cannot ask for hours or for all the memory.

Key name: `Tally`, which counts what a drawing has asked for so far and refuses what is past a limit.

A file multiplies what is in it in a few ways: `use` copies it, nesting holds on to all it stands in, a
dash is cut out of a line over and over, and a stroke is walked a pixel at a time however far it goes. Each
is counted here before the work is done. The limits are far over what a drawing program writes: twenty
groups inside one another are many, and so are two thousand lines from side to side. The rules of a style sheet are counted where they are read, in `pyntpot.ink.svg_style_sheet`.

It reads nothing and draws nothing.

Invariant: what is refused raises `ValueError`, its message naming what there is too much of.
"""

import math
from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink.flatten import MAX_POINTS
from pyntpot.ink.line_geometry import run_along
from pyntpot.ink.shapes import Shape, line_arrays

#: The most named groups, and the most of `use`, inside one another.
_DEEPEST = 100
#: The most elements that are walked again because a `use` refers to them, and the most characters in
#: the attributes that are read again with them.
_MOST_COPIES, _MOST_COPIED_TEXT = 100_000, 100_000_000
#: The most pixels of one line that may lie off the canvas.
_MOST_OFF_CANVAS_PX = 1_000_000
#: How many times across and down the canvas its strokes may go, all together. It is no number of pixels,
#: so that a drawing is not read at one size and refused at another.
_MOST_CROSSINGS = 10_000


class Tally:
    """What one drawing has asked for so far."""

    def __init__(self, w: int, h: int) -> None:
        """Nothing yet, on a canvas of this size."""
        self.points = 0.0
        self._size = np.array([w, h], np.float64)
        self._copies = 0
        self._copied_text = 0
        self._stroked = 0.0

    def nest(self, inside: Sequence[object], what: str) -> None:
        """Count one more thing inside others of its kind.

        Args:
            inside: Those it is inside.
            what: What they are, for the message.
        """
        if len(inside) >= _DEEPEST:
            raise ValueError(f"more than {_DEEPEST} {what} are inside one another")

    def copy(self, attributes: Mapping[str, str]) -> None:
        """Count one element that is walked again."""
        self._copies += 1
        if self._copies > _MOST_COPIES:
            raise ValueError(f"<use> makes more than {_MOST_COPIES} copies")
        self._copied_text += sum(map(len, attributes.values()))
        if self._copied_text > _MOST_COPIED_TEXT:
            raise ValueError(f"<use> has more than {_MOST_COPIED_TEXT} characters read again")

    def stroke(self, shape: Shape) -> None:
        """Count a shape's stroke: how wide it is, how far it goes and how many dashes it is cut to."""
        (w, h), wide = self._size, shape.stroke_width
        if not wide <= w + h:
            raise ValueError(f"a stroke is {wide:g} pixels wide on a canvas of {w:g} by {h:g}")
        lines = line_arrays(shape)
        with np.errstate(over="ignore", invalid="ignore"):
            runs = [float(run_along(line)[-1]) for line in lines]
            if not all(self._past_the_edges(line) <= _MOST_OFF_CANVAS_PX for line in lines):
                raise ValueError(
                    f"a stroke runs more than {_MOST_OFF_CANVAS_PX} pixels off the canvas"
                )
        self._stroked += sum(runs)
        most = _MOST_CROSSINGS * (w + h)
        if self._stroked > most:
            raise ValueError(f"the drawing's strokes are more than {most:.0f} pixels long")
        if shape.dashes:
            self._dashes(shape.dashes, runs)

    def _dashes(self, pattern: Sequence[float], runs: Sequence[float]) -> None:
        """Count the ends of the dashes that lines of these lengths are cut to."""
        whole = sum(pattern)
        times = sum(run / whole + 1 for run in runs) if whole else math.inf
        self.points += times * len(pattern)
        if self.points > MAX_POINTS:
            raise ValueError(f"the drawing's dashes need more than {MAX_POINTS} points")

    def _past_the_edges(self, line: np.ndarray) -> float:
        """How much of a line is off the canvas, or not finite where that is too far to say."""
        start, step = line[:-1], np.diff(line, axis=0)
        # Where each piece crosses the lines a pixel outside the canvas, as shares of the piece.
        # A piece along one of those lines divides nothing by nothing there, which counts for nothing.
        with np.errstate(divide="ignore", invalid="ignore"):
            crossed = np.stack([(-1 - start) / step, (self._size + 1 - start) / step])
        enters = np.fmin.reduce(crossed).max(axis=1)
        leaves = np.fmax.reduce(crossed).min(axis=1)
        shown = np.clip(np.minimum(leaves, 1) - np.maximum(enters, 0), 0, 1)
        return float((np.hypot(*step.T) * (1 - shown)).sum())
