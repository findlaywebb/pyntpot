"""An SVG file's elements as painted shapes: the walk down the tree, copies and all.

Key names: `SvgReader`, which walks one `Tree` and holds the shapes it found; `Fit`, the canvas a
drawing is fitted to.

An element that `use` refers to is walked where the `use` stands, as if it were written there. The
walk keeps a stack of its own, so nesting cannot exhaust Python's.

Invariants: an element, reference or effect that is not supported raises `ValueError`, its message
starting with the line; a definition or a hidden element is passed over with everything in it.
"""

import math
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace

from fontTools.misc.transform import Identity, Transform

from pyntpot.ink.flatten import MAX_POINTS
from pyntpot.ink.gradient import Gradient
from pyntpot.ink.polyline import Point
from pyntpot.ink.shapes import Group, Shape
from pyntpot.ink.svg_gradient import Place, gradient_fill, referred
from pyntpot.ink.svg_grammar import length, numbers, transform
from pyntpot.ink.svg_look import Look, Paint, own_properties, refuse_effects
from pyntpot.ink.svg_outline import OUTLINES, LinePen
from pyntpot.ink.svg_style_sheet import StyleSheets
from pyntpot.ink.svg_tree import SVG, Element, Tree

#: Elements that draw nothing where they stand: descriptions, styles, and definitions others refer to.
_NOT_DRAWN = frozenset(
    {
        "title",
        "desc",
        "metadata",
        "style",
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
_VIEW_BOX_NUMBERS = 4
_MOST_COPIES = 100_000
"""The most elements that are walked again because a `use` refers to them."""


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
class _Open:
    """An element being walked, and what those inside it inherit.

    Attributes:
        name: Its tag.
        inside: What is still to be walked in it.
        look: Its properties.
        to_canvas: From its units to the canvas.
        groups: The things it is part of, itself the last if it has a name.
        copied: What each `use` it stands in refers to.
    """

    name: str
    inside: Iterator[Element]
    look: Look
    to_canvas: Transform
    groups: tuple[Group, ...] = ()
    copied: tuple[Element, ...] = ()


class SvgReader:
    """Reads one drawing; `shapes` holds what it has found, back to front."""

    def __init__(self, tree: Tree, fit: Fit) -> None:
        """Read a file for a canvas, with nothing found yet."""
        self.shapes: list[Shape] = []
        self._tree = tree
        self._fit = fit
        self._view = (0.0, 0.0)
        self._points = 0
        self._copies = 0
        self._groups = 0
        self._styles = StyleSheets()
        for sheet in tree.styles:
            try:
                self._styles.add(sheet.text, sheet.attributes)
            except ValueError as exc:
                raise ValueError(f"line {sheet.line}: {exc}") from exc

    def read(self) -> None:
        """Walk the whole drawing, adding to `shapes`.

        Raises:
            ValueError: When it is not SVG, or not a drawing this supports.
        """
        at = self._tree.root
        try:
            root = self._root(at)
            stack = [] if root is None else [root]
            while stack:
                found = next(stack[-1].inside, None)
                if found is None:
                    stack.pop()
                    continue
                at = found
                opened = self._visit(at, stack[-1])
                if opened is not None:
                    stack.append(opened)
        except ValueError as exc:
            raise ValueError(f"line {at.line}: {exc}") from exc

    def _own(self, element: Element) -> dict[str, str]:
        """The properties an element sets."""
        ruled = self._styles.set_on(element.name, element.attributes)
        return own_properties(element.attributes, ruled)

    def _visit(self, element: Element, parent: _Open) -> _Open | None:
        """Draw an element, open it, pass it over or refuse it."""
        name, given = element.name, element.attributes
        if parent.copied:
            self._copies += 1
            if self._copies > _MOST_COPIES:
                raise ValueError(f"<use> makes more than {_MOST_COPIES} copies")
        if element.space != SVG or name in _NOT_DRAWN:
            return None
        if parent.name in OUTLINES or name not in {"g", "use", *OUTLINES}:
            raise ValueError(f"<{name}> inside <{parent.name}> is not supported")
        own = self._own(element)
        if own.get("display") == "none":
            return None
        refuse_effects(own)
        for condition in _CONDITIONS:
            if condition in given:
                raise ValueError(f"{condition} is not supported")
        opened = replace(
            parent,
            name=name,
            inside=iter(element.children),
            look=parent.look.under(own),
            to_canvas=parent.to_canvas.transform(transform(given.get("transform", ""))),
        )
        if name in OUTLINES:
            self._draw(element, opened)
            return opened
        opened = replace(opened, groups=self._grouped(parent.groups, given))
        return self._copy(element, opened) if name == "use" else opened

    def _grouped(self, groups: tuple[Group, ...], given: Mapping[str, str]) -> tuple[Group, ...]:
        """The things an element's insides are part of: those it is in, and itself if it has a name."""
        name, classes = given.get("id", ""), tuple(given.get("class", "").split())
        if not name and not classes:
            return groups
        self._groups += 1
        return (*groups, Group(name=name, classes=classes, number=self._groups))

    def _copy(self, element: Element, opened: _Open) -> _Open | None:
        """A `use`, holding what it refers to."""
        target = referred(element, self._tree.named)
        if target is None:
            return None
        if any(target is one for one in opened.copied):
            raise ValueError(f"<use> of #{target.attributes['id']} comes back to itself")
        given = element.attributes
        x, y = (length(given.get(name, "0")) for name in ("x", "y"))
        opened = replace(
            opened,
            to_canvas=opened.to_canvas.translate(x, y),
            copied=(*opened.copied, target),
        )
        if (target.space, target.name) != (SVG, "symbol"):
            if target.space != SVG or target.name in _NOT_DRAWN:
                raise ValueError(f"<use> of a <{target.name}> is not supported")
            return replace(opened, inside=iter((target,)))
        own = self._own(target)
        refuse_effects(own)
        return replace(
            opened,
            inside=iter(target.children),
            look=opened.look.under(own),
            to_canvas=opened.to_canvas.transform(self._symbol_fit(target, given)),
            groups=self._grouped(opened.groups, target.attributes),
        )

    def _symbol_fit(self, symbol: Element, using: Mapping[str, str]) -> Transform:
        """From a symbol's units to those of the `use`: its `viewBox` in the size it is given."""
        given = symbol.attributes
        turned = transform(given.get("transform", ""))
        if "viewBox" not in given:
            return turned
        if given.get("preserveAspectRatio", "xMidYMid meet") not in {"xMidYMid meet", "xMidYMid"}:
            raise ValueError("preserveAspectRatio on a <symbol> is not supported")
        room = []
        for name, whole in zip(("width", "height"), self._view, strict=True):
            size = using.get(name, given.get(name))
            room.append(whole if size is None else length(size))
        w, h = room
        if w < 0 or h < 0:
            raise ValueError(f"a <symbol> is used {w:g} by {h:g}")
        return Transform(*turned.transform(_fitted(_view_box(given), (w / 2, h / 2), (w, h))))

    def _root(self, root: Element) -> _Open | None:
        """The `svg` element: the drawing's box, fitted to the canvas."""
        given = root.attributes
        if (root.space, root.name) != (SVG, "svg"):
            raise ValueError(f"the file's root is <{root.name}>, not an <svg> in the SVG namespace")
        if "transform" in given:
            raise ValueError("a transform on the <svg> element is not supported")
        own = self._own(root)
        refuse_effects(own)
        box = _view_box(given)
        self._view = box[2:]
        fit = self._fit
        room = (fit.w - 2 * fit.margin, fit.h - 2 * fit.margin)
        to_canvas = _fitted(box, (fit.w / 2, fit.h / 2), room)
        if own.get("display") == "none":
            return None
        return _Open("svg", iter(root.children), Look().under(own), to_canvas)

    def _draw(self, element: Element, opened: _Open) -> None:
        """Keep an element's outline, when there is anything of it to paint."""
        look, to_canvas, given = opened.look, opened.to_canvas, element.attributes
        area = abs(to_canvas[0] * to_canvas[3] - to_canvas[1] * to_canvas[2])
        if not math.isfinite(area):
            raise ValueError("the transforms here scale the drawing past what a number holds")
        if not look.visible or area == 0:
            return
        fill = Paint() if element.name == "line" else look.fill()
        stroke, width = look.stroke()
        pen = LinePen(to_canvas, self._fit.tolerance)
        OUTLINES[element.name](given, pen)
        lines = pen.lines()
        self._points += sum(len(line) for line in lines)
        if self._points > MAX_POINTS:
            raise ValueError(f"the drawing needs more than {MAX_POINTS} points at this tolerance")
        if not lines:
            return
        shape = Shape(
            lines=lines,
            evenodd=look.evenodd,
            name=given.get("id", ""),
            classes=tuple(given.get("class", "").split()),
            groups=opened.groups,
        )
        shape = self._filled(shape, fill, to_canvas)
        if stroke.opacity:
            shape = _stroked(shape, look, stroke, width, math.sqrt(area))
            if shape.dashes and "pathLength" in given:
                raise ValueError("pathLength on a dashed line is not supported")
        if shape.fill is not None or shape.stroke is not None:
            self.shapes.append(shape)

    def _filled(self, shape: Shape, paint: Paint, to_canvas: Transform) -> Shape:
        """A shape with its fill."""
        if not paint.opacity:
            return shape
        colour, opacity = paint.colour, paint.opacity
        if paint.reference:
            if paint.reference not in self._tree.named:
                raise ValueError(f"fill refers to #{paint.reference}, which is not in the file")
            element = self._tree.named[paint.reference]
            place = Place(shape.lines, to_canvas, self._view)
            found = gradient_fill(element, self._tree.named, place, self._own)
            if found is None:
                return shape
            if isinstance(found, Gradient):
                return replace(shape, fill=found.middle, gradient=found, fill_opacity=opacity)
            colour, opacity = found[0], opacity * found[1]
        return replace(shape, fill=colour, fill_opacity=opacity) if opacity else shape


def _stroked(shape: Shape, look: Look, paint: Paint, width: float, k: float) -> Shape:
    """A shape with its stroke, whose lengths are `k` pixels to a unit."""
    dashing = look.dashing()
    return replace(
        shape,
        stroke=paint.colour,
        stroke_width=width * k,
        stroke_opacity=paint.opacity,
        dashes=tuple(one * k for one in dashing.pattern),
        dash_start=dashing.start * k,
        cap=dashing.cap,
    )


def _fitted(
    box: tuple[float, float, float, float], middle: Point, room: tuple[float, float]
) -> Transform:
    """A box as large as fits in a room, its middle put at a point."""
    x, y, w, h = box
    scale = min(room[0] / w, room[1] / h)
    centred = Identity.translate(*middle).scale(scale).translate(-(x + w / 2), -(y + h / 2))
    return Transform(*centred)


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
