"""The price of wheat and the wages of a good mechanic, 1565 to 1821, after William Playfair.

Playfair engraved the price of a quarter of wheat as a bar for every five years, ran the week's wages under
them as a line, and set the reigns along the top. This is a new plate from the same figures, made as his were: every tone in the bars
is a ruled line, the letters are cut by hand, the copper leaves its mark in the paper, and a
colourist goes over it afterwards with four pots of thin colour.

The figures are in `data/history/playfair.json`; `data-by-hand.toml` says where they are from. It takes `size=`, the
picture's width in pixels. Run it with `uv run python examples/pictures/wheat_and_wages.py out/`; it writes
`out/wheat-and-wages.png`.
"""

import dataclasses
import itertools
import json
from pathlib import Path

import numpy as np
from data_by_hand_kit import Folds, Plate, in_a_line, noise, offset
from history_kit import brush_line, brushed, dry_plate, graver, plate_mark, runs_outside
from painting_kit import paint_from_command

from pyntpot.ink import Pen, engraved_border, ruled
from pyntpot.letters import ENGRAVED, Setting

SIZE, HIGH = 3200, 1980
SEED = 1821
DATA = Path(__file__).parent / "data" / "history" / "playfair.json"
#: The engraver's black, and the colourist's pots.
BLACK = "#29201a"
WHEAT, WATER, CRIMSON = "#e0a838", "#4f86a0", "#b3243c"
REIGN_TINTS = ("#c9566a", "#6f9d6b", "#d6a340", "#5d8fae")
#: The frame round the plate, the year and price that lie at the corners of the field, and the field.
FRAME = (182.0, 168.0, 3018.0, 1652.0)
FIRST, LAST, DEAREST = 1565, 1825, 100
LEFT, RIGHT, FOOT, HEAD = 222.0, 2886.0, 1620.0, 392.0
#: The clear oval the title is cut in: its middle and its half width and height.
OVAL = (1232.0, 588.0, 700.0, 196.0)
#: The two levels the reigns stand on, top and foot.
LEVELS = ((206.0, 262.0), (286.0, 342.0))


def at(year: float, shillings: float) -> tuple[float, float]:
    """Where a year and a price fall on the plate."""
    x = LEFT + (year - FIRST) / (LAST - FIRST) * (RIGHT - LEFT)
    return x, FOOT - shillings / DEAREST * (FOOT - HEAD)


@dataclasses.dataclass(frozen=True)
class Figures:
    """The table: a price for each five years, and the wages as far as they are given."""

    years: np.ndarray
    wheat: np.ndarray
    wages: np.ndarray
    reigns: list[tuple[str, int, int]]

    @classmethod
    def read(cls) -> "Figures":
        """The figures from the data file."""
        held = json.loads(DATA.read_text())
        table, kings = held["wheat"], held["monarchs"]
        wages = np.array([np.nan if w is None else w for w in table["Wages"]])
        reigns = list(zip(kings["name"], kings["start"], kings["end"], strict=True))
        return cls(np.array(table["Year"]), np.array(table["Wheat"]), wages, reigns)

    def price_at(self, x: np.ndarray) -> np.ndarray:
        """The price of the bar that stands at each x."""
        year = FIRST + (x - LEFT) / (RIGHT - LEFT) * (LAST - FIRST)
        which = np.clip(np.searchsorted(self.years, year, side="right") - 1, 0, len(self.years) - 1)
        return np.where(year < self.years[-1], self.wheat[which], 0)

    def wages_at(self, year: np.ndarray) -> np.ndarray:
        """The week's wages, straight from one figure to the next, and 0 after the last."""
        known = ~np.isnan(self.wages)
        return np.interp(year, self.years[known], self.wages[known], right=0.0)

    def wage_line(self) -> np.ndarray:
        """The line of wages on the plate."""
        known = ~np.isnan(self.wages)
        years = np.linspace(FIRST, self.years[known][-1], 260)
        return np.array([at(y, w) for y, w in zip(years, self.wages_at(years), strict=True)])


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    figures = Figures.read()
    plate = dry_plate(SIZE, HIGH, scale=size / SIZE, seed=SEED, tint="#efe6d0")
    plate = plate_mark(plate, (84, 74, 3118, 1890), seed=SEED)
    plate = _colour(plate, figures)
    plate = _engrave(plate, figures)
    plate = _letter(plate, figures)
    plate = offset(plate, 0.5, 0.10)
    plate = plate.age(seed=SEED, folds=Folds(across=(0.5,), wear=0.8), toned=1.0)
    return plate.write(out_dir / "wheat-and-wages.png")


def _colour(plate: Plate, figures: Figures) -> Plate:
    """What the colourist did. It is laid first: the engraver's ink is opaque, and shows through thin colour the same."""
    known = ~np.isnan(figures.wages)
    line = figures.wage_line()
    rng = np.random.default_rng(SEED + 1)
    tops = []
    for (y0, y1), price in zip(itertools.pairwise(figures.years), figures.wheat, strict=False):
        missed = rng.normal(0, 1.6) + rng.choice([0, 0, 0, 1]) * rng.uniform(-7, 13)
        tops += [(x, y + missed + rng.normal(0, 1.2)) for x, y in (at(y0, price), at(y1, price))]
    under = [at(y, w) for y, w in zip(figures.years[known], figures.wages[known], strict=True)]
    wheat = np.array([*tops, at(1821, 0), at(1810, 0), *under[::-1]])
    water = np.array([*line, at(1810, 0), at(FIRST, 0)])
    layers = [
        (brushed(plate, wheat, body=0.23, miss=6, seed=3) * _thinned(plate), WHEAT, 0.2),
        (brushed(plate, water, body=0.30, miss=6, seed=4), WATER, 0.1),
        (brush_line(plate, line - (0, 5.5), 9.5, body=0.62, seed=5), CRIMSON, 0.1),
    ]
    for n, (_, start, end) in enumerate(figures.reigns):
        top, foot = LEVELS[n % 2]
        a, b = at(start, 0)[0], at(end, 0)[0]
        box = np.array([(a, top), (b, top), (b, foot), (a, foot)])
        tint = REIGN_TINTS[n % len(REIGN_TINTS)]
        layers.append((brushed(plate, box, body=0.23, miss=5, seed=20 + n), tint, 0.12))
    return plate.paint(layers)


def _thinned(plate: Plate) -> np.ndarray:
    """How strong the yellow is across the bars: every so often two or three neighbours were done with a thinner brush."""
    k, (h, w) = plate.sheet.scale, plate.shape
    rng = np.random.default_rng(SEED + 2)
    strength: list[float] = []
    while len(strength) < (LAST - FIRST) // 5:
        thin = len(strength) > 0 and strength[-1] > 0.8  # noqa: PLR2004 - never two thin runs together
        strength += [rng.uniform(0.38, 0.62) if thin else rng.uniform(0.86, 1.18)] * int(
            rng.integers(2, 4) if thin else rng.integers(3, 8)
        )
    x = np.arange(w, dtype=np.float32)[None] / k
    stray = 9 * (noise((h, w), (90 * k, 60 * k), 71) - 0.5) + 3 * (
        noise((h, w), (9 * k, 9 * k), 72) - 0.5
    )
    bar = (x + stray - LEFT) / (at(FIRST + 5, 0)[0] - LEFT)
    knots = np.concatenate([[n + 0.03, n + 0.97] for n in range(len(strength))])
    return np.interp(bar, knots, np.repeat(strength, 2)).astype(np.float32)


def _shading(figures: Figures) -> list[np.ndarray]:
    """The lines ruled down each bar, closer to its right side.

    No two bars are ruled alike: he sets some closer than others by a third, and stops short of the wages in one and runs
    over them in the next.
    """
    rng = np.random.default_rng(SEED)
    out = []
    for (y0, y1), price in zip(itertools.pairwise(figures.years), figures.wheat, strict=False):
        a, b = at(y0, 0)[0], at(y1, 0)[0]
        count = max(round((b - a) / (3.9 * rng.uniform(0.80, 1.28))), 2)
        ends = rng.choice([-1.0, 2.0, 9.0, 17.0, -7.0], p=[0.34, 0.26, 0.14, 0.08, 0.18])
        began = rng.choice([0.0, 4.0, 9.0], p=[0.7, 0.2, 0.1])
        share = 1 - (1 - np.linspace(0.10, 0.985, count)) ** 1.6
        for x in a + share * (b - a) + rng.normal(0, 0.45, count):
            year = FIRST + (x - LEFT) / (RIGHT - LEFT) * (LAST - FIRST)
            top = at(0, price)[1] + abs(rng.normal(0, 1.6)) + 1 + began * rng.uniform(0.6, 1.2)
            foot = (
                at(0, float(figures.wages_at(np.array(year))))[1]
                - ends * rng.uniform(0.6, 1.3)
                - rng.uniform(-1.5, 2.5)
            )
            lean = rng.normal(0, 0.5)
            out.append(np.array([(x, top), (x + lean, foot)]))
    return out


def _grid(figures: Figures) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """The fine lines and the stronger ones, stopped where a bar stands and round the title."""

    def blocked(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        cx, cy, rx, ry = OVAL
        ragged = 0.03 * np.sin(x * 0.013) + 0.03 * np.sin(y * 0.031 + 1)
        oval = np.abs((x - cx) / rx) ** 2.4 + np.abs((y - cy) / ry) ** 2.4 < 1 + ragged
        oval &= y > HEAD + 6
        standing = y > at(0, 0)[1] - figures.price_at(x) / DEAREST * (FOOT - HEAD) - 1
        return oval | standing

    fine, strong = [], []
    for value in range(5, DEAREST + 1, 5):
        y = at(0, value)[1]
        cut = runs_outside([(LEFT, y), (RIGHT, y)], blocked)
        (fine if value % 10 else strong).extend(cut)
    for year in range(FIRST + 5, LAST, 5):
        x = at(year, 0)[0]
        cut = runs_outside([(x, HEAD), (x, FOOT)], blocked)
        (fine if year % 50 else strong).extend(cut)
    return fine, strong


def _engrave(plate: Plate, figures: Figures) -> Plate:
    """The copper: the frame, the grid, the bars line by line, the wages and the reigns."""
    k = plate.sheet.scale
    frame = engraved_border(
        (k * FRAME[0], k * FRAME[1], k * FRAME[2], k * FRAME[3]),
        plate.sheet,
        heavy_px=8,
        fine_px=1.8,
        gap_px=6,
        seed=2,
    )
    plate = plate.cover(frame * 0.96, BLACK)
    hair = dataclasses.replace(graver(1.3), ink=0.66, lift_px=24, lift_to=0.45)
    fine, strong = _grid(figures)
    plate = plate.ink(ruled(fine, slack_px=0.5, seed=3), hair, BLACK, seed=3)
    firmer = dataclasses.replace(hair, width_px=1.7, ink=0.8)
    plate = plate.ink(ruled(strong, slack_px=0.5, seed=4), firmer, BLACK, seed=4)
    plate = plate.ink(
        ruled(_shading(figures), over_px=0.6, slack_px=0.4, seed=5), graver(1.7), BLACK, seed=5
    )
    tops, sides = [], []
    for (y0, y1), price in zip(itertools.pairwise(figures.years), figures.wheat, strict=False):
        tops.append(np.array([at(y0, price), at(y1, price)]))
        foot = float(figures.wages_at(np.array(y1 - 0.01)))
        sides.append(np.array([at(y1, price), at(y1, foot)]))
    outline = dataclasses.replace(graver(2.0), lift_px=8, lift_to=0.7)
    plate = plate.ink(ruled(tops, over_px=1.5, seed=6), outline, BLACK, seed=6)
    plate = plate.ink(
        ruled(sides, over_px=1.5, seed=7), dataclasses.replace(outline, width_px=2.7), BLACK, seed=7
    )
    plate = plate.ink(
        [figures.wage_line()], dataclasses.replace(outline, width_px=2.0), BLACK, seed=8
    )
    flourish = dataclasses.replace(graver(3.0), vary=0.5, lift_px=110, lift_to=0.12, ink=0.9)
    plate = plate.ink(_flourishes(), flourish, BLACK, seed=11)
    return _reigns(plate, figures, outline)


def _flourishes() -> list[np.ndarray]:
    """The writing master's strokes on either side of the title's first word, each struck once and curled up at its end."""
    turn = np.linspace(0, 1, 160)
    out = []
    for side, waves, curl in ((-1, 1.35, 5.4), (1, 1.42, 5.9)):
        heading = 0.62 * np.sin(2 * np.pi * waves * turn / 0.74 + 0.5) * (turn < 0.74)  # noqa: PLR2004 - where the curl begins
        heading += np.where(turn > 0.74, 0.62 * np.sin(2 * np.pi * waves + 0.5), 0)  # noqa: PLR2004 - the same
        heading -= curl * np.maximum((turn - 0.70) / 0.30, 0) ** 2
        steps = 3.1 * np.stack([side * np.cos(heading), np.sin(heading)], 1)
        out.append(np.array([OVAL[0] + side * 176, 446]) + np.cumsum(steps, axis=0))
    return out


def _reigns(plate: Plate, figures: Figures, outline: Pen) -> Plate:
    """The reigns, each a box with the light from the left, on two levels by turns."""
    light, heavy = [], []
    for n, (_, start, end) in enumerate(figures.reigns):
        top, foot = LEVELS[n % 2]
        a, b = at(start, 0)[0], at(end, 0)[0]
        light += [np.array([(a, top), (b, top)]), np.array([(a, top), (a, foot)])]
        heavy += [np.array([(a, foot), (b, foot)]), np.array([(b, top), (b, foot)])]
    plate = plate.ink(
        ruled(light, seed=9), dataclasses.replace(outline, width_px=1.4), BLACK, seed=9
    )
    return plate.ink(
        ruled(heavy, seed=10), dataclasses.replace(outline, width_px=3.2), BLACK, seed=10
    )


def _letter(plate: Plate, figures: Figures) -> Plate:
    """The words, which another man cut."""
    cx = OVAL[0]
    title = Setting(
        "CHART", 74, anchor=(cx, 466), align="middle", face="engraver-roman", tracking=0.16
    )
    price = Setting(
        "The Price of the ", 44, anchor=(cx, 596), align="middle", face="engraver-italic"
    )
    caps = {"size": 62.0, "small_caps": True, "face": "engraver-roman", "tracking": 0.05}
    words = [
        title,
        dataclasses.replace(
            title,
            text="shewing at one view",
            size=62,
            anchor=(cx, 532),
            face="copperplate",
            tracking=0.0,
        ),
        *in_a_line([price, dataclasses.replace(price, text="Quarter of Wheat", **caps)]),
        *in_a_line(
            [
                dataclasses.replace(price, text="& ", anchor=(cx, 670)),
                dataclasses.replace(price, text="Wages of Labour ", **caps),
                dataclasses.replace(price, text="by the Week"),
            ]
        ),
        dataclasses.replace(
            title,
            text="from the Year 1565 to 1821",
            size=62,
            anchor=(cx, 744),
            face="copperplate",
            tracking=0.0,
        ),
    ]
    note = Setting(
        "The Bars are the Price of a Quarter of Wheat, in Shillings; the Red Line, the Wages of a good Mechanic by the Week.",
        41,
        anchor=(1600, 1776),
        align="middle",
        face="engraver-italic",
    )
    words += [
        Setting("Shillings.", 24, anchor=(2894, 366), face="engraver-italic"),
        note,
        dataclasses.replace(
            note, text="After William Playfair, 1821.", size=24, anchor=(184, 1836), align="start"
        ),
        dataclasses.replace(
            note, text="His line of wages ends at 1810.", size=24, anchor=(3018, 1836), align="end"
        ),
    ]
    words += _figures_round_the_edge() + _names(figures)
    return plate.letter(words, dataclasses.replace(ENGRAVED, ink=BLACK), seed=SEED)


def _figures_round_the_edge() -> list[Setting]:
    """The years along the foot and the shillings up the right-hand side."""
    out = []
    for year in range(1570, 1821, 10):
        big = year % 50 == 0
        out.append(
            Setting(
                str(year),
                34 if big else 27,
                anchor=(at(year, 0)[0], 1696),
                align="middle",
                face="engraver-roman",
            )
        )
    for value in range(5, DEAREST + 1, 5):
        big = value % 10 == 0
        out.append(
            Setting(
                str(value),
                31 if big else 22,
                anchor=(2900, at(0, value)[1] + (10 if big else 7)),
                face="engraver-roman",
            )
        )
    return out


def _names(figures: Figures) -> list[Setting]:
    """The reigns' names in their boxes, or beside those too short to hold one, and the year each began."""
    full = {"W&M": "William & Mary", "Cromwell": "Cromwell"}
    out = []
    for n, (name, start, end) in enumerate(figures.reigns):
        foot = LEVELS[n % 2][1]
        a, b = at(start, 0)[0], at(end, 0)[0]
        text = full.get(name, name)
        word = Setting(
            text, 34, anchor=((a + b) / 2, foot - 17), align="middle", face="engraver-italic"
        )
        if name == "W&M":
            word = dataclasses.replace(
                word, text="Wm. & Mary", size=22, anchor=((a + b) / 2, foot - 21)
            )
        elif name == "Cromwell":
            word = dataclasses.replace(word, size=24, anchor=((a + b) / 2, foot - 20))
        elif name == "James II":
            word = dataclasses.replace(word, size=24, anchor=((a + b) / 2, foot + 28))
        elif name == "George IV":
            word = dataclasses.replace(word, size=24, anchor=(b + 10, foot - 20), align="start")
        out.append(word)
    return out


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
