"""What is ruled round and behind a chart: its grid, its axes and its border.

Key types: `Grid`, fine lines that stop where a bar or a word stands; `Axis`, a side's line with its ticks and figures;
`Frame`, an engraver's border round a panel.

They work in full-size pixels and draw nothing.

Invariants: a line of the grid and a tick are at their value; with none given they are at the measure's own round
ones.
"""

import dataclasses
import itertools
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np

from pyntpot.charts.drawn import Drawn, Inked, PenName
from pyntpot.charts.manner import Manner
from pyntpot.charts.measures import Measure
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import among, as_long_as, none_missing, on_the_side
from pyntpot.ink import Box, Pen, grid_lines
from pyntpot.letters import LabelledLines, Setting, TickStyle, axis, measure_setting

#: How long a tick is and the gap after it, in figures' sizes. The gap clears a `Frame` round the panel.
_TICK, _GAP = 0.5, 0.35
#: How much larger the figures of `large` are, and how much smaller the others then are.
_LARGE, _SMALL = 1.12, 0.84
#: The paper between two figures, in type sizes, and the least share of its size a figure is shrunk to.
_APART, _LEAST = 0.4, 0.7
#: How far an engraved border's heavy line is off its panel, in pixels, so that its fine line is the panel's edge.
_FRAME_PX = 8.0
#: The least a figure is off its panel, in pixels, which clears a border there.
_CLEARS_PX = 17.0
#: How much stronger a strong line of the grid is.
_STRONGER = 1.3


def _values(measure: Measure, given: Sequence[float | str] | None) -> list[float | str]:
    """The values to rule: the caller's, or the measure's own round ones."""
    return list(measure.ticks() if given is None else given)


@dataclass(frozen=True)
class Grid:
    """Fine lines across and up a panel, which stop at a bar and round a word.

    A value that comes twice is ruled once. A missing one, and one off the panel, is refused when the grid is drawn.

    Attributes:
        on: The panel.
        across: The values with an upright line; None is the measure's round ones and empty is none.
        up: The values with a level line, in the same way.
        strong: Those of the values whose lines are a little heavier, across and up.
        pen: What the others are ruled with. A plate with two grids on it has the wider spaced in a firmer pen.
    """

    on: Panel
    across: Sequence[float | str] | None = None
    up: Sequence[float | str] | None = None
    strong: tuple[Sequence[float | str], Sequence[float | str]] = ((), ())
    pen: PenName | Pen = "hair"

    def drawn(self, manner: Manner) -> Drawn:
        """The grid as two lots of lines, the stronger with a wider pen."""
        across, up = _values(self.on.across, self.across), _values(self.on.up, self.up)
        for column, values, measure, strong in (
            ("across", across, self.on.across, self.strong[0]),
            ("up", up, self.on.up, self.strong[1]),
        ):
            none_missing("Grid", column, values, measure)
            on_the_side("Grid", column, values, measure)
            among("Grid", "strong", strong, set(values))
        across, up = list(dict.fromkeys(across)), list(dict.fromkeys(up))
        heavier = [set(values) for values in self.strong]
        fine = self._lines(
            [v for v in across if v not in heavier[0]], [v for v in up if v not in heavier[1]]
        )
        strong = self._lines(
            [v for v in across if v in heavier[0]], [v for v in up if v in heavier[1]]
        )
        pen = getattr(manner.pens, self.pen) if isinstance(self.pen, str) else self.pen
        firmer = dataclasses.replace(
            pen, width_px=_STRONGER * pen.width_px, ink=min(1.2 * pen.ink, 1)
        )
        return Drawn(
            lines=(
                Inked(fine, self.pen, gives_way=True),
                Inked(strong, firmer, gives_way=True),
            )
        )

    def _lines(self, across: list[float | str], up: list[float | str]) -> list[np.ndarray]:
        """The lines at some values."""
        box = self.on.box
        x = box[0] + self.on.across.share(across) * (box[2] - box[0]) if across else ()
        y = box[3] - self.on.up.share(up) * (box[3] - box[1]) if up else ()
        return grid_lines(box, list(x), list(y))


@dataclass(frozen=True)
class Axis:
    """A side of a panel with its ticks, its figures and what they measure.

    A value that is missing, comes twice or is off the panel is refused when the axis is drawn.

    Attributes:
        on: The panel.
        side: Which side: `"foot"`, `"head"`, `"left"` or `"right"`.
        at: The values figured; None is the measure's round ones.
        large: Those of them figured larger than the rest.
        name: What is measured, or its unit: in the middle under a foot, and over the figures of an upright side.
        texts: What is lettered at each of `at`, in place of the measure's own.
        gap_px: The paper between the ticks and the figures; None clears a `Frame`.
        turned: `"level"`, or `"across"` to read up the page, with the figures at their full size; None shrinks those
            along a foot or a head that would touch, and turns them where that is not enough.
        ruled: Whether the side itself is drawn, as well as its ticks.
    """

    on: Panel
    side: Literal["foot", "head", "left", "right"]
    at: Sequence[float | str] | None = None
    large: Sequence[float | str] = ()
    name: str = ""
    texts: Sequence[str] | None = None
    gap_px: float | None = None
    turned: Literal["across", "level"] | None = None
    ruled: bool = True

    def drawn(self, manner: Manner) -> Drawn:
        """The side, its ticks and its figures."""
        measure = self.on.across if self.side in {"foot", "head"} else self.on.up
        at = _values(measure, self.at)
        none_missing("Axis", "at", at, measure)
        on_the_side("Axis", "at", at, measure)
        places = measure.share(at).tolist() if at else []
        twice = [n for n, place in enumerate(places) if place in places[:n]]
        if twice:
            raise ValueError(
                f"Axis: row {twice[0]} of at is {at[twice[0]]}, which is there already, and two figures at one place "
                "cannot be read"
            )
        among("Axis", "large", self.large, set(at))
        texts = [measure.text(v) for v in at] if self.texts is None else list(self.texts)
        as_long_as("Axis", at=at, texts=texts)
        path = self._path()
        length = float(np.hypot(*(path[1] - path[0])))
        rows = list(zip(measure.share(at) * length, texts, at, strict=True)) if at else []
        kinds = [(1.0, rows)]
        if self.large:
            chosen = set(self.large)
            kinds = [
                (_LARGE, [row for row in rows if row[2] in chosen]),
                (_SMALL, [row for row in rows if row[2] not in chosen]),
            ]
        ticks, words = [], []
        for times, kind in kinds:
            if kind:
                size = manner.type_size(times)
                labels = [(float(distance), text) for distance, text, _ in kind]
                part = self._figured(labels, path, size, manner)
                ticks += part.ticks
                words += part.words
        lines = [Inked(ticks, "fine")]
        if self.ruled:
            lines.append(Inked([path], "outline"))
        if self.name:
            words.append(self._named(path, words, manner))
        return Drawn(lines=lines, words=words)

    def _path(self) -> np.ndarray:
        """The side from its measure's first value to its last."""
        left, top, right, bottom = self.on.box
        ends = {
            "foot": [(left, bottom), (right, bottom)],
            "head": [(left, top), (right, top)],
            "left": [(left, bottom), (left, top)],
            "right": [(right, bottom), (right, top)],
        }
        return np.array(ends[self.side], np.float64)

    def _figured(
        self, labels: list[tuple[float, str]], path: np.ndarray, size: float, manner: Manner
    ) -> LabelledLines:
        """Some figures at one size: smaller, and then turned on end, where they would touch."""
        pattern = Setting("", size, anchor=(0.0, 0.0), face=manner.faces.figures)
        level = self.side in {"foot", "head"}
        turned: Literal["across", "level"] = self.turned or "level"
        if self.turned is None and level and len(labels) > 1:
            places = sorted(distance for distance, _ in labels)
            room = min(b - a for a, b in itertools.pairwise(places))
            widest = max(
                measure_setting(dataclasses.replace(pattern, text=t))[0] for _, t in labels
            )
            share = room / (widest + _APART * size)
            pattern = dataclasses.replace(pattern, size=size * float(np.clip(share, _LEAST, 1)))
            turned = "level" if share >= _LEAST else "across"
        side: Literal[1, -1] = 1 if self.side in {"foot", "right"} else -1
        gap = self._gap(size, manner)
        style = TickStyle(side=side, tick_px=manner.type_size(_TICK), gap_px=gap, turned=turned)
        return axis(labels, path, pattern, style=style)

    def _gap(self, size: float, manner: Manner) -> float:
        """The paper between the ticks and the figures."""
        if self.gap_px is not None:
            return self.gap_px
        return max(_GAP * size, _CLEARS_PX - manner.type_size(_TICK))

    def _named(self, path: np.ndarray, figures: list[Setting], manner: Manner) -> Setting:
        """What the side measures, clear of its figures."""
        size = manner.type_size(0.85)
        clear = manner.type_size(_TICK) + self._gap(manner.type_size(), manner)
        word = Setting(self.name, size, anchor=(0.0, 0.0), face=manner.faces.words)
        sizes = [f.size for f in figures] or [size]
        middle = float(path[:, 0].mean())
        # Over an upright side's figures and not over the side, where a border's corner is.
        column = clear + 0.5 * max((measure_setting(f)[0] for f in figures), default=0.0)
        match self.side:
            case "foot":
                place, align = (
                    (middle, path[0, 1] + clear + 0.8 * max(sizes) + 1.35 * size),
                    "middle",
                )
            case "head":
                place, align = (middle, path[0, 1] - clear - 1.2 * max(sizes)), "middle"
            case "left":
                place, align = (path[1, 0] - column, path[1, 1] - 1.1 * max(sizes)), "middle"
            case "right":
                place, align = (path[1, 0] + column, path[1, 1] - 1.1 * max(sizes)), "middle"
        return dataclasses.replace(word, anchor=place, align=align)


@dataclass(frozen=True)
class Frame:
    """An engraver's border, a heavy line with a fine one inside it.

    Attributes:
        round: What it goes round: a panel, or a box in full-size pixels, `(left, top, right, bottom)`.
        room_px: The paper between a panel and the border.
    """

    round: Panel | Box
    room_px: float = 0.0

    def drawn(self, manner: Manner) -> Drawn:
        """The border's box."""
        if not isinstance(self.round, Panel):
            return Drawn(borders=(self.round,))
        off = self.room_px + _FRAME_PX
        left, top, right, bottom = self.round.box
        return Drawn(borders=((left - off, top - off, right + off, bottom + off),))
