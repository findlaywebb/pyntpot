"""Africa as land and water alone, in hachures, after the hand atlases that Justus Perthes printed in Gotha.

Adolf Stieler's and August Petermann's sheets, engraved on copper from 1817 on, showed a range as rows of short strokes down
its two sides, with the crest left white. `hatch_rows` lays the rows, on a root of the smoothed heights: over a continent slopes differ too much
for one row to suit them all. Level ground is left bare, and a stroke stops short of every letter. Rivers widen with
the length of water above them. There are no countries.

`atlas.toml` says where the heights are from. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/africa_in_hachures.py out/`; it writes `out/africa-in-hachures.png`.
"""

import dataclasses
from pathlib import Path
from typing import Literal

import numpy as np
from data_by_hand_kit import Folds, Plate, noise
from engraved_land_kit import (
    GRID,
    bow,
    clear_of,
    coast_lines,
    ground_under,
    large,
    round_letters,
    spread,
)
from history_kit import dry_plate, plate_mark
from painting_kit import paint_from_command
from river_kit import rivers_on

from pyntpot import atlas, charts
from pyntpot.ink import (
    Light,
    Pen,
    blurred,
    box_lines,
    edge_distance,
    hatch_rows,
    ink_lines,
    misfit,
    ramp,
    resized,
)
from pyntpot.letters import ENGRAVED, Setting

#: Which end of a word its anchor is.
type Align = Literal["start", "middle", "end"]

SIZE, HIGH = 2600, 3080
SEED = 1850
DATA = Path(__file__).parent / "data" / "atlas"
#: The map's neat line on the sheet, in pixels, and what it has to hold, in degrees.
NEAT = (170.0, 170.0, 2430.0, 2850.0)
LNGS, LATS, MIDDLE = (-18.5, 52.5), (-36.0, 38.5), (17.5, 1.0)
#: The rivers that are drawn: those that begin and end in this box, in degrees.
WATERED = (-18.0, -35.5, 51.5, 33.0)
INK, WATER = "#2a211b", "#33505c"
#: The colourist's three washes: the sea along its shores, land under `LOW_M` metres, and the rest.
SEA, LOWLAND, UPLAND = "#6fa3ab", "#9dae78", "#d9a86c"
LOW_M = 300.0
#: How wide the brush's band of blue is along a shore, in pixels.
TIDE = 27.0
#: The hachures: the smoothing of the heights, in pixels, the row in roots of a metre, and how far apart the strokes stand.
SMOOTH, ROW, APART = 4.5, 2.0, 3.3
#: Ground less steep than this, in metres a kilometre, has no strokes, and a range smaller than this, in pixels across, is left out.
FLAT, SMALL = 3.7, 26.0
#: A mask's edge, and how much of the ground about a place is steep where there is a range.
HALF, MASSED = 0.5, 0.30
LINED = (6.0, 13.0, 21.5, 31.5, 43.0, 56.0)
ROMAN, ITALIC = "engraver-roman", "engraver-italic"
#: Names spread along a line: the name, its size, its face, and places the line passes through.
SPREAD = (
    ("SAHARA", 62, ROMAN, ((-7.5, 25.4), (9.5, 29.4), (27.5, 27.2))),
    ("KALAHARI", 30, ROMAN, ((17.6, -21.6), (20.9, -22.6), (24.6, -22.6))),
    ("ATLAS", 32, ROMAN, ((-3.0, 33.0), (1.4, 34.3), (6.2, 34.9))),
    ("ATLANTIC OCEAN", 56, ITALIC, ((-16.5, 1.5), (-6.5, -4.0), (3.5, -15.5))),
    ("INDIAN OCEAN", 42, ITALIC, ((38.0, -32.6), (44.6, -32.9), (51.0, -30.8))),
    ("MEDITERRANEAN", 32, ITALIC, ((14.8, 34.4), (22.5, 33.8), (31.4, 33.0))),
    ("RED SEA", 24, ITALIC, ((35.7, 25.2), (38.0, 21.2), (40.6, 16.9))),
    ("MADAGASCAR", 28, ROMAN, ((50.4, -17.2), (49.3, -21.2), (47.6, -25.2))),
)
#: Names written level: the name, its size, its face, its place, and which way it runs from there.
LEVEL = (
    ("Ahaggar", 34, ITALIC, (5.4, 21.6), "middle"),
    ("Tibesti", 34, ITALIC, (17.6, 18.6), "middle"),
    ("A\u00efr", 32, ITALIC, (9.8, 18.2), "start"),
    ("Jebel Marra", 30, ITALIC, (24.4, 11.3), "middle"),
    ("Fouta Djallon", 26, ITALIC, (-12.5, 6.7), "end"),
    ("Adamaoua", 28, ITALIC, (12.6, 5.6), "start"),
    ("Bi\u00e9", 28, ITALIC, (16.6, -13.2), "start"),
    ("Virunga", 26, ITALIC, (28.2, -1.6), "end"),
    ("L. Victoria", 26, ITALIC, (32.6, -3.8), "middle"),
    ("Tanganyika", 26, ITALIC, (28.6, -6.4), "end"),
    ("Malawi", 26, ITALIC, (35.4, -12.2), "start"),
    ("Turkana", 24, ITALIC, (36.9, 3.6), "start"),
    ("Tana", 22, ITALIC, (36.8, 11.9), "end"),
    ("Chad", 26, ITALIC, (15.4, 13.2), "start"),
)
#: The rivers' names, along their banks: the name, its size, and places its line passes through.
ALONG = (
    ("Nile", 32, ((30.2, 27.6), (31.0, 26.2), (32.0, 24.8))),
    ("White Nile", 24, ((31.6, 10.6), (31.9, 12.8), (31.9, 15.2))),
    ("Niger", 30, ((-2.2, 17.6), (0.2, 17.4), (1.6, 15.6))),
    ("Benue", 26, ((7.4, 6.8), (8.7, 6.8), (9.9, 7.3))),
    ("Senegal", 24, ((-15.4, 17.2), (-13.4, 16.6), (-12.0, 15.2))),
    ("Chari", 24, ((16.2, 11.4), (17.4, 10.4), (18.6, 9.7))),
    ("Congo", 34, ((18.6, 2.7), (21.0, 3.0), (23.4, 2.5))),
    ("Lualaba", 26, ((25.0, -4.4), (25.0, -2.4), (24.6, -0.4))),
    ("Kasai", 24, ((19.4, -5.8), (20.0, -7.6), (20.5, -9.4))),
    ("Zambezi", 30, ((23.8, -18.7), (25.8, -18.9), (27.8, -18.3))),
    ("Limpopo", 24, ((28.0, -21.6), (29.8, -21.5), (31.4, -21.9))),
    ("Orange", 26, ((17.4, -27.7), (19.2, -27.6), (21.0, -27.7))),
    ("Drakensberg", 30, ((31.3, -32.2), (33.6, -30.0), (34.9, -27.2))),
    ("Okavango", 22, ((17.6, -17.1), (19.6, -17.3), (21.4, -18.0))),
)
#: Summits: name, height in metres, place, where its name stands from it in pixels, and which way it runs.
SUMMITS = (
    ("Kilimanjaro", 5895, (37.35, -3.08), (14, 24), "start"),
    ("Mt Kenya", 5199, (37.3, -0.15), (14, 4), "start"),
    ("Ras Dejen", 4533, (38.37, 13.24), (-14, -6), "end"),
    ("Toubkal", 4165, (-7.92, 31.06), (-8, 34), "end"),
    ("Emi Koussi", 3415, (18.55, 19.79), (12, 10), "start"),
)


def the_map() -> atlas.MapPanel:
    """Africa inside the neat line, with every area as large as it is."""
    return atlas.MapPanel.between(NEAT, lngs=LNGS, lats=LATS, projection=atlas.Azimuthal(MIDDLE))


@dataclasses.dataclass(frozen=True, eq=False)
class Ground:
    """The land under each square of the grid: its height in metres, how much of it is dry, and how much is Africa."""

    height: np.ndarray
    dry: np.ndarray
    africa: np.ndarray
    relief: atlas.Surface

    @classmethod
    def read(cls, on: atlas.MapPanel) -> "Ground":
        """The relief as the map lays it."""
        size = (SIZE, HIGH)
        dry = ground_under(on, size)
        h, w = dry.shape
        y, x = (np.mgrid[0:h, 0:w] + 0.5) * GRID
        with np.load(DATA / "relief-world.npz") as held:
            relief = atlas.Surface.over(tuple(held["box"].tolist()), held["height"].astype(float))
        places = np.stack(on.read(np.stack([x.ravel(), y.ravel()], 1)), 1)
        height = np.nan_to_num(relief.at(places)).reshape(h, w).astype(np.float32)
        sheet = dry_plate(SIZE, HIGH, scale=1 / GRID, seed=SEED, tint="#ffffff").sheet
        return cls(height, dry, on.mask("Africa", sheet) * dry, relief)

    def level(self, kilometre: float) -> np.ndarray:
        """Where there are no strokes: off Africa, on level ground, and on a rise too small to be a range.

        Ground is steep or level beside the country round it, so that a small massif in a plain is seen.
        """
        rise = blurred(np.maximum(self.height, 0), SMOOTH / GRID)
        steep = np.hypot(*np.gradient(rise, GRID / kilometre)).astype(np.float32)
        near, about = blurred(steep, 7 / GRID), blurred(steep, 60 / GRID)
        ragged = 1 + 0.5 * (noise(near.shape, (14 / GRID, 14 / GRID), SEED) - 0.5)
        ranges = near > FLAT * np.clip(0.62 + 0.17 * about, 0.62, 1.5) * ragged
        broad = (
            blurred((ranges & (self.africa > HALF)).astype(np.float32), SMALL / 2 / GRID) > MASSED
        )
        return (~(ranges & broad & (self.africa > HALF))).astype(np.float32)


def named(on: atlas.MapPanel) -> list[Setting]:
    """Every name on the map, in full-size pixels."""
    words: list[Setting] = []
    for text, size, face, through in SPREAD:
        words += spread(
            Setting(text, size, anchor=(0, 0), face=face), on.at(*np.transpose(through))
        )
    for text, size, through in ALONG:
        path = bow(on.at(*np.transpose(through)))
        words.append(Setting(text, size, path=path, align="middle", face=ITALIC, tracking=0.04))
    for text, size, face, (lng, lat), align in LEVEL:
        x, y = on.at(lng, lat)[0]
        words.append(Setting(text, size, anchor=(x, y), align=align, face=face, tracking=0.03))
    for text, metres, (lng, lat), (right, down), align in SUMMITS:
        x, y = on.at(lng, lat)[0]
        words.append(
            Setting(f"{text} {metres:,}", 23, anchor=(x + right, y + down), align=align, face=ROMAN)
        )
    return words


def coloured(plate: Plate, ground: Ground) -> Plate:
    """The three washes, thin, each a little off its edge, before a line is printed over them."""
    k, (h, w) = plate.sheet.scale, plate.shape
    low = ramp(blurred(ground.height, 9 / GRID), LOW_M + 25, LOW_M - 25)
    left, top, right, foot = (round(side / GRID) for side in NEAT)
    inside = np.zeros_like(ground.dry)
    inside[top:foot, left:right] = 1
    off = -np.asarray(edge_distance(large(ground.dry))) * GRID
    reach = TIDE * (0.72 + 0.56 * noise(off.shape, (70 / GRID, 70 / GRID), SEED + 3))
    band = ramp(off - reach, 3, -3) * (0.72 + 0.28 * ramp(off - reach, -9, 0))
    tide = (0.88 * band + 0.12 * ramp(off - reach, 1.2 * TIDE, 0)) * (1 - ground.dry) * inside
    layers = []
    washes = (
        (tide, 0.17, SEA),
        (low * ground.africa, 0.10, LOWLAND),
        ((1 - low) * ground.africa, 0.085, UPLAND),
    )
    for n, (cover, strong, colour) in enumerate(washes):
        laid = np.clip(resized(cover.astype(np.float32), w=w, h=h), 0, 1)
        laid = misfit(laid, miss_px=5.0, scale=k, seed=SEED + n)
        pool = 0.7 + 0.6 * noise((h, w), (210 * k, 260 * k), SEED + 7 * n)
        layers.append((laid * strong * pool, colour, 0.9))
    return plate.paint(layers)


def hatched(plate: Plate, on: atlas.MapPanel, ground: Ground, letters: np.ndarray) -> Plate:
    """The ranges."""
    kilometre = float(np.hypot(*(on.at(18, 2) - on.at(18, 1))[0])) / 111.2
    bare = np.maximum(ground.level(kilometre), letters)
    rise = blurred(np.maximum(ground.height, 0), SMOOTH / GRID)
    rows = hatch_rows(
        np.sqrt(rise + 30),
        row=ROW,
        spacing_px=APART / GRID,
        light=Light(lit=0.27, shaded=0.80),
        bare=bare,
        seed=SEED,
    )
    burin = Pen(width_px=GRID, vary=0.10, ink=0.96, ragged_px=0.2, skip=0.03)
    lines = plate.scaled([line * GRID for line in rows.lines])
    return plate.cover(ink_lines(lines, burin, plate.sheet, seed=SEED, widths=rows.widths), INK)


def watered(plate: Plate, on: atlas.MapPanel, ground: Ground, letters: np.ndarray) -> Plate:
    """The coasts, the lines that follow them out, and the rivers."""
    for n, lines in enumerate(coast_lines(large(ground.dry), NEAT, LINED)):
        pen = Pen(width_px=1.25, vary=0.25, skip=0.07, ragged_px=0.25, ink=0.80 - 0.085 * n)
        plate = plate.ink(clear_of(lines, letters), pen, INK, seed=SEED + n)
    shores = atlas.Land(on, coast="hair", borders=None).drawn(charts.COPPER_ENGRAVING).lines
    coast = Pen(width_px=2.1, vary=0.25, skip=0.02, ragged_px=0.3, ink=0.95)
    plate = plate.ink([line for each in shores for line in each.lines], coast, INK, seed=SEED)
    pieces, widths = [], []
    for river in rivers_on(on, WATERED, ground.relief, least=1.2, most=6.0):
        run = np.append(0, np.cumsum(np.hypot(*np.diff(river.line, axis=0).T)))
        for piece in clear_of([river.line], np.maximum(letters, ground.dry < HALF)):
            near = [int(np.hypot(*(river.line - p).T).argmin()) for p in (piece[0], piece[-1])]
            pieces.append(piece)
            widths.append(
                np.interp(np.linspace(run[near[0]], run[near[1]], len(piece)), run, river.wide)
            )
    pen = Pen(width_px=1.0, vary=0.15, ragged_px=0.3, ink=0.95)
    return plate.cover(
        ink_lines(plate.scaled(pieces), pen, plate.sheet, seed=SEED, widths=widths), INK
    )


def framed(plate: Plate, on: atlas.MapPanel, letters: np.ndarray) -> Plate:
    """The net, faint, and the frame."""
    net = atlas.Graticule(on, every=10, rim=None).drawn(charts.COPPER_ENGRAVING)
    hair = Pen(width_px=1.1, vary=0.2, ink=0.55, skip=0.10, ragged_px=0.25)
    lines = [line for each in net.lines for line in each.lines]
    plate = plate.ink(clear_of(lines, letters), hair, INK, seed=SEED)
    fine, heavy = (dataclasses.replace(Pen.ruling(w), dip_px=0) for w in (1.7, 6.0))
    plate = plate.ink([*box_lines(NEAT), *box_lines(NEAT, -40)], fine, INK, seed=SEED)
    return plate.ink(box_lines(NEAT, -52), heavy, INK, seed=SEED + 1)


def degrees(on: atlas.MapPanel) -> list[Setting]:
    """The figures of the net in the frame, where each meridian and parallel leaves the map."""
    left, top, right, foot = NEAT
    words: list[Setting] = []
    for y, base in ((top + 1, top - 11), (foot - 1, foot + 29)):
        x = np.arange(left + 1, right, 1.0)
        lngs, _ = on.read(np.stack([x, np.full(len(x), y)], 1))
        words += [_figure(f"{abs(ten)}", (x[n], base)) for ten, n in _tens(lngs)]
    for x, middle in ((left + 1, left - 20), (right - 1, right + 20)):
        y = np.arange(top + 1, foot, 1.0)
        _, lats = on.read(np.stack([np.full(len(y), x), y], 1))
        words += [_figure(f"{abs(ten)}", (middle, y[n] + 8)) for ten, n in _tens(lats)]
    return words


def _tens(along: np.ndarray) -> list[tuple[int, int]]:
    """Each ten degrees that a row of them passes, and where."""
    whole = np.floor(along / 10)
    return [(round(along[n] / 10) * 10, int(n)) for n in np.flatnonzero(np.diff(whole))]


def _figure(text: str, at: tuple[float, float]) -> Setting:
    """A figure in the frame."""
    return Setting(text, 22, anchor=(float(at[0]), float(at[1])), align="middle", face=ROMAN)


def titled() -> list[Setting]:
    """The title in the empty sea, and the notes under the map."""
    middle = 610.0
    rows = (
        ("AFRICA", 132, 2275, ROMAN, 0.14),
        ("its mountains and its waters", 46, 2350, ITALIC, 0.02),
        ("after the hand atlases of Gotha", 34, 2420, ITALIC, 0.02),
    )
    words = [
        Setting(text, size, anchor=(middle, y), align="middle", face=face, tracking=wide)
        for text, size, y, face, wide in rows
    ]
    foot = NEAT[3] + 102
    said: tuple[tuple[float, float, Align, str], ...] = (
        (
            NEAT[0],
            foot,
            "start",
            "Heights in metres. Green, land under 300 metres; buff, land over it.",
        ),
        (NEAT[0], foot + 42, "start", "A river is drawn thicker the farther its water has come."),
        (NEAT[2], foot, "end", "Relief: NOAA, ETOPO 2022. Coasts and rivers: Natural Earth."),
        (NEAT[2], foot + 42, "end", "Drawn in 2026."),
    )
    return words + [
        Setting(text, 28, anchor=(x, y), align=side, face=ITALIC) for x, y, side, text in said
    ]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Engrave the map and colour it."""
    on = the_map()
    ground = Ground.read(on)
    words = [*named(on), *titled()]
    letters = round_letters(words, (SIZE, HIGH)).astype(np.float32)
    plate = dry_plate(SIZE, HIGH, scale=size / SIZE, seed=SEED, tint="#f3ead6")
    plate = plate_mark(plate, (56, 52, SIZE - 56, HIGH - 48), seed=SEED)
    plate = coloured(plate, ground)
    plate = framed(plate, on, letters)
    plate = watered(plate, on, ground, letters)
    plate = hatched(plate, on, ground, letters)
    summits = [on.at(lng, lat) for _, _, (lng, lat), *_ in SUMMITS]
    plate = plate.ink(summits, Pen(width_px=7.5), INK, seed=SEED)
    plate = plate.letter([*words, *degrees(on)], ENGRAVED, seed=SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    folds = Folds(across=(0.5,), down=(), wear=0.5)
    return plate.age(seed=SEED, folds=folds, toned=0.6).write(out_dir / "africa-in-hachures.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
