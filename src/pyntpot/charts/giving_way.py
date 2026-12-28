"""Where the fine lines of a chart stop: at a bar, and round a word.

Key functions: `giving_way`, the pieces of some lines left where nothing stands; `given_way`, some lines of a chart as those pieces, each with
what it keeps of its line's widths.

An engraver ruled his grid last, up to what was there. No part has to know of another for this: the painter
gathers every solid shape and every word first.

Invariants: a line is only ever shortened; it stops within a pixel of a shape's edge, and at a ragged distance from a
word.
"""

import math
from collections.abc import Sequence
from dataclasses import replace

import numpy as np

from pyntpot.charts.drawn import Inked
from pyntpot.ink import filled
from pyntpot.letters import Setting, measure_setting

#: The clear paper round a word, along and up, in type sizes.
_ASIDE, _OVER = 0.55, 0.38
#: How square the clearing round a word is: 2 is an oval and more is squarer.
_SQUARE = 2.6
#: How ragged its edge is, as a share.
_RAGGED = 0.035
#: The letters' own height over their foot and under it, in type sizes, where they are not measured.
_UP, _DOWN = 0.72, 0.22
#: How far apart the points of a line are asked whether they are free, in pixels.
_STEP_PX = 1.0
#: The shortest piece of a cut line worth drawing, in pixels.
_SHORT_PX = 12.0
_ROWS_APART = 1.06


def giving_way(
    lines: Sequence[np.ndarray],
    solid: Sequence[np.ndarray],
    words: Sequence[Setting],
    size: tuple[int, int],
) -> list[np.ndarray]:
    """The pieces of some lines that no solid shape and no word stands in the way of.

    Args:
        lines: The lines, in full-size pixels.
        solid: The outlines they stop at.
        words: What is lettered over them.
        size: The picture's width and height.
    """
    blocked = _blocked(solid, words, size)
    if blocked is None or not lines:
        return list(lines)
    return [piece for line in lines for piece, _ in _free(np.asarray(line, np.float64), blocked)]


def given_way(
    part: Inked, solid: Sequence[np.ndarray], words: Sequence[Setting], size: tuple[int, int]
) -> Inked:
    """Some lines as the pieces of them that nothing stands in the way of; `giving_way` says what it takes."""
    if part.widths is None:
        return replace(part, lines=giving_way(part.lines, solid, words, size))
    blocked = _blocked(solid, words, size)
    if blocked is None:
        return part
    lines, widths = [], []
    for line, wide in zip(part.lines, part.widths, strict=True):
        along = np.linspace(0, 1, len(wide))
        for piece, (first, last) in _free(np.asarray(line, np.float64), blocked):
            lines.append(piece)
            widths.append(np.interp(np.linspace(first, last, len(wide)), along, wide))
    return replace(part, lines=lines, widths=widths)


def _blocked(
    solid: Sequence[np.ndarray], words: Sequence[Setting], size: tuple[int, int]
) -> np.ndarray | None:
    """Where on the page something stands, or None when nothing does."""
    stands = [*solid, *(ring for word in words for ring in _clearings(word))]
    w, h = size
    return filled(stands, w=w, h=h) > 0.5 if stands else None  # noqa: PLR2004 - half a pixel


def _free(line: np.ndarray, blocked: np.ndarray) -> list[tuple[np.ndarray, tuple[float, float]]]:
    """The pieces of one line that are free, each from its first point to its last, and the shares of the line it runs between."""
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, run[-1], max(math.ceil(run[-1] / _STEP_PX), 1) + 1)
    points = np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], axis=1)
    h, w = blocked.shape
    column, row = (np.floor(points).astype(int)).T
    on = (column >= 0) & (column < w) & (row >= 0) & (row < h)
    free = np.ones(len(points), bool)
    free[on] = ~blocked[row[on], column[on]]
    edges = np.flatnonzero(np.diff(free.astype(int))) + 1
    pieces = np.split(np.arange(len(points)), edges)
    return [
        (_thinned(points[p], len(line)), (p[0] / (len(at) - 1), p[-1] / (len(at) - 1)))
        for p in pieces
        if free[p[0]] and (len(pieces) == 1 or at[p[-1]] - at[p[0]] > _SHORT_PX)
    ]


def _thinned(points: np.ndarray, corners: int) -> np.ndarray:
    """A straight piece as its two ends, which is what a ruler takes; a bent one as it is."""
    return points[[0, -1]] if corners == 2 else points  # noqa: PLR2004 - a straight line's ends


def _clearings(word: Setting) -> list[np.ndarray]:
    """The clear paper round each row of a word."""
    wide, _ = measure_setting(word)
    size = word.size
    if word.anchor is None:
        return _along(word, wide)
    x, y = word.anchor
    left = x - wide * {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align]
    middle = (left + wide / 2, y + (_DOWN - _UP) / 2 * size)
    half = (wide / 2 + _ASIDE * size, (_UP + _DOWN) / 2 * size + _OVER * size)
    turn = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    ragged = 1 + _RAGGED * (np.sin(5 * turn + x) + np.sin(11 * turn + y))
    cos, sin = np.cos(turn), np.sin(turn)
    ring = np.stack(
        [
            half[0] * np.sign(cos) * np.abs(cos) ** (2 / _SQUARE) * ragged,
            half[1] * np.sign(sin) * np.abs(sin) ** (2 / _SQUARE) * ragged,
        ],
        axis=1,
    )
    rows = max(len(word.lines), 1)
    return [ring + middle + (0, n * _ROWS_APART * size) for n in range(rows)]


def _along(word: Setting, wide: float) -> list[np.ndarray]:
    """The clear paper along a word's own path: a strip over the part of the path the word takes up."""
    path = np.asarray(word.path, np.float64)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    begin = {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align] * max(run[-1] - wide, 0.0)
    room = 0.3 * word.size
    at = np.linspace(begin - room, begin + wide + room, max(math.ceil(wide / 6), 2))
    points = np.stack([np.interp(at, run, path[:, axis]) for axis in (0, 1)], axis=1)
    way = np.gradient(points, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-6)
    up = np.stack([way[:, 1], -way[:, 0]], axis=1) * word.size
    return [np.concatenate([points + (_UP + 0.2) * up, (points - (_DOWN + 0.1) * up)[::-1]])]
