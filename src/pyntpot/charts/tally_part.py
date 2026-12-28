"""Tallies: a small bar for every one of a count, stacked off its place as Dr John Snow stacked the deaths of a street.

Key type: `Tallies`; `inked_bars` is what its bars are drawn with.

It works in full-size pixels and draws nothing.

Invariants: there are as many bars as the count, each as long and as thick as the next, so a pile's height is its
number; a part of one is a bar as much shorter, and never less than a dot. A hand's strays move no count and no pile's
far end.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column, read_names
from pyntpot.charts.drawn import Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import all_there, as_long_as, not_empty, numbers, on_the_side
from pyntpot.ink import Pen
from pyntpot.ink.keyed import keyed_rng
from pyntpot.letters import Align, Setting, measure_setting

#: A place this near the line it stands off has no side of its own, in pixels.
_ON_IT = 0.5
#: How far a hand's bars stray: each step up a column, a bar along itself and in its length, in pixels, and its lean.
_STEP_STRAYS_PX, _ASIDE_PX, _LONGER_PX, _LEANS_DEG = 0.5, 0.55, 0.9, 0.9
#: The clear ground round a pile, in pixels.
_CLEAR_PX = 4.0
#: The share of a bar that is a rounding error in a count and not one more.
_NOTHING = 1e-9
#: What a bar with square ends is blacked in with: the pen's width, and no more than so much of the bar's; how far apart
#: two pulls of it are; and how far a pull strays along the bar at either end, and across it, in pixels.
_PULL_PX, _PULL_SHARE, _PULLS_APART_PX, _ENDS_STRAY_PX, _ACROSS_PX = 3.9, 0.6, 2.2, 0.8, 0.25
#: A name's size, in figures' sizes, the paper before it and how far apart its rows are, in its own size.
_NAME, _AWAY, _ROWS_APART = 1.15, 0.5, 1.06
#: How steeply a pile must rise, as the share of a step that is across the page, for its name to be over it or under it
#: and not beside it.
_STEEP = 0.5
#: How many bars' lengths a pile is from its place before a line leads to it, and the paper at the place's end of that
#: line, in pixels.
_LED_FROM, _LED_OFF_PX = 2.5, 12.0


@dataclass(frozen=True, eq=False)
class Tallies:
    """Counts as piles of small bars, each pile off its own place.

    Attributes:
        on: The panel, a map's or any other.
        at: The places, `(n, 2)` values, across and up: longitude first on a map.
        counts: How many bars stand at each.
        away: Which way the piles rise: an angle in degrees, clockwise from the right with -90 up the page, one for
            all or one for each; or `(n, 2)` values, a street or a shore that they stand off, each on the
            side its place is on, or outside a closed one that its place is on.
        each: How much one bar stands for. What is left over is a shorter bar, as long as its share, however little that
            is. The pen leaves a dot at the least, so one shorter than it is thick is seen and not measured.
        long_px: How long a bar is, along the street.
        thick_px: How thick it is.
        gap_px: The paper between two bars.
        row: How many bars stand side by side before the next row begins further off. In rows of five a reader counts
            by fives; the last row is the short one, so a pile's length is still its number.
        off_px: The paper between a place and its first bar, for a mark there or to stand clear of a crowd: one for all
            or one for each. None is as much as between two bars.
        slide_px: How far a pile is moved along its first row, to its right as it rises, so that it misses a name or
            a bank: one for all, or one for each.
        colour: A `#rrggbb`, or empty for the manner's black.
        names: What each place is called, lettered past the far end of its pile; a line break begins a new row, and
            empty is no name. A name is not moved off what is there: turn the pile, or slide it.
        led: Whether a line leads from each place to a pile that stands more than two bars and a half off it.
        square_ends: Whether each bar is blacked in by a few pulls of a narrow pen, which leaves its ends square and a
            little uneven. Otherwise it is one stroke of a pen as wide as itself, and round at both ends, which shows
            where a bar is over about 5 pixels thick.

    Raises:
        ValueError: When there are no places or not one count for each, a count is under 0 or missing, a place is off the
            panel, a place or a way has a value missing, or what is one for each is not as many as the places.
    """

    on: Panel
    at: npt.ArrayLike
    counts: npt.ArrayLike
    away: float | npt.ArrayLike = -90.0
    each: float = 1.0
    long_px: float = 22.0
    thick_px: float = 5.0
    gap_px: float = 2.5
    row: int = 1
    off_px: float | npt.ArrayLike | None = None
    slide_px: float | npt.ArrayLike = 0.0
    colour: str = ""
    names: Sequence[str] = ()
    led: bool = False
    square_ends: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that no piles stand for."""
        at, counts = read_column(self.at, np.float64), numbers(self.counts)
        as_long_as("Tallies", at=at, counts=counts)
        not_empty("Tallies", "at", at)
        if at.ndim != 2 or at.shape[1] != 2:  # noqa: PLR2004 - across and up
            raise ValueError("Tallies: at is a value across and one up for each count")
        all_there("Tallies", "at", at)
        on_the_side("Tallies", "at, across,", at[:, 0], self.on.across)
        on_the_side("Tallies", "at, up,", at[:, 1], self.on.up)
        if names := read_names(self.names):
            as_long_as("Tallies", at=at, names=names)
        each_one = {"away": self.away, "off_px": self.off_px, "slide_px": self.slide_px}
        for name, given in each_one.items():
            each = read_column(0.0 if given is None else given, np.float64)
            all_there("Tallies", name, each)
            if each.ndim == 1 and len(each) > 1:
                as_long_as("Tallies", at=at, **{name: each})
        wrong = np.flatnonzero(~((counts >= 0) & np.isfinite(counts)))
        if len(wrong):
            raise ValueError(f"Tallies: count {wrong[0]} is {counts[wrong[0]]}, and is 0 or more")
        if not (self.each > 0 and self.long_px > 0 and self.thick_px > 0 and self.row > 0):
            raise ValueError("Tallies: each, long_px, thick_px and row are over 0")

    def piles(self) -> list[list[np.ndarray]]:
        """Each place's bars, the first nearest to it, every one a line down its middle in full-size pixels.

        They are where a ruler would put them; `drawn` lays them by hand, within two pixels of there.
        """
        places, ways = self._stands()
        offs = np.broadcast_to(
            np.asarray(self.gap_px if self.off_px is None else self.off_px, np.float64), len(places)
        )
        slides = np.broadcast_to(np.asarray(self.slide_px, np.float64), len(places))
        places = places + slides[:, None] * np.stack([-ways[:, 1], ways[:, 0]], axis=1)
        return [
            self._pile(place, way, count / self.each, off)
            for place, way, off, count in zip(
                places, ways, offs.tolist(), numbers(self.counts), strict=True
            )
        ]

    def drawn(self, manner: Manner) -> Drawn:
        """The bars, the ground cleared round each pile, and the names and the lines to the piles if they are wanted."""
        piles = self.piles()
        lines = [inked_bars(self, [self._by_hand(pile, n) for n, pile in enumerate(piles)])]
        leaders = self._leaders(piles) if self.led else []
        if leaders:
            lines.append(Inked(leaders, "fine", "exact"))
        clear = [self._round(pile) for pile in piles if pile]
        words = self._words(piles, manner)
        return Drawn(lines=lines, clear=clear, words=words)

    def _stands(self) -> tuple[np.ndarray, np.ndarray]:
        """Each place in full-size pixels, and the way its pile rises as a step of one pixel."""
        places = self.on.at(*np.asarray(self.at, np.float64).T)
        return places, self._ways(places)

    def _leaders(self, piles: Sequence[Sequence[np.ndarray]]) -> list[np.ndarray]:
        """A line to each pile that stands well off, from beside its place to the middle of its near side."""
        out = []
        for pile, place, way in zip(piles, *self._stands(), strict=True):
            if not pile:
                continue
            near = self._side(pile, -way)
            far = math.dist(near, place)
            if far > _LED_FROM * self.long_px:
                out.append(np.array([place + _LED_OFF_PX / far * (near - place), near]))
        return out

    def _side(self, pile: Sequence[np.ndarray], way: np.ndarray) -> np.ndarray:
        """The middle of a pile's side that faces a way, on the edge of its ground."""
        points = np.concatenate(pile)
        along = np.array([-way[1], way[0]])
        level, out = points @ along, (points @ way).max() + self.thick_px / 2 + _CLEAR_PX
        return along * (level.min() + level.max()) / 2 + way * out

    def _words(self, piles: Sequence[Sequence[np.ndarray]], manner: Manner) -> list[Setting]:
        """Each name past the far side of its pile: beside one that goes across the page, over or under one that rises."""
        names, size = read_names(self.names), manner.type_size(_NAME)
        words = []
        for name, pile, place, way in zip(
            names or [""] * len(piles), piles, *self._stands(), strict=True
        ):
            if not name:
                continue
            x, y = (
                self._side(pile, way) if pile else place + way * _LED_OFF_PX
            ) + way * _AWAY * size
            rows = tuple(name.split("\n"))
            word = Setting(
                rows[0] if len(rows) == 1 else "",
                size,
                anchor=(0.0, 0.0),
                face=manner.faces.words,
                lines=rows if len(rows) > 1 else (),
            )
            capital = measure_setting(replace(word, text="H", lines=()))[1]
            deep = (len(rows) - 1) * _ROWS_APART * size
            align: Align = "middle"
            foot = y - deep if way[1] < 0 else y + capital
            if abs(way[0]) > _STEEP:
                align = "start" if way[0] > 0 else "end"
                foot = y + (capital - deep) / 2
            words.append(replace(word, anchor=(float(x), float(foot)), align=align))
        return words

    def _by_hand(self, pile: list[np.ndarray], place: int) -> list[np.ndarray]:
        """A pile's bars as they were laid: each column by itself, so that no two line up into a grille."""
        out: list[np.ndarray] = []
        for column in range(min(self.row, len(pile))):
            rng = keyed_rng(place, "tallies", column)
            bars = np.array(pile[column :: self.row])
            steps = rng.normal(0, _STEP_STRAYS_PX, len(bars)).cumsum()
            # The far end is where the count puts it, however the bars before it were spaced.
            steps -= np.linspace(0, 1, len(bars)) * steps[-1] if len(bars) > 1 else steps
            half = (bars[:, 1] - bars[:, 0]) / 2
            long = np.hypot(*half.T)[:, None]
            way = half / np.maximum(long, 1e-9)
            off = np.stack([-way[:, 1], way[:, 0]], axis=1)
            aside, lean, longer = (
                rng.normal(0, stray, (len(bars), 1)).clip(-2 * stray, 2 * stray)
                for stray in (_ASIDE_PX, math.radians(_LEANS_DEG), _LONGER_PX)
            )
            middle = bars.mean(axis=1) + np.clip(steps, -1, 1)[:, None] * off + aside * way
            half = half + longer / 2 * way + lean * long * off
            out += list(np.stack([middle - half, middle + half], axis=1))
        return out

    def _round(self, pile: list[np.ndarray]) -> np.ndarray:
        """The outline of a pile's ground, a little larger than its bars."""
        points = np.concatenate(pile)
        along = pile[0][1] - pile[0][0]
        along = along / np.hypot(*along)
        off = np.array([-along[1], along[0]])
        x, y = points @ along, points @ off
        deep = _CLEAR_PX + self.thick_px / 2
        left, right = x.min() - _CLEAR_PX, x.max() + _CLEAR_PX
        near, far = y.min() - deep, y.max() + deep
        return np.array(
            [
                along * a + off * b
                for a, b in ((left, near), (right, near), (right, far), (left, far))
            ]
        )

    def _pile(
        self, place: np.ndarray, way: np.ndarray, count: float, off: float
    ) -> list[np.ndarray]:
        """One place's bars, the first so far off it, a row at a time, the last row the short one."""
        along = np.array([-way[1], way[0]])
        step = self.thick_px + self.gap_px
        whole = math.ceil(count - _NOTHING)
        columns = min(self.row, whole)
        bars = []
        for n in range(whole):
            row, column = divmod(n, self.row)
            aside = (column - (columns - 1) / 2) * (self.long_px + 1.5 * self.gap_px)
            middle = place + way * (off + self.thick_px / 2 + row * step) + along * aside
            half = along * self.long_px / 2
            share = min(count - n, 1.0)
            bars.append(np.stack([middle - half, middle - half + 2 * half * share]))
        return bars

    def _ways(self, places: np.ndarray) -> np.ndarray:
        """The way each pile rises, as a step of one pixel."""
        away = np.asarray(self.away, np.float64)
        if away.ndim > 1:
            line = self.on.at(*away.T)
            return np.array([_off(line, place) for place in places])
        angle = np.radians(np.broadcast_to(away, len(places)))
        return np.stack([np.cos(angle), np.sin(angle)], axis=1)


def _off(line: np.ndarray, place: np.ndarray) -> np.ndarray:
    """The way from the nearest part of a line to a place; square to it, and out of it, for a place that is on it."""
    starts, ways = line[:-1], np.diff(line, axis=0)
    long = np.maximum((ways**2).sum(axis=1), 1e-12)
    share = np.clip(((place - starts) * ways).sum(axis=1) / long, 0, 1)
    off = place - (starts + share[:, None] * ways)
    near = np.hypot(*off.T)
    n = int(near.argmin())
    if near[n] > _ON_IT:
        return off[n] / near[n]
    aside = np.array([ways[n, 1], -ways[n, 0]]) / math.sqrt(long[n])
    x, y = line.T
    # Which way round a closed line runs says which side of it is out.
    turned = float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))
    return aside if turned >= 0 else -aside


def inked_bars(tallies: Tallies, piles: Sequence[Sequence[np.ndarray]]) -> Inked:
    """The bars of some piles as strokes: one each of a pen as wide as a bar is thick, or a few of a narrow one."""
    thick = tallies.thick_px
    if not tallies.square_ends:
        pen = replace(Pen.ruling(thick), blob=0.0, lift_to=0.95, vary=0.05, dip_px=0.0)
        return Inked([bar for pile in piles for bar in pile], pen, colour=tallies.colour)
    pen = Pen(
        width_px=min(_PULL_PX, _PULL_SHARE * thick), vary=0.10, ragged_px=0.35, skip=0.05, ink=0.97
    )
    pulls = []
    for n, pile in enumerate(piles):
        rng = keyed_rng(n, "tallies", "pulls")
        pulls += [pull for bar in pile for pull in _pulls(bar, thick, pen.width_px, rng)]
    return Inked(pulls, pen, "exact", colour=tallies.colour)


def _pulls(
    bar: np.ndarray, thick_px: float, pen_px: float, rng: np.random.Generator
) -> list[np.ndarray]:
    """One bar as pulls side by side, no two of a length, and as often one way as the other."""
    long = float(np.hypot(*(bar[1] - bar[0])))
    way = (bar[1] - bar[0]) / max(long, 1e-9)
    aside = np.array([-way[1], way[0]])
    # The nib is round, and goes half its width past either end of its way.
    bar = bar + np.outer((1, -1), way) * min(pen_px, 0.8 * long) / 2
    room = thick_px - pen_px
    count = math.ceil(room / _PULLS_APART_PX) + 1
    out = []
    for across in np.linspace(-room / 2, room / 2, count):
        ends = bar + aside * (across + rng.normal(0, _ACROSS_PX, (2, 1)))
        pull = ends + way * rng.normal(0, _ENDS_STRAY_PX, (2, 1))
        out.append(pull[:: rng.choice([1, -1])])
    return out
