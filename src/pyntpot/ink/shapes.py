"""What a drawing is made of: painted outlines, the groups they stand in, and how to name some of them.

Key names: `Shape`, one outline with its colours: the lines `stamp` inks, the coverage mask `wash`
lays; `Group`, one thing that several shapes make up.

Shapes come from `read_svg`, or from any points a program has. It paints nothing, picks no brush and
reads no file.

Invariants: points are in canvas pixels, y down; a `Shape` and a `Group` never change once made.
"""

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt

from pyntpot.ink.colour import Colour
from pyntpot.ink.gradient import Gradient
from pyntpot.ink.line_geometry import checked_line
from pyntpot.ink.mask_tracing import traced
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
        gradient: What a fill that is not one colour runs between. `fill` is then the mean of its
            colours, for whatever paints in one.
        fill_opacity: How opaque the fill is, 0 to 1. One under 1 hides nothing behind it.
        stroke_opacity: How opaque the stroke is, 0 to 1.
        dashes: The lengths of a dash, a gap, a dash and so on along the stroke, over and over, in
            canvas pixels. Empty is a whole line.
        dash_start: How far into that pattern each line starts, in canvas pixels.
        cap: How a dash ends: `"butt"`, at its length, or `"round"` or `"square"`, half the
            stroke's width past it at either end. A dash of 0 is a dot with these and nothing with
            `"butt"`, and a whole line of no length is a dot with these. The ends of any other whole
            line are the brush's own.
        evenodd: Whether an outline inside another cuts a hole whichever way it is wound
            (`fill-rule: evenodd`); otherwise only one wound the other way does.
        name: The element's `id`, empty when it has none.
        classes: The names in the element's `class`, in order: a place to say which brush.
        groups: The things it is part of, outermost first: as `read_svg` has it, each `g`, `use` or
            `symbol` it stands in that has an `id` or a `class`.
    """

    lines: list[list[Point]]
    fill: Colour | None = None
    stroke: Colour | None = None
    stroke_width: float = 0.0
    gradient: Gradient | None = None
    fill_opacity: float = 1.0
    stroke_opacity: float = 1.0
    dashes: tuple[float, ...] = ()
    dash_start: float = 0.0
    cap: str = "butt"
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
            stroke_width: The stroke's width. A stroke of none is painted as the finest line there is.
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

    @classmethod
    def from_mask(
        cls,
        mask: np.ndarray,
        *,
        tolerance: float = 0.1,
        fill: Colour | None = None,
        stroke: Colour | None = None,
        stroke_width: float = 0.0,
        classes: tuple[str, ...] = (),
    ) -> "Shape":
        """A shape from what a mask covers, so that what a program painted can be redrawn by hand.

        Args:
            mask: The coverage, `(h, w)` in 0 to 1. The outline runs where it is a half.
            tolerance: The furthest, in pixels, a point left out may stand off the outline.
            fill: The fill colour, if it is filled.
            stroke: The stroke colour, if it is stroked.
            stroke_width: The stroke's width.
            classes: What to find it by.

        Returns:
            One shape, with a closed line for each edge and each hole. Its `mask` is this mask,
            near enough.

        Raises:
            ValueError: When the mask covers nothing, is not `(h, w)` or is not finite, or the
                tolerance is under 0.
        """
        lines = traced(mask, tolerance)
        if not lines:
            raise ValueError("the mask covers nothing")
        return cls.from_points(
            lines, fill=fill, stroke=stroke, stroke_width=stroke_width, classes=classes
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
    """The same shape along other lines, its gradient where it was."""
    return replace(shape, lines=point_lists(lines))


def carried(shape: Shape, before: Sequence[np.ndarray], after: Sequence[np.ndarray]) -> Shape:
    """A shape whose points have gone from one place to another, its gradient gone with them.

    Args:
        shape: The shape.
        before: Its lines, with as many points as they are moved with.
        after: The same points moved.

    Returns:
        The shape along the moved lines.
    """
    gradient = shape.gradient
    if gradient is not None:
        gradient = gradient._following(np.concatenate(before), np.concatenate(after))
    return replace(shape, lines=point_lists(after), gradient=gradient)


def with_lengths(shape: Shape, k: float) -> Shape:
    """A shape whose stroke is `k` times as wide, its dashes as much longer."""
    return replace(
        shape,
        stroke_width=shape.stroke_width * k,
        dashes=tuple(one * k for one in shape.dashes),
        dash_start=shape.dash_start * k,
    )


def fill_strengths(
    shape: Shape, rows: slice, columns: slice
) -> Iterator[tuple[Colour, float | np.ndarray]]:
    """Each colour a shape is filled with, and how strongly, on part of the canvas.

    Args:
        shape: The shape.
        rows: The rows of the canvas that are wanted.
        columns: The columns.

    Yields:
        The fill and its opacity; or each colour of its gradient, with an array of that window's
        size. Nothing, for a shape with no fill.
    """
    if shape.fill is None:
        return
    if shape.gradient is None:
        yield shape.fill, shape.fill_opacity
        return
    for colour, share in shape.gradient._shares(rows, columns):
        yield colour, share * np.float32(shape.fill_opacity)


def hides(shape: Shape) -> bool:
    """Whether a shape's fill lets nothing behind it show."""
    return shape.fill_opacity == 1 and (shape.gradient is None or shape.gradient.opaque)
