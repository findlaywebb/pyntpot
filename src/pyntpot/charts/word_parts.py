"""Words on a chart: a note at a value, and a title.

Key types: `Note`, words at a value or led to it by a line; `Title`, rows of an engraver's title at a place on the page;
`Paragraph`, sentences wrapped at one.

They work in full-size pixels and draw nothing.

Invariants: a note's line ends at the value it is about.
"""

import dataclasses
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np

from pyntpot.charts.drawn import Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Dial, Panel
from pyntpot.ink import Point, arrow
from pyntpot.letters import Align, Setting, leader, measure_setting, paragraph

#: A note is set beside its point, and not over or under it, when it is this many times further along than up.
_BESIDE = 1.2
#: The paper between the end of a note's line and the point it is about, in pixels.
_SHORT_PX = 12.0
#: How far apart the rows of a note are, in type sizes, as `lettering_density` sets them.
_ROWS_APART = 1.06
#: How near a line of the grid may run to a note's line, in pixels.
_BESIDE_PX = 9.0
#: The size of the rows of a title in a face of capitals and in the one between, in figures' sizes.
_CAPITALS, _BETWEEN = 2.45, 2.0
#: How far one row is under the last, in the size of the row.
_LEADING = 1.22
#: How much larger than its rows a title's clearing is, and how square: 2 is an oval and more is squarer.
_OVAL, _SQUARE = 1.06, 2.5
#: The space between a title's capitals, in type sizes.
_TRACKING = 0.09


@dataclass(frozen=True)
class Note:
    """Words about a value: at it, or off to one side with a line to it.

    Attributes:
        on: The panel or the dial.
        text: The words; a line break begins a new row.
        to: The value the note is about, across and up, or a dial's turn and amount. It may be off the panel, in
            the margin, and is refused when it is missing.
        off: How far from there the words stand, right and down, in full-size pixels. With none they are set at the
            value and there is no line.
        size: The type size, in figures' sizes.
        head: Whether the line has an arrow's head.
        bend_px: How far the line bows.
    """

    on: Panel | Dial
    text: str
    to: tuple[float | str, float | str]
    off: tuple[float, float] = (0.0, 0.0)
    size: float = 1.0
    head: bool = False
    bend_px: float = 0.0

    def drawn(self, manner: Manner) -> Drawn:
        """The words, and the line from them to the value."""
        across, up = self.to
        x, y = self.on.at(across, up)[0] if isinstance(self.on, Panel) else self._on_dial()
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(
                f"Note: {self.text!r} is about ({across}, {up}), part of which is missing: give the value, or leave the "
                "note out"
            )
        rows = tuple(self.text.split("\n"))
        align: Align = "middle"
        if abs(self.off[0]) > _BESIDE * abs(self.off[1]):
            align = "start" if self.off[0] > 0 else "end"
        word = Setting(
            self.text if len(rows) == 1 else "",
            manner.type_size(self.size),
            anchor=(float(x) + self.off[0], float(y) + self.off[1]),
            align=align,
            face=manner.faces.words,
            lines=rows if len(rows) > 1 else (),
        )
        if not any(self.off):
            return Drawn(words=(word,))
        start = word.anchor or (0.0, 0.0)
        far = math.dist(start, (x, y))
        short = min(_SHORT_PX / far, 0.5)
        end = (x + short * (start[0] - x), y + short * (start[1] - y))
        led = leader(self._nearest_row(word, end[1]), end, bend_px=self.bend_px)
        lines = arrow(led.rules[0], 0.4 * word.size) if self.head else led.rules
        inked = Inked(lines, "fine", hand="exact")
        return Drawn(lines=(inked,), words=(word,), clear=[_beside(led.rules[0])])

    def _nearest_row(self, word: Setting, level: float) -> Setting:
        """The row a line to a level leaves from: the last where that is under the words, so that it crosses none."""
        if not word.lines or word.anchor is None:
            return word
        x, y = word.anchor
        last = y + (len(word.lines) - 1) * _ROWS_APART * word.size
        text, foot = (word.lines[-1], last) if level > last else (word.lines[0], y)
        return dataclasses.replace(word, text=text, lines=(), anchor=(x, foot))

    def _on_dial(self) -> np.ndarray:
        """The point of a dial the note is about."""
        turn, amount = np.asarray(self.to, np.float64)
        assert isinstance(self.on, Dial)
        return self.on.at(turn, amount)[0]


def _beside(line: np.ndarray) -> np.ndarray:
    """The clear paper along a note's line, so that no line of the grid runs close beside it."""
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-9)
    off = _BESIDE_PX * np.stack([-way[:, 1], way[:, 0]], axis=1)
    return np.concatenate([line + off, (line - off)[::-1]])


@dataclass(frozen=True)
class Title:
    """An engraver's title: a row in spaced capitals, the next in a running hand, and so by turns.

    `Chart.title` is one of these set over the chart; this is for one that stands elsewhere, as Playfair's do in
    the emptiest part of the grid, which stops round it.

    Attributes:
        text: The rows, one a line.
        at: The middle of the first row's foot, in full-size pixels.
        size: How large, 1 for the usual: a first row about two and a half times a figure's height.
        rows: How large each row is beside the usual, the first first; a row with no number of its own is 1.
        clearing: What a grid stops at: one `"oval"` round all the rows, or each of the `"rows"` alone.
    """

    text: str
    at: Point
    size: float = 1.0
    rows: Sequence[float] = ()
    clearing: Literal["oval", "rows"] = "oval"

    def drawn(self, manner: Manner) -> Drawn:
        """The rows, and the clear paper round them."""
        rows = title_rows(self.text, self.at, manner, self.size, self.rows)
        return Drawn(words=rows, clear=[_oval(rows)] if self.clearing == "oval" else [])


@dataclass(frozen=True)
class Paragraph:
    """Sentences at a place on the page, wrapped, as a map's stand in its empty corners.

    Attributes:
        text: The words; a line break begins a paragraph, and an empty line leaves a gap.
        at: The first row's foot, in full-size pixels: its left end, its middle or its right end, by `align`.
        wide_px: How wide a row may be.
        size: The type size, in figures' sizes.
        align: `"start"`, `"middle"` or `"end"`.
        hang: How far every row after a paragraph's first is moved in, in type sizes, where they are flush left.
    """

    text: str
    at: Point
    wide_px: float
    size: float = 1.0
    align: Align = "start"
    hang: float = 0.0

    def drawn(self, manner: Manner) -> Drawn:
        """The rows, in the manner's face for words."""
        size = manner.type_size(self.size)
        pattern = Setting(
            self.text, size, anchor=self.at, align=self.align, face=manner.faces.words
        )
        return Drawn(words=paragraph(pattern, self.wide_px, hang=self.hang))


def _oval(rows: tuple[Setting, ...]) -> np.ndarray:
    """A soft oval round a title's rows, ragged, since each line of the grid was stopped by eye."""
    wide, tall, deep = rows_extent(rows)
    x, y = rows[0].anchor or (0.0, 0.0)
    size = rows[0].size
    middle = (x, y + (deep - tall) / 2)
    half = (_OVAL * wide / 2 + 0.6 * size, _OVAL * (tall + deep) / 2 + 0.45 * size)
    turn = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    ragged = 1 + 0.02 * np.sin(17 * turn + x) + 0.02 * np.sin(29 * turn + y)
    cos, sin = np.cos(turn), np.sin(turn)
    round_it = [
        reach * np.sign(way) * np.abs(way) ** (2 / _SQUARE) * ragged
        for reach, way in zip(half, (cos, sin), strict=True)
    ]
    return np.stack(round_it, axis=1) + middle


def title_rows(
    text: str, at: Point, manner: Manner, size: float = 1.0, each: Sequence[float] = ()
) -> tuple[Setting, ...]:
    """The rows of a title, the first with its foot at a place."""
    x, y = at
    rows = []
    for n, row in enumerate(text.split("\n")):
        capitals = n % 2 == 0 or manner.ruled_capitals
        own = size * (each[n] if n < len(each) else 1.0)
        high = manner.type_size(own * (_BETWEEN if n % 2 else _CAPITALS))
        if rows:
            y += _LEADING * high
        rows.append(
            Setting(
                row,
                high,
                anchor=(x, y),
                align="middle",
                face=manner.faces.title if capitals else manner.faces.between,
                small_caps=capitals,
                tracking=_TRACKING if capitals else 0.0,
            )
        )
    return tuple(rows)


def rows_extent(rows: tuple[Setting, ...]) -> tuple[float, float, float]:
    """How wide some rows are, and how far their ink goes over the first one's foot and under it."""
    wide = max(measure_setting(row)[0] for row in rows)
    first, last = rows[0], rows[-1]
    tall = measure_setting(dataclasses.replace(first, text="H"))[1]
    feet = [row.anchor[1] for row in rows if row.anchor is not None]
    return wide, tall, feet[-1] - feet[0] + 0.25 * last.size
