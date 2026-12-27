"""What a drawing is made of: painted outlines, the groups they stand in, and how to name some of them.

Key names: `Shape`, one outline with its colours: the lines `stamp` inks, the coverage mask `wash`
lays; `Group`, one thing that several shapes make up.

Shapes come from `read_svg`, or from any points a program has. It paints nothing, picks no brush and
reads no file.

Invariants: points are in canvas pixels, y down; a `Shape` and a `Group` never change once made.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt

from pyntpot.ink.colour import Colour
from pyntpot.ink.line_geometry import checked_line
from pyntpot.ink.polyline import Point
from pyntpot.ink.raster import fill_cov
from pyntpot.ink.sheet import Canvas

_FEWEST = 2


@dataclass(frozen=True, kw_only=True)
class Group:
    """One thing that several shapes make up: a leaf, of its blade and its veins.

    Attributes:
        name: What it is called, empty when it has no name.
        classes: Its classes, in order. `select` finds it by these and by its name.
        number: What tells it from another thing of the same name and classes.
    """

    name: str = ""
    classes: tuple[str, ...] = ()
    number: int = 0


@dataclass(frozen=True, kw_only=True)
class Shape:
    """One painted shape of a drawing, on the canvas it was read or made for.

    Attributes:
        lines: The outline as point lists in canvas pixels, y down, curves flattened: one for
            each subpath, each of two points or more. A closed one ends on the point it began
            at. Each is a path for `stamp`.
        fill: The fill colour, or None when the shape is not filled.
        stroke: The stroke colour, or None when the shape is not stroked.
        stroke_width: The stroke's width in canvas pixels, 0 without a stroke. Where a
            transform stretches the drawing unevenly, it is scaled by the mean stretch.
        evenodd: Whether an outline inside another cuts a hole whichever way it is wound
            (`fill-rule: evenodd`); otherwise only one wound the other way does.
        name: The element's `id`, empty when it has none.
        classes: The names in the element's `class`, in order: a place to say which brush.
        groups: The things it is part of, outermost first. `read_svg` leaves it empty.
    """

    lines: list[list[Point]]
    fill: Colour | None = None
    stroke: Colour | None = None
    stroke_width: float = 0.0
    evenodd: bool = False
    name: str = ""
    classes: tuple[str, ...] = ()
    groups: tuple[Group, ...] = ()

    @classmethod
    def from_points(
        cls,
        lines: Sequence[npt.ArrayLike],
        *,
        closed: bool = False,
        fill: Colour | None = None,
        stroke: Colour | None = None,
        stroke_width: float = 0.0,
        classes: tuple[str, ...] = (),
    ) -> "Shape":
        """A shape from the points a program has.

        Args:
            lines: The outline, `(n, 2)` canvas pixels for each line of it, y down. One inside
                another cuts a hole when it is wound the other way.
            closed: Whether to end each line on the point it began at.
            fill: The fill colour, if it is filled. A shape given no fill and no stroke is still
                painted by a recipe that names a pigment for it.
            stroke: The stroke colour, if it is stroked.
            stroke_width: The stroke's width.
            classes: What to find it by.

        Returns:
            The shape.

        Raises:
            ValueError: When there is no line, or one is not two points or more of `(n, 2)` finite
                numbers.
        """
        if not len(lines):
            raise ValueError("a shape has one line or more")
        checked = [checked_line(line) for line in lines]
        if min(map(len, checked)) < _FEWEST:
            raise ValueError("a shape's line has two points or more")
        if closed:
            checked = [
                line if np.array_equal(line[0], line[-1]) else np.concatenate([line, line[:1]])
                for line in checked
            ]
        return cls(
            lines=point_lists(checked),
            fill=fill,
            stroke=stroke,
            stroke_width=stroke_width,
            classes=classes,
        )

    def mask(self, *, w: int, h: int) -> np.ndarray:
        """The coverage mask of the shape's inside, for `wash`.

        An open line is filled as if it were closed, as SVG fills it. The mask is the same
        whether or not the shape has a `fill`, and leaves the stroke out.

        Args:
            w: The canvas's width in pixels.
            h: The canvas's height in pixels.

        Returns:
            A float32 array shaped `(h, w)`, 1 inside the shape, 0 outside and between them
            where the edge crosses a pixel.

        Raises:
            ValueError: When `w` or `h` is under 1.
        """
        rings = [[(x, h - y) for x, y in line] for line in self.lines]
        return fill_cov(rings, Canvas.pixels(w=w, h=h), evenodd=self.evenodd)


def point_lists(lines: Iterable[np.ndarray]) -> list[list[Point]]:
    """Arrays of points as the lists a `Shape` holds."""
    return [[(x, y) for x, y in line.tolist()] for line in lines]


def line_arrays(shape: Shape) -> list[np.ndarray]:
    """A shape's lines as `(n, 2)` arrays."""
    return [np.array(line, np.float64).reshape(-1, 2) for line in shape.lines]


def with_lines(shape: Shape, lines: Iterable[np.ndarray]) -> Shape:
    """The same shape along other lines."""
    return replace(shape, lines=point_lists(lines))
