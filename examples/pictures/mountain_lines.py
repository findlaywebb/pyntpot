"""How the mountains of the comparative plate are engraved.

`draw_mountains` is the graver's part: hatching that runs the way water would, closer where it is darker; the ribs that
stand out between light and shadow; and the skylines. The farther a mountain, the greyer its ink and the finer its line.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np
from contour_kit import level_lines
from data_by_hand_kit import Plate
from history_kit import graver, inked
from mountain_kit import Peak
from mountain_view import View

from pyntpot.ink import Colour, Looseness, blurred, hatch, redraw_line, rgb

#: The ink of each row's lines, and how much of it is laid.
INKS = ("#5a5f6e", "#535360", "#494248", "#3b322e", "#332a23", "#2c241d", "#2a231d")
_STRENGTH = (0.72, 0.75, 0.80, 0.86, 0.90, 0.96, 1.0)
#: How a skyline or a rib is drawn: in pulls, with a hand that is hardly loose.
HOW = Looseness(
    sway_px=0.8,
    sway_cell_px=40,
    tremor_px=0.45,
    tremor_cell_px=8,
    pull_px=170,
    pull_gap_px=3,
    ends_px=4,
)
#: How long a hatched line is, how near it lies to the next in shadow and in light, and the palest tone that has any.
_LONG, _CLOSE, _APART, _PALE = 54.0, 3.6, 13.0, 0.05
#: How far out of the mist a rib must be, and how much steeper than level.
_CLEAR, _STEEP = 0.5, 0.9
#: The fewest points a line is worth drawing with.
_FEWEST = 10


def draw_mountains(plate: Plate, view: View, peaks: Sequence[Peak]) -> Plate:
    """The plate with the mountains' lines engraved on it, but for where a name stands."""
    groups = []
    ribs = _ribs(view)
    for row in range(len(INKS)):
        near = row / (len(INKS) - 1)
        lines = [r for n, p in enumerate(peaks) if p.rank == row for r in _skyline(n, view)]
        lines += [r for rib in ribs for r in _runs(rib, view.row[view.cells(rib)] == row)]
        drawn = [
            s for n, line in enumerate(lines) for s in redraw_line(line, HOW, seed=100 * row + n)
        ]
        groups.append((drawn, 1.25 + 0.65 * near))
    groups.append((_hatching(view), 0.92))
    pen = dataclasses.replace(graver(1.4), lift_px=34, vary=0.34)
    laid = inked(plate, groups, pen, seed=41)
    rows = np.clip(view.row, 0, None)
    strength = view.on_page(np.array(_STRENGTH, np.float32)[rows])
    colours = np.array([rgb(Colour(ink)) for ink in INKS], np.float32)
    colour = np.stack([view.on_page(colours[rows, c]) for c in range(3)], -1)
    outside = strength == 0
    strength[outside], colour[outside] = _STRENGTH[-1], colours[-1]
    return plate.cover(laid * strength, colour)


def _hatching(view: View) -> list[np.ndarray]:
    """Lines down the slopes, each kept to the mountain it began on."""
    step, seen = view.seen.step, view.seen
    tone = np.clip((view.dark - 0.20 - 0.13 * view.snow) * 1.15, 0, 1) * (1 - 0.62 * view.snow)
    tone *= np.clip((view.clear - 0.2) * 2.2, 0, 1) * (view.row >= 0) * view.bare
    tone = np.where(tone > _PALE, tone, 0).astype(np.float32)
    strokes = hatch(
        tone,
        angle=seen.falls,
        spacing_px=(_CLOSE / step, _APART / step),
        length_px=_LONG / step,
        seed=3,
    )
    out = []
    for stroke in strokes:
        at = np.clip(stroke.astype(int), 0, np.array(tone.shape)[::-1] - 1)
        mine = seen.owner[at[:, 1], at[:, 0]]
        kept = stroke[: np.argmax(np.append(mine != mine[0], True))]
        if len(kept) > 1:
            out.append(view.places(kept))
    return out


def _ribs(view: View) -> list[np.ndarray]:
    """The lines where a slope turns from the light, wherever they run down it and not across."""
    out = []
    turns = level_lines(blurred(view.dark, 2.0 / view.seen.step), 0.55)
    for line in (each for each in turns if len(each) > _FEWEST):
        way = np.abs(np.gradient(line, axis=0))
        way = np.stack([np.convolve(way[:, a], np.ones(9) / 9, "same") for a in (0, 1)], 1)
        there = view.places(line)
        cells = view.cells(there)
        steep = way[:, 1] > _STEEP * way[:, 0]
        out += _runs(there, steep & (view.clear[cells] > _CLEAR) & view.bare[cells])
    return out


def _skyline(n: int, view: View) -> list[np.ndarray]:
    """The parts of a mountain's skyline that no nearer one hides and no name stands on."""
    line = view.seen.skylines[n]
    cells = view.cells(line, lower=3)
    shown = (view.seen.owner[cells] == n) & view.bare[cells] & (line[:, 0] < view.page[2] - 2)
    return _runs(line, shown & (line[:, 0] > view.page[0]) & (line[:, 1] < view.page[3] - 6))


def _runs(line: np.ndarray, kept: np.ndarray) -> list[np.ndarray]:
    """The stretches of a line whose points are kept, but for the shortest."""
    pieces = np.split(np.arange(len(line)), np.flatnonzero(np.diff(kept.astype(int))) + 1)
    return [line[p] for p in pieces if kept[p[0]] and len(p) > _FEWEST]
