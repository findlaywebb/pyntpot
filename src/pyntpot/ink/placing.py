"""A drawing, or a part of one, put somewhere: moved, turned and scaled, as many times as is wanted.

Key function: `placed`, shapes at another place, as a thing of their own.

It varies nothing: every copy is the same, and `vary` tells them apart. It cuts nothing off at the
canvas.

Invariants: the shapes given are not changed; the same call gives the same shapes; two copies in
different places are two different things.
"""

import dataclasses
import math
from collections.abc import Sequence

import numpy as np

from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.polyline import Point
from pyntpot.ink.shapes import Group, Shape, carried, line_arrays, with_lengths

#: Two copies are at one place when they agree to this many pixels.
_PLACE_GRID_PX = 0.01


def placed(
    shapes: Sequence[Shape],
    *,
    to: Point | None = None,
    about: Point = (0.0, 0.0),
    turn_deg: float = 0.0,
    scale: float | tuple[float, float] = 1.0,
    group: str = "",
) -> list[Shape]:
    """Shapes scaled and turned about a point, and that point put where it is wanted.

    Each call makes a thing of its own: the groups the shapes are in become new groups, so
    `select` finds forty leaves placed by forty calls as forty things.

    Args:
        shapes: What to place: a leaf drawn once, or a whole drawing.
        to: Where the point goes, in canvas pixels. None leaves it where it is.
        about: The point of the shapes that is held: where a leaf joins its twig.
        turn_deg: How far to turn them, clockwise.
        scale: How much larger to make them, or `(across, down)` before they are turned. A negative
            number is a mirror image.
        group: A class for the whole of it. The shapes then make up one thing, `.leaf` for
            `group="leaf"`.

    Returns:
        New shapes. A stroke is made wider by the mean of the scale, as SVG has it, and its dashes
        longer. A gradient goes with its shape.

    Raises:
        ValueError: When a number is not finite or a scale is 0.
    """
    across, down = scale if isinstance(scale, tuple) else (scale, scale)
    end = about if to is None else to
    if not all(map(math.isfinite, (*about, *end, turn_deg, across, down))) or not across * down:
        raise ValueError(
            f"a place, a turn and a scale are finite and the scale is not 0, got {scale}"
        )
    cos, sin = math.cos(math.radians(turn_deg)), math.sin(math.radians(turn_deg))
    turn = np.array([[cos, sin], [-sin, cos]])
    out = []
    for shape in shapes:
        lines = line_arrays(shape)
        put = [(line - about) * (across, down) @ turn + end for line in lines]
        out.append(carried(with_lengths(shape, math.sqrt(abs(across * down))), lines, put))
    return _as_a_thing(out, group)


def _as_a_thing(shapes: list[Shape], name: str) -> list[Shape]:
    """Shapes whose groups are their own, all in one more of class `name` when there is a name."""
    lines = [line for shape in shapes for line in line_arrays(shape)[:1]]
    where = line_key(np.concatenate(lines), _PLACE_GRID_PX) if lines else (0, 0)
    around = (Group(classes=(name,), number=_number(0, where)),) if name else ()
    return [
        dataclasses.replace(
            shape,
            groups=around
            + tuple(
                dataclasses.replace(one, number=_number(one.number, where)) for one in shape.groups
            ),
        )
        for shape in shapes
    ]


def _number(old: int, where: tuple[int, int]) -> int:
    """A group's new number, from its old one and where it now is."""
    return int(keyed_rng(old, "placed", *where).integers(1 << 62))
