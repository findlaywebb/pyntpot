"""An SVG element's outline as flattened lines in canvas pixels.

Key names: `LinePen`, which records what is drawn on it as lines, each curve flattened and
every point mapped to the canvas; `OUTLINES`, for each element that has an outline, the
function that draws it on a pen.

The basic shapes are drawn as the paths the SVG specification makes them equal to. It reads
an element's geometry only: no colour, no transform attribute, no nesting.

Invariants: a closed line ends on the point it began at; a line has at least two points, no
two neighbours alike, save for a dot, which is one point twice over; every point is finite.
"""

import math
from collections.abc import Callable, Mapping

from fontTools.misc.transform import Transform
from fontTools.svgLib.path.parser import parse_path

from pyntpot.ink.flatten import MAX_POINTS, arc, cubic
from pyntpot.ink.polyline import Point
from pyntpot.ink.svg_grammar import length, numbers, path_data

#: The fewest points that make a line.
_MIN_LINE = 2


def stretch(matrix: Transform) -> float:
    """The most an affine lengthens any line, its larger singular value."""
    a, b, c, d, _, _ = matrix
    return (math.hypot(a + d, b - c) + math.hypot(a - d, b + c)) / 2


class LinePen:
    """A pen that keeps what is drawn on it as lines on the canvas.

    It has the methods fontTools' `parse_path` calls, `arcTo` among them.
    """

    def __init__(self, to_canvas: Transform, tolerance: float, taken: float = 0) -> None:
        """Draw through `to_canvas`, which is not degenerate, flattening to `tolerance` pixels.

        `taken` is how many of the points a drawing may have are gone already.
        """
        self._map = to_canvas
        self._tolerance = tolerance / stretch(to_canvas)
        if self._tolerance == 0:
            raise ValueError("the transforms here scale the drawing past what a number holds")
        self._lines: list[list[Point]] = []
        self._drawn: set[int] = set()
        self._at: Point = (0.0, 0.0)
        self._start: Point = (0.0, 0.0)
        self._taken = taken
        self.count = 0
        """How many points it has been given, those it does not keep among them."""

    def lines(self, *, dots: bool = False) -> list[list[Point]]:
        """Every line drawn so far that has a length.

        With `dots` those that have none are among them, each its one point twice over. A point that
        was only moved to is not a line.
        """
        out = []
        for number, line in enumerate(self._lines):
            if len(line) >= _MIN_LINE:
                out.append(line)
            elif dots and number in self._drawn:
                out.append(line * 2)
        return out

    def _draw(self, points: list[Point]) -> None:
        """Carry the current line through `points`, or leave it where it is when there are none."""
        self._drawn.add(len(self._lines) - 1)
        self._add(points)

    def _add(self, points: list[Point]) -> None:
        """Put `points`, given in the element's own units, on the current line."""
        line = self._lines[-1]
        self.count += len(points)
        if self._taken + self.count > MAX_POINTS:
            whose = "an outline" if self.count > MAX_POINTS else "the drawing"
            raise ValueError(f"{whose} needs more than {MAX_POINTS} points at this tolerance")
        for point in points:
            x, y = self._map.transformPoint(point)
            if not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError("an outline has a point too far away to hold")
            if not line or line[-1] != (x, y):
                line.append((x, y))
        if points:
            self._at = points[-1]

    def moveTo(self, pt: Point) -> None:  # noqa: N802 - fontTools' pen protocol
        """Begin a line."""
        self._lines.append([])
        self._add([pt])
        self._start = pt

    def lineTo(self, pt: Point) -> None:  # noqa: N802 - fontTools' pen protocol
        """A straight piece."""
        self._draw([pt])

    def curveTo(self, p1: Point, p2: Point, p3: Point) -> None:  # noqa: N802 - fontTools' pen protocol
        """A cubic Bezier."""
        self._draw(cubic(self._at, p1, p2, p3, self._tolerance))

    def qCurveTo(self, p1: Point, p2: Point) -> None:  # noqa: N802 - fontTools' pen protocol
        """A quadratic Bezier, as the cubic it equals."""
        (ax, ay), (bx, by), (cx, cy) = self._at, p1, p2
        self.curveTo(
            (ax + (bx - ax) * 2 / 3, ay + (by - ay) * 2 / 3),
            (cx + (bx - cx) * 2 / 3, cy + (by - cy) * 2 / 3),
            p2,
        )

    def arcTo(  # noqa: N802 - fontTools' pen protocol
        self,
        rx: float,
        ry: float,
        rotation: float,
        large: bool,  # noqa: FBT001 - fontTools' pen protocol
        sweep: bool,  # noqa: FBT001 - fontTools' pen protocol
        pt: Point,
    ) -> None:
        """An elliptical arc, in SVG's terms."""
        ends = (self._at, pt)
        self._draw(arc(ends, (rx, ry), rotation, self._tolerance, large=large, sweep=sweep))

    def closePath(self) -> None:  # noqa: N802 - fontTools' pen protocol
        """Run the line back to where it began."""
        self._draw([self._start])

    def endPath(self) -> None:  # noqa: N802 - fontTools' pen protocol
        """Leave the line open."""


Attributes = Mapping[str, str]
"""An element's attributes, by name."""


def _size(attributes: Attributes, name: str) -> float:
    """A length that may not be negative, 0 when it is not given."""
    value = length(attributes.get(name, "0"))
    if value < 0:
        raise ValueError(f"{name} is negative: {value:g}")
    return value


def _path(attributes: Attributes, pen: LinePen) -> None:
    """A `path`: its `d`."""
    parse_path(path_data(attributes.get("d", "")), pen)


def _corner(attributes: Attributes) -> tuple[float, float]:
    """A `rect`'s corner radii: either stands in for the other, neither passes half a side."""
    given = {
        name: _size(attributes, name)
        for name in ("rx", "ry")
        if attributes.get(name, "auto").strip() != "auto"
    }
    rx = given.get("rx", given.get("ry", 0.0))
    ry = given.get("ry", given.get("rx", 0.0))
    return min(rx, _size(attributes, "width") / 2), min(ry, _size(attributes, "height") / 2)


def _rect(attributes: Attributes, pen: LinePen) -> None:
    """A `rect`, its corners rounded when it has radii."""
    x, y = length(attributes.get("x", "0")), length(attributes.get("y", "0"))
    w, h = _size(attributes, "width"), _size(attributes, "height")
    rx, ry = _corner(attributes)
    if w == 0 or h == 0:
        return
    pen.moveTo((x + rx, y))
    pen.lineTo((x + w - rx, y))
    pen.arcTo(rx, ry, 0, False, True, (x + w, y + ry))  # noqa: FBT003 - fontTools' pen protocol
    pen.lineTo((x + w, y + h - ry))
    pen.arcTo(rx, ry, 0, False, True, (x + w - rx, y + h))  # noqa: FBT003 - fontTools' pen protocol
    pen.lineTo((x + rx, y + h))
    pen.arcTo(rx, ry, 0, False, True, (x, y + h - ry))  # noqa: FBT003 - fontTools' pen protocol
    pen.lineTo((x, y + ry))
    pen.arcTo(rx, ry, 0, False, True, (x + rx, y))  # noqa: FBT003 - fontTools' pen protocol
    pen.closePath()


def _round(attributes: Attributes, pen: LinePen, rx: float, ry: float) -> None:
    """A whole ellipse about `cx`, `cy`, from its x end towards y."""
    cx, cy = length(attributes.get("cx", "0")), length(attributes.get("cy", "0"))
    if rx == 0 or ry == 0:
        return
    pen.moveTo((cx + rx, cy))
    for end in ((cx, cy + ry), (cx - rx, cy), (cx, cy - ry), (cx + rx, cy)):
        pen.arcTo(rx, ry, 0, False, True, end)  # noqa: FBT003 - fontTools' pen protocol
    pen.closePath()


def _circle(attributes: Attributes, pen: LinePen) -> None:
    """A `circle`."""
    r = _size(attributes, "r")
    _round(attributes, pen, r, r)


def _ellipse(attributes: Attributes, pen: LinePen) -> None:
    """An `ellipse`."""
    _round(attributes, pen, _size(attributes, "rx"), _size(attributes, "ry"))


def _line(attributes: Attributes, pen: LinePen) -> None:
    """A `line`."""
    x1, y1, x2, y2 = (length(attributes.get(name, "0")) for name in ("x1", "y1", "x2", "y2"))
    pen.moveTo((x1, y1))
    pen.lineTo((x2, y2))


def _polyline(attributes: Attributes, pen: LinePen) -> None:
    """A `polyline`: its `points`."""
    values = numbers(attributes.get("points", ""))
    if len(values) % 2:
        raise ValueError(f"points holds {len(values)} numbers, not pairs")
    for i in range(0, len(values), 2):
        draw = pen.lineTo if i else pen.moveTo
        draw((values[i], values[i + 1]))


def _polygon(attributes: Attributes, pen: LinePen) -> None:
    """A `polygon`: a `polyline` closed."""
    _polyline(attributes, pen)
    if attributes.get("points", "").strip():
        pen.closePath()


OUTLINES: dict[str, Callable[[Attributes, LinePen], None]] = {
    "path": _path,
    "rect": _rect,
    "circle": _circle,
    "ellipse": _ellipse,
    "line": _line,
    "polyline": _polyline,
    "polygon": _polygon,
}
"""The elements that have an outline, each with the function that draws it on a pen."""
