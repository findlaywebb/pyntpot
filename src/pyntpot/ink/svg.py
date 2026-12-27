"""Reading an SVG drawing as what the engine paints: outlines on a canvas, with their colours.

Key function: `read_svg`, from a file to its shapes, back to front, each a `Shape` with the fill
and stroke the file gives.

What it reads:

- `path`, with every path command, and `rect`, `circle`, `ellipse`, `line`, `polyline` and
  `polygon`, inside any nesting of `g`;
- `use`, of any of these, a `g` or a `symbol` in the same file. A symbol is not cut off at its box;
- `transform`, on any of them; `viewBox`, or `width` and `height` where there is none;
- `fill`, `stroke`, `stroke-width`, `fill-rule`, `color`, `display` and `visibility`, from
  attributes, a `style` attribute or a `style` element, inherited as SVG has it. A shape that
  names no fill is filled black. Colours are names, hex, `rgb()` and `hsl()`, and may be
  translucent;
- `opacity`, `fill-opacity` and `stroke-opacity`. A group's opacity is given to each shape in it, so
  that where two of them overlap the far one shows through the near;
- linear and radial gradients as fills;
- `stroke-dasharray`, `stroke-dashoffset` and `stroke-linecap`. A line of no length with a round or
  square cap and no dashes is a dot: one point, twice over;
- in a `style` element, rules for a tag, `*`, a `.class`, an `#id` or these run together;
- lengths in plain numbers or `px`.

A `g`, `use` or `symbol` that has an `id` or a `class` is a `Group` of every shape in it.

What it passes over, because it paints nothing or is the brush's to decide: titles,
descriptions and metadata; definitions (`defs`, gradients, clips and the like, which count
only when something refers to them); hidden elements; elements and attributes of other
namespaces, such as an editor's; line joins and mitres; `preserveAspectRatio` (the
drawing is always centred and never stretched); and any other property not named here. A
shape that runs past the drawing's box is not cut off at it.

What it refuses, with a `ValueError` naming the file and the line: every other element,
`text`, `image`, `a`, `switch` and a nested `svg` among them; a `use` that comes back to itself; a
stylesheet outside the file, and in one inside it `@` rules, `!important` and any selector that
asks what stands round an element; patterns; a gradient on a stroke, one that repeats, and a radial one with
its focus off its centre; markers, clips, masks, filters and blend modes; other units; and
anything malformed.

The file is treated as untrusted: a document type with declarations of its own is refused, so
no entity can be declared, and nothing is fetched and no other file is opened. So that a small file
cannot ask for hours or for all the memory, a drawing is held to:

- 1,000,000 points, those of a curve that comes to nothing and the ends of dashes among them;
- 100,000 copies made by `use`, with 100,000,000 characters of attributes to read again;
- 100 named groups inside one another, and 100 of `use`. A `g` with no name may go as deep as it likes;
- 10,000 style rules, tested 1,000,000 times (once for each kind of element, by its tag, id and classes);
- 64 stops a gradient;
- strokes 10,000 times as long, all together, as the canvas is across and down, none of them wider than
  that is once, and no line with more than 1,000,000 pixels off the canvas.

A file's size has no limit here, nor has how far off the canvas a fill may lie.

It paints nothing and picks no brush. `PigmentRegistry.nearest` finds a pigment for a colour.

Invariants: points are in canvas pixels, y down; no curve stands further than the tolerance
from its line; what is not supported is refused, never left out in silence.
"""

import math
from pathlib import Path

from pyntpot.ink.shapes import Shape
from pyntpot.ink.svg_reader import Fit, SvgReader
from pyntpot.ink.svg_tree import parsed


def read_svg(
    path: Path, *, w: int, h: int, margin: float = 0.0, tolerance: float = 0.1
) -> list[Shape]:
    """Read an SVG drawing's painted shapes, fitted to a canvas.

    The drawing keeps its proportions: it is scaled to the largest size that fits inside the
    margin, and centred.

    It reads `path`, `rect`, `circle`, `ellipse`, `line`, `polyline` and `polygon` in any
    nesting of `g`, and copies of them made by `use`, with their transforms; fills, flat or
    graded, and strokes, whole or dashed, with their opacities, given by attributes, a `style`
    attribute or a `style` element whose rules name a tag, a class or an id. Definitions, descriptions and hidden elements are
    passed over, and line joins are left to the brush. Everything else that would
    change the picture is refused: text, images, patterns, markers, clips, masks and filters,
    gradients on strokes, and lengths in other units than plain numbers or `px`.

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
        is left out: one with no fill and no stroke, no length and no cap to make a dot of it, or
        hidden.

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
    try:
        reader = SvgReader(parsed(data), Fit(w, h, margin, tolerance))
        reader.read()
    except ValueError as exc:
        raise ValueError(f"{path}, {exc}") from exc
    return reader.shapes
