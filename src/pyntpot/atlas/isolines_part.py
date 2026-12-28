"""Lines of equal value over a map: Humboldt's lines of equal warmth, or the contours of the land.

Key type: `Isolines`.

It works in full-size pixels and draws nothing.

Invariants: all along a line the surface, smoothed to what the page can show, is at the line's level; no two cross; a line stops at the edge of the map and where the
surface has no number, and none is drawn along either.
"""

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property

import numpy as np

from pyntpot.atlas.laid_surface import LaidSurface, cell_px, laid
from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.surface import Surface
from pyntpot.charts import Drawn, Inked, Manner, PenName
from pyntpot.charts.clipping import lines_within
from pyntpot.charts.measures import figure_text
from pyntpot.ink import Pen
from pyntpot.ink.level_tracing import level_lines
from pyntpot.letters import Setting, measure_setting

logger = logging.getLogger(__name__)

#: How large the squares are that a line is followed over, in pixels, and the least that the surface is smoothed.
_STEP_PX, _SMOOTH_PX = 2.0, 3.0
#: How many times a crossing of the map's edge is halved to find it: to a hundredth of a square.
_HALVED = 8
#: How far a letter's feet are from the middle of its height, in type sizes.
_FEET = 0.33
#: How long a line has to be for a figure, how much of it there is a figure for, and how far two figures are apart, in type sizes.
_LONG, _EACH, _APART = 16.0, 75.0, 7.0
#: The line left on either side of a figure at the least, in type sizes.
_LEFT = 2.0
#: How far apart the places are that a figure is tried at, and the points of the path it is written along, in type sizes.
_TRIED, _PATH = 0.8, 0.5
#: How far a figure is from the edge of the map, in type sizes.
_OFF_EDGE = 1.1
#: The bare paper before a figure and after it, and over its feet and under them, in type sizes: a minus is as high as the line, and
#: has to be told from it.
_BARE, _OVER, _UNDER = 0.45, 0.85, 0.25
_MINUS = "\N{MINUS SIGN}"
#: How much a figure would rather be level than upright, and have its line to itself than others within its height, beside its line's
#: being straight.
_LEVEL, _ALONE = 0.25, 0.3


@dataclass(frozen=True, eq=False)
class Isolines:
    """Lines along which a surface has one value, each with its figure written in it.

    Attributes:
        on: The map.
        surface: The numbers.
        levels: The values that a line is drawn at, rising.
        pen: What they are drawn with.
        heavy: Those of the levels that are drawn with the manner's outline pen, such as every fifth, or freezing.
        colours: One for all, or one for each level; None is the manner's black.
        figures: Whether each level's number is written in its line, or what to write for a level.
        figures_at: The longitudes at which a level's figures stand, by level, such as `{5: (-20, 80)}`: on every line of it that passes there,
            or as near by as there is room. A level that is not named has its figures where its lines are straightest. A figure knows nothing of other parts'
            words, and this is how to keep it off them.
        smooth_px: How far the surface is smoothed before a line is drawn on it. None is one of its own cells, which takes their
            corners off, and 3 pixels at the least.
        least_px: The shortest line that is drawn: one round a single peak is a speck.

    Raises:
        ValueError: When the levels do not rise, one of `heavy` or of `figures_at` is not among them, no line of a level passes a longitude
            that its figure was to be at, there is not one colour for each, or no part of the surface is on the map.
    """

    on: MapPanel
    surface: Surface
    levels: Sequence[float]
    pen: PenName | Pen = "fine"
    heavy: Sequence[float] = ()
    colours: str | Sequence[str] | None = None
    figures: bool | Callable[[float], str] = True
    figures_at: Mapping[int, Sequence[float]] | Mapping[float, Sequence[float]] = field(
        default_factory=dict[float, Sequence[float]]
    )
    smooth_px: float | None = None
    least_px: float = 30.0

    def __post_init__(self) -> None:
        """Refuse levels that no lines stand for, and say which this map has none of."""
        levels = [float(level) for level in self.levels]
        if not levels or not (np.diff(levels) > 0).all() or not np.isfinite(levels).all():
            raise ValueError(f"Isolines: levels rise, each over the one before it, got {levels}")
        for name, some in (("heavy", self.heavy), ("figures_at", self.figures_at)):
            other = [float(level) for level in some if float(level) not in levels]
            if other:
                raise ValueError(
                    f"Isolines: {name} has {other[0]:g}, which is not one of the levels"
                )
        if not (self.colours is None or isinstance(self.colours, str)) and len(self.colours) != len(
            levels
        ):
            raise ValueError(
                f"Isolines: there are {len(levels)} levels and colours for {len(self.colours)}"
            )
        for level, lngs in self.figures_at.items():
            lines = self.lines[levels.index(float(level))]
            for lng in lngs:
                if not any(self._passing(line, lng) for line in lines):
                    raise ValueError(
                        f"Isolines: figures_at has {level:g} at longitude {lng:g}, where no line of it on this map passes"
                    )
        if self.left_out:
            logger.warning(
                "Isolines: no line on this map is at %s: it has %s to %s",
                ", ".join(f"{level:g}" for level in self.left_out),
                *(f"{end:.4g}" for end in self._range),
            )

    @cached_property
    def _laid(self) -> LaidSurface:
        """The surface on the page."""
        smooth = self.smooth_px
        if smooth is None:
            smooth = max(cell_px(self.on, self.surface), _SMOOTH_PX)
        return laid(self.on, self.surface, _STEP_PX, smooth)

    @property
    def _range(self) -> tuple[float, float]:
        """The least and the most that the surface comes to on this map."""
        shown = self._laid.values[self._laid.there]
        return float(np.nanmin(shown)), float(np.nanmax(shown))

    @cached_property
    def lines(self) -> list[list[np.ndarray]]:
        """The lines at each level, in full-size pixels, each with the higher ground on its right."""
        return [
            [line for line in self._at(float(level)) if _length(line)[-1] >= self.least_px]
            for level in self.levels
        ]

    @property
    def left_out(self) -> tuple[float, ...]:
        """The levels that have no line on this map."""
        return tuple(
            float(level) for level, lines in zip(self.levels, self.lines, strict=True) if not lines
        )

    def _passing(self, line: np.ndarray, lng: float) -> list[float]:
        """How far along a line it first passes a longitude, in pixels; nothing where it does not."""
        off = (self.on.read(line)[0] - lng + 180) % 360 - 180
        # Half round the Earth from it the sign turns as well.
        turns = (off[1:] * off[:-1] <= 0) & (np.abs(off[1:] - off[:-1]) < 180)  # noqa: PLR2004 - half round
        at = np.flatnonzero(turns)[:1]
        return [float(_length(line)[n]) for n in at]

    def _at(self, level: float) -> list[np.ndarray]:
        """The lines at a level, cut where the map ends."""
        traced = [self._laid.on_page(line) for line in level_lines(self._laid.values, level)]
        if not self._laid.there.all():
            traced = [piece for line in traced for piece in _on_the_map(line, self.on)]
        return lines_within(traced, self.on.box)

    def drawn(self, manner: Manner) -> Drawn:
        """The lines, broken where their figures are."""
        heavy = {float(level) for level in self.heavy}
        inked = []
        for n, (level, lines) in enumerate(zip(self.levels, self.lines, strict=True)):
            own = self.colours
            colour = (own or "") if own is None or isinstance(own, str) else own[n]
            pen = "outline" if float(level) in heavy else self.pen
            if lines:
                inked.append(Inked(lines, pen, "free", gives_way=True, colour=colour))
        words, clear = self._figures(manner) if self.figures else ([], [])
        return Drawn(lines=inked, words=words, clear=clear)

    def _figures(self, manner: Manner) -> tuple[list[Setting], list[np.ndarray]]:
        """Each level's figure, in the longest of its lines first and off the figures that are there, and the bare paper round it."""
        size, face = manner.type_size(), manner.faces.words
        placed: list[Setting] = []
        clear: list[np.ndarray] = []
        taken = np.zeros((0, 2))
        for level, line, places in self._ways(size):
            told = self.figures if callable(self.figures) else figure_text
            text = told(level).replace("-", _MINUS)
            if not text:
                continue
            wide, _ = measure_setting(Setting(text, size, anchor=(0.0, 0.0), face=face))
            for near in places:
                path = self._place(line, (wide, size), taken, near)
                if path is None:
                    if near is not None:
                        logger.warning(
                            "Isolines: a line at %g has no room for a figure where figures_at has one",
                            level,
                        )
                    continue
                taken = np.concatenate([taken, path.mean(axis=0)[None]])
                clear.append(_strip(path, size))
                placed.append(Setting(text, size, path=path, align="middle", face=face))
        return placed, clear

    def _ways(self, size: float) -> list[tuple[float, np.ndarray, Sequence[float | None]]]:
        """Each line that has figures, those with places of their own first and then the longest, and how far along it each is, or None for the best."""
        told = {float(level): lngs for level, lngs in self.figures_at.items()}
        own: list[tuple[float, np.ndarray, Sequence[float | None]]] = []
        others: list[tuple[float, np.ndarray, Sequence[float | None]]] = []
        for level, lines in zip(self.levels, self.lines, strict=True):
            for line in lines:
                if float(level) in told:
                    places = [at for lng in told[level] for at in self._passing(line, lng)]
                    own.append((float(level), line, places))
                else:
                    many = max(int(_length(line)[-1] / (_EACH * size)), 1)
                    others.append((float(level), line, [None] * many))
        return own + sorted(others, key=lambda way: -_length(way[1])[-1])

    def _place(
        self,
        line: np.ndarray,
        extent: tuple[float, float],
        taken: np.ndarray,
        near: float | None,
    ) -> np.ndarray | None:
        """The path of a figure, its width and its size given, on a line: off the others, where it is straightest and most level or nearest to a place."""
        wide, size = extent
        run = _length(line)
        room = wide + 2 * _LEFT * size
        if run[-1] < max(room, _LONG * size):
            return None
        middles = np.arange(room / 2, run[-1] - room / 2 + 1e-6, _TRIED * size)
        if near is not None:
            middles = np.append(np.clip(near, room / 2, run[-1] - room / 2), middles)
        offs = np.linspace(-wide / 2, wide / 2, max(round(wide / (_PATH * size)), 2) + 1)
        at = middles[:, None] + offs
        points = np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], axis=-1)
        across = points[:, -1] - points[:, 0]
        straight = np.hypot(*across.T) / wide
        slope = np.abs(across[:, 1]) / np.maximum(np.hypot(*across.T), 1e-9)
        if near is None:
            crowded = self._crowded(points[:, len(offs) // 2], size)
            worth = straight - _LEVEL * slope - _ALONE * crowded
        else:
            worth = -np.abs(middles - near)
        worth = np.where(self._off_the_edge(points, size), worth, -np.inf)
        if len(taken):
            away = points[:, len(offs) // 2, None] - taken
            close = np.hypot(*away.transpose(2, 0, 1)).min(axis=1) < _APART * size
            worth = np.where(close, -np.inf, worth)
        best = int(worth.argmax())
        if not np.isfinite(worth[best]):
            return None
        path = points[best] if across[best, 0] >= 0 else points[best, ::-1]
        # A figure stands on its path, and the line is to run through the middle of it.
        return path - _FEET * size * _upward(path)

    @cached_property
    def _slope(self) -> np.ndarray:
        """How fast the surface changes at each square, for each pixel."""
        down, across = np.gradient(self._laid.values)
        return np.nan_to_num(np.hypot(down, across)) / self._laid.step_px

    def _crowded(self, points: np.ndarray, size: float) -> np.ndarray:
        """How many lines more than one there are within a figure's height of some points, about, and 1 at the most."""
        if len(self.levels) == 1:
            return np.zeros(len(points))
        column, row = ((points - self._laid.corner) / self._laid.step_px).astype(int).T
        between = float(np.diff([float(level) for level in self.levels]).min())
        return np.minimum(self._slope[row, column] * size / between, 1)

    def _off_the_edge(self, paths: np.ndarray, size: float) -> np.ndarray:
        """Which of some paths, `(n, m, 2)`, have the map all round them."""
        off = size * _OFF_EDGE * np.array([(0, -1), (0, 1), (-1, 0), (1, 0)])
        round_it = (paths[:, [0, -1], None] + off).reshape(-1, 2)
        left, top, right, foot = self.on.box
        there = np.isfinite(self.on.read(round_it)[0])
        there &= ((round_it >= (left, top)) & (round_it <= (right, foot))).all(axis=1)
        return there.reshape(len(paths), -1).all(axis=1)


def _upward(path: np.ndarray) -> np.ndarray:
    """The way up from a path at each of its points, for one who reads along it."""
    way = np.gradient(path, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-9)
    return np.stack([way[:, 1], -way[:, 0]], axis=1)


def _strip(path: np.ndarray, size: float) -> np.ndarray:
    """The outline of the bare paper round a figure on a path."""
    before, after = path[0] - path[1], path[-1] - path[-2]
    first, last = (way / max(float(np.hypot(*way)), 1e-9) * _BARE * size for way in (before, after))
    longer = np.concatenate([[path[0] + first], path, [path[-1] + last]])
    up = _upward(longer) * size
    return np.concatenate([longer + _OVER * up, (longer - _UNDER * up)[::-1]])


def _length(line: np.ndarray) -> np.ndarray:
    """How far along a line each of its points is."""
    return np.append(0.0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))


def _on_the_map(line: np.ndarray, on: MapPanel) -> list[np.ndarray]:
    """The pieces of a line that are on a map, each to the map's edge."""
    there = np.isfinite(on.read(line)[0])
    if there.all():
        return [line]
    over = np.flatnonzero(there[1:] != there[:-1])
    inner = np.where(there[over, None], line[over], line[over + 1])
    outer = np.where(there[over, None], line[over + 1], line[over])
    for _ in range(_HALVED):
        middle = (inner + outer) / 2
        has = np.isfinite(on.read(middle)[0])[:, None]
        inner, outer = np.where(has, middle, inner), np.where(has, outer, middle)
    edges = dict(zip((over + 1).tolist(), inner, strict=True))
    pieces = []
    for piece in np.split(np.arange(len(line)), over + 1):
        first, last = int(piece[0]), int(piece[-1]) + 1
        if there[first]:
            ends = [[edges[n]] if n in edges else np.zeros((0, 2)) for n in (first, last)]
            pieces.append(np.concatenate([ends[0], line[piece], ends[1]]))
    return pieces
