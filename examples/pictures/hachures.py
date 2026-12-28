"""Yr Wyddfa in hachures, as a sheet of Guillaume-Henri Dufour's survey of Switzerland would have cut it.

Before contours, maps showed hills by strokes that run straight down the fall. On Dufour's sheets, engraved from 1845 to 1864,
they stand in rows, each between two heights: short where the ground is steep and long where it is gentle, and heavier on the
sides away from a light in the north-west. Crests and valley floors are left white. `hatch_rows` lays the rows. They stop round
each letter of a name, as an engraver's do, so that nothing is boxed in.

The heights are NASA's, one every arc second. They hold Llyn Llydaw dead level; the smaller lakes are lost in the radar's own
roughness and are not drawn, so Glaslyn is only a white hollow. `showpieces.toml` says where they are from. It takes `size=`, the picture's
width in pixels. Run it with `uv run python examples/pictures/hachures.py out/`; it writes `out/hachures.png`.
"""

import dataclasses
import math
from pathlib import Path

import numpy as np
from contour_kit import level_lines
from data_by_hand_kit import Folds, Plate, noise
from history_kit import dry_plate, plate_mark
from painting_kit import paint_from_command

from pyntpot.ink import (
    Pen,
    Sheet,
    blurred,
    box_lines,
    edge_distance,
    hatch_rows,
    ink_lines,
    misfit,
    ramp,
    resized,
)
from pyntpot.letters import ENGRAVED, Setting, lettering_density, measure_setting, scale_bar

SIZE, HIGH = 3000, 2440
SEED = 1845
DATA = Path(__file__).parent / "data" / "yr-wyddfa.npz"
#: The map's left and top, and how wide it is, in full-size pixels; and how many of them a cell of its own grid is.
LEFT, TOP, WIDE = 200.0, 220.0, 2600.0
GRID = 2.0
#: Metres in a degree of latitude.
DEGREE_M = 111_320.0
#: The height between a row's two edges, in metres, and how far apart the strokes stand where it is steep, in pixels.
ROW_M, APART = 30.0, 4.5
#: Ground flatter than this is left bare: four degrees.
FLAT = 0.07
#: How far a crest stands over the ground some 60 metres about it, in metres, where it is left white on its lit side.
CREST_M = 8.5
INK, WATER, RIPPLE = "#2b211a", "#4c9296", "#2f565a"
#: The height of the lake's surface as the radar has it, and how near to it is level, in metres.
LAKE_M, LEVEL_M = 432, 0.5
#: How far from the shore each line of the water is, in pixels.
LINED = (6.0, 13.0, 21.5, 32.0, 44.0, 58.0)
#: How far the strokes keep from a letter, and half the widest gap between two letters that is left clear, in pixels: a stroke in
#: it would read as a hyphen.
ROOM, GAP = 6.0, 16.0
#: A mask's edge, and the ink at which a letter begins.
HALF, INKED = 0.5, 0.3
ROMAN, ITALIC = "engraver-roman", "engraver-italic"
#: The summits: name, height in metres as surveyed, latitude and longitude, the name's place from the summit and its size, in pixels.
SUMMITS = (
    ("Yr Wyddfa", 1085, 53.0684, -4.0767, (-26, 40), 66, ROMAN),
    ("Garnedd Ugain", 1065, 53.0756, -4.0756, (-30, -20), 46, ITALIC),
    ("Crib Goch", 923, 53.0762, -4.0551, (22, -34), 46, ITALIC),
    ("Glyder Fawr", 1001, 53.1013, -4.0290, (-30, -20), 48, ITALIC),
    ("Moel Cynghorion", 674, 53.0858, -4.1121, (-24, -10), 40, ITALIC),
    ("Llechog", 720, 53.0900, -4.0828, (-22, 12), 38, ITALIC),
)
#: The hollows, the village and the lake: name, latitude and longitude of its middle, and size.
PLACES = (
    ("Cwm Brwynog", 53.0917, -4.1000, 36, ITALIC),
    ("Cwm Glas", 53.0803, -4.0625, 36, ITALIC),
    ("Cwm Clogwyn", 53.0703, -4.0965, 36, ITALIC),
    ("Cwm Dyli", 53.0655, -4.0290, 36, ITALIC),
    ("Nant Peris", 53.1038, -4.0832, 38, ROMAN),
    ("Llyn Llydaw", 53.0632, -4.0445, 42, ITALIC),
)


@dataclasses.dataclass(frozen=True, eq=False)
class Hill:
    """The ground, one value a cell of the map's grid, and where the map lies on the sheet.

    `right` and `down` are how fast it rises each way, metre for metre, `lake` is where it is dead level at the lake's height,
    and `metres` is the ground a full-size pixel covers.
    """

    box: tuple[float, ...]
    height: np.ndarray
    right: np.ndarray
    down: np.ndarray
    lake: np.ndarray
    metres: float

    @classmethod
    def read(cls) -> "Hill":
        """The hill, as wide as `WIDE`."""
        with np.load(DATA) as data:
            table, box = data["height"].astype(np.float32), tuple(float(v) for v in data["box"])
        south, west, north, east = box
        across = (east - west) * math.cos(math.radians((south + north) / 2))
        w = round(WIDE / GRID)
        height = resized(table, w=w, h=round(w * (north - south) / across))
        level = blurred((np.abs(height - LAKE_M) < LEVEL_M).astype(np.float32), 4)
        lake = level * (blurred(level, 18) > HALF / 2)
        metres = across * DEGREE_M / WIDE
        # The radar's cells are six or seven pixels across: this takes their corners off.
        height = blurred(height, 3)
        down, right = np.gradient(height, metres * GRID)
        return cls(box, height, right, down, lake, metres)

    @property
    def foot(self) -> float:
        """The map's lower edge on the sheet, in full-size pixels."""
        return TOP + len(self.height) * GRID

    def at(self, lat: float, lon: float) -> tuple[float, float]:
        """A latitude and longitude on the sheet, in full-size pixels."""
        south, west, north, east = self.box
        x = LEFT + (lon - west) / (east - west) * WIDE
        return x, TOP + (north - lat) / (north - south) * (self.foot - TOP)

    def steep(self) -> np.ndarray:
        """The slope, as a rise over a run."""
        return np.hypot(self.right, self.down)

    def shade(self) -> np.ndarray:
        """How far the ground is turned from a light in the north-west: 0 where it faces it, 1 where it faces away."""
        facing = (self.right + self.down) / math.sqrt(2) / np.maximum(self.steep(), 1e-6)
        return np.clip((1 - facing) / 2, 0, 1)

    def bare(self) -> np.ndarray:
        """Where the ground itself has no strokes: the lake, the level, and the lit side of a crest, whose edge is ragged."""
        steep, about = self.steep(), 40 / GRID
        broad = np.hypot(blurred(self.right, about), blurred(self.down, about))
        broad += 0.5 * blurred(steep, about) * (steep > 2.5 * FLAT)
        level = (np.minimum(steep, broad) < FLAT).astype(np.float32)
        stands = self.height - blurred(self.height, 20 / GRID)
        crest = ramp(stands, 0.4 * CREST_M, 1.6 * CREST_M) * (1 - ramp(self.shade(), 0.45, 0.62))
        crest += 0.5 * (noise(crest.shape, (9 / GRID, 9 / GRID), SEED) - HALF) * (crest > 0)
        return np.maximum(np.maximum(level, crest), blurred(self.lake, 1) > INKED)


def names(hill: Hill) -> list[Setting]:
    """What is lettered on the ground: the summits, each with its height, the hollows, the village and the lake."""
    out = []
    for text, metres, lat, lon, (right, down), size, face in SUMMITS:
        x, y = hill.at(lat, lon)
        x, y, gap = x + right, y + down, 0.30 * size
        word = Setting(text, size, anchor=(x, y), face=face)
        figure = Setting(str(metres), 0.6 * size + 5, anchor=(x, y), face=ROMAN)
        long, after = measure_setting(word)[0] + gap, measure_setting(figure)[0]
        # A name to the left of its summit ends there, with its height.
        start = x if right > 0 else x - long - after
        out.append(dataclasses.replace(word, anchor=(start, y)))
        out.append(dataclasses.replace(figure, anchor=(start + long, y)))
    for text, lat, lon, size, face in PLACES:
        spaced = 0.0 if text.startswith("Llyn") else 0.06
        word = Setting(text, size, anchor=hill.at(lat, lon), align="middle", tracking=spaced)
        out.append(dataclasses.replace(word, face=face))
    return out


def round_letters(words: list[Setting], shape: tuple[int, int]) -> np.ndarray:
    """The ground within `ROOM` of a letter or in a gap between two, a cell of the map's grid each, which an engraver leaves clear."""
    h, w = shape
    sheet = Sheet(w=w, h=h, gran_px=3.0, seed=SEED, scale=1 / GRID)
    placed = []
    for word in words:
        x, y = word.anchor or (LEFT, TOP)
        at = ((x - LEFT) / GRID, (y - TOP) / GRID)
        placed.append(dataclasses.replace(word, size=word.size / GRID, anchor=at))
    letters = lettering_density(placed, sheet, ENGRAVED, seed=SEED) > INKED
    near = edge_distance(letters.astype(np.float32)) > -(ROOM + GAP) / GRID
    return edge_distance(near.astype(np.float32)) > GAP / GRID


def engraved(plate: Plate, hill: Hill, words: list[Setting]) -> Plate:
    """The hachures, all in one bite of the acid, and a point on each summit."""
    bare = np.maximum(hill.bare(), round_letters(words, hill.height.shape))
    rows = hatch_rows(hill.height, row=ROW_M, spacing_px=APART / GRID, bare=bare, seed=SEED)
    lines = plate.scaled([line * GRID + np.array([LEFT, TOP]) for line in rows.lines])
    burin = Pen(width_px=GRID, vary=0.10, ink=0.96, ragged_px=0.25, skip=0.03)
    ink = ink_lines(lines, burin, plate.sheet, seed=SEED, widths=rows.widths)
    plate = plate.cover(ink, INK)
    points = [np.array([hill.at(lat, lon)]) for _, _, lat, lon, *_ in SUMMITS]
    return plate.ink(points, Pen(width_px=9.5), INK, seed=SEED)


def watered(plate: Plate, hill: Hill) -> Plate:
    """The lake: a thin tint that misses the shore a little, the shore, and lines that follow it out, each paler."""
    top, left = round(TOP / GRID), round(LEFT / GRID)
    whole = np.zeros((round(HIGH / GRID), round(SIZE / GRID)), np.float32)
    whole[top : top + hill.lake.shape[0], left : left + hill.lake.shape[1]] = hill.lake
    sheet = plate.sheet
    cover = np.clip((resized(whole, w=sheet.w, h=sheet.h) - HALF) * 6 + HALF, 0, 1)
    tint = misfit(cover, miss_px=2.5, scale=sheet.scale, seed=SEED)
    plate = plate.paint([(tint * 0.08, WATER, 0.9)])
    away = blurred(edge_distance(hill.lake) * GRID, 2)
    for n, off in enumerate((0.0, *LINED)):
        lines = [(line + HALF) * GRID + np.array([LEFT, TOP]) for line in level_lines(away, off)]
        lines = [line for line in lines if len(line) > 30]  # noqa: PLR2004 - a shred of a line
        pen = Pen(width_px=1.35, vary=0.25, skip=0.06, ragged_px=0.25, ink=0.88 - 0.07 * n)
        if n == 0:
            pen = dataclasses.replace(pen, width_px=2.2)
        plate = plate.ink(lines, pen, RIPPLE if n else INK, seed=SEED + n)
    return plate


def graduated(plate: Plate, hill: Hill) -> tuple[Plate, list[Setting]]:
    """The neat line, a ladder of ten seconds to a cell round it, the minutes and their figures, and the frame."""
    south, west, north, east = hill.box
    neat, deep = (LEFT, TOP, LEFT + WIDE, hill.foot), 11.0
    lines, bars = [*box_lines(neat), *box_lines(neat, -deep)], []
    words: list[Setting] = []
    for edge, out in ((north, (0, -1)), (south, (0, 1)), (west, (-1, 0)), (east, (1, 0))):
        level, away = out[0] == 0, np.array(out, float)
        low, high = (west, east) if level else (south, north)
        tens = np.arange(math.ceil(low * 360 - 1e-6), math.floor(high * 360 + 1e-6) + 1)
        spots = np.array(
            [hill.at(edge, t / 360) if level else hill.at(t / 360, edge) for t in tens]
        )
        minutes = tens % 6 == 0
        lines += [
            np.stack([p, p + away * (30 if whole else deep)])
            for p, whole in zip(spots, minutes, strict=True)
        ]
        # Each black cell is filled by three strokes side by side, so that its ends are square.
        cells = np.stack([spots[:-1], spots[1:]], 1)[tens[:-1] % 2 == 0]
        bars += [cell + away * deep * part for cell in cells for part in (0.24, 0.5, 0.76)]
        words += [
            _figure(t, p, away, last=t in (tens[minutes][0], tens[minutes][-1]))
            for t, p in zip(tens[minutes], spots[minutes], strict=True)
        ]
    fine = dataclasses.replace(Pen.ruling(1.7), skip=0.05, dip_px=0)
    heavy = dataclasses.replace(Pen.ruling(5.5), skip=0.03, dip_px=0)
    plate = plate.ink(bars, Pen(width_px=0.34 * deep, vary=0.05, ragged_px=0.25), INK, seed=SEED)
    plate = plate.ink([*lines, *box_lines(neat, -76)], fine, INK, seed=SEED + 1)
    return plate.ink(box_lines(neat, -84), heavy, INK, seed=SEED + 2), words


def _figure(ten: int, spot: np.ndarray, away: np.ndarray, *, last: bool) -> Setting:
    """A minute's figures outside its tick, with the quarter it is in at each end of a side."""
    whole, part = divmod(abs(int(ten)) // 6, 60)
    level = away[0] == 0
    text = f"{whole}\u00b0 {part}\u2032" + ((" W." if level else " N.") if last else "")
    # Up the sides they are read from the right, as the sheet is turned.
    x, y = spot + away * (47 + 9 * (away.sum() > 0) - 9 * (away.sum() < 0))
    figure = Setting(text, 26, anchor=(float(x), float(y)), align="middle", face=ROMAN)
    if level:
        return figure
    path = ((float(x), float(y) + 80), (float(x), float(y) - 80))
    return dataclasses.replace(figure, anchor=None, path=path)


def margin(plate: Plate, hill: Hill) -> tuple[Plate, list[Setting]]:
    """The title over the map, and under it a scale in kilometres and what the strokes and the figures say."""
    middle, km = LEFT + WIDE / 2, 1000 / hill.metres
    bar = scale_bar(
        [(0, "0"), (km, "1"), (2 * km, "2 kilometres")],
        (middle - km, hill.foot + 160),
        Setting("", 28, anchor=(0, 0), face=ROMAN),
        ticks_at=[n * km / 2 for n in range(5)],
        height_px=9,
    )
    plate = plate.ink(bar.lines, dataclasses.replace(Pen.ruling(1.8), dip_px=0), INK, seed=SEED)
    plate = plate.ink(bar.fill, Pen(width_px=2.4), INK, seed=SEED)
    title = Setting("YR WYDDFA", 68, anchor=(middle, TOP - 110), align="middle", tracking=0.20)
    said = [
        ("A row of strokes to every 30 metres of height,", LEFT - 84, 146),
        ("each straight down the fall. Light from the north-west.", LEFT - 84, 184),
        ("Heights by radar from space, one to a second of arc.", LEFT + WIDE + 84, 146),
        ("Summits as surveyed, in metres above the sea.", LEFT + WIDE + 84, 184),
    ]
    notes = [
        Setting(
            text,
            30,
            anchor=(x, hill.foot + under),
            align="start" if x < middle else "end",
            face=ITALIC,
        )
        for text, x, under in said
    ]
    return plate, [dataclasses.replace(title, face=ROMAN), *notes, *bar.words]


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Engrave the sheet."""
    hill = Hill.read()
    plate = dry_plate(SIZE, HIGH, scale=size / SIZE, seed=SEED, tint="#f3ead5")
    plate = plate_mark(plate, (52, 44, SIZE - 52, HIGH - 40), seed=SEED)
    words = names(hill)
    plate = engraved(watered(plate, hill), hill, words)
    plate, figures = graduated(plate, hill)
    plate, said = margin(plate, hill)
    plate = plate.letter([*words, *figures, *said], ENGRAVED, seed=SEED)
    folds = Folds(across=(), down=(0.5,), wear=0.6)
    return plate.age(seed=SEED, folds=folds, toned=0.6).write(out_dir / "hachures.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
