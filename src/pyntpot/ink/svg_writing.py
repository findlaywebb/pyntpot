"""Writing a drawing as an SVG file, for an editor to open or `read_svg` to read again.

Key function: `write_svg`.

It writes each shape as a `path` and each group as a `g`, with straight pieces only, the curves having
been flattened when the shapes were made. It writes no paint: washes, pens and paper are the picture's.

Invariants: what is written is well-formed whatever the names hold; every `id` is written once;
nothing is written when a shape cannot be.
"""

import itertools
import math
import re
from collections.abc import Sequence
from pathlib import Path
from xml.sax.saxutils import quoteattr

import numpy as np

from pyntpot.ink.colour import Colour
from pyntpot.ink.gradient import Gradient
from pyntpot.ink.line_geometry import is_closed, thinned
from pyntpot.ink.shapes import Group, Shape, line_arrays

#: A character XML has no way to write.
_FORBIDDEN = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def write_svg(
    shapes: Sequence[Shape], path: Path, *, w: int, h: int, tolerance: float = 0.02
) -> None:
    """Write shapes to an SVG file.

    `read_svg` at the same `w` and `h` gives them back: their points to within 0.05 pixels, and their
    names, classes, groups, colours, gradients, opacities, dashes and caps. A name used again is written
    with a number after it, since an `id` is one element's. A shape with neither fill nor stroke is
    written, for an editor to show, and is not read back; nor is a line of no length, unless it has a
    round or square cap and no dashes, which make it a dot.

    Args:
        shapes: The shapes, back to front, in canvas pixels.
        path: The file to write. One that is there already is written over.
        w: The canvas's width in pixels.
        h: The canvas's height in pixels.
        tolerance: The furthest, in pixels, a point that is left out may stand off its line.

    Raises:
        ValueError: When `w` or `h` is under 1, the tolerance is under 0, a point is not finite, a
            name holds a character XML does not have, a class is empty or has a space in it, or a
            gradient has no length.
    """
    if w < 1 or h < 1:
        raise ValueError(f"a canvas is at least 1 by 1, got w={w}, h={h}")
    if not 0 <= tolerance < math.inf:
        raise ValueError(f"the tolerance is a distance of 0 or more, got {tolerance}")
    names = {shape.name for shape in shapes} | {
        group.name for shape in shapes for group in shape.groups
    }
    ids = _Ids(names)
    gradients: dict[Gradient, str] = {}
    for shape in shapes:
        of = shape.gradient
        if of is not None and shape.fill is not None and of not in gradients:
            gradients[of] = ids.unused("gradient")
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    ]
    if gradients:
        out += ["<defs>", *itertools.starmap(_gradient, gradients.items()), "</defs>"]
    inside: tuple[Group, ...] = ()
    for shape in shapes:
        groups = tuple(one for one in shape.groups if one.name or one.classes)
        shared = _shared(inside, groups)
        out += ["</g>"] * (len(inside) - shared)
        out += [f"<g{_named(ids, one.name, one.classes)}>" for one in groups[shared:]]
        inside = groups
        named = _named(ids, shape.name, shape.classes)
        out.append(f"<path{named}{_look(shape, gradients)} d={_outline(shape, tolerance)}/>")
    out += ["</g>"] * len(inside)
    path.write_text("\n".join([*out, "</svg>", ""]), encoding="utf-8")


class _Ids:
    """The ids written so far, so that none is written twice."""

    def __init__(self, names: set[str]) -> None:
        """Keep clear of every name the drawing has."""
        self._names = names
        self._written: set[str] = set()

    def once(self, name: str) -> str:
        """A name as it is the first time, and with a number after it from then on."""
        return self._take(name) if name in self._written else self._keep(name)

    def unused(self, name: str) -> str:
        """A name with a number after it, that nothing in the drawing has."""
        return self._take(name, 1)

    def _take(self, name: str, number: int = 2) -> str:
        """The first of `name-2`, `name-3` and so on that is free."""
        found = (f"{name}-{n}" for n in itertools.count(number))
        return self._keep(next(one for one in found if one not in self._names | self._written))

    def _keep(self, name: str) -> str:
        """Count a name as written."""
        self._written.add(name)
        return name


def _shared(one: tuple[Group, ...], other: tuple[Group, ...]) -> int:
    """How many groups two shapes stand in together, from the outermost in."""
    pairs = zip(one, other, strict=False)
    return sum(1 for _ in itertools.takewhile(lambda pair: pair[0] == pair[1], pairs))


def _quoted(text: str) -> str:
    """A text as an attribute's value, with its quotation marks."""
    if (bad := _FORBIDDEN.search(text)) is not None:
        raise ValueError(f"{text!r} holds {bad[0]!r}, which XML cannot")
    return quoteattr(text)


def _number(value: float, places: int = 6) -> str:
    """A number with no more places than it needs."""
    if not math.isfinite(value):
        raise ValueError(f"a drawing has a number that is not finite: {value}")
    return np.format_float_positional(value, places, trim="-")


def _named(ids: _Ids, name: str, classes: tuple[str, ...]) -> str:
    """The attributes an element is found by."""
    for one in classes:
        if one.split() != [one]:
            raise ValueError(f"a class is one word, got {one!r}")
    ident = f" id={_quoted(ids.once(name))}" if name else ""
    return ident + (f" class={_quoted(' '.join(classes))}" if classes else "")


def _look(shape: Shape, gradients: dict[Gradient, str]) -> str:
    """The attributes that say how a shape is painted, those left out that say nothing."""
    fill = "none" if shape.fill is None else str(shape.fill)
    if shape.fill is not None and shape.gradient is not None:
        fill = f"url(#{gradients[shape.gradient]})"
    said = {"fill": fill}
    if shape.fill is not None and shape.fill_opacity != 1:
        said["fill-opacity"] = _number(shape.fill_opacity)
    if shape.evenodd:
        said["fill-rule"] = "evenodd"
    if shape.stroke is not None:
        said |= {"stroke": str(shape.stroke), "stroke-width": _number(shape.stroke_width)}
        if shape.stroke_opacity != 1:
            said["stroke-opacity"] = _number(shape.stroke_opacity)
        if shape.dashes:
            said["stroke-dasharray"] = " ".join(map(_number, shape.dashes))
            said["stroke-dashoffset"] = _number(shape.dash_start)
        if shape.cap != "butt":
            said["stroke-linecap"] = shape.cap
    return "".join(f" {name}={_quoted(value)}" for name, value in said.items())


def _outline(shape: Shape, tolerance: float) -> str:
    """A shape's lines as the value of `d`, its quotation marks included."""
    pieces = []
    for line in line_arrays(shape):
        if not np.isfinite(line).all():
            raise ValueError("a shape has a point that is not finite")
        closed = is_closed(line)
        kept = thinned(line, tolerance).tolist()
        places = [f"{_number(x, 2)} {_number(y, 2)}" for x, y in (kept[:-1] if closed else kept)]
        pieces.append(f"M{'L'.join(places)}{'Z' if closed else ''}")
    return f'"{"".join(pieces)}"'


def _gradient(gradient: Gradient, name: str) -> str:
    """A gradient as an element, laid out in the canvas's own pixels."""
    a, b, c, d, e, f = gradient.to_unit
    if gradient.radial:
        area = a * d - b * c
        if not area:
            raise ValueError("a gradient with no length cannot be written")
        back = (d, -b, -c, a, c * f - d * e, b * e - a * f)
        matrix = " ".join(repr(one / area) for one in back)
        kind, place = "radialGradient", f'cx="0" cy="0" r="1" gradientTransform="matrix({matrix})"'
    else:
        slope = a * a + c * c
        if not slope:
            raise ValueError("a gradient with no length cannot be written")
        start = np.array([a, c]) * -e / slope
        end = start + np.array([a, c]) / slope
        ends = zip(("x1", "y1", "x2", "y2"), [*start.tolist(), *end.tolist()], strict=True)
        kind, place = "linearGradient", " ".join(f'{key}="{value!r}"' for key, value in ends)
    stops = "".join(map(_stop, gradient.stops))
    return f'<{kind} id={_quoted(name)} gradientUnits="userSpaceOnUse" {place}>{stops}</{kind}>'


def _stop(stop: tuple[float, Colour, float]) -> str:
    """One stop as an element."""
    place, colour, opacity = stop
    pale = "" if opacity == 1 else f' stop-opacity="{_number(opacity)}"'
    return f'<stop offset="{_number(place)}" stop-color={_quoted(str(colour))}{pale}/>'
