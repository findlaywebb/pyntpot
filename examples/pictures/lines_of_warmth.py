"""Lines of equal warmth, after the chart of isothermal lines that Alexander von Humboldt published in 1817.

His was the first chart to join places that are equally warm: a net of ruled lines, a few heavy curves, and no coast. This one is as bare, with
the warmth of 1990 to 2019. The small rings are his own points, which he gave in print beside the chart. The lines are smoothed and
brought down to the level of the sea, as he did, so that a mountain does not bend them.

The net is squares stretched to be true at 55 degrees north, which no projection of `pyntpot.atlas` is, so `Net` is one of our own.
`atlas.toml` says where the warmth is from. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/lines_of_warmth.py out/`; it writes `out/lines-of-warmth.png`.
"""

import dataclasses
import json
import logging
import math
from pathlib import Path
from typing import Literal

import numpy as np
from data_by_hand_kit import Folds, Plate
from engraved_map_kit import swelled
from history_kit import runs_outside
from painting_kit import paint_from_command

from pyntpot import atlas, charts
from pyntpot.ink import Pen
from pyntpot.letters import Setting, measure_setting

logger = logging.getLogger(__name__)

#: Places on the sheet that a line stops short of, and how short, in pixels; and which end of a word its anchor is.
type Gaps = list[tuple[np.ndarray, float]]
type Align = Literal["start", "middle", "end"]

SIZE, HIGH = 3000, 2000
SEED = 1817
DATA = Path(__file__).parent / "data" / "atlas"
#: The chart's edges, in degrees, and its box on the sheet, in pixels.
WEST, EAST, SOUTH, NORTH = -140.0, 150.0, 10.0, 80.0
LEFT, TOP, RIGHT = 300.0, 520.0, 2700.0
#: The latitude at which the net is true.
TRUE_AT = 55.0
#: How much cooler it is for each metre of height, in degrees, and how far the lines are smoothed, in pixels.
LAPSE, SMOOTH_PX = 0.0055, 16.0
#: The warmth that each line stands for, in degrees Celsius.
LEVELS = (-10, -5, 0, 5, 10, 15, 20, 25)
#: Humboldt's five lines, which are the heavy ones.
HIS = (0, 5, 10, 15, 20)
#: Where the figures of each line stand in it, in degrees of longitude.
FIGURED = {
    -10: (-106, 100),
    -5: (-122, 80),
    0: (-24, 84),
    5: (-108, -20, 80),
    10: (-34, 90),
    15: (-42, 86),
    20: (-44, 74),
    25: (-60, 118),
}
#: Paris, in degrees east of Greenwich.
PARIS = 2.337
#: Places on the lines: name, longitude, latitude, where its name stands from it and on which side of it the figures are, and how far
#: they are pushed off that, right and down, in pixels.
PLACES = (
    ("Goose Bay", -60.3, 53.3, (-16, -20), "end", (5, 14)),
    ("Bear Island", 19.0, 74.5, (-16, 38), "end", (0, 38)),
    ("St John's", -52.7, 47.56, (-12, -24), "end", (0, 0)),
    ("Bodø", 14.4, 67.28, (-52, 24), "end", None),
    ("Nootka", -126.6, 49.6, (-2, 48), "middle", None),
    ("Boston", -71.06, 42.36, (-14, -28), "end", (0, -9)),
    ("Berlin", 13.4, 52.5, (16, -20), "start", (0, 0)),
    ("Hakodate", 140.7, 41.8, (-8, 48), "end", (0, 0)),
)
#: How large a town's name is and the figures beside it, in pixels.
NAMED, SEASONED = 33, 23
CREDIT = (
    "Contains modified Copernicus Climate Change Service information 2026. Neither the European Commission nor ECMWF is responsible "
    "for any use that may be made of the information it contains."
)
BURIN = Pen(width_px=4.4, vary=0.12, ink=0.95, ragged_px=0.35, skip=0.03)
LIGHT = Pen(width_px=2.2, vary=0.20, lift_px=70, lift_to=0.4, ink=0.88, ragged_px=0.35, skip=0.03)
HAIR = Pen(width_px=1.4, vary=0.2, lift_px=24, lift_to=0.5, ink=0.72, skip=0.10, ragged_px=0.3)
#: How large his points' rings are, in pixels.
RING = 8.5
ROMAN, ITALIC = "engraver-roman", "engraver-italic"


@dataclasses.dataclass(frozen=True)
class Net:
    """The Earth as a net of oblongs, longitude across and latitude up, true to shape at `TRUE_AT`."""

    middle_lng: float

    @property
    def edge(self) -> atlas.Seam:
        """The meridian opposite the middle one."""
        return atlas.Seam(self.middle_lng)

    def plane(self, turned: np.ndarray) -> np.ndarray:
        """Where places fall."""
        return turned * np.array([math.cos(math.radians(TRUE_AT)), 1.0])

    def globe(self, flat: np.ndarray) -> np.ndarray:
        """What `plane` undoes."""
        return flat / np.array([math.cos(math.radians(TRUE_AT)), 1.0])


def the_map() -> atlas.MapPanel:
    """The chart on the sheet, as tall as the net makes it."""
    each = (RIGHT - LEFT) / (EAST - WEST)
    foot = TOP + (NORTH - SOUTH) * each / math.cos(math.radians(TRUE_AT))
    box = (LEFT, TOP, RIGHT, foot)
    net = Net((WEST + EAST) / 2)
    return atlas.MapPanel.between(box, lngs=(WEST, EAST), lats=(SOUTH, NORTH), projection=net)


@dataclasses.dataclass(frozen=True, eq=False)
class Warmth:
    """The mean warmth of the year, of January and of July, all at the level of the sea."""

    year: atlas.Surface
    january: atlas.Surface
    july: atlas.Surface

    @classmethod
    def read(cls) -> "Warmth":
        """The three, each cell raised by what its mean height had cooled it."""
        with np.load(DATA / "warmth.npz") as held, np.load(DATA / "relief-world.npz") as relief:
            lngs, lats = held["lon"].astype(float), held["lat"].astype(float)
            months = [held[name] / 10 for name in ("year", "january", "july")]
            land = np.maximum(relief["height"].astype(float), 0)
            ground = atlas.Surface.over(tuple(relief["box"].tolist()), land)
        lng, lat = np.meshgrid(lngs, lats)
        steps = np.linspace(-0.28, 0.28, 5)
        height = np.mean(
            [
                ground.at(np.stack([(lng + a).ravel(), np.clip(lat + b, -90, 90).ravel()], 1))
                for a in steps
                for b in steps
            ],
            axis=0,
        ).reshape(lng.shape)
        return cls(*(atlas.Surface(month + LAPSE * height, lngs, lats) for month in months))


def ring(middle: np.ndarray, radius: float) -> np.ndarray:
    """A small circle, its ends a little past one another as a hand leaves them."""
    turn = np.linspace(-0.3, 2 * np.pi, 28)
    return middle + radius * np.stack([np.cos(turn), np.sin(turn)], 1)


def signed(value: float) -> str:
    """A whole number of degrees, with a true minus."""
    return f"{round(value):d}".replace("-", "\u2212")


def season(at: tuple[float, float], january: float, july: float) -> charts.Drawn:
    """The warmth of January over that of July, as Humboldt set winter over summer."""
    x, y = at
    words = [
        Setting(signed(each), SEASONED, anchor=(x, y + down), align="middle", face=ROMAN)
        for each, down in ((january, -6), (july, 21))
    ]
    bar = np.array([(x - 16, y), (x + 16, y)])
    return charts.Drawn(lines=[charts.Inked([bar], "fine", "exact")], words=words)


def places(on: atlas.MapPanel, warmth: Warmth) -> list[charts.Drawn]:
    """The towns on the lines: a dot, a name, and January over July beside the name or under it."""
    out = []
    for name, lng, lat, (right, down), align, push in PLACES:
        x, y = on.at(lng, lat)[0]
        word = Setting(name, NAMED, anchor=(x + right, y + down), align=align, face=ITALIC)
        january, july = (float(each.at([(lng, lat)])[0]) for each in (warmth.january, warmth.july))
        half = measure_setting(word)[0] / 2
        middle = right + {"start": half, "end": -half, "middle": 0.0}[align]
        if push is None:
            at = (x + middle, y + down + 36)
        else:
            figures = [
                Setting(signed(each), SEASONED, anchor=(0, 0), face=ROMAN)
                for each in (january, july)
            ]
            off = half + 14 + max(16.0, *(measure_setting(each)[0] / 2 for each in figures))
            side = off if align == "start" else -off
            at = (x + middle + side + push[0], y + down - 0.3 * NAMED + push[1])
        out.append(season(at, january, july))
        dot = charts.Inked([np.array([(x, y)])], Pen(width_px=11), "exact")
        out.append(charts.Drawn(lines=[dot], words=[word]))
        logger.info("%s: %.1f through the year", name, float(warmth.year.at([(lng, lat)])[0]))
    return out


def curves(on: atlas.MapPanel, lines: atlas.Isolines) -> charts.Drawn:
    """The lines, heavy where Humboldt had one, and what each stands for in gaps of it."""
    inked, words = [], []
    for level, found in zip(LEVELS, lines.lines, strict=True):
        size, pen = (38, BURIN) if level in HIS else (30, LIGHT)
        gaps: Gaps = []
        for lng in FIGURED[level]:
            word = figure(found, float(on.at(lng, 45)[0, 0]), f"{signed(level)}°", size)
            words.append(word)
            gaps.append(
                (
                    np.mean(word.path or (), axis=0),
                    measure_setting(word)[0] / 2 + (9 if level >= 0 else 22),
                )
            )

        def in_a_gap(x: np.ndarray, y: np.ndarray, gaps: Gaps = gaps) -> np.ndarray:
            return np.any([np.hypot(x - at[0], y - at[1]) < room for at, room in gaps], axis=0)

        kept = [piece for line in found for piece in runs_outside(line, in_a_gap, step=4.0)]
        if level in HIS:
            cuts, widths = swelled(kept, seed=SEED + level)
            inked.append(charts.Inked(cuts, pen, "exact", widths=widths))
        else:
            inked.append(charts.Inked(kept, pen, "free"))
    return charts.Drawn(lines=inked, words=words)


def figure(lines: list[np.ndarray], x: float, text: str, size: float) -> Setting:
    """A line's figure in a gap of it at an x of the sheet, upright to it."""
    line = min(lines, key=lambda line: float(np.abs(line[:, 0] - x).min()))
    n = int(np.argmin(np.abs(line[:, 0] - x)))
    a, b = line[max(n - 16, 0)], line[min(n + 16, len(line) - 1)]
    way = (b - a) / np.hypot(*(b - a)) * np.sign(b[0] - a[0])
    foot = line[n] + 0.33 * size * np.array([-way[1], way[0]])
    path = np.stack([foot - way * 3 * size, foot + way * 3 * size])
    return Setting(text, size, path=path, align="middle", face=ROMAN)


def his_points(on: atlas.MapPanel, lines: atlas.Isolines) -> charts.Drawn:
    """A ring at each point Humboldt gave, and a thin stroke from it due north or south to where that line runs now."""
    rings, stems, north = [], [], 0
    for point in json.loads((DATA / "humboldt.json").read_text(encoding="utf-8"))["points"]:
        today = lines.lines[LEVELS.index(point["line"])]
        x, y = on.at(point["from_paris"] + PARIS, point["lat"])[0]
        now = min((row for line in today for row in meets(line, x)), key=lambda row: abs(row - y))
        north += now < y
        rings.append(ring(np.array([x, y]), RING))
        if abs(now - y) > RING:
            stems.append(np.array([(x, y + math.copysign(RING, now - y)), (x, now)]))
    logger.info("today's lines are north of %d of %d points", north, len(rings))
    small = Pen(width_px=2.4, vary=0.25, ink=0.95, ragged_px=0.3)
    stem = Pen(width_px=1.8, vary=0.2, lift_px=30, lift_to=0.5, ink=0.85)
    inked = [
        charts.Inked(rings, small, "exact"),
        charts.Inked(stems, stem, "exact", gives_way=True),
    ]
    return charts.Drawn(lines=inked, clear=rings)


def meets(line: np.ndarray, x: float) -> np.ndarray:
    """Where a line crosses an upright one: how far down the sheet each time."""
    n = np.flatnonzero((line[:-1, 0] < x) != (line[1:, 0] < x))
    before, after = line[n], line[n + 1]
    share = (x - before[:, 0]) / (after[:, 0] - before[:, 0])
    return before[:, 1] + share * (after[:, 1] - before[:, 1])


def coast(on: atlas.MapPanel) -> charts.Drawn:
    """The coasts of what is large, in dots so fine that they are seen last."""
    drawn = atlas.Land(on, coast="hair", borders=None, lakes=False).drawn(charts.COPPER_ENGRAVING)
    lines = [line for each in drawn.lines for line in each.lines]
    lines = [line for line in lines if np.ptp(line, axis=0).max() > 90]  # noqa: PLR2004
    pen = Pen(width_px=1.7, ink=0.62)
    return charts.Drawn(
        lines=[charts.Inked(lines, pen, "exact", gives_way=True, dash_px=(1.0, 5.0))]
    )


def net(on: atlas.MapPanel) -> list[charts.ChartPart]:
    """The ruled net, the neat line round it and the figures of its degrees."""
    left, top, right, foot = on.box
    words = []
    for lng in range(math.ceil(WEST / 20) * 20, int(EAST) + 1, 20):
        x = float(on.at(lng, 45)[0, 0])
        text = f"{abs(lng)}" + ("" if lng == 0 else " W" if lng < 0 else " E")
        words += [
            Setting(text, 26, anchor=(x, y), align="middle", face=ROMAN)
            for y in (top - 34, foot + 52)
        ]
    for lat in range(20, int(NORTH), 10):
        y = float(on.at(0, lat)[0, 1]) + 9
        words += [
            Setting(f"{lat}", 26, anchor=(x, y), align=align, face=ROMAN)
            for x, align in ((left - 30, "end"), (right + 30, "start"))
        ]
    grid = atlas.Graticule(on, every=10, pen=HAIR, rim=None)
    return [
        grid,
        charts.Frame((left - 18, top - 18, right + 18, foot + 18)),
        charts.Drawn(words=words),
    ]


def lettered(on: atlas.MapPanel) -> charts.Drawn:
    """The title over the chart, and under it what the lines, the figures and the rings are."""
    middle, foot = SIZE / 2, on.box[3]
    words = [
        Setting(
            "LINES OF EQUAL WARMTH",
            74,
            anchor=(middle, 230),
            align="middle",
            tracking=0.16,
            face=ROMAN,
        ),
        Setting(
            "the mean of thirty years, 1990 to 2019",
            48,
            anchor=(middle, 306),
            align="middle",
            face=ITALIC,
        ),
        Setting(
            "after the chart of isothermal lines by Alexander von Humboldt, 1817",
            38,
            anchor=(middle, 372),
            align="middle",
            face=ITALIC,
        ),
    ]
    return charts.Drawn(words=[*words, *notes(foot)])


def notes(foot: float) -> list[Setting]:
    """The two notes under the chart."""
    rows: tuple[tuple[float, Align, str], ...] = (
        (
            LEFT,
            "start",
            "Each line joins places that are equally warm through the year, in degrees",
        ),
        (LEFT, "start", "Celsius, brought down to the level of the sea. So Bodø, within the polar"),
        (LEFT, "start", "circle, is as warm as St John's, nearly twenty degrees to the south."),
        (LEFT, "start", "Beside a town is the mean of January over that of July."),
        (RIGHT, "end", "The small rings are points that Humboldt gave for his five lines,"),
        (RIGHT, "end", "and a thin stroke runs from each to where that line is now."),
    )
    return [
        Setting(text, 33, anchor=(x, foot + 130 + 44 * (n % 4)), align=align, face=ITALIC)
        for n, (x, align, text) in enumerate(rows)
    ]


def chart() -> charts.Chart:
    """The whole plate."""
    on, warmth = the_map(), Warmth.read()
    lines = atlas.Isolines(on, warmth.year, LEVELS, smooth_px=SMOOTH_PX, least_px=400)
    parts: list[charts.ChartPart] = [
        *net(on),
        coast(on),
        curves(on, lines),
        *places(on, warmth),
        his_points(on, lines),
        lettered(on),
    ]
    return charts.Chart((SIZE, HIGH), parts, credit=CREDIT, manner=charts.COPPER_ENGRAVING)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Engrave the chart."""
    layers = charts.chart_layers(chart(), scale=size / SIZE, seed=SEED)
    plate = Plate(layers.sheet, layers.style, image=layers.composited(), bare=layers.paper)
    return plate.age(seed=SEED, toned=0.5, folds=Folds(across=(0.5,), wear=0.45)).write(
        out_dir / "lines-of-warmth.png"
    )


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
