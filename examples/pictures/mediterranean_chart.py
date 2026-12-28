"""The Mediterranean as an engraved sea chart, after William Heather's of 1797.

The sea is the subject. The land is bare paper with a heavy edge, a stroke at a time; the names of the ports run in from the
coast; dots shade the shoals. The lines of three compasses cross the water and stop at every name and shore. The depths are
from a grid made in 2022 and not from a lead line, and the chart says so.

`atlas.toml` says where the depths are from. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/mediterranean_chart.py out/`; it writes `out/mediterranean-chart.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from data_by_hand_kit import Folds, Plate, offset
from engraved_land_kit import GRID, clear_of, ground_under, round_letters
from engraved_sea_kit import Depths, rhumbs, shore_strokes, sounded
from history_kit import dry_plate, graver, plate_mark
from mediterranean_words import ITALIC, ROMAN, named, titled
from painting_kit import paint_from_command
from sea_chart_kit import Chart, compass, degree_border

from pyntpot import atlas, charts
from pyntpot.ink import (
    Looseness,
    Pen,
    blurred,
    box_lines,
    dashes,
    edge_distance,
    redraw_line,
    stipple,
)
from pyntpot.letters import ENGRAVED, Setting

SIZE, HIGH = 3200, 1768
SEED = 1797
DATA = Path(__file__).parent / "data" / "atlas"
FRAME = (150.0, 150.0, 3050.0, 1518.0)
LNGS, LATS = (-6.4, 37.9), (30.0, 46.3)
INK = "#241e19"
#: How far the graver strays from the coast it is given.
HAND = Looseness(sway_px=0.8, sway_cell_px=46, tremor_px=1.3, tremor_cell_px=10, simplify_px=0.8)
#: Water under this many metres is dotted.
SHOAL = 50
#: The size of the figures, in pixels, and the edge of a mask.
FIGURE, HALF = 19.0, 0.5
#: The compasses: where each stands, how large its rose is in pixels, and the point of the 32 that another's line already takes.
#: Each lies on a course from the first, so that one line joins them.
ROSES = (((19.0, 34.4), 96.0, None), ((5.3, 38.95), 0.0, 10), ((30.3, 34.4), 0.0, 24))
#: The middle of the deepest cell of the grid.
DEEPEST = (21.083, 36.55)
#: The box over the Bay of Biscay, which is no part of the sea, and the latitude its scale is for.
BOX, SCALED = (150.0, 150.0, 606.0, 500.0), 38


def the_map() -> atlas.MapPanel:
    """The sea from Gibraltar to Syria inside the frame, where a straight line is a course on one bearing."""
    return atlas.MapPanel.between(FRAME, lngs=LNGS, lats=LATS, projection=atlas.Mercator())


@dataclasses.dataclass(frozen=True, eq=False)
class Ground:
    """What is land under each square of the grid, what is outside the chart, and the shores."""

    dry: np.ndarray
    outside: np.ndarray
    shores: list[np.ndarray]

    @classmethod
    def read(cls, on: atlas.MapPanel) -> "Ground":
        """The land as the chart lays it, its shores a little loosened, as a graver follows a drawing."""
        dry = ground_under(on, (SIZE, HIGH))
        boxed = _within(dry.shape, BOX)
        outside = np.maximum(1 - _within(dry.shape, FRAME), boxed)
        land = atlas.Land(on, coast="hair", borders=None, lakes=False)
        lines = [ln for each in land.drawn(charts.COPPER_ENGRAVING).lines for ln in each.lines]
        loose = [s for n, ln in enumerate(lines) for s in redraw_line(ln, HAND, seed=n)]
        return cls(dry, outside, clear_of(loose, boxed))


def _within(shape: tuple[int, ...], box: tuple[float, float, float, float]) -> np.ndarray:
    """1 in the squares of a box, and 0 round it."""
    left, top, right, foot = (round(side / GRID) for side in box)
    mask = np.zeros(shape, np.float32)
    mask[top:foot, left:right] = 1
    return mask


def crossed(
    plate: Plate, on: atlas.MapPanel, ground: Ground, letters: np.ndarray
) -> tuple[Plate, list[np.ndarray]]:
    """The lines of the compasses, whole and broken by turns, with the rose of the first; and the lines themselves."""
    shore = np.maximum(ground.dry, ground.outside)
    courses: list[np.ndarray] = []
    for (lng, lat), rose, joined in ROSES:
        middle = on.at(lng, lat)[0]
        whole, broken = (
            clear_of(
                rhumbs(middle, shore, [n for n in points if n != joined], start=1.05 * rose),
                letters,
            )
            for points in (range(0, 32, 4), range(2, 32, 4))
        )
        courses += whole + broken
        plate = plate.ink(whole, Pen(width_px=1.7, vary=0.2, skip=0.04, ink=0.85), INK, seed=SEED)
        cut = dashes(broken, pattern_px=(6, 4), vary=0.2, seed=SEED)
        plate = plate.ink(cut, Pen(width_px=1.3, vary=0.2, ink=0.75), INK, seed=SEED)
        if rose:
            fine, heavy = compass(middle, rose)
            near = [line for line in fine if np.hypot(*(line - middle).T).max() < 2 * rose]
            plate = plate.ink(near, dataclasses.replace(graver(1.4), ink=0.8), INK, seed=6)
            plate = plate.ink(heavy, dataclasses.replace(graver(1.7), ink=0.95), INK, seed=7)
    return plate, courses


def edged(plate: Plate, ground: Ground, letters: np.ndarray) -> Plate:
    """The coast and the strokes that make it heavy, none of them among letters."""
    coast = Pen(width_px=2.4, vary=0.25, skip=0.01, ragged_px=0.4, ink=0.96)
    plate = plate.ink(ground.shores, coast, INK, seed=SEED)
    strokes = shore_strokes(ground.shores, ground.dry, seed=SEED)
    kept = [stroke for stroke in strokes if not _touches(stroke, letters)]
    return plate.ink(kept, Pen(width_px=1.9, vary=0.25, ragged_px=0.3, ink=0.96), INK, seed=4)


def soundings(
    on: atlas.MapPanel,
    depths: Depths,
    ground: Ground,
    letters: np.ndarray,
    courses: list[np.ndarray],
) -> list[tuple[np.ndarray, int]]:
    """Where the depths are written, clear of the shore, the names, the compasses and their lines."""
    shore = (edge_distance(ground.dry) > -10 / GRID).astype(np.float32)
    taken = np.maximum.reduce([letters, ground.outside, shore])
    for line in courses:
        steps = np.linspace(line[0], line[-1], int(np.hypot(*(line[-1] - line[0])) / GRID) + 2)
        column, row = np.floor(steps / GRID).astype(int).T
        taken[row, column] = 1
    rows, columns = np.mgrid[0 : taken.shape[0], 0 : taken.shape[1]]
    for (lng, lat), rose, _ in ROSES:
        x, y = on.at(lng, lat)[0] / GRID
        taken[np.hypot(rows - y, columns - x) < (1.55 * rose + 8) / GRID] = 1
    return sounded(on, depths, taken, apart=(32, 54), size=FIGURE, seed=SEED)


def _figure(metres: int, at: np.ndarray, size: float) -> Setting:
    """A depth written on its place."""
    x, y = at
    return Setting(str(metres), size, anchor=(x, y + size / 3), align="middle", face=ITALIC)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Engrave the chart."""
    on = the_map()
    ground = Ground.read(on)
    depths = Depths.read(DATA / "depths-mediterranean.npz")
    names, spots = named(on, ground.shores)
    deepest = int(depths.at(*np.array(DEEPEST)[:, None])[0])
    words = [*names, *titled(FRAME), _figure(deepest, on.at(*DEEPEST)[0], 27)]
    letters = round_letters(words, (SIZE, HIGH), room=4, gap=7).astype(np.float32)
    plate = dry_plate(SIZE, HIGH, scale=size / SIZE, seed=SEED, tint="#efe5cd")
    plate = plate_mark(plate, (40, 36, SIZE - 40, HIGH - 34), seed=SEED)
    plate, courses = crossed(plate, on, ground, letters)
    dots = shoals(on, depths, ground.dry, np.maximum(letters, ground.outside))
    plate = plate.ink(dots, Pen(width_px=1.7, vary=0.3), INK, seed=3)
    plate = edged(plate, ground, letters)
    plate = plate.ink(spots, Pen(width_px=8, vary=0.1), INK, seed=5)
    figures = soundings(on, depths, ground, letters, courses)
    words += [_figure(metres, at, FIGURE) for at, metres in figures]
    plate, scale = scale_bar(plate, on, deepest)
    (west, east), (south, north) = _edges(on)
    chart = Chart(west, east, south, north, FRAME[0], FRAME[2], FRAME[1])
    plate = degree_border(plate, chart, INK, seed=8)
    plate = plate.letter([*words, *scale], dataclasses.replace(ENGRAVED, ink=INK), seed=SEED)
    plate = offset(plate, 0.5, 0.16)
    folds = Folds(across=(0.25, 0.5, 0.75), down=(0.5,), wear=0.8)
    out_dir.mkdir(parents=True, exist_ok=True)
    return plate.age(seed=SEED, folds=folds, toned=0.8).write(out_dir / "mediterranean-chart.png")


def _touches(stroke: np.ndarray, letters: np.ndarray) -> bool:
    """Whether a stroke's inner end is among letters."""
    column, row = np.floor(stroke[1] / GRID).astype(int)
    return bool(letters[row, column] > 0)


def scale_bar(plate: Plate, on: atlas.MapPanel, deepest: int) -> tuple[Plate, list[Setting]]:
    """The box's scale, true at one latitude, and what the figures and the dots are."""
    degree = on.at(1, SCALED)[0, 0] - on.at(0, SCALED)[0, 0]
    hundred = 100 / (111.32 * np.cos(np.radians(SCALED))) * degree
    x, y = (BOX[0] + BOX[2]) / 2 - 2 * hundred, 300.0
    lines = [np.array([(x, y + d), (x + 4 * hundred, y + d)]) for d in (0, 11)]
    lines += [np.array([(x + n * hundred, y - 7), (x + n * hundred, y + 11)]) for n in range(5)]
    filled = [
        np.array([(x + n * hundred, y + d), (x + (n + 1) * hundred, y + d)])
        for n in (0, 2)
        for d in (3, 5.5, 8)
    ]
    plate = plate.ink(box_lines(BOX), graver(2.2), INK, seed=9)
    plate = plate.ink(lines, graver(1.6), INK, seed=10)
    plate = plate.ink(filled, Pen(width_px=2.6, ragged_px=0.3), INK, seed=11)
    middle = (BOX[0] + BOX[2]) / 2
    words = [
        Setting(f"{n * 100}", 20, anchor=(x + n * hundred, y - 15), align="middle", face=ROMAN)
        for n in range(5)
    ]
    rows = (
        ("KILOMETRES", 24, 226, ROMAN),
        (f"in latitude {SCALED}\u00b0", 24, 346, ITALIC),
        ("Depths in metres.", 26, 402, ITALIC),
        (f"Dots: water under {SHOAL}.", 26, 436, ITALIC),
        (f"The deepest is {deepest}.", 26, 470, ITALIC),
    )
    return plate, words + [
        Setting(t, z, anchor=(middle, b), align="middle", face=f, tracking=0.04)
        for t, z, b, f in rows
    ]


def _edges(on: atlas.MapPanel) -> tuple[tuple[float, float], tuple[float, float]]:
    """The west and east and the south and north of the frame, in degrees."""
    left, top, right, foot = FRAME
    lngs, lats = on.read(np.array([(left + 0.01, foot - 0.01), (right - 0.01, top + 0.01)]))
    return (float(lngs[0]), float(lngs[1])), (float(lats[0]), float(lats[1]))


def shoals(
    on: atlas.MapPanel, depths: Depths, dry: np.ndarray, taken: np.ndarray
) -> list[np.ndarray]:
    """The dots that shade shoal water, closest along its outer edge."""
    h, w = dry.shape
    y, x = (np.mgrid[0:h, 0:w] + 0.5) * GRID
    deep = depths.at(*on.read(np.stack([x.ravel(), y.ravel()], 1))).reshape(h, w)
    shoal = ((deep > 0) & (deep < SHOAL)).astype(np.float32)
    shoal = (blurred(shoal, 2.0) > HALF) & (dry < HALF) & (taken < HALF)
    inside = np.asarray(edge_distance(shoal.astype(np.float32))) * GRID
    tone = np.where(shoal, 0.12 + 0.88 * np.exp(-np.maximum(inside, 0) / 9), 0).astype(np.float32)
    return [dot * GRID for dot in stipple(tone, spacing_px=(5 / GRID, 14 / GRID), seed=SEED)]


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
