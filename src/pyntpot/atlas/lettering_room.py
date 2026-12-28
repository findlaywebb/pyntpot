"""Room on a map for its words: what is taken already, and where in an area a word of some shape is largest.

Key type: `Taken`, the places on a page that words and dots have. Key functions: `word_discs`, a word as the discs that cover it;
`roomiest`, the place in an area for a box of a given shape; `Shore`, how much of a word is over land.

It draws nothing and works in full-size pixels.

Invariant: two words that `Taken` let in stand clear of one another, whichever way each runs.
"""

import math
from collections.abc import Iterable, Sequence

import numpy as np

from pyntpot.atlas.map_panel import MapPanel
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.standing import holds_points, square_px
from pyntpot.charts import ChartPart, Manner
from pyntpot.ink import filled
from pyntpot.letters import Setting, measure_setting

#: The middle of a row of letters above the line they stand on and half their height, in type sizes, and how far apart the discs on it are.
MIDDLE = 0.26
_HALF, _APART = 0.48, 0.35
#: The clear paper between two words, in pixels.
CLEAR_PX = 3.0
#: How far apart the rows of a word are, in type sizes.
ROWS_APART = 1.06
#: How many places are tried along the longer side of an area, and how far apart its outline is measured, as a share of a box's height.
_TRIED, _MEASURED = 26, 0.4
#: How many pixels across a cell is in which land is told from sea.
_CELL_PX = 4.0
#: The most points that an outline is measured at.
_MOST = 900


class Taken:
    """What of a map has something on it.

    Args:
        on: The map. No word is let in that would go over its edge.
    """

    def __init__(self, on: MapPanel) -> None:
        """Nothing is taken yet."""
        self._rim = on.rim
        self._discs = np.zeros((0, 3))

    def take(self, discs: np.ndarray) -> None:
        """Put something down: `(n, 3)`, the middle of each disc of it and its radius."""
        self._discs = np.concatenate([self._discs, discs])

    def take_words(self, parts: Sequence[ChartPart], manner: Manner) -> None:
        """Put down every word of some parts of a chart."""
        for part in parts:
            for word in part.drawn(manner).words:
                self.take(word_discs(word, manner.faces.words))

    def has_room(self, discs: np.ndarray) -> bool:
        """Whether something is on the map and clear of all that is there."""
        rim = np.concatenate([self._rim, self._rim[:1]])
        if not holds_points(self._rim, discs[:, :2]).all() or _off(rim, discs) < 0:
            return False
        near = np.hypot(*(discs[:, None, :2] - self._discs[None, :, :2]).transpose(2, 0, 1))
        return bool((near > discs[:, None, 2] + self._discs[None, :, 2] + CLEAR_PX).all())


class Shore:
    """Which of a map is land, in cells of a few pixels.

    Args:
        on: The map.
    """

    def __init__(self, on: MapPanel) -> None:
        """Fill the land of every country."""
        self._box = on.box
        self._shapes, self._bare = on_page_shapes(on.land(None).rings(), on)
        self._land = self._cells(self._shapes)

    def _cells(self, shapes: Sequence[np.ndarray]) -> np.ndarray:
        """Which cells of the map some pieces of land fill."""
        left, top, right, foot = self._box
        w, h = (math.ceil(long / _CELL_PX) + 1 for long in (right - left, foot - top))
        rings, bare = (
            [(ring - (left, top)) / _CELL_PX for ring in those] for those in (shapes, self._bare)
        )
        return filled(rings, w=w, h=h, holes=bare)

    def under(self, line: np.ndarray) -> np.ndarray:
        """The cells of the pieces of land that a line goes over, such as the islands of a group."""
        return self._cells([ring for ring in self._shapes if holds_points(ring, line).any()])

    def share(self, discs: np.ndarray, land: np.ndarray | None = None) -> float:
        """How much of a word is on land or a hair from it, 0 to 1: it is felt for over, on and under each disc.

        Args:
            discs: The word.
            land: The cells of the land that counts; None is all there is.
        """
        land = self._land if land is None else land
        lift = np.array([-1.3, 0.0, 1.3])
        points = np.concatenate([discs[:, :2] + (0, 1) * (n * discs[:, 2:]) for n in lift])
        h, w = land.shape
        column, row = np.rint((points - self._box[:2]) / _CELL_PX).astype(int).T
        return float(land[row.clip(0, h - 1), column.clip(0, w - 1)].mean())


def _off(line: np.ndarray, discs: np.ndarray) -> float:
    """How far the nearest of some discs is from a line, under nought where one is over it."""
    a, b = line[:-1], line[1:]
    way = b - a
    from_a = discs[:, None, :2] - a[None]
    share = np.clip((from_a * way).sum(2) / np.maximum((way * way).sum(1), 1e-9), 0, 1)
    off = np.hypot(*(from_a - share[..., None] * way).transpose(2, 0, 1))
    return float((off - discs[:, None, 2]).min())


def word_discs(word: Setting, face: str) -> np.ndarray:
    """A word as discs along each of its rows, `(n, 3)`: their middles and how large they are.

    Args:
        word: The word, on an anchor or along a path.
        face: The face of one that names none.
    """
    rows = word.lines or (word.text,)
    out: list[np.ndarray] = []
    for n, row in enumerate(rows):
        wide = _width(word, row, face)
        count = max(math.ceil(wide / (_APART * word.size)), 1) + 1
        at = np.linspace(0, wide, count)
        if word.anchor is not None:
            x, y = word.anchor
            left = x - wide * {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align]
            foot = y + (n * ROWS_APART - MIDDLE) * word.size
            out.append(np.stack([left + at, np.full(count, foot)], axis=1))
        else:
            out.append(_on_path(word, at))
    middles = np.concatenate(out)
    return np.concatenate([middles, np.full((len(middles), 1), _HALF * word.size)], axis=1)


def _width(word: Setting, row: str, face: str) -> float:
    """How wide one row of a word is."""
    told = Setting(
        row,
        word.size,
        anchor=(0, 0),
        face=word.face or face,
        tracking=word.tracking,
        small_caps=word.small_caps,
        slant=word.slant,
        word_space=word.word_space,
    )
    return measure_setting(told)[0]


def _on_path(word: Setting, at: np.ndarray) -> np.ndarray:
    """The middles of the letters of a word at some distances along it, where it follows a path."""
    path = np.asarray(word.path, np.float64)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    begin = {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align] * max(run[-1] - at[-1], 0.0)
    points = np.stack([np.interp(begin + at, run, path[:, axis]) for axis in (0, 1)], axis=1)
    return points + MIDDLE * word.size * upward(points)


def upward(line: np.ndarray) -> np.ndarray:
    """The way up from each point of a line that letters stand on, one pixel long."""
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-6)
    return np.stack([way[:, 1], -way[:, 0]], axis=1)


def roomiest(
    outlines: Sequence[np.ndarray], wide: float, tall: float, bare: Sequence[np.ndarray] = ()
) -> tuple[np.ndarray, float]:
    """The place in an area for a level box of a given shape, and how many times its size it may be there.

    Args:
        outlines: The pieces of the area. The box stands in the largest.
        wide: How wide the box is.
        tall: How tall it is.
        bare: Outlines that the box keeps out of, such as those of lakes.
    """
    ring = max(outlines, key=square_px)
    shape = np.array([wide, tall]) / 2
    # Where the box is a square of two across, its room is the distance to the outline along the nearer axis.
    flat = ring / shape
    cut = [
        hole / shape
        for hole in bare
        if (hole.max(axis=0) > ring.min(axis=0)).all()
        and (hole.min(axis=0) < ring.max(axis=0)).all()
    ]
    edge = np.concatenate([_close(each) for each in (flat, *cut)])
    low, high = flat.min(axis=0), flat.max(axis=0)
    step = max(float((high - low).max()) / _TRIED, 1e-6)
    best, room = flat.mean(axis=0), 0.0
    for _ in range(3):
        across, down = (np.arange(a + step / 2, b, step) for a, b in zip(low, high, strict=True))
        tried = np.stack(np.meshgrid(across, down), axis=-1).reshape(-1, 2)
        tried = np.concatenate([[best], tried])
        kept = tried[holds_points(flat, tried)]
        for hole in cut:
            kept = kept[~holds_points(hole, kept)]
        if not len(kept):
            break
        away = np.abs(kept[:, None] - edge[None]).max(axis=2).min(axis=1)
        best, room = kept[int(away.argmax())], float(away.max())
        low, high, step = best - step, best + step, step / 6
    return best * shape, room


def _close(ring: np.ndarray) -> np.ndarray:
    """An outline as points so close together that no box slips between two."""
    closed = np.concatenate([ring, ring[:1]])
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(closed, axis=0).T))])
    count = min(max(math.ceil(run[-1] / _MEASURED), len(ring)), _MOST)
    at = np.linspace(0, run[-1], count, endpoint=False)
    return np.stack([np.interp(at, run, closed[:, axis]) for axis in (0, 1)], axis=1)


def told(names: Iterable[str], most: int = 12) -> str:
    """Some names for a message, and how many more there are."""
    every = list(names)
    more = f" and {len(every) - most} more" if len(every) > most else ""
    return ", ".join(every[:most]) + more
