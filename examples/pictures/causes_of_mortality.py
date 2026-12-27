"""The causes of mortality in the army in the East, after the plate Florence Nightingale printed in 1858.

Two years of the war in the Crimea, a wedge a month, each laid from the centre: blue for deaths by disease
that could have been prevented, red for wounds, black for everything else. A wedge's area is the deaths. In
January 1855 disease was killing at a rate of 1,022.8 in every thousand men a year.

It is a chalk lithograph. Each colour is a flat tint with crayon grain over it (`tint`), laid a little
off its place, and a month's grain is its own, so that the seams show. The black wedges are gone over again in
curved crayon strokes and ruled round with a pen. The months are drawn letter by letter round their arcs.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/causes_of_mortality.py out/`; it writes `out/causes-of-mortality.png`.
"""

import dataclasses
import functools
import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from block_letters import Capitals, broad, ruled_capitals
from data_by_hand_kit import BLACK, Folds, Plate, in_a_line, noise, offset, raised
from painting_kit import paint_from_command

from pyntpot.ink import Pen, dashes, filled, hatch, ink_lines, misfit, ruled, tint
from pyntpot.letters import ENGRAVED, Setting

#: The picture's width in pixels, and its height.
SIZE, HEIGHT = 3200, 1790
SEED = 1858
DATA = Path(__file__).parent / "data" / "history" / "nightingale.json"
CAUSES = ("disease", "wounds", "other")
#: The radius of a wedge that stands for one death a year in a thousand, in pixels.
ROOT = 28.2
#: The middles of the first year's circle and of the second's.
FIRST, SECOND = (2352.0, 668.0), (742.0, 668.0)
#: Months in a year, and the angle of one; April begins at nine o'clock.
MONTHS, WEDGE, NINE = 12, 30.0, 180.0
NAMES = [
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
    "January",
    "February",
    "March",
]
#: The month whose black wedge is a line across the red one and no more, as her notes say.
NOVEMBER_1854 = 7
#: The last month of all, and how far out the names stand of months with small wedges, in pixels.
LAST_MONTH, RING = 23, 296.0
#: The paper; each colour's flat tint, its crayon and a darker crayon.
PAPER = "#f1e6de"
BLUE = ("#c3d4d8", "#7ba3b4", "#3f7089")
ROSE = ("#ecc0b4", "#cf8f82", "#a86459")
SMOKE = ("#c0b2a8", "#6d625c", "#332c28")
MONTH = Capitals(high=27, pen=4.8, rounding=0.36, apart=0.30, unsure=0.03)

NOTES = (
    "The Areas of the blue, red, & black wedges are each measured from",
    "   the centre as the common vertex.",
    "The blue wedges measured from the centre of the circle represent area",
    "   for area the deaths from Preventible or Mitigable Zymotic diseases; the",
    "   red wedges measured from the centre the deaths from wounds; & the",
    "   black wedges measured from the centre the deaths from all other causes.",
    "The black line across the red triangle in Nov.^r^ 1854 marks the boundary",
    "   of the deaths from all other causes during the month.",
    "In October 1854, & April 1855, the black area coincides with the red;",
    "   in January & February 1856, the blue coincides with the black.",
    "The entire areas may be compared by following the blue, the red & the",
    "   black lines enclosing them.",
)


@dataclasses.dataclass(frozen=True)
class Circle:
    """A year: the middle it is drawn from, and each cause's radius in each month."""

    middle: tuple[float, float]
    first_month: int
    radii: dict[str, np.ndarray]

    def round(self, radius: float, start: float, end: float) -> np.ndarray:
        """Points round the circle at a radius, clockwise from one angle to another, in degrees."""
        t = np.radians(np.linspace(start, end, max(round(abs(end - start)), 1) + 1))
        return np.stack([np.cos(t), np.sin(t)], 1) * radius + self.middle

    def wedge(self, cause: str, month: int) -> np.ndarray:
        """A month's wedge, from the centre."""
        start = NINE + WEDGE * month
        arc = self.round(self.radii[cause][month], start, start + WEDGE)
        return np.concatenate([[self.middle], arc])

    def edge(self, cause: str, months: Sequence[int]) -> list[np.ndarray]:
        """The line round a cause's wedges: an arc a month, and the steps between them."""
        lines = []
        for m in months:
            start = NINE + WEDGE * m
            r, before = self.radii[cause][m], self.radii[cause][m - 1]
            lines.append(self.round(r, start, start + WEDGE))
            if m and abs(r - before) > 1:
                lines.append(
                    np.concatenate([self.round(before, start, start), self.round(r, start, start)])
                )
        return lines


def circles() -> tuple[Circle, Circle]:
    """The two years. A wedge's area is as many deaths as its month's yearly rate, so its radius goes as the root."""
    table = json.loads(DATA.read_text(encoding="utf-8"))
    radii = {cause: ROOT * np.sqrt(np.asarray(table[f"{cause}_rate"])) for cause in CAUSES}
    return (
        Circle(FIRST, 0, {cause: r[:MONTHS] for cause, r in radii.items()}),
        Circle(SECOND, MONTHS, {cause: r[MONTHS:] for cause, r in radii.items()}),
    )


def covers(plate: Plate, years: Sequence[Circle], cause: str) -> tuple[np.ndarray, np.ndarray]:
    """A cause's wedges, the even months and the odd ones apart, with no wedge that a smaller one hides."""
    h, w = plate.shape
    halves = []
    for odd in (0, 1):
        shown, hidden = [], []
        for year in years:
            for m in range(odd, MONTHS, 2):
                own = year.radii[cause][m]
                only_a_line = cause == "other" and year.first_month + m == NOVEMBER_1854
                if own < 1 or only_a_line:
                    continue
                shown.append(year.wedge(cause, m))
                smaller = [c for c in CAUSES if c != cause and 1 <= year.radii[c][m] < own]
                if "other" in smaller and year.first_month + m == NOVEMBER_1854:
                    smaller.remove("other")
                hidden += [year.wedge(c, m) for c in smaller]
        halves.append(filled(plate.scaled(shown), w=w, h=h, holes=plate.scaled(hidden)))
    return halves[0], halves[1]


def chalk(
    plate: Plate,
    halves: Sequence[np.ndarray],
    colours: tuple[str, str, str],
    strengths: tuple[float, float, float],
) -> Plate:
    """A colour printed from its own stones: a flat tint, a crayon and a sparser, darker crayon."""
    k = plate.sheet.scale
    seed = SEED + round(1000 * strengths[1])
    flat, first, second = (np.zeros(plate.shape, np.float32) for _ in range(3))
    drift = _rubbed(plate, seed)
    for n, cover in enumerate(halves):
        cloud = drift * (0.86 + 0.28 * noise(plate.shape, (300 * k, 380 * k), seed + n))
        loose = misfit(cover, miss_px=3.0, shift_px=(1.6 - 2.4 * n, -1.4), scale=k, seed=seed + n)
        flat = np.maximum(flat, loose * (0.96 + 0.08 * n))
        tone = np.clip(loose * cloud, 0, 1).astype(np.float32)
        grain = functools.partial(tint, sheet=plate.sheet, grain_px=2.2, angle=0.7 + 1.9 * n)
        first = np.maximum(first, grain(strengths[1] * tone, seed=seed + n))
        second = np.maximum(second, grain(strengths[2] * tone, seed=seed + 7 + n))
    return plate.paint(
        [
            (strengths[0] * flat, colours[0], 0.5),
            (0.62 * first, colours[1], 0.35),
            (0.55 * second, colours[2], 0.3),
        ]
    )


def _rubbed(plate: Plate, seed: int) -> np.ndarray:
    """How hard the crayon was rubbed: harder towards one side of each month, and towards the rim."""
    k = plate.sheet.scale
    y, x = np.mgrid[0 : plate.shape[0], 0 : plate.shape[1]].astype(np.float32) / k
    right = x > (FIRST[0] + SECOND[0]) / 2 - 300
    across = x - np.where(right, FIRST[0], SECOND[0])
    down = y - np.where(right, FIRST[1], SECOND[1])
    months = (np.degrees(np.arctan2(down, across)) - NINE) / WEDGE % MONTHS
    one = np.minimum(months.astype(int), MONTHS - 1) + MONTHS * right
    lean = np.random.default_rng(seed).uniform(0.10, 0.34, 2 * MONTHS)[one]
    far = np.clip(np.hypot(across, down) / 900, 0, 1)
    return (0.90 + lean * (months % 1 - 0.5) + 0.20 * (far - 0.4)).astype(np.float32)


def smoke_strokes(plate: Plate, years: Sequence[Circle], cover: np.ndarray) -> Plate:
    """The black wedges gone over in curved crayon strokes, round the centre they are drawn from."""
    k = plate.sheet.scale
    y, x = np.mgrid[0 : plate.shape[0], 0 : plate.shape[1]].astype(np.float32) / k
    strokes = []
    for year in years:
        dx, dy = x - year.middle[0], y - year.middle[1]
        near = np.hypot(dx, dy) < year.radii["other"].max() + 4
        round_it = np.arctan2(dy, dx) + np.pi / 2 + 0.35
        how = {"spacing_px": (5.0 * k, 16 * k), "length_px": 46 * k, "seed": SEED}
        strokes += hatch(0.6 * cover * near, angle=round_it, **how)
    pen = dataclasses.replace(Pen.crayon(2.6), ink=0.62)
    laid = ink_lines(strokes, pen, plate.sheet, seed=SEED) * cover
    return plate.cover(0.46 * laid, SMOKE[2])


def pen_lines(plate: Plate, years: Sequence[Circle]) -> Plate:
    """The lines: heavy round the black, light round the red, a hair between months."""
    solid, red, spokes = [], [], []
    for year in years:
        solid += year.edge("other", range(MONTHS))
        red += year.edge("wounds", [m for m in range(MONTHS) if year.radii["wounds"][m] > 1])
        for m in range(MONTHS):
            far = max(float(year.radii[c][n]) for c in CAUSES for n in (m, m - 1))
            spoke = year.round(far, NINE + WEDGE * m, NINE + WEDGE * m)
            spokes.append(np.concatenate([[year.middle], spoke]))
    first, second = years
    flat = NINE
    join = [
        first.round(first.radii["disease"][-1], flat, flat)[0],
        ((first.middle[0] + second.middle[0]) / 2 - 500, 956.0),
        second.round(second.radii["disease"][0], flat, flat)[0],
    ]
    join[1] = (join[2][0] + 0.49 * (join[0][0] - join[2][0]), 952.0)
    hair = dataclasses.replace(Pen.ruling(1.5), skip=0.06, vary=0.3)
    plate = plate.ink(ruled(spokes, seed=1), hair, "#5d6467", seed=1)
    # The blue has no line round it: it stops where the crayon stops.
    edge = dataclasses.replace(Pen.pointed(1.8), skip=0.05, vary=0.3)
    plate = plate.ink(red, edge, "#8a6660", seed=3)
    plate = plate.ink(solid, dataclasses.replace(Pen.ruling(4.0), skip=0.12), seed=4)
    return plate.ink(
        dashes([join], pattern_px=(10, 7.5), vary=0.14, seed=5), Pen.ruling(3.2), seed=5
    )


def months(years: Sequence[Circle]) -> list[np.ndarray]:
    """The months lettered round their arcs, feet to the centre, clear of the widest wedge under them."""
    pieces = []
    for year in years:
        for m, name in enumerate(NAMES):
            # She dates the last March of the first year and not of the second.
            dated = (0, 9) if year.first_month else (0, 9, 11)
            date = str(1854 + (year.first_month + m + 3) // MONTHS) if m in dated else ""
            # The last March stands clear of the dotted line that joins the two years.
            middle = NINE + WEDGE * (m + 0.5) - 3 * (year.first_month + m == LAST_MONTH)
            radius = max(*(float(year.radii[c][m]) for c in CAUSES), RING) + 20
            room = np.radians(WEDGE - 6) * radius
            rows = [f"{name} {date}".strip()]
            if date and MONTH.wide(rows[0]) > 1.25 * room:
                rows = [date, name]
            for text in rows:
                high = min(MONTH.high, MONTH.high * room / MONTH.wide(text))
                how = dataclasses.replace(
                    MONTH, high=high, pen=MONTH.pen * (high / MONTH.high) ** 0.7
                )
                line = year.round(radius, middle - WEDGE, middle + WEDGE)
                pieces += broad(ruled_capitals(text, how, line, align="middle", seed=m), how.pen)
                radius += 1.45 * high
    x, y = FIRST
    war = dataclasses.replace(MONTH, high=21, pen=3.6)
    pieces += broad(
        ruled_capitals("Bulgaria", war, [(x - 11, y - 70), (x - 11, y - 322)], align="middle"),
        war.pen,
    )
    pieces += broad(ruled_capitals("Crimea", war, [(x + 520, y + 26)]), war.pen)
    return pieces


def headings() -> list[np.ndarray]:
    """The second line of the title and the two years, in block capitals of two heights."""
    lines = (
        (1612, 176, 44, 6.4, ("in the ", "ARMY ", "in the ", "EAST.")),
        (2520, 158, 31, 5.4, ("APRIL 1854 ", "to ", "MARCH 1855.")),
        (690, 158, 31, 5.4, ("APRIL 1855 ", "to ", "MARCH 1856.")),
        (2520, 108, 26, 4.2, ("1.",)),
        (690, 108, 26, 4.2, ("2.",)),
    )
    pieces = []
    for x, y, high, pen, words in lines:
        sizes = [
            Capitals(
                high=high * (1 if t.isupper() or len(words) == 1 else 0.74), pen=pen, rounding=0.36
            )
            for t in words
        ]
        gaps = [how.wide(t) + how.apart * how.high for t, how in zip(words, sizes, strict=True)]
        at = x - sum(gaps) / 2
        for text, how, gap in zip(words, sizes, gaps, strict=True):
            pieces += broad(ruled_capitals(text, how, [(at, y)], seed=round(x)), how.pen)
            at += gap
    return pieces


def words(plate: Plate) -> Plate:
    """The title in spaced roman, her notes in italic, and whose plate it is after."""
    first = Setting("Diagram", 70, (1612, 106), align="middle", face="engraver-roman")
    first = dataclasses.replace(first, small_caps=True, tracking=0.07)
    texts = (("Diagram ", 70), ("of the ", 48), ("Causes ", 70), ("of ", 48), ("Mortality", 70))
    title = in_a_line([dataclasses.replace(first, text=t, size=s) for t, s in texts])
    # Cut twice, a hair apart, for the weight of a fat face.
    again = [
        dataclasses.replace(t, anchor=(t.anchor[0] + 1.7, t.anchor[1] + 0.4))
        for t in title
        if t.anchor
    ]
    plate = plate.letter([*title, *again], ENGRAVED, seed=SEED)
    rows = []
    for n, row in enumerate(NOTES):
        at = (300 + 54 * row.startswith(" "), 1158 + 48.5 * n)
        rows.append(Setting(row.strip(), 38, at, face="engraver-italic"))
    note = (
        "After Florence Nightingale, 1858. The area of a wedge is the deaths in a year among 1,000 men, at that"
        " month's rate: 1,022.8 from disease in January 1855."
    )
    rows.append(Setting(note, 27, (SIZE - 90, HEIGHT - 42), align="end", face="engraver-italic"))
    plain = [piece for row in rows for piece in (raised(row) if "^" in row.text else [row])]
    return plate.letter(plain, ENGRAVED, seed=SEED)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the causes of mortality into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `causes-of-mortality.png`.
    """
    plate = Plate.blank(SIZE, HEIGHT, scale=size / SIZE, seed=SEED, tint=PAPER)
    h, w = plate.shape
    years = circles()
    blue, red, black = (covers(plate, years, cause) for cause in CAUSES)
    plate = chalk(plate, blue, BLUE, (0.16, 0.56, 0.24))
    plate = chalk(plate, red, ROSE, (0.46, 0.20, 0.07))
    plate = chalk(plate, black, SMOKE, (0.46, 0.44, 0.17))
    plate = smoke_strokes(plate, years, np.maximum(*black))
    plate = pen_lines(plate, years)
    letters = filled(plate.scaled([*months(years), *headings()]), w=w, h=h)
    plate = plate.cover(0.96 * misfit(letters, miss_px=0.7, scale=plate.sheet.scale, seed=3), BLACK)
    under = [[(1285, 214), (1905, 215)], [(1330, 222), (1858, 221.5)]]
    under += [[(2280, 178), (2760, 177)], [(450, 177), (930, 178)]]
    plate = plate.ink(ruled(under, over_px=6, slack_px=1.5, seed=7), Pen.ruling(2.4), seed=7)
    plate = words(plate)
    plate = offset(plate, 0.4, 0.05)
    plate = plate.age(seed=SEED, folds=Folds(across=(0.4,), wear=0.8), toned=0.8)
    return plate.write(out_dir / "causes-of-mortality.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
