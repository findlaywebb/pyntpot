"""A whole drawing drawn again by hand: its outlines by one looseness, its colour by another.

Key names: `redraw`, from shapes to shapes; `LineChange`, any other way to redraw the strokes.

What it gives back are shapes, to paint in any way or to move further. It paints nothing, moves no
shape as a whole (`vary` and `warp` do), and makes up no outline for a shape that has none.

Invariants: with nothing asked for, the points come back equal; what one shape becomes depends on
no other, except where `share_edges` is set.
"""

import dataclasses
from collections.abc import Callable, Sequence

import numpy as np

from pyntpot.ink.keyed import line_key
from pyntpot.ink.line_redrawing import (
    Draws,
    Looseness,
    breaks_line,
    edge_redrawn,
    strokes_redrawn,
)
from pyntpot.ink.shapes import Shape, line_arrays, with_lines
from pyntpot.ink.shared_edges import cut_at_meetings

LineChange = Callable[[Sequence[np.ndarray], int], list[np.ndarray]]
"""A shape's lines and a seed, to the strokes they become: another way to redraw a stroke."""

_FEWEST_IN_A_RING = 3


def redraw(
    shapes: Sequence[Shape],
    *,
    line: Looseness | LineChange | None = None,
    colour: Looseness | None = None,
    seed: int = 0,
    share_edges: bool = False,
) -> list[Shape]:
    """A drawing drawn again: its outlines by `line`, the edges of its colour by `colour`.

    The two go their own ways, so colour misses its outline as it does in a hand-coloured print. A
    shape with both a fill and a stroke therefore comes back as two, the fill and then the
    stroke, each with its name, classes and groups.

    Args:
        shapes: The drawing, back to front.
        line: How loosely each stroke is redrawn, or a function that redraws a shape's lines. None
            leaves the strokes as they are.
        colour: How loosely the edge of each fill is redrawn. A shape's rings stray together, so a
            hole keeps its place in its outline. None leaves the fills as they are.
        seed: Another seed is another try.
        share_edges: Whether shapes that have the same points along a border keep it in
            common. The colour then strays, and is set down off its place, as one sheet; a stroke
            two shapes share is drawn once, with the first of them.

    Returns:
        The shapes, back to front. One with neither a fill nor a stroke goes by `colour` where
        that is given, and otherwise by `line`.

    Raises:
        ValueError: When `colour` ends, pulls or repeats a line: a fill's edge is one closed line.
    """
    if colour is not None and breaks_line(colour):
        raise ValueError("the edge of a fill takes no ends_px, pull_px or again: it is one line")
    split = line is not None or colour is not None
    parts = [
        part
        for shape in shapes
        for part in _parts(shape, split=split, plain_is_fill=colour is not None)
    ]
    drawn = [line_arrays(shape) for shape, _ in parts]
    fills = [i for i, (_, fill) in enumerate(parts) if fill]
    strokes = [i for i, (_, fill) in enumerate(parts) if not fill]
    if colour is not None and colour != Looseness():
        edges = _edges([drawn[i] for i in fills], colour, seed, share=share_edges)
        drawn = _put_back(drawn, fills, edges)
    if line is not None:
        pulls = _strokes([drawn[i] for i in strokes], line, seed, share=share_edges)
        drawn = _put_back(drawn, strokes, pulls)
    return [with_lines(part, lines) for (part, _), lines in zip(parts, drawn, strict=True) if lines]


def _parts(shape: Shape, *, split: bool, plain_is_fill: bool) -> list[tuple[Shape, bool]]:
    """A shape as the parts that are redrawn apart, each with whether it is a fill."""
    if shape.fill is None:
        return [(shape, shape.stroke is None and plain_is_fill)]
    if shape.stroke is None or not split:
        return [(shape, True)]
    fill = dataclasses.replace(shape, stroke=None, stroke_width=0.0)
    return [(fill, True), (dataclasses.replace(shape, fill=None), False)]


def _put_back(
    every: list[list[np.ndarray]], where: list[int], new: list[list[np.ndarray]]
) -> list[list[np.ndarray]]:
    """A list with some of its items exchanged."""
    swap = dict(zip(where, new, strict=True))
    return [swap.get(i, old) for i, old in enumerate(every)]


def _edges(
    shapes: list[list[np.ndarray]], how: Looseness, seed: int, *, share: bool
) -> list[list[np.ndarray]]:
    """The rings of each fill redrawn, those of one fill in one field, or all of them in one."""
    rings = [[_as_ring(ring) for ring in shape] for shape in shapes]
    if not share:
        return [
            [
                edge_redrawn(ring, how, _edge_draws(ring, seed, *line_key(shape[0], 1.0)))
                for ring in shape
            ]
            for shape in rings
        ]
    cut = cut_at_meetings([ring for shape in rings for ring in shape])
    redrawn = [edge_redrawn(one, how, _edge_draws(one, seed, "shared")) for one in cut.stretches]
    joined = iter([cut.joined(i, redrawn) for i in range(len(cut.parts))])
    return [[next(joined) for _ in shape] for shape in rings]


def _edge_draws(ring: np.ndarray, seed: int, *field: int | str) -> Draws:
    """The draws of a fill's edge, apart from those of a stroke along the same points."""
    return Draws(seed, ("fill", *line_key(ring, 1.0)), ("fill", *field))


def _as_ring(line: np.ndarray) -> np.ndarray:
    """The edge that filling a line gives it: closed, whether or not the line is."""
    if len(line) < _FEWEST_IN_A_RING or np.array_equal(line[0], line[-1]):
        return line
    return np.concatenate([line, line[:1]])


def _strokes(
    shapes: list[list[np.ndarray]], how: Looseness | LineChange, seed: int, *, share: bool
) -> list[list[np.ndarray]]:
    """The strokes each shape's lines become; with `share`, none along a stretch already drawn."""
    if share:
        new = iter(cut_at_meetings([line for shape in shapes for line in shape]).first_met())
        shapes = [[stretch for _ in shape for stretch in next(new)] for shape in shapes]
    if isinstance(how, Looseness):
        return [
            [pull for line in shape for pull in strokes_redrawn(line, how, Draws.of(line, seed))]
            for shape in shapes
        ]
    return [how(shape, seed) if shape else [] for shape in shapes]
