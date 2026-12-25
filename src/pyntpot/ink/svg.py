"""Reading an SVG drawing as what the engine paints: outlines on a canvas, with their colours.

Key names: `read_svg`, from a file to its shapes, back to front; `Shape`, one of them: the
lines `stamp` inks, the coverage mask `wash` lays, and the fill and stroke the file gives.

What it reads:

- `path`, with every path command, and `rect`, `circle`, `ellipse`, `line`, `polyline` and
  `polygon`, inside any nesting of `g`;
- `transform`, on any of them; `viewBox`, or `width` and `height` where there is none;
- `fill`, `stroke`, `stroke-width`, `fill-rule`, `color`, `display` and `visibility`, from
  attributes or a `style` attribute, inherited as SVG has it. A shape that names no fill is
  filled black. Colours are names, hex, `rgb()` and `hsl()`;
- lengths in plain numbers or `px`.

What it passes over, because it paints nothing or is the brush's to decide: titles,
descriptions and metadata; definitions (`defs`, gradients, clips and the like, which count
only when something refers to them); hidden elements; elements and attributes of other
namespaces, such as an editor's; line caps, joins and mitres; `preserveAspectRatio` (the
drawing is always centred and never stretched); and any other property not named here. A
shape that runs past the drawing's box is not cut off at it.

What it refuses, with a `ValueError` naming the file and the line: every other element,
`text`, `image`, `use`, `a`, `switch` and a nested `svg` among them; `style` elements and
stylesheets; gradients and patterns as paint; any opacity below 1; dashes, markers, clips,
masks, filters and blend modes; other units; and anything malformed.

The file is treated as untrusted: a document type with declarations of its own is refused, so
no entity can be declared, and nothing is fetched and no other file is opened. A drawing is
held to 1,000,000 points. The file's size, and how far off the canvas a point may lie, have
no limit here.

It paints nothing and picks no brush. `PigmentRegistry.nearest` finds a pigment for a colour.
It writes no SVG.

Invariants: points are in canvas pixels, y down; no curve stands further than the tolerance
from its line; what is not supported is refused, never left out in silence.
"""

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from pyntpot.ink.colour import Colour
from pyntpot.ink.polyline import Point
from pyntpot.ink.raster import fill_cov
from pyntpot.ink.sheet import Canvas
from pyntpot.ink.svg_reader import Fit, Outline, SvgReader


@dataclass(frozen=True, kw_only=True)
class Shape:
    """One painted shape of a drawing, on the canvas it was read for.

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
    """

    lines: list[list[Point]]
    fill: Colour | None = None
    stroke: Colour | None = None
    stroke_width: float = 0.0
    evenodd: bool = False
    name: str = ""
    classes: tuple[str, ...] = ()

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


def read_svg(
    path: Path, *, w: int, h: int, margin: float = 0.0, tolerance: float = 0.1
) -> list[Shape]:
    """Read an SVG drawing's painted shapes, fitted to a canvas.

    The drawing keeps its proportions: it is scaled to the largest size that fits inside the
    margin, and centred.

    It reads `path`, `rect`, `circle`, `ellipse`, `line`, `polyline` and `polygon` in any
    nesting of `g`, with their transforms, and flat, opaque fills and strokes given by
    attributes or a `style` attribute. Definitions, descriptions and hidden elements are
    passed over, and line caps and joins are left to the brush. Everything else that would
    change the picture is refused: text, images, `use`, `style` elements, gradients,
    patterns, opacity, dashes, markers, clips, masks and filters, and lengths in other units
    than plain numbers or `px`.

    A file is treated as untrusted: one whose document type declares anything is refused, and
    nothing it names is opened or fetched. A file that cannot be opened raises what opening it
    raises.

    Args:
        path: The SVG file, uncompressed.
        w: The canvas's width in pixels.
        h: The canvas's height in pixels.
        margin: The bare border kept on every side, in pixels.
        tolerance: The furthest, in pixels, a curve may stand off the line it is flattened to.

    Returns:
        The shapes in the file's order, which is back to front. A shape that paints nothing
        is left out: one with no fill and no stroke, no length, or hidden.

    Raises:
        ValueError: When the file is not an SVG drawing this reads, the message naming the
            file, the line and the cause; or when `w` or `h` is under 1, the margin is
            negative or leaves no room, or the tolerance is not above 0.
    """
    if w < 1 or h < 1:
        raise ValueError(f"a canvas is at least 1 by 1, got w={w}, h={h}")
    if not 0 <= 2 * margin < min(w, h):
        raise ValueError(f"a margin of {margin:g} leaves no room on a canvas {w} by {h}")
    if not 0 < tolerance < math.inf:
        raise ValueError(f"the tolerance is a distance above 0, got {tolerance:g}")
    data = path.read_bytes()
    reader = SvgReader(Fit(w, h, margin, tolerance))
    try:
        reader.read(data)
    except ValueError as exc:
        raise ValueError(f"{path}, line {reader.line}: {exc}") from exc
    return [_shape(outline) for outline in reader.outlines]


def _shape(found: Outline) -> Shape:
    """An outline as the public value."""
    return Shape(
        lines=found.lines,
        fill=found.fill,
        stroke=found.stroke,
        stroke_width=found.stroke_width,
        evenodd=found.evenodd,
        name=found.attributes.get("id", ""),
        classes=tuple(found.attributes.get("class", "").split()),
    )
