"""How a name is set on a map: how large, how far its letters are spread, and where along its line or in its area.

Key functions: `along_line`, a name along the middle of a sea or a range, in the places it might go; `inside_area`, a name in a country where it is
roomiest.

They draw nothing and work in full-size pixels. Whether something else stands there already is for `Taken` to say.

Invariants: a name reads from left to right, or upward where it is upright; it is never smaller than a set share of a figure's size.
"""

import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from functools import partial

import numpy as np

from pyntpot.atlas.lettering_room import MIDDLE, ROWS_APART, roomiest, upward
from pyntpot.charts import Manner
from pyntpot.letters import Setting, measure_setting

#: How large a name is by its rank, in a figure's type size, and the smallest it is made to fit.
_SIZES = (2.3, 1.8, 1.45, 1.2, 1.05)
_LEAST = 0.85
#: The rank down to which a name along a line is in capitals.
_CAPITALS = 1
#: How much of the line that a name follows it fills, the most that it may, and the most that its letters are spread, in type sizes.
_FILLS, _MOST_FULL, _SPREAD = 0.72, 0.94, 1.3
#: How much larger a name is made that has much room, and how much of its line it fills when it is.
_GROWS, _GROWN = 1.5, 0.36
#: Where a name along a line is tried, the first being the best: how much of its spread it keeps, how far it goes to a side in type sizes, and
#: how far along, as a share of the room there is; and how much worse each is, beside a name that is wholly on the wrong side of the shore.
_SPREADS, _ASIDE, _ALONG = (
    (1.0, 0.5, 0.15),
    (0.0, -0.8, 0.8, -1.6, 1.6),
    (0.0, -0.5, 0.5, -1.0, 1.0),
)
_WORSE = (0.08, 0.05, 0.04)
#: How much longer than a name, at each end, the curve is that it stands on, which is shorter than the line it is drawn through.
_LONGER = 0.12
#: The spread of the letters of a country's name, the widest first, and how large it is at the most.
_WIDE, _LARGEST = (0.45, 0.22, 0.06), 1.8
#: How much larger a name is to be with its letters closer, or over lakes, for that to be better.
_WORTH = 1.25
#: How much of its full size a name is tried at where it has a neighbour's in its way.
_SMALLER = (1.0, 0.85, 0.7, 0.57)
#: How much of its room a country's name fills.
_ROOM = 0.86
#: The slants that a name is tried at which has no room to be level, in degrees up from there.
_SLANTS = (*range(-75, 91, 15),)


def along_line(
    text: str, line: np.ndarray, rank: int, manner: Manner, *, water: bool
) -> Iterator[tuple[float, Setting]]:
    """A name spread along a line, in each place that it might go: there it has one bend, however the line winds.

    Args:
        text: The name.
        line: The middle of what it is the name of, `(n, 2)`.
        rank: How important that is, 0 the most.
        manner: The manner, for its faces and its type size.
        water: Whether it is a sea, whose name is in the face for words.

    Yields:
        How much worse the place is than the best, and the name there, the best first; nothing when it is too long at its smallest.
    """
    line, long = _even(np.asarray(line, np.float64))
    text = text.upper() if rank <= _CAPITALS else text
    face = manner.faces.words if water else manner.faces.figures
    size = _SIZES[min(rank, len(_SIZES) - 1)] * manner.type_size()
    wide, _ = measure_setting(Setting(text, size, anchor=(0, 0), face=face))
    if wide > _MOST_FULL * long:
        size *= _MOST_FULL * long / wide
        wide = _MOST_FULL * long
    if size < _LEAST * manner.type_size():
        return
    grown = float(np.clip(_GROWN * long / wide, 1, _GROWS))
    size, wide = size * grown, wide * grown
    gaps = max(len(text) - 1, 1)
    most = _SPREAD if _has_letters(text) else 0.0
    widest = float(np.clip((_FILLS * long - wide) / (gaps * size), 0.0, most))
    places = [
        (_WORSE[0] * n + _WORSE[1] * abs(aside) + _WORSE[2] * abs(along), keeps, aside, along)
        for n, keeps in enumerate(_SPREADS)
        for aside in _ASIDE
        for along in _ALONG
    ]
    for worse, keeps, aside, along in sorted(places):
        spread = keeps * widest
        takes = (wide + gaps * size * spread) / long
        begin = (1 - takes) / 2 * (1 + along)
        first, last = (round(share * (len(line) - 1)) for share in (begin, begin + takes))
        middle = _bow(line[first : max(last, first + 2) + 1])
        foot = middle + (aside - MIDDLE) * size * upward(middle)
        yield worse, Setting(text, size, path=foot, align="middle", tracking=spread, face=face)


@dataclass(frozen=True)
class _Fit:
    """A place for a name in an area: how many times a figure's size it is there at the most, and the name there at so many times it."""

    times: float = 0.0
    sized: Callable[[float], Setting] | None = None

    def or_better(self, other: "_Fit") -> "_Fit":
        """This one, unless the other is a good deal larger."""
        return other if other.times > self.times * (_WORTH if self.sized else 1) else self


def inside_area(
    text: str,
    outlines: Sequence[np.ndarray],
    holes: Sequence[np.ndarray],
    lakes: Sequence[np.ndarray],
    manner: Manner,
) -> Iterator[tuple[float, Setting]]:
    """A name in an area where it is roomiest: level in one row or two, clear of the lakes where it can be, or else aslant.

    Args:
        text: The name.
        outlines: The pieces of the area.
        holes: What is cut out of them, as Lesotho is.
        lakes: The lakes of the map.
        manner: The manner, for its face and its type size.

    Yields:
        How much worse it is than the best, and the name, as large as fits and then smaller, for a neighbour's may be in the way; nothing when it has no
        room at its smallest.
    """
    name = text.upper()
    best = _Fit()
    for bare in ([*holes, *lakes], holes):
        for rows in _rows(name):
            best = best.or_better(_level(rows, outlines, bare, manner))
    if best.sized is None:
        slanted = [_aslant(name, outlines, holes, slant, manner) for slant in _SLANTS]
        best = max(slanted, key=lambda fit: fit.times)
    if best.sized is None:
        return
    for n, share in enumerate(_SMALLER):
        if n == 0 or best.times * share >= _LEAST:
            yield _WORSE[0] * n, best.sized(best.times * share)


def _level(
    rows: tuple[str, ...],
    outlines: Sequence[np.ndarray],
    bare: Sequence[np.ndarray],
    manner: Manner,
) -> _Fit:
    """A name level where it is roomiest, its letters as far apart as leaves it large."""
    unit = manner.type_size()
    best = _Fit()
    for tracking in _WIDE if _has_letters(rows[0]) else (0.0,):
        flat = Setting(
            " ".join(rows),
            unit,
            anchor=(0, 0),
            align="middle",
            lines=rows,
            tracking=tracking,
            face=manner.faces.figures,
        )
        wide, tall = measure_setting(flat)[0], (len(rows) - 1) * ROWS_APART * unit + unit
        middle, room = roomiest(outlines, wide, tall, bare)
        times = min(_ROOM * room, _LARGEST)
        if times >= _LEAST:
            best = best.or_better(_Fit(times, partial(_level_at, flat, middle)))
    return best


def _level_at(flat: Setting, middle: np.ndarray, times: float) -> Setting:
    """A level name of one row or more with its middle at a place, so many times its size."""
    size = times * flat.size
    foot = middle[1] + size * (MIDDLE - (len(flat.lines) - 1) * ROWS_APART / 2)
    return replace(flat, size=size, anchor=(float(middle[0]), float(foot)))


def _aslant(
    name: str,
    outlines: Sequence[np.ndarray],
    bare: Sequence[np.ndarray],
    slant: int,
    manner: Manner,
) -> _Fit:
    """A name in one row at a slant, where it is roomiest."""
    unit = manner.type_size()
    turn = math.radians(slant)
    # The way along the row and the way down from it.
    axes = np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
    tracking = _WIDE[-1] if _has_letters(name) else 0.0
    flat = Setting(name, unit, anchor=(0, 0), tracking=tracking, face=manner.faces.figures)
    wide, _ = measure_setting(flat)
    turned, cut = ([ring @ axes.T for ring in rings] for rings in (outlines, bare))
    middle, room = roomiest(turned, wide, unit, cut)
    times = min(_ROOM * room, _LARGEST)
    if times < _LEAST:
        return _Fit()
    # Its foot runs the same way at any size, and is longer than the name is there.
    ends = np.array([[-wide, MIDDLE * unit], [wide, MIDDLE * unit]])
    return _Fit(times, partial(_aslant_at, flat, middle @ axes, ends @ axes))


def _aslant_at(flat: Setting, middle: np.ndarray, ends: np.ndarray, times: float) -> Setting:
    """A name on a straight line with its middle at a place, so many times its size."""
    path = middle + times * ends
    return replace(flat, size=times * flat.size, anchor=None, path=path, align="middle")


def _has_letters(text: str) -> bool:
    """Whether a word may be spread: the figures of a number that stand apart are read as several numbers."""
    return any(letter.isalpha() for letter in text)


def _rows(text: str) -> list[tuple[str, ...]]:
    """A name in one row, and in two where it has several words, broken where they are most alike."""
    words = text.split()
    if len(words) < 2:  # noqa: PLR2004 - one word is one row
        return [(text,)]
    halves = [(" ".join(words[:n]), " ".join(words[n:])) for n in range(1, len(words))]
    return [(text,), min(halves, key=lambda pair: max(map(len, pair)))]


def _even(line: np.ndarray) -> tuple[np.ndarray, float]:
    """A line as points evenly along it, read from left to right as a whole, and how long it is."""
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, run[-1], max(int(run[-1] / 4), 12))
    even = np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], axis=1)
    return (even if even[-1, 0] >= even[0, 0] else even[::-1]), float(run[-1])


def _bow(piece: np.ndarray) -> np.ndarray:
    """A piece of a line as a curve with one bend and a little longer than it, read from left to right, or upward where it is nearly upright."""
    share = np.linspace(0, 1, len(piece))
    longer = np.linspace(-_LONGER, 1 + _LONGER, 2 * len(piece))
    bent = np.stack([np.polyval(np.polyfit(share, xy, 2), longer) for xy in piece.T], axis=1)
    across, down = bent[-1] - bent[0]
    upright = abs(across) < 0.2 * abs(down)
    return bent[::-1] if (down > 0 if upright else across < 0) else bent
