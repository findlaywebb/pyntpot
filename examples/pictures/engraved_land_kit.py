"""What an engraved map of a continent is made of besides its hills and its rivers: lines round the coasts, and room for the letters.

Key names: `ground_under`, what is dry land under each square of a coarse grid; `coast_lines`, the lines that shade the
sea off its shores; `round_letters`, the paper an engraver keeps clear round names, and `clear_of`, what is left of some
lines outside it; `spread`, a name in capitals along a bow.

Every length is in full-size pixels, and a grid's squares are `GRID` of them. It draws nothing.
"""

import dataclasses
import math
from collections.abc import Sequence

import numpy as np
from contour_kit import level_lines
from history_kit import even, runs_outside

from pyntpot import atlas, charts
from pyntpot.ink import Sheet, blurred, edge_distance, filled
from pyntpot.letters import ENGRAVED, Setting, lettering_density, measure_setting

#: How many pixels a square of the grid is across.
GRID = 2.0
#: A mask's edge, and the ink at which a letter begins.
_HALF, _INKED = 0.5, 0.3
#: The shortest line that is drawn, in pixels.
_LEAST = 16.0


def ground_under(on: atlas.MapPanel, size: tuple[int, int]) -> np.ndarray:
    """How much of each square is land and not sea or a lake, 0 to 1."""
    w, h = (round(side / GRID) for side in size)
    dry = np.zeros((h, w), np.float32)
    part = atlas.Land(on, "#000000", coast=None, borders=None)
    for each in part.drawn(charts.COPPER_ENGRAVING).colours:
        shapes, holes = ([ring / GRID for ring in rings] for rings in (each.shapes, each.holes))
        dry = np.maximum(dry, filled(shapes, w=w, h=h, holes=holes))
    return dry


def large(dry: np.ndarray) -> np.ndarray:
    """The land without its specks: an island ten pixels across or less has no lines and no wash round it."""
    return dry * (blurred(dry, 7 / GRID) > 0.13)  # noqa: PLR2004 - what a small island comes to


def coast_lines(
    dry: np.ndarray, neat: tuple[float, float, float, float], out: Sequence[float]
) -> list[list[np.ndarray]]:
    """The lines that shade the water off every shore inside a neat line, for each distance out in turn.

    An island is ringed no further out than it is large, or every rock in the ocean would be a target.
    """
    left, top, right, foot = (round(side / GRID) for side in neat)
    inside = dry[top:foot, left:right]
    away = blurred(-np.asarray(edge_distance(inside), np.float32), 1.0)
    corner = np.array([left, top]) + _HALF
    kept = []
    for level in out:
        lines = [
            line for line in level_lines(away, level / GRID) if not _target(line, level / GRID)
        ]
        kept.append([(line + corner) * GRID for line in lines if _long(line) * GRID > _LEAST])
    return kept


def _target(line: np.ndarray, off: float) -> bool:
    """Whether a line is a ring round land that is small beside how far out the ring is."""
    if np.abs(line[0] - line[-1]).max() > 1:
        return False
    return float(np.ptp(line, axis=0).max()) < 2.6 * off


def round_letters(
    words: Sequence[Setting], size: tuple[int, int], *, room: float = 6.0, gap: float = 12.0
) -> np.ndarray:
    """The squares within `room` of a letter, or between two that are within twice `gap`, which an engraver leaves clear."""
    w, h = (round(side / GRID) for side in size)
    sheet = Sheet(w=w, h=h, gran_px=3.0, seed=0, scale=1 / GRID)
    placed = [
        dataclasses.replace(
            word,
            size=word.size / GRID,
            anchor=None if word.anchor is None else (word.anchor[0] / GRID, word.anchor[1] / GRID),
            path=None if word.path is None else np.asarray(word.path, float) / GRID,
        )
        for word in words
    ]
    letters = lettering_density(placed, sheet, ENGRAVED, seed=0) > _INKED
    near = edge_distance(letters.astype(np.float32)) > -(room + gap) / GRID
    return edge_distance(near.astype(np.float32)) > gap / GRID


def clear_of(lines: Sequence[np.ndarray], taken: np.ndarray) -> list[np.ndarray]:
    """What is left of some lines where a mask of squares has nothing."""
    h, w = taken.shape

    def in_the_way(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        column, row = (np.floor(v / GRID).astype(int) for v in (x, y))
        there = (column >= 0) & (row >= 0) & (column < w) & (row < h)
        return ~there | (taken[np.clip(row, 0, h - 1), np.clip(column, 0, w - 1)] > _HALF)

    return [
        piece
        for line in lines
        for piece in runs_outside(line, in_the_way)
        if _long(piece) > _LEAST / 2
    ]


def spread(word: Setting, through: np.ndarray) -> list[Setting]:
    """A name in capitals spread over a bow through three points, the gaps between its letters all alike and each upright to it."""
    points = even(bow(through), 2.0)
    wide = [measure_setting(dataclasses.replace(word, text=letter))[0] for letter in word.text]
    gap = (_long(points) - sum(wide)) / (len(wide) - 1)
    out: list[Setting] = []
    run = 0.0
    for letter, broad in zip(word.text, wide, strict=True):
        middle = min(round((run + broad / 2) / 2.0), len(points) - 1)
        a, b = points[max(middle - 14, 0)], points[min(middle + 14, len(points) - 1)]
        way = (b - a) / math.hypot(*(b - a))
        path = np.stack([points[middle] - way * broad, points[middle] + way * broad])
        if letter != " ":
            out.append(
                dataclasses.replace(word, text=letter, anchor=None, path=path, align="middle")
            )
        run += broad + gap
    return out


def bow(through: np.ndarray) -> np.ndarray:
    """A curve with one bend, from the first of three points by the second to the third."""
    t = np.linspace(0, 1, 60)[:, None]
    first, middle, last = through
    bend = 2 * middle - (first + last) / 2
    return (1 - t) ** 2 * first + 2 * t * (1 - t) * bend + t**2 * last


def _long(line: np.ndarray) -> float:
    """How long a line is."""
    return float(np.hypot(*np.diff(line, axis=0).T).sum())
