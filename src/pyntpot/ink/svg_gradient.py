"""An SVG file's gradients, each laid on the shape it fills.

Key names: `gradient_fill`, from the element that defines one and the outline it fills to what the outline
is filled with; `Place`, where that outline is.

It reads linear and radial gradients in either kind of units, with their transforms, and what one
takes from another by `href`. It refuses a gradient that repeats or reflects, a radial one whose
focus is off its centre, and a pattern.

Invariants: a chain of references that comes back to itself raises `ValueError`; so does any
value that is not understood.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from fontTools.misc.transform import Transform

from pyntpot.ink.colour import Colour
from pyntpot.ink.gradient import MOST_STOPS, Gradient
from pyntpot.ink.polyline import Point
from pyntpot.ink.svg_grammar import numbers, transform
from pyntpot.ink.svg_look import colour_of, opacity_of
from pyntpot.ink.svg_tree import SVG, Element

_KINDS = ("linearGradient", "radialGradient")
#: The attribute that refers to another element, as SVG 2 has it and as SVG 1.1 has it.
_REFERENCES = ("href", "http://www.w3.org/1999/xlink}href")
#: What says something of the element itself, which another does not take from it.
_ITS_OWN = frozenset({"id", "class", "style", *_REFERENCES})

Stop = tuple[float, Colour, float]


@dataclass(frozen=True)
class Place:
    """Where the outline to be filled is.

    Attributes:
        lines: The outline on the canvas.
        to_canvas: From the element's own units to the canvas.
        view: The width and height of the drawing's box, which a percentage is a share of.
    """

    lines: Sequence[Sequence[Point]]
    to_canvas: Transform
    view: tuple[float, float]


def referred(element: Element, named: Mapping[str, Element]) -> Element | None:
    """The element another refers to.

    Args:
        element: The element.
        named: The file's elements by `id`.

    Returns:
        The one its `href` names, or None when it has no `href`.

    Raises:
        ValueError: When the `href` is not to an element of the file.
    """
    for name in _REFERENCES:
        if name in element.attributes:
            to = element.attributes[name].strip()
            if not to.startswith("#") or to[1:] not in named:
                raise ValueError(f"<{element.name}> refers to {to!r}, which is not in the file")
            return named[to[1:]]
    return None


def gradient_fill(
    element: Element,
    named: Mapping[str, Element],
    place: Place,
    properties: Callable[[Element], Mapping[str, str]],
) -> Gradient | tuple[Colour, float] | None:
    """What a gradient fills an outline with.

    Args:
        element: The element a `fill` refers to.
        named: The file's elements by `id`.
        place: Where the outline is.
        properties: What an element sets, its style sheet's rules counted.

    Returns:
        The gradient on the canvas; one colour and its opacity, where the gradient has no length; or
        None, where it has no stops or the outline has no width or no height to share out.

    Raises:
        ValueError: When the element is not a gradient this reads.
    """
    chain = _chain(element, named)
    said: dict[str, str] = {}
    for one in reversed(chain):
        said |= {name: value for name, value in one.attributes.items() if name not in _ITS_OWN}
    if said.get("spreadMethod", "pad") != "pad":
        raise ValueError(f"spreadMethod {said['spreadMethod']!r} is not supported")
    stops = next(filter(None, (_stops(one, properties) for one in chain)), ())
    units = _units(said, place)
    if not stops or units is None:
        return None
    radial = element.name == "radialGradient"
    frame = (_radial if radial else _linear)(said, _measure(said, place))
    whole = units.transform(transform(said.get("gradientTransform", ""))).transform(frame)
    if not _flat(frame) and _flat(whole):
        raise ValueError("a gradientTransform squeezes the gradient flat")
    if _flat(frame):
        return stops[-1][1:]
    a, b, c, d, e, f = whole.inverse()
    return Gradient(stops=stops, to_unit=(a, b, c, d, e, f), radial=radial)


def _chain(element: Element, named: Mapping[str, Element]) -> list[Element]:
    """A gradient and those it takes from, nearest first."""
    chain: list[Element] = []
    seen: set[int] = set()
    at: Element | None = element
    while at is not None:
        if at.space != SVG or at.name not in _KINDS:
            raise ValueError(f"a fill of <{at.name}> is not supported")
        if id(at) in seen:
            raise ValueError("a gradient refers back to itself")
        seen.add(id(at))
        chain.append(at)
        at = referred(at, named)
    return chain


def _stops(
    element: Element, properties: Callable[[Element], Mapping[str, str]]
) -> tuple[Stop, ...]:
    """The stops a gradient has of its own, each no nearer its start than the one before."""
    out: list[Stop] = []
    for child in element.children:
        if (child.space, child.name) != (SVG, "stop"):
            continue
        if len(out) == MOST_STOPS:
            raise ValueError(f"a gradient has more than {MOST_STOPS} stops")
        own = properties(child)
        colour, alpha = colour_of("stop-color", own.get("stop-color", "black"))
        place = opacity_of("offset", child.attributes.get("offset", "0").strip())
        opacity = alpha * opacity_of("stop-opacity", own.get("stop-opacity", "1"))
        out.append((max(place, out[-1][0]) if out else place, colour, opacity))
    return tuple(out)


def _in_box(said: Mapping[str, str]) -> bool:
    """Whether a gradient is measured in the box round what it fills."""
    units = said.get("gradientUnits", "objectBoundingBox")
    if units not in {"objectBoundingBox", "userSpaceOnUse"}:
        raise ValueError(f"gradientUnits is not a value SVG has: {units!r}")
    return units == "objectBoundingBox"


def _units(said: Mapping[str, str], place: Place) -> Transform | None:
    """From a gradient's units to the canvas, or None when they have no size."""
    if not _in_box(said):
        return place.to_canvas
    back = place.to_canvas.inverse()
    points = np.array([back.transformPoint(point) for line in place.lines for point in line])
    (left, top), (right, bottom) = points.min(axis=0).tolist(), points.max(axis=0).tolist()
    if right <= left or bottom <= top:
        return None
    box = Transform(right - left, 0, 0, bottom - top, left, top)
    return Transform(*place.to_canvas.transform(box))


def _measure(
    said: Mapping[str, str], place: Place
) -> Callable[[Mapping[str, str], str, str, int | None], float]:
    """How to read one of a gradient's lengths: a number, or a share of what it is measured in."""
    w, h = (1.0, 1.0) if _in_box(said) else place.view
    wholes = {0: w, 1: h, None: math.hypot(w, h) / math.sqrt(2)}

    def read(given: Mapping[str, str], name: str, unless: str, axis: int | None) -> float:
        text = given.get(name, unless).strip()
        found = numbers(text.removesuffix("%").removesuffix("px"))
        if len(found) != 1:
            raise ValueError(f"{name} is not a length: {text!r}")
        return found[0] / 100 * wholes[axis] if text.endswith("%") else found[0]

    return read


def _linear(
    said: Mapping[str, str],
    read: Callable[[Mapping[str, str], str, str, int | None], float],
) -> Transform:
    """From a line's own measure, 0 at its start and 1 at its end, to the gradient's units."""
    x1, y1 = read(said, "x1", "0%", 0), read(said, "y1", "0%", 1)
    dx, dy = read(said, "x2", "100%", 0) - x1, read(said, "y2", "0%", 1) - y1
    return Transform(dx, dy, -dy, dx, x1, y1)


def _radial(
    said: Mapping[str, str],
    read: Callable[[Mapping[str, str], str, str, int | None], float],
) -> Transform:
    """From a circle's own measure, 0 at its centre and 1 at its rim, to the gradient's units."""
    cx, cy, r = (
        read(said, name, "50%", axis) for name, axis in (("cx", 0), ("cy", 1), ("r", None))
    )
    if r < 0:
        raise ValueError(f"r is negative: {r:g}")
    focus = (
        read(said, "fx", said.get("cx", "50%"), 0),
        read(said, "fy", said.get("cy", "50%"), 1),
    )
    if focus != (cx, cy) or read(said, "fr", "0", None):
        raise ValueError("a radial gradient whose focus is off its centre is not supported")
    return Transform(r, 0, 0, r, cx, cy)


def _flat(of: Transform) -> bool:
    """Whether a transform leaves no area."""
    return of[0] * of[3] - of[1] * of[2] == 0
