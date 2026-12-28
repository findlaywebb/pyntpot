"""What the maps of figures share: a sea shaded with lines, a ruled tint over countries, and where a figure fits on one.

`ground` is where there is land. `shore_lines` are an engraver's lines round every coast, wider apart as they go out. `ruled_tint` is a flat tint with parallel
lines over it, for the countries of one step, each printed a little off its place as a second stone is. `roomiest` finds the
widest place in a country, for its figure. `spread_along` spaces the name of a sea over a line.

It is a helper, not a picture.
"""

import dataclasses
import math
from collections.abc import Callable, Sequence

import numpy as np
from contour_kit import level_lines
from history_kit import even, runs_outside

from pyntpot import atlas, charts
from pyntpot.ink import Box, Sheet, blurred, edge_distance, filled, misfit, ramp, tint
from pyntpot.letters import Setting, measure_setting

#: How strong the sea's tint is.
SEA = 0.19
#: How far from the shore each line lies, in full-size pixels.
LINED = (3.4, 6.9, 10.6, 14.6, 18.9, 23.6, 28.8, 34.6, 41.0, 48.0)
#: The sea is measured on a grid this many full-size pixels apart.
_GRID = 2


@dataclasses.dataclass(frozen=True)
class Ruling:
    """How a step is printed: how strong its flat tint is, and how wide its rules are, one way and across.

    A rule's width is a share of `apart_px`, the space from one to the next.
    """

    flat: float
    along: float = 0.0
    over: float = 0.0
    apart_px: float = 5.0


def ground(on: atlas.MapPanel, sheet: Sheet) -> np.ndarray:
    """How much of each pixel is land and not sea or a large lake, 0 to 1."""
    dry = np.zeros((sheet.h, sheet.w), np.float32)
    for each in (
        atlas.Land(on, "#000000", coast=None, borders=None).drawn(charts.LITHOGRAPH).colours
    ):
        shapes, holes = (
            [ring * sheet.scale for ring in rings] for rings in (each.shapes, each.holes)
        )
        bare = filled(holes, w=sheet.w, h=sheet.h) if holes else 0
        dry = np.maximum(dry, filled(shapes, w=sheet.w, h=sheet.h) * (1 - bare))
    return dry


def shore_lines(
    on: atlas.MapPanel, size: tuple[int, int], out: Sequence[float] = LINED
) -> list[list[np.ndarray]]:
    """The lines that shade the sea off every coast on a map, for each distance in turn, in full-size pixels.

    An island is ringed as far out as it is large: a line further off than about three times its half width is left out, and so
    is one round several islands that none of their own lines reaches.

    Args:
        on: The map.
        size: The whole picture's.
        out: How far from the shore each is.
    """
    w, h = (side // _GRID for side in size)
    land = ground(on, Sheet(w=w, h=h, gran_px=1.0, seed=0, scale=1 / _GRID))
    left, top, right, foot = (round(side / _GRID) for side in on.box)
    away = blurred(-np.asarray(edge_distance(land), np.float32), 0.8)
    away = away[max(top, 0) : foot, max(left, 0) : right]
    low = np.array([max(left, 0), max(top, 0)]) + 0.5
    within = _around(on.rim)
    kept: list[list[np.ndarray]] = []
    last: list[np.ndarray] | None = None
    for level in out:
        lines = [
            line
            for line in level_lines(away, level / _GRID)
            if _GRID * _length(line) > 2 * level + 12
        ]
        last = [line for line in lines if _is_shore(line, level / _GRID, away, last)]
        placed = [(line + low) * _GRID for line in last]
        kept.append([piece for line in placed for piece in runs_outside(line, within)])
    return kept


def _is_shore(
    line: np.ndarray, level: float, away: np.ndarray, last: list[np.ndarray] | None
) -> bool:
    """Whether a line is worth drawing: a coast's, a basin's, or a ring round land that is large beside how far off it is."""
    if np.abs(line[0] - line[-1]).max() > 1:
        return True
    x, y = (line - line[0]).T
    turned = float(np.dot(x[:-1], y[1:]) - np.dot(y[:-1], x[1:])) / 2
    way = (line[3] - line[0]) * np.sign(turned)
    column, row = np.round(line[1] + 2.5 * np.array([-way[1], way[0]]) / np.hypot(*way)).astype(int)
    if away[row, column] > level:
        return True
    if math.sqrt(abs(turned) / math.pi) - level < 0.32 * level:
        return False
    return last is None or any(_holds(line, inner[0]) for inner in last)


def _holds(ring: np.ndarray, point: np.ndarray) -> bool:
    """Whether a ring has a point inside it."""
    (x, y), (after_x, after_y) = (ring - point).T, (np.roll(ring, -1, axis=0) - point).T
    over = (y > 0) != (after_y > 0)
    meets = x[over] - y[over] * (after_x[over] - x[over]) / (after_y[over] - y[over])
    return bool((meets > 0).sum() % 2)


def _around(rim: np.ndarray) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """What tells which places are off a map, for `runs_outside`."""
    low, high = np.floor(rim.min(axis=0)) - 2, np.ceil(rim.max(axis=0)) + 2
    w, h = (high - low).astype(int).tolist()
    inside = filled([rim - low], w=w, h=h) > 0.5  # noqa: PLR2004 - half a pixel

    def off(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        column, row = (
            np.clip(at, 0, n - 1).astype(int) for at, n in ((x - low[0], w), (y - low[1], h))
        )
        return ~inside[row, column]

    return off


def cut_out(part: charts.ChartPart, box: Box, manner: charts.Manner) -> charts.Drawn:
    """A part of a chart with none of its lines in a box, where another map stands."""
    left, top, right, foot = box
    drawn = part.drawn(manner)
    lines = [
        dataclasses.replace(
            each,
            lines=[
                piece
                for line in each.lines
                for piece in runs_outside(
                    line, lambda x, y: (x > left) & (x < right) & (y > top) & (y < foot)
                )
            ],
        )
        for each in drawn.lines
    ]
    return dataclasses.replace(drawn, lines=lines)


def round_words(words: np.ndarray, sheet: Sheet, off_px: float = 5.0) -> np.ndarray:
    """How clear a tint is kept round lettering, 0 to 1, as a lithographer scrapes the stone where a word will stand."""
    near = blurred(np.asarray(words, np.float32), off_px * sheet.scale)
    return ramp(near, 0.03, 0.16)


def sea_tint(maps: Sequence[atlas.MapPanel], sheet: Sheet, *, seed: int) -> np.ndarray:
    """The stone that prints the sea of some maps, each over the ones before it, a little off its place."""
    wet = np.zeros((sheet.h, sheet.w), np.float32)
    for on in maps:
        whole = filled([on.rim * sheet.scale], w=sheet.w, h=sheet.h)
        wet = wet * (1 - whole) + whole * (1 - ground(on, sheet))
    laid = misfit(wet, miss_px=1.5, shift_px=(-1.5, 1.0), scale=sheet.scale, seed=seed).clip(0, 1)
    return tint(SEA * laid, sheet, kind="crayon", grain_px=1.2, seed=seed + 1)


def ruled_tint(
    cover: np.ndarray, how: Ruling, sheet: Sheet, *, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    """One step's countries as two stones print them: a flat tint a little off its place, and the rules that darken it."""
    flat = how.flat * misfit(cover, miss_px=1.6, shift_px=(1.8, -1.2), scale=sheet.scale, seed=seed)
    flat = flat.clip(0, 1)
    laid = tint(flat, sheet, kind="crayon", grain_px=1.2, angle=0.4, seed=seed)
    # A crayon pales from one side of the page to the other, and a step has to be one tone in the west, the east and the key.
    wide = 40.0 * sheet.scale
    flat = (laid * blurred(flat, wide) / np.maximum(blurred(laid, wide), 1e-3)).clip(0, 1)
    rules = np.zeros_like(flat)
    for wide, angle in ((how.along, 0.0), (how.over, math.pi / 2)):
        if wide:
            laid = tint(
                wide * cover, sheet, kind="ruled", grain_px=how.apart_px, angle=angle, seed=seed
            )
            rules = 1 - (1 - rules) * (1 - laid)
    return flat, rules


def roomiest(shapes: Sequence[np.ndarray], wide: float) -> tuple[float, float, float]:
    """The place in some shapes with the most room for a word `wide` times as wide as it is tall, and how tall it may be there."""
    ring = max(shapes, key=lambda each: float(np.prod(np.ptp(each, axis=0))))
    squeezed = ring / np.array([wide, 1.0])
    low, step = squeezed.min(axis=0) - 2, 0.5
    w, h = np.ceil((np.ptp(squeezed, axis=0) + 4) / step).astype(int).tolist()
    cover = filled([(squeezed - low) / step], w=w, h=h)
    if not (cover > 0.5).any() or min(w, h) < 3:  # noqa: PLR2004 - under a pixel
        return float(ring[:, 0].mean()), float(ring[:, 1].mean()), 0.0
    room = edge_distance(cover)
    y, x = np.unravel_index(int(room.argmax()), room.shape)
    at = (np.array([x, y]) + 0.5) * step + low
    return float(at[0]) * wide, float(at[1]), math.sqrt(2) * step * float(room.max())


def spread_along(line: np.ndarray, word: Setting) -> list[Setting]:
    """A word in capitals spread over the whole of a line, each letter by itself and upright to it."""
    points = even(line, 4.0)
    wide = [measure_setting(dataclasses.replace(word, text=letter))[0] for letter in word.text]
    gap = (_length(points) - sum(wide)) / (len(wide) - 1)
    out: list[Setting] = []
    run = 0.0
    for letter, broad in zip(word.text, wide, strict=True):
        middle = round((run + broad / 2) / 4.0)
        a, b = points[max(middle - 10, 0)], points[min(middle + 10, len(points) - 1)]
        way = (b - a) / np.hypot(*(b - a))
        foot = points[min(middle, len(points) - 1)]
        path = np.array([foot - way * broad, foot + way * broad])
        if letter != " ":
            out.append(
                dataclasses.replace(word, text=letter, anchor=None, path=path, align="middle")
            )
        run += broad + gap
    return out


def _length(line: np.ndarray) -> float:
    """How long a line is, in pixels."""
    return float(np.hypot(*np.diff(line, axis=0).T).sum())
