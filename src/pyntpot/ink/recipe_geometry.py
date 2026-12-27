"""A drawing as a recipe would have it, before anything is painted: what is there, and where.

Key names: `things_by_entry`, which shapes each entry of a recipe picks; `handled`, how each shape is
painted by those that pick it; `moved_by_recipe`, the shapes warped and varied; `parts_to_paint`, every fill and stroke
of them that is to be painted, redrawn, each a `PaintedPart` with how it is painted.

It paints nothing. It works at full size, whatever size the picture is painted at, so a proof has the
strokes of the print.

Invariants: a part is painted as the shape it came from is; one seed gives one drawing, whatever is
said about paint.
"""

import dataclasses
import itertools
from collections import defaultdict
from collections.abc import Sequence

from pyntpot.ink.colour import Colour
from pyntpot.ink.handling import Handling, Recipe, Settled, settled
from pyntpot.ink.selecting import things_picked
from pyntpot.ink.shape_moving import Variation, vary, warp
from pyntpot.ink.shape_redrawing import Part, redrawn_parts
from pyntpot.ink.shapes import Shape, hides, with_lines

#: The colour of a part that has none: what it is painted in is named by its handling.
_NAMELESS = Colour("#000000")
#: How wide a stroke is that has a colour and no width, in full-size pixels: the finest there is of the
#: brushes that `paint_drawing` draws with.
_FINEST_PX = 0.8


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


def things_by_entry(shapes: Sequence[Shape], recipe: Recipe) -> list[list[list[int]]]:
    """The things each entry of a recipe picks, by where their shapes stand in the drawing.

    A selector that is a function is called here and nowhere else.

    Args:
        shapes: The drawing at full size, as it is before the recipe moves it.
        recipe: How it is painted.

    Returns:
        For each entry in turn, its things as `select` finds them.
    """
    return [things_picked(shapes, selector) for selector in recipe.parts]


def handled(count: int, recipe: Recipe, things: Sequence[Sequence[Sequence[int]]]) -> list[Settled]:
    """How each shape of a drawing is painted.

    Args:
        count: How many shapes there are.
        recipe: How they are painted.
        things: What each of its entries picks, from `things_by_entry`.

    Returns:
        What the entries that pick a shape come to, for each shape.
    """
    said: list[list[Handling]] = [[] for _ in range(count)]
    for handling, picked in zip(recipe.parts.values(), things, strict=True):
        for i in itertools.chain.from_iterable(picked):
            said[i].append(handling)
    return [settled(each) for each in said]


def moved_by_recipe(
    shapes: Sequence[Shape],
    recipe: Recipe,
    things: Sequence[Sequence[Sequence[int]]],
    *,
    seed: int,
) -> list[Shape]:
    """The shapes warped all together, and each thing a selector picks varied from the next.

    Args:
        shapes: The drawing at full size.
        recipe: How it is painted. The last entry to vary a shape is the one that does.
        things: What each of its entries picks, from `things_by_entry`.
        seed: What the field and the variations are drawn from.

    Returns:
        The same shapes, moved.
    """
    shapes = warp(shapes, by_px=recipe.warp_px, cell_px=recipe.warp_cell_px, seed=seed)
    whose: dict[int, tuple[int, int]] = {}
    hows: list[Variation] = []
    for handling, picked in zip(recipe.parts.values(), things, strict=True):
        if handling.vary is not None:
            for number, thing in enumerate(picked):
                whose |= dict.fromkeys(thing, (len(hows), number))
            hows.append(handling.vary)
    varied_as: defaultdict[tuple[int, int], list[int]] = defaultdict(list)
    for i, thing in whose.items():
        varied_as[thing].append(i)
    for (how, _), members in varied_as.items():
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
    fill, stroke, width = shape.fill, shape.stroke, shape.stroke_width or _FINEST_PX
    if fill is None and stroke is None and how.pigment is not None:
        fill = _NAMELESS
    if stroke is None and how.outline_px:
        stroke = _NAMELESS
        width = how.outline_px
    return dataclasses.replace(
        shape,
        fill=None if how.fill == "none" else fill,
        stroke=None if how.stroke == "none" else stroke,
        stroke_width=width,
    )
