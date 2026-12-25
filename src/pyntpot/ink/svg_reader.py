"""An SVG file's bytes as outlines: the XML parser's handlers and the stack of open elements.

Key names: `SvgReader`, fed a whole file by `read`; `Outline`, one painted element as it was
found; `Fit`, the canvas a drawing is fitted to.

The file is untrusted. The parser is the standard library's expat, driven directly so that a
document type can be refused before it declares anything: an internal subset, the only place
an entity can be declared, is refused, and an external one is never opened. Nothing is
fetched and no other file is read. The elements are handled as they stream past, on a stack
of its own, so nesting cannot exhaust Python's.

Invariants: an element, reference or effect that is not supported raises `ValueError`; a
definition or a hidden element is passed over with everything in it, except a `style`
element, which reaches the whole drawing wherever it stands.
"""

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from xml.parsers import expat

from fontTools.misc.transform import Identity, Transform

from pyntpot.ink.colour import Colour
from pyntpot.ink.flatten import MAX_POINTS
from pyntpot.ink.polyline import Point
from pyntpot.ink.svg_grammar import length, numbers, transform
from pyntpot.ink.svg_look import Look, own_properties, refuse_effects
from pyntpot.ink.svg_outline import OUTLINES, LinePen

_SVG = "http://www.w3.org/2000/svg"
#: Elements that draw nothing where they stand: descriptions, and definitions others refer to.
_NOT_DRAWN = frozenset(
    {
        "title",
        "desc",
        "metadata",
        "defs",
        "symbol",
        "clipPath",
        "mask",
        "marker",
        "filter",
        "pattern",
        "linearGradient",
        "radialGradient",
    }
)
#: Attributes that make an element's drawing depend on who is looking.
_CONDITIONS = ("requiredExtensions", "requiredFeatures", "systemLanguage")
#: A reference to an entity XML does not define itself.
_ENTITY = re.compile(rb"&(?!#|(?:amp|lt|gt|quot|apos);)")
_VIEW_BOX_NUMBERS = 4


@dataclass(frozen=True)
class Fit:
    """The canvas a drawing is fitted to, in pixels.

    Attributes:
        w: The canvas's width.
        h: The canvas's height.
        margin: The bare border kept on every side.
        tolerance: The furthest a curve may stand off its line.
    """

    w: int
    h: int
    margin: float
    tolerance: float


@dataclass(frozen=True)
class Outline:
    """One painted element, on the canvas.

    Attributes:
        lines: Its flattened lines.
        fill: Its fill, or None.
        stroke: Its stroke, or None.
        stroke_width: Its stroke's width in pixels, 0 without a stroke.
        evenodd: Whether its fill rule is `evenodd`.
        attributes: The element's own attributes.
    """

    lines: list[list[Point]]
    fill: Colour | None
    stroke: Colour | None
    stroke_width: float
    evenodd: bool
    attributes: Mapping[str, str]


@dataclass(frozen=True)
class _Open:
    """An element whose end has not come: what its children inherit, or None to pass them over."""

    name: str
    look: Look
    to_canvas: Transform | None


class SvgReader:
    """Reads one drawing; `outlines` holds what it has found, back to front."""

    def __init__(self, fit: Fit) -> None:
        """Read for a canvas, with nothing found yet."""
        self.outlines: list[Outline] = []
        self._fit = fit
        self._open: list[_Open] = []
        self._points = 0
        self._has_doctype = False
        self._parser = expat.ParserCreate(namespace_separator="}")
        self._parser.StartDoctypeDeclHandler = self._doctype
        self._parser.ProcessingInstructionHandler = self._instruction
        self._parser.StartElementHandler = self._start
        self._parser.EndElementHandler = self._end

    @property
    def line(self) -> int:
        """The line of the file the reader has reached."""
        return self._parser.CurrentLineNumber

    def read(self, data: bytes) -> None:
        """Read a whole file, adding to `outlines`.

        Args:
            data: The file's bytes.

        Raises:
            ValueError: When the file is not XML, not SVG, or not a drawing this supports.
        """
        try:
            self._parser.Parse(data, True)  # noqa: FBT003 - expat takes the flag by position
        except (expat.ExpatError, LookupError) as exc:
            raise ValueError(f"not XML that can be read: {exc}") from exc
        # Under a document type expat drops an undefined entity from an attribute and says
        # nothing. Without its zero bytes, UTF-16 shows a reference as the others do.
        if self._has_doctype and _ENTITY.search(data.replace(b"\0", b"")):
            raise ValueError("a reference to an entity the file does not define")

    def _doctype(self, _name: str, _system: str | None, _public: str | None, subset: int) -> None:
        """Refuse a document type that declares anything."""
        if subset:
            raise ValueError("a document type with declarations of its own is not read")
        self._has_doctype = True

    def _instruction(self, target: str, _data: str) -> None:
        """Refuse a stylesheet named outside the drawing."""
        if target == "xml-stylesheet":
            raise ValueError("a stylesheet is not read; give each shape its own attributes")

    def _end(self, _tag: str) -> None:
        """Close the innermost element."""
        self._open.pop()

    def _start(self, tag: str, given: dict[str, str]) -> None:
        """Open an element: draw it, pass it over or refuse it."""
        space, _, name = tag.rpartition("}")
        if not self._open:
            self._open.append(self._root(space, name, given))
            return
        parent = self._open[-1]
        if space == _SVG and name == "style":
            raise ValueError("a <style> element is not read; give each shape its own attributes")
        passed_over = _Open(name, parent.look, None)
        if parent.to_canvas is None or space != _SVG or name in _NOT_DRAWN:
            self._open.append(passed_over)
            return
        if parent.name in OUTLINES or (name != "g" and name not in OUTLINES):
            raise ValueError(f"<{name}> inside <{parent.name}> is not supported")
        own = own_properties(given)
        if own.get("display") == "none":
            self._open.append(passed_over)
            return
        refuse_effects(own)
        for condition in _CONDITIONS:
            if condition in given:
                raise ValueError(f"{condition} is not supported")
        to_canvas = parent.to_canvas.transform(transform(given.get("transform", "")))
        element = _Open(name, parent.look.under(own), to_canvas)
        self._open.append(element)
        if name in OUTLINES:
            self._draw(element, to_canvas, given)

    def _root(self, space: str, name: str, given: dict[str, str]) -> _Open:
        """The `svg` element: the drawing's box, fitted to the canvas."""
        if (space, name) != (_SVG, "svg"):
            raise ValueError(f"the file's root is <{name}>, not an <svg> in the SVG namespace")
        if "transform" in given:
            raise ValueError("a transform on the <svg> element is not supported")
        own = own_properties(given)
        refuse_effects(own)
        x, y, w, h = _view_box(given)
        fit = self._fit
        scale = min((fit.w - 2 * fit.margin) / w, (fit.h - 2 * fit.margin) / h)
        middle = Identity.translate(fit.w / 2, fit.h / 2).scale(scale)
        to_canvas = middle.translate(-(x + w / 2), -(y + h / 2))
        hidden = own.get("display") == "none"
        return _Open(name, Look().under(own), None if hidden else to_canvas)

    def _draw(self, element: _Open, to_canvas: Transform, given: dict[str, str]) -> None:
        """Keep an element's outline, when there is anything of it to paint."""
        look = element.look
        area = abs(to_canvas[0] * to_canvas[3] - to_canvas[1] * to_canvas[2])
        if not math.isfinite(area):
            raise ValueError("the transforms here scale the drawing past what a number holds")
        if not look.visible or area == 0:
            return
        fill = None if element.name == "line" else look.fill()
        stroke, width = look.stroke()
        pen = LinePen(to_canvas, self._fit.tolerance)
        OUTLINES[element.name](given, pen)
        lines = pen.lines()
        self._points += sum(len(line) for line in lines)
        if self._points > MAX_POINTS:
            raise ValueError(f"the drawing needs more than {MAX_POINTS} points at this tolerance")
        if lines and not (fill is None and stroke is None):
            wide = width * math.sqrt(area)
            self.outlines.append(Outline(lines, fill, stroke, wide, look.evenodd, given))


def _view_box(given: Mapping[str, str]) -> tuple[float, float, float, float]:
    """The drawing's box: its `viewBox`, or its `width` and `height` from the origin."""
    if "viewBox" in given:
        box = numbers(given["viewBox"])
        if len(box) != _VIEW_BOX_NUMBERS:
            raise ValueError(f"viewBox takes 4 numbers, not {len(box)}")
    elif "width" in given and "height" in given:
        box = [0.0, 0.0, length(given["width"]), length(given["height"])]
    else:
        raise ValueError("the drawing has no viewBox, and no width and height to use for one")
    x, y, w, h = box
    if w <= 0 or h <= 0:
        raise ValueError(f"the drawing's box is {w:g} by {h:g}, which holds nothing")
    return x, y, w, h
