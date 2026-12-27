"""A drawing as a recipe would have it, before anything is painted: what is there, and where.

Key names: `moved_by_recipe`, the shapes warped and varied; `parts_to_paint`, every fill and stroke
of them that is to be painted, redrawn, each a `PaintedPart` with how it is painted.

It paints nothing. It works at full size, whatever size the picture is painted at, so a proof has the
strokes of the print.

Invariants: a part is painted as the shape it came from is; one seed gives one drawing, whatever is
said about paint.
"""

import dataclasses
from collections import defaultdict
from collections.abc import Sequence

from pyntpot.ink.colour import Colour
from pyntpot.ink.handling import Recipe, Settled
from pyntpot.ink.pigment_registry import pigment
from pyntpot.ink.selecting import things_picked
from pyntpot.ink.shape_moving import Variation, vary, warp
from pyntpot.ink.shape_redrawing import Part, redrawn_parts
from pyntpot.ink.shapes import Shape, hides, with_lines

#: The colour of a part that has none: what it is painted in is named by its handling.
_NAMELESS = Colour("#000000")


@dataclasses.dataclass(frozen=True)
class PaintedPart:
    """One fill or one stroke to paint.

    Attributes:
        shape: Its lines, its colour and its name.
        fill: Whether it is a fill.
        how: How it is painted.
        front: What of the plate strokes behind it stop at, on the first part of a shape that hides
            what is behind it: all within its outline as redrawn, or its fill where it has none.
    """

    shape: Shape
    fill: bool
    how: Settled
    front: Shape | None = None


def moved_by_recipe(shapes: Sequence[Shape], recipe: Recipe, *, seed: int) -> list[Shape]:
    """The shapes warped all together, and each thing a selector picks varied from the next.

    Args:
        shapes: The drawing at full size.
        recipe: How it is painted. The last entry to vary a shape is the one that does.
        seed: What the field and the variations are drawn from.

    Returns:
        The same shapes, moved.
    """
    shapes = warp(shapes, by_px=recipe.warp_px, cell_px=recipe.warp_cell_px, seed=seed)
    whose: dict[int, tuple[int, int]] = {}
    hows: list[Variation] = []
    for selector, handling in recipe.parts.items():
        if handling.vary is not None:
            for number, thing in enumerate(things_picked(shapes, selector)):
                whose |= dict.fromkeys(thing, (len(hows), number))
            hows.append(handling.vary)
    things: defaultdict[tuple[int, int], list[int]] = defaultdict(list)
    for i, thing in whose.items():
        things[thing].append(i)
    for (how, _), members in things.items():
        varied = vary([shapes[i] for i in members], hows[how], seed=seed)
        for i, shape in zip(members, varied, strict=True):
            shapes[i] = shape
    return shapes


def parts_to_paint(
    shapes: Sequence[Shape], hows: Sequence[Settled], *, seed: int, share_edges: bool
) -> list[PaintedPart]:
    """Every fill and stroke there is to paint, redrawn as loosely as each is to be.

    Args:
        shapes: The drawing at full size, back to front.
        hows: How each shape is painted.
        seed: What every stray is drawn from.
        share_edges: Whether shapes of one looseness keep their borders in common.

    Returns:
        The parts, back to front, a shape's fill before its stroke and its closed lines before the
        open ones.
    """
    alike: defaultdict[object, list[int]] = defaultdict(list)
    for i, how in enumerate(hows):
        if not how.leave_out:
            alike[how.loose_line, how.loose_colour].append(i)
    out: dict[int, list[PaintedPart]] = {}
    for members in alike.values():
        first = hows[members[0]]
        coloured = [_with_colours(shapes[i], hows[i]) for i in members]
        own: defaultdict[int, list[Part]] = defaultdict(list)
        for part in redrawn_parts(
            coloured,
            first.loose_line,
            first.loose_colour,
            seed=seed,
            share_edges=share_edges,
            open_apart=True,
        ):
            if part.shape.fill is not None or part.shape.stroke is not None:
                own[members[part.of]].append(part)
        out |= {i: _painted(parts, hows[i]) for i, parts in own.items()}
    return [part for i in sorted(out) for part in out[i]]


def _painted(parts: Sequence[Part], how: Settled) -> list[PaintedPart]:
    """One shape's fill and strokes, with how each is painted and what the first of them hides."""
    finer = dataclasses.replace(how, width=how.width * how.open_width)
    out = [PaintedPart(part.shape, part.fill, finer if part.inner else how) for part in parts]
    first = parts[0]
    if first.fill and hides(first.shape):
        edge = next((part.rings for part in parts if not part.fill and not part.inner), None)
        front = first.shape if edge is None else with_lines(first.shape, edge)
        out[0] = dataclasses.replace(out[0], front=front)
    return out


def _with_colours(shape: Shape, how: Settled) -> Shape:
    """A shape with a colour for each part of it that is painted, and none for each that is not."""
    fill, stroke, width = shape.fill, shape.stroke, shape.stroke_width
    if fill is None and stroke is None and how.pigment is not None:
        fill = _NAMELESS
    if stroke is None and how.outline_px:
        stroke = _NAMELESS if how.ink is None else pigment(how.ink).colour
        width = how.outline_px
    return dataclasses.replace(
        shape,
        fill=None if how.fill == "none" else fill,
        stroke=None if how.stroke == "none" else stroke,
        stroke_width=width,
    )
