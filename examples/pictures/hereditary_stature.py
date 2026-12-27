"""The heights of 934 children against their parents', after two plates Francis Galton drew in 1886.

His Plate X wrote the number of children in each square of a table of heights, and drew an ellipse through places where they
are equally many. His Plate IX ruled two lines: one where children would stand if they were as tall as their parents,
and a flatter one where they do stand. This puts the lines on the tallies, and works out all of it from the families'
own heights: the middle, the slope of the line, and the ellipse with half the children in it.

It is made with `pyntpot.charts`. The figures are in `data/history/galton-families.json`; `data-by-hand.toml` says where
they are from. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/hereditary_stature.py out/`; it writes `out/hereditary-stature.png`.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Self

import numpy as np
from painting_kit import paint_from_command

from pyntpot import charts
from pyntpot.ink import save_image
from pyntpot.letters import Setting, measure_setting

SIZE, HIGH = 3000, 2370
SEED = 1886
DATA = Path(__file__).parent / "data" / "history" / "galton-families.json"
#: What a woman's height is multiplied by, to stand beside a man's.
AS_A_MAN = 1.08
CM = 2.54
#: The whole inches that have a column and a row, a square each, and how large a square is in pixels.
ACROSS, UP, SQUARE = range(60, 80), range(64, 76), 118
#: The left and the top of the squares; the left of each upright scale, and the top of each band over them.
LEFT, TOP = 520, 620
SCALES, BANDS = (150, 335), (130, 350, 470, 545)
RIGHT, FOOT = LEFT + SQUARE * len(ACROSS), TOP + SQUARE * len(UP)
RED, TINT = "#a8322a", "#7ba3b4"
#: The face of the counts, and the paper left round one, in pixels.
FIGURES, AIR = "engraver-italic", 7.0
CREDIT = (
    "The Heights are from Francis Galton's own notebook of Families, as the package HistData has them. "
    "After plates IX and X of his Regression towards Mediocrity in Hereditary Stature, 1886."
)


@dataclass(frozen=True)
class Heights:
    """The heights in inches, a child each: its parents' mean and its own, a woman's as a man's."""

    parents: np.ndarray
    children: np.ndarray

    @property
    def middle(self) -> tuple[float, float]:
        """The mean of the children and the mean of the parents."""
        return float(self.children.mean()), float(self.parents.mean())

    @property
    def slope(self) -> float:
        """How far the children of a row stand from the middle, for each inch that their parents do."""
        return float(np.polyfit(self.parents, self.children, 1)[0])

    def tallies(self) -> np.ndarray:
        """How many children there are in each square, a row for each inch of the parents."""
        edges = [np.arange(side.start, side.stop + 1) - 0.5 for side in (UP, ACROSS)]
        return np.histogram2d(self.parents, self.children, edges)[0].astype(int)

    def ellipse(self) -> np.ndarray:
        """The ellipse of equal numbers that has half the children in it, `(n, 2)`, across and up."""
        both = np.stack([self.children, self.parents])
        spread = np.cov(both)
        off = both - both.mean(axis=1, keepdims=True)
        far = (off * np.linalg.solve(spread, off)).sum(axis=0)
        turn = np.linspace(0, 2 * np.pi, 240)
        ring = np.linalg.cholesky(spread * np.median(far)) @ np.stack([np.cos(turn), np.sin(turn)])
        return ring.T + self.middle


def read() -> Heights:
    """The families' heights."""
    held = json.loads(DATA.read_text(encoding="utf-8"))
    own = np.array(held["childHeight"])
    women = np.array(held["gender"]) == "female"
    return Heights(np.array(held["midparentHeight"]), np.where(women, AS_A_MAN * own, own))


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `hereditary-stature.png`.
    """
    heights = read()
    across, up = (charts.Linear(side.start - 0.5, side.stop - 0.5) for side in (ACROSS, UP))
    plate = charts.Panel((LEFT, TOP, RIGHT, FOOT), across, up)
    x, y = heights.middle
    ends = np.array([up.first, up.last])
    fallen = _dense(plate.at(x + heights.slope * (ends - y), ends))
    whole = _dense(plate.at(x + ends - y, ends))
    ring = heights.ellipse()
    counts = Counts.set_down(plate, heights.tallies(), plate.at(*ring.T), [fallen, whole])
    slants = [
        charts.Inked(counts.between(whole), "fine", dash_px=(26, 12)),
        charts.Inked(counts.between(fallen), "heavy", colour=RED),
    ]
    middles = [[(x, ends[0]), (x, ends[1])], [(across.first, y), (across.last, y)]]
    parts = [
        *scales(plate),
        charts.Drawn(lines=slants, words=[*headings(heights.slope), *counts.figures]),
        charts.Shapes(plate, [ring], colour=TINT, pen="heavy", strength=0.45, gives_way=False),
        charts.Lines(plate, middles, {1: MIDDLE.format(CM * y)}, name_at=0.9, pen="hair"),
        charts.Note(plate, WHOLE, (x + 75.2 - y, 75.2), off=(165, 32), size=1.5),
        charts.Note(
            plate, FALLEN, (x + heights.slope * (75.35 - y), 75.35), off=(-240, 46), size=1.5
        ),
        *(charts.Paragraph(text, at, 800, size=1.6, align="middle") for text, at in FINDINGS),
    ]
    chart = charts.Chart((SIZE, HIGH), parts, note=NOTE, credit=CREDIT, manner=charts.LITHOGRAPH)
    path = out_dir / "hereditary-stature.png"
    save_image(charts.paint_chart(chart, scale=size / SIZE, seed=SEED), path, seed=SEED)
    return path


#: What the lines are.
MIDDLE = "the middle height, {:.0f} centimetres"
WHOLE = "were they as tall\nas their Parents"
FALLEN = "where the\nChildren stand"
NOTE = (
    "Each figure is the number of children whose height, and whose parents', come to that inch. The parents' is the mean of the "
    "father's and 1.08 times the mother's. Half of the 934 children, of 205 families, are within the ellipse."
)
#: What the two lines show, in the two corners where there are no children, and where the first row of each stands.
FINDINGS = (
    (
        "Where the Parents are taller than\nthe middle height, their Children\ntend to be shorter than they.",
        (900, 770),
    ),
    (
        "Where the Parents are shorter than\nthe middle height, their Children\ntend to be taller than they.",
        (2495, 1855),
    ),
)


def scales(plate: charts.Panel) -> list[charts.ChartPart]:
    """The ruled boxes, and the scales along the head and the left: centimetres, and Galton's inches."""
    x, y, (title, names, centimetres, inches) = *SCALES, BANDS
    box = [(x, title), (RIGHT, title), (RIGHT, FOOT), (x, FOOT), (x, title)]
    rules = [
        [(x, names), (RIGHT, names)],
        [(x, centimetres), (RIGHT, centimetres)],
        [(LEFT, inches), (RIGHT, inches)],
        [(x, TOP), (RIGHT, TOP)],
        [(y, centimetres), (y, FOOT)],
        [(LEFT, names), (LEFT, FOOT)],
    ]
    ruled = [np.array(line, float) for line in rules]
    out: list[charts.ChartPart] = [
        charts.Drawn(
            lines=[charts.Inked(ruled, "fine"), charts.Inked([np.array(box, float)], "heavy")]
        )
    ]
    over = charts.Panel((LEFT, inches, RIGHT, FOOT), plate.across, plate.up)
    beside = charts.Panel((y, TOP, RIGHT, FOOT), plate.across, plate.up)
    for side, whole, far in (("head", ACROSS, over), ("left", UP, beside)):
        tens = [v for v in range(155, 205, 5) if whole.start - 0.5 < v / CM < whole.stop - 0.5]
        at, texts = [v / CM for v in tens], [str(v) for v in tens]
        out.append(charts.Axis(plate, side, at=list(whole), gap_px=6, ruled=False))
        out.append(charts.Axis(far, side, at=at, texts=texts, gap_px=6, ruled=False))
    return out


def headings(slope: float) -> list[Setting]:
    """The title in its box, with the slope that was found, and the names of the scales."""
    middle, (title, names, centimetres, _) = (SCALES[0] + RIGHT) / 2, BANDS
    rate = f"For every 10 centimetres that Parents stand above or below the middle, their Children stand {10 * slope:.1f}. Galton made it two thirds, or 6.7."
    roman, italic = "engraver-roman", "engraver-italic"
    over, beside = (LEFT + RIGHT) / 2, (SCALES[0] + LEFT) / 2
    rows = [
        ("RATE OF REGRESSION IN HEREDITARY STATURE.", 74, (middle, title + 105), roman),
        (rate, 45, (middle, title + 180), italic),
        ("ADULT CHILDREN", 52, (over, names + 58), roman),
        ("their Heights; a Daughter's is multiplied by 1.08", 40, (over, names + 104), italic),
        ("MID-PARENTS", 42, (beside, names + 58), roman),
        ("their mean Heights", 36, (beside, names + 104), italic),
    ]
    for n, left in enumerate((SCALES[0], SCALES[1])):
        x = left + (SCALES[1] - SCALES[0]) / 2
        rows += [
            ("in", 34, (x, centimetres + 62), italic),
            (("centimetres", "inches")[n], 34, (x, centimetres + 102), italic),
        ]
    return [Setting(text, size, at, align="middle", face=face) for text, size, at, face in rows]


@dataclass(frozen=True)
class Counts:
    """The number of children in each square that has any: the figures, and the room each one takes."""

    figures: list[Setting]
    middles: np.ndarray
    halves: np.ndarray

    @classmethod
    def set_down(
        cls, plate: charts.Panel, tallies: np.ndarray, edge: np.ndarray, slants: list[np.ndarray]
    ) -> Self:
        """The figures set by eye: near the middle of their squares, and moved a little off the edge and the lines."""
        rng = np.random.default_rng(SEED)
        steps = np.stack(np.meshgrid(np.arange(-16, 17, 2), np.arange(-10, 11, 2)), -1).reshape(
            -1, 2
        )
        near = [(_dense(edge), 4.0), *((line, 1.0) for line in slants)]
        figures, middles, halves = [], [], []
        for row, own in np.argwhere(tallies):
            text, size = str(tallies[row, own]), 46 * rng.normal(1, 0.02)
            wide, tall = measure_setting(Setting(text, size, anchor=(0, 0), face=FIGURES))
            half = np.array([wide, tall]) / 2
            at = plate.at(ACROSS[own], UP[row])[0] + rng.normal(0, 2.2, 2) + steps
            struck = 0.6 * np.hypot(*steps.T)
            for line, matters in near:
                inside = (np.abs(line[None] - at[:, None]) < half + AIR).all(axis=2)
                struck += matters * inside.sum(axis=1)
            x, y = at[struck.argmin()]
            figures.append(Setting(text, size, (x, y + half[1]), align="middle", face=FIGURES))
            middles.append((x, y))
            halves.append(half)
        return cls(figures, np.array(middles), np.array(halves))

    def between(self, line: np.ndarray) -> list[np.ndarray]:
        """The pieces of a line that strike no figure out."""
        off = np.abs(line[:, None] - self.middles[None]) < self.halves + AIR
        free = ~off.all(axis=2).any(axis=1)
        pieces = np.split(np.arange(len(line)), np.flatnonzero(np.diff(free)) + 1)
        return [line[piece[[0, -1]]] for piece in pieces if free[piece[0]] and len(piece) > AIR]


def _dense(line: np.ndarray) -> np.ndarray:
    """A line with a point at every pixel."""
    run = np.append(0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
    at = np.arange(0, run[-1])
    return np.stack([np.interp(at, run, line[:, k]) for k in (0, 1)], axis=1)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
