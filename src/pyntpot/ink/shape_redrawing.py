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

from pyntpot.ink.keyed import steady_key
from pyntpot.ink.line_geometry import is_closed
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
            leaves the strokes as they are. One with dashes is gone over once, whatever `again` is.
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
    if line is None and colour is None:
        return list(shapes)
    parts = redrawn_parts(shapes, line, colour, seed=seed, share_edges=share_edges)
    return [part.shape for part in parts]


@dataclasses.dataclass(frozen=True)
class Part:
    """A fill or a stroke, once it is a shape by itself.

    Attributes:
        shape: The part, with the colour of what it is and no other.
        fill: Whether it is a fill.
        of: Where the shape it is part of stands in the drawing.
        inner: Whether it is lines that end, and not the edge of a fill: veins, not the outline.
        rings: Its lines as redrawn, but unbroken by the pulls they are drawn in, and gone over once.
    """

    shape: Shape
    fill: bool
    of: int
    inner: bool = False
    rings: list[np.ndarray] = dataclasses.field(default_factory=list)


def redrawn_parts(
    shapes: Sequence[Shape],
    line: Looseness | LineChange | None,
    colour: Looseness | None,
    *,
    seed: int,
    share_edges: bool,
    open_apart: bool = False,
) -> list[Part]:
    """`redraw`, with every fill and stroke apart and told where it came from.

    With `open_apart`, a stroke that has both closed lines and open ones is two parts, in that order,
    and `Part.inner` is told.
    """
    if colour is not None and breaks_line(colour):
        raise ValueError("the edge of a fill takes no ends_px, pull_px or again: it is one line")
    parts = [
        part
        for i, shape in enumerate(shapes)
        for part in _parts(shape, i, plain_is_fill=colour is not None)
    ]
    if open_apart:
        parts = [
            half
            for part in parts
            for half in _by_ends(part, edges=shapes[part.of].fill is not None)
        ]
    drawn = [line_arrays(part.shape) for part in parts]
    fills = [i for i, part in enumerate(parts) if part.fill]
    strokes = [i for i, part in enumerate(parts) if not part.fill]
    if colour is not None and colour != Looseness():
        edges = _edges([drawn[i] for i in fills], colour, seed, share=share_edges)
        drawn = _put_back(drawn, fills, edges)
    rings = drawn
    if line is not None:
        before = [drawn[i] for i in strokes]
        hows = [_for_dashes(parts[i].shape, line) for i in strokes]
        drawn = _put_back(drawn, strokes, _strokes(before, hows, seed, share=share_edges))
        if isinstance(line, Looseness):
            rings = _put_back(rings, strokes, _rings(before, line, seed, share=share_edges))
    return [
        dataclasses.replace(part, shape=with_lines(part.shape, lines), rings=whole)
        for part, lines, whole in zip(parts, drawn, rings, strict=True)
        if lines
    ]


def _parts(shape: Shape, of: int, *, plain_is_fill: bool) -> list[Part]:
    """A shape's fill, its stroke or both; one with no colour is the one it is to be taken for."""
    if shape.fill is None:
        return [Part(shape, fill=shape.stroke is None and plain_is_fill, of=of)]
    if shape.stroke is None:
        return [Part(shape, fill=True, of=of)]
    fill = dataclasses.replace(shape, stroke=None, stroke_width=0.0)
    return [
        Part(fill, fill=True, of=of),
        Part(dataclasses.replace(shape, fill=None), fill=False, of=of),
    ]


def _by_ends(part: Part, *, edges: bool) -> list[Part]:
    """A stroke's closed lines and its open ones; the open ones are inner unless they edge a fill."""
    if part.fill:
        return [part]
    lines = line_arrays(part.shape)
    closed = [line for line in lines if is_closed(line)]
    rest = [line for line in lines if not is_closed(line)]
    halves = ((closed, False), (rest, bool(closed) or not edges))
    return [
        dataclasses.replace(part, shape=with_lines(part.shape, half), inner=inner)
        for half, inner in halves
        if half
    ]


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
                edge_redrawn(ring, how, _edge_draws(ring, seed, *steady_key(shape[0], 1.0)))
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
    return Draws(seed, ("fill", *steady_key(ring, 1.0)), ("fill", *field))


def _as_ring(line: np.ndarray) -> np.ndarray:
    """The edge that filling a line gives it: closed, whether or not the line is."""
    if len(line) < _FEWEST_IN_A_RING or np.array_equal(line[0], line[-1]):
        return line
    return np.concatenate([line, line[:1]])


def _strokes(
    shapes: list[list[np.ndarray]],
    hows: Sequence[Looseness | LineChange],
    seed: int,
    *,
    share: bool,
) -> list[list[np.ndarray]]:
    """The strokes each shape's lines become; with `share`, none along a stretch already drawn."""
    if share:
        new = iter(cut_at_meetings([line for shape in shapes for line in shape]).first_met())
        shapes = [[stretch for _ in shape for stretch in next(new)] for shape in shapes]
    return [
        _by_hand(shape, how, seed) if shape else [] for shape, how in zip(shapes, hows, strict=True)
    ]


def _by_hand(lines: list[np.ndarray], how: Looseness | LineChange, seed: int) -> list[np.ndarray]:
    """One shape's lines as the strokes they become."""
    if isinstance(how, Looseness):
        return [pull for line in lines for pull in strokes_redrawn(line, how, Draws.of(line, seed))]
    return how(lines, seed)


def _for_dashes(shape: Shape, how: Looseness | LineChange) -> Looseness | LineChange:
    """How a shape is redrawn: once over where it has dashes, for a second would fill their gaps."""
    if shape.dashes and isinstance(how, Looseness):
        return dataclasses.replace(how, again=0.0)
    return how


def _rings(
    shapes: list[list[np.ndarray]], how: Looseness, seed: int, *, share: bool
) -> list[list[np.ndarray]]:
    """The lines `_strokes` redraws, by the same draws, with nothing in them broken or repeated."""

    def unbroken(line: np.ndarray) -> np.ndarray:
        """One of them."""
        return edge_redrawn(line, how, Draws.of(line, seed), held=not is_closed(line))

    if not share:
        return [[unbroken(line) for line in shape] for shape in shapes]
    cut = cut_at_meetings([line for shape in shapes for line in shape])
    redrawn = cut.each_first_met(unbroken)
    joined = iter([cut.joined(i, redrawn) for i in range(len(cut.parts))])
    return [[next(joined) for _ in shape] for shape in shapes]
