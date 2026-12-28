"""Lines and shapes in a panel's own measures: trains on a graph, a coast and its lakes, and a bar for how far is far.

Key types: `Lines`, many lines that may turn any way, each with its name along it (`Curve` is one quantity, and runs one
way); `Shapes`, such as a lake with its water-lines or a plain field of colour; `ScaleBar`, a length on the panel with what it is.

They work in full-size pixels and draw nothing. They fetch nothing either: a caller brings its own coast.

Invariants: what runs past the panel is cut off at its edge, and no line is drawn along the cut.
"""

import logging
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt

from pyntpot.charts.clipping import lines_within, shape_within
from pyntpot.charts.columns import read_column, read_names
from pyntpot.charts.drawn import Coloured, Drawn, Inked, PenName
from pyntpot.charts.manner import Manner
from pyntpot.charts.measures import Linear, figure_text
from pyntpot.charts.off_the_page import told_of_what_is_cut
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import all_there, as_long_as
from pyntpot.charts.water_lines import water_lines
from pyntpot.ink import Pen, Point
from pyntpot.letters import Setting, TickStyle, axis, measure_setting, scale_bar

log = logging.getLogger(__name__)

#: The fewest points of a line, and of a shape.
_LINE, _SHAPE = 2, 3
#: The gap between a path and its name, and the size of the name, in type sizes.
_NAME_GAP, _NAME = 0.45, 1.0
#: The least a name is shrunk to, to fit its line.
_LEAST = 0.6
#: How far apart the points of a name's own line are, in pixels, and how much of the path on each side of a place it is
#: the mean of, in the length of the name.
_STEP_PX, _SLOWED = 3.0, 0.35
#: The pen water is lined with: how wide it is, in pixels, how much ink it has at the shore, how much less for each line
#: further out, and the least.
_LINING_PX, _INK, _PALER, _PALEST = 1.35, 0.72, 0.045, 0.3
#: How much longer than its panel a scale bar may be, as a share of it: a rounding error's worth.
_SLACK = 1e-9
#: How deep a scale bar is, and the paper before its unit, in type sizes.
_DEEP, _AWAY = 0.28, 0.5


@dataclass(frozen=True, eq=False)
class Lines:
    """Many lines on a panel, running any way: trains on a graph, a coast, rivers, roads.

    Attributes:
        on: The panel.
        lines: The lines, `(n, 2)` values each, across and up: longitude first on a map.
        names: What is lettered along each, on its upper side and from left to right; or along a few, by the line's
            number, as `{4: "the first train"}`. A name longer than its line is set smaller, and a line that is all off
            the panel is not drawn or named, and the log has a warning.
        name_at: How far along its line the middle of each name is, 0 to 1.
        pen: What they are drawn with.
        colour: A `#rrggbb`, or empty for the manner's black.
        dash_px: The lengths of a dash and of the gap after it; empty for whole lines.
        gives_way: Whether they stop where a word or a solid shape stands.

    Raises:
        ValueError: When a line has under two points or a value missing; when there are names and not one for each line,
            a number has no line, or a name would be under three fifths of its size on its line.
    """

    on: Panel
    lines: Sequence[npt.ArrayLike]
    names: Sequence[str] | Mapping[int, str] = ()
    name_at: float = 0.55
    pen: PenName | Pen = "fine"
    colour: str = ""
    dash_px: tuple[float, ...] = ()
    gives_way: bool = True

    def __post_init__(self) -> None:
        """Refuse a line with a gap in it, and names that are not the lines' own."""
        _whole("Lines", "line", self.lines, _LINE)
        if isinstance(self.names, Mapping):
            stray = [n for n in self.names if not 0 <= n < len(self.lines)]
            if stray:
                raise ValueError(
                    f"Lines: a name is for line {stray[0]}, and the lines are 0 to {len(self.lines) - 1}"
                )
        elif names := read_names(self.names):
            as_long_as("Lines", lines=self.lines, names=names)

    def drawn(self, manner: Manner) -> Drawn:
        """The lines, as loosely as the hand draws them, and their names."""
        cut = [
            lines_within([self.on.at(*np.asarray(line, np.float64).T)], self.on.box)
            for line in self.lines
        ]
        inked = Inked(
            [piece for pieces in cut for piece in pieces],
            self.pen,
            "free",
            gives_way=self.gives_way,
            dash_px=self.dash_px,
            colour=self.colour,
        )
        named = self.names
        given = named if isinstance(named, Mapping) else dict(enumerate(read_names(named)))
        self._told_of(given, [n for n, pieces in enumerate(cut) if not pieces])
        words = [
            word
            for n, name in given.items()
            if cut[n] and name
            for word in _along(max(cut[n], key=_length), name, self.name_at, manner)
        ]
        return Drawn(lines=[inked], words=words)

    def _told_of(self, names: Mapping[int, str], gone: Sequence[int]) -> None:
        """Warn of the lines that are all off the panel: of each that has a name, and of the rest together."""
        for n in gone:
            if names.get(n, ""):
                msg = "Lines: line %d, %r, is off the panel, and neither is drawn"
                log.warning(msg, n, names[n])
        nameless = [n for n in gone if not names.get(n, "")]
        told_of_what_is_cut("Lines", "line", nameless, len(self.lines))


def _whole(part: str, what: str, lines: Sequence[npt.ArrayLike], least: int) -> None:
    """Refuse a line with too few points to be drawn, or with a gap that would leave a piece of it out."""
    for n, line in enumerate(lines):
        points = read_column(line, np.float64)
        if len(points) < least:
            told = f"{len(points)} point{'' if len(points) == 1 else 's'}"
            raise ValueError(f"{part}: {what} {n} has {told}, and needs {least} or more")
        all_there(part, f"{what} {n}", points)


def _length(line: np.ndarray) -> float:
    """How long a line is, in pixels."""
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def _along(line: np.ndarray, name: str, share: float, manner: Manner) -> tuple[Setting, ...]:
    """A name on the upper side of a line, on a slowed copy of it that has none of its small bends."""
    line = line if line[-1, 0] >= line[0, 0] else line[::-1]
    size = manner.type_size(_NAME)
    wide = measure_setting(Setting(name, size, anchor=(0.0, 0.0), face=manner.faces.words))[0]
    fits = _length(line) / wide
    if fits < _LEAST:
        raise ValueError(
            f"Lines: {name!r} is {wide:.0f} pixels long and its line {_length(line):.0f}; "
            "put it beside the line with a Note"
        )
    size *= min(fits, 1.0)
    run = np.append(0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
    at = np.linspace(0, run[-1], max(int(run[-1] / _STEP_PX), 2))
    points = np.stack([np.interp(at, run, line[:, k]) for k in (0, 1)], axis=1)
    reach = max(round(_SLOWED * 0.5 * len(name) * size / _STEP_PX), 1)
    near = np.arange(len(at))[:, None] + np.arange(-reach, reach + 1)[None]
    held = np.clip(near, 0, len(at) - 1)
    # Past an end the line goes on as it came, so that its slowed copy is not drawn in from there.
    turned = np.clip(2 * held - near, 0, len(at) - 1)
    slowed = (2 * points[held] - points[turned]).mean(axis=1)
    pattern = Setting("", size, anchor=(0.0, 0.0), face=manner.faces.words)
    beside = TickStyle(side=-1, tick_px=0, gap_px=_NAME_GAP * size, turned="along")
    return tuple(axis([(share * _length(slowed), name)], slowed, pattern, style=beside).words)


@dataclass(frozen=True, eq=False)
class Shapes:
    """Shapes on a panel: a field of colour, a year marked off, a lake, a county.

    Attributes:
        on: The panel.
        shapes: Each shape's outline, `(n, 2)` values, across and up: longitude first on a map. The log has a warning of
            those that are all off the panel.
        colour: A `#rrggbb`, a pigment's name, None for the manner's next pot, or empty for no colour.
        holes: Shapes left bare, an island in a lake.
        pen: What the outlines are drawn with; None draws none.
        strength: How strong the colour is beside the manner's own.
        gives_way: Whether the outlines stop where a word or a solid shape stands. The shore of water that is lined
            never does.
        lined: How many water-lines shade the shapes, inside them and round their holes, further apart and paler as
            they go out from the shore; eight reach 96 pixels. They stop at words and at solid shapes. For a sea, give
            an outline that goes past the panel on every side, with the land as `holes`.

    Raises:
        ValueError: When a shape or a hole has under three points or a value missing, or `strength` or `lined` is
            under 0.
    """

    on: Panel
    shapes: Sequence[npt.ArrayLike]
    colour: str | None = None
    holes: Sequence[npt.ArrayLike] = ()
    pen: PenName | Pen | None = "fine"
    strength: float = 1.0
    gives_way: bool = True
    lined: int = 0

    def __post_init__(self) -> None:
        """Refuse an outline that is not whole, and less than no colour or lines."""
        _whole("Shapes", "shape", self.shapes, _SHAPE)
        _whole("Shapes", "hole", self.holes, _SHAPE)
        if not (self.strength >= 0 and math.isfinite(self.strength)):
            raise ValueError(f"Shapes: strength is {self.strength}, and is 0 or more")
        if self.lined < 0:
            raise ValueError(f"Shapes: lined is {self.lined}, and is 0 or more")

    def drawn(self, manner: Manner) -> Drawn:
        """The shapes filled, their outlines, and the lines that shade them as water."""
        colour = manner.pots[0] if self.colour is None else self.colour
        shapes, holes = (
            [self.on.at(*np.asarray(ring, np.float64).T) for ring in rings]
            for rings in (self.shapes, self.holes)
        )
        within, bare = (
            [shape_within(ring, self.on.box) for ring in rings] for rings in (shapes, holes)
        )
        gone = [n for n, ring in enumerate(within) if len(ring) < _SHAPE]
        told_of_what_is_cut("Shapes", "shape", gone, len(shapes))
        kept, bare = ([ring for ring in rings if len(ring) >= _SHAPE] for rings in (within, bare))
        colours = [Coloured(kept, colour, holes=bare, strength=self.strength)]
        edges = lines_within(
            [np.concatenate([ring, ring[:1]]) for ring in shapes + holes], self.on.box
        )
        stops = self.gives_way and not self.lined
        lines = [] if self.pen is None else [Inked(edges, self.pen, "free", stops)]
        if self.lined and kept:
            lines += water_lining(water_lines(shapes, holes, self.on.box, self.lined))
        return Drawn(colours=colours if colour and kept else [], lines=lines)


def water_lining(lines: Sequence[Sequence[np.ndarray]]) -> list[Inked]:
    """Water-lines with their pen, the paler the further they are from the shore."""
    pen = replace(Pen.ruling(_LINING_PX), skip=0.16, dip_px=0.0, vary=0.2)
    return [
        Inked(some, replace(pen, ink=max(_INK - _PALER * n, _PALEST)), "free", gives_way=True)
        for n, some in enumerate(lines)
        if some
    ]


@dataclass(frozen=True)
class ScaleBar:
    """A length on a panel, drawn as a bar in black and white cells.

    Attributes:
        on: The panel.
        length: How long the bar is, in the panel's measure across, which is `Linear`: on any other a length is not as
            long in one place as in the next.
        unit: What that is, such as "kilometres", lettered after the last figure.
        at: The bar's left end, on the edge its figures stand over, in full-size pixels.
        cells: How many cells it is cut into.

    Raises:
        ValueError: When the length is not over 0 or is longer than the panel, there are no cells, or the panel's measure
            across is not `Linear`.
    """

    on: Panel
    length: float
    unit: str
    at: Point
    cells: int = 2

    def __post_init__(self) -> None:
        """Refuse a bar with no length, or one that is true nowhere."""
        if not (0 < self.length < math.inf and self.cells > 0):
            raise ValueError("ScaleBar: length is over 0, and there is a cell or more")
        across = self.on.across
        if not isinstance(across, Linear):
            raise ValueError(  # noqa: TRY004 - a Panel is right and its measure is not
                "ScaleBar: a length is the same all along a Linear measure across the panel, and this one is "
                f"{type(across).__name__}: leave the bar out, and let an Axis say what is where"
            )
        whole = abs(across.last - across.first)
        if self.length > whole * (1 + _SLACK):
            raise ValueError(
                f"ScaleBar: length is {figure_text(self.length)}, and the panel is {figure_text(whole)} across"
            )

    def drawn(self, manner: Manner) -> Drawn:
        """The bar, its figures and its unit."""
        first = float(self.on.across.value(0.0))
        left, right = self.on.at([first, first + self.length], 0.0)[:, 0]
        long, size = abs(float(right - left)), manner.type_size(0.85)
        shares = [n / self.cells for n in range(self.cells + 1)]
        labels = [(share * long, figure_text(share * self.length)) for share in shares]
        figures = Setting("", size, anchor=(0.0, 0.0), face=manner.faces.figures)
        deep = _DEEP * size
        bar = Drawn.of(scale_bar(labels, self.at, figures, height_px=deep))
        foot = (self.at[0] + long + _AWAY * size, self.at[1] + deep / 2 + 0.3 * size)
        unit = Setting(self.unit, size, anchor=foot, face=manner.faces.words)
        return Drawn(lines=bar.lines, words=(*bar.words, unit))
