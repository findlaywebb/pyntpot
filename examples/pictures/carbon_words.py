"""The words on the map of carbon in electricity: its countries' names and figures, its seas, its title, and the scale of grams.

`named` letters each country with its figure in the widest place it has, by name where there is room and by figure alone where
not. `scale_of_grams` is the key: every step at its true height, and countries along it. `title` and `told` are what the
printer says of it.

It is a helper, not a picture.
"""

import dataclasses
import math
from collections.abc import Iterator, Mapping, Sequence
from itertools import pairwise

import numpy as np
from statistical_map_kit import roomiest, spread_along

from pyntpot import atlas, charts
from pyntpot.ink import Box, Pen
from pyntpot.letters import Setting, measure_setting, paragraph

ROMAN, ITALIC = "engraver-roman", "engraver-italic"

#: What is lettered for the countries whose names are long, or are not the ones their maps use most.
SHORT = {
    "USA": "UNITED STATES",
    "GBR": "BRITAIN",
    "COD": "D. R. CONGO",
    "ZAF": "SOUTH AFRICA",
    "SAU": "SAUDI ARABIA",
}
#: The largest and the smallest that a name with its figure is lettered, and a figure alone, in pixels.
NAMED, FIGURED = (30.0, 18.0), (25.0, 16.5)
#: How far apart the letters of a country's name are, in type sizes.
TRACKED = 0.12

#: Where in Europe a figure is led to from the sea, in degrees, and how far off it stands, right and down in pixels.
BESIDE = {
    "PRT": ((-8.6, 39.6), (-46.0, 22.0)),
    "NLD": ((4.9, 52.7), (-34.0, -52.0)),
    "DNK": ((8.8, 56.2), (-62.0, -14.0)),
}
NO_FIGURE = (31.5, 49.2)
#: Where on the world's map a country's name and figure stand in the sea by it, in degrees.
AT_SEA = {
    "JPN": (152.0, 35.0),
    "PHL": (136.0, 12.5),
    "IDN": (101.0, -11.5),
    "NZL": (165.0, -35.5),
    "MDG": (57.0, -23.0),
    "CUB": (-67.0, 26.0),
}

TITLE = (
    ("Map of", 30, 0),
    ("CARBON IN ELECTRICITY", 58, 74),
    ("SHOWING THE GRAMS OF CARBON DIOXIDE", 27, 58),
    ("GIVEN OFF FOR EACH KILOWATT-HOUR", 27, 38),
    ("MADE IN EVERY COUNTRY", 27, 38),
    ("IN THE YEAR 2024", 34, 56),
)
SENTENCE = "A unit of electricity made in India gave off seventeen times as much carbon dioxide as one made in France."
TOLD = (
    "The unit is a kilowatt-hour, and the figures on the map are grams. They are for what a country makes, and not "
    "for what it buys from its neighbours. The whole life of a power station is counted, so that wind and sun are not "
    "nought; and methane and other gases, as the carbon dioxide that would warm as much.\n"
    "A country ruled with slanting lines has no figure for 2024. Ukraine's end in 2022.\n"
    "Borders after Natural Earth. A broken line is in dispute."
)
CREDIT = "Data: Ember, Yearly Electricity Data, 2026, CC BY 4.0."
IMPRINT = "In the manner of F. A. Walker's Statistical Atlas of the United States, 1874. Painted with pyntpot, 2026."

#: The countries that stand along the scale.
ALONG = {
    "FRA": "France",
    "BRA": "Brazil",
    "GBR": "Britain",
    "DEU": "Germany",
    "USA": "The United States",
    "AUS": "Australia",
    "POL": "Poland",
    "IND": "India",
    "KAZ": "Kazakhstan",
}


def named(shaded: atlas.Shaded, grams: Mapping[str, float], manner: charts.Manner) -> charts.Drawn:
    """Every country that has room for it, with its figure: its name over it, or the figure alone."""
    words: list[Setting] = []
    for region in (region for group in shaded.groups for region in group):
        shapes = [
            shape
            for each in atlas.Land(shaded.on, "#000000", of=region).drawn(manner).colours
            for shape in each.shapes
        ]
        figure = f"{grams[region.code]:,.0f}"
        name = SHORT.get(region.code, region.name.upper())
        words += _fitted((name, figure), shapes, NAMED) or _fitted((figure,), shapes, FIGURED)
    return charts.Drawn(words=words)


def _fitted(
    rows: tuple[str, ...], shapes: Sequence[np.ndarray], sizes: tuple[float, float]
) -> list[Setting]:
    """A name and a figure, or a figure, as large as the widest place in a country takes; nothing where that is too small."""
    pattern = Setting("", 100.0, anchor=(0.0, 0.0), align="middle", face=ROMAN)
    # The name's capitals are smaller than the figure under it.
    share = (0.82, 1.0) if len(rows) > 1 else (1.0,)
    set_as = [
        dataclasses.replace(
            pattern, text=row, size=100 * each, tracking=0.0 if row[-1].isdigit() else TRACKED
        )
        for row, each in zip(rows, share, strict=True)
    ]
    wide = max(measure_setting(row)[0] for row in set_as)
    tall = 72.0 + 105.0 * (len(rows) - 1)
    x, y, room = roomiest(shapes, wide / tall)
    size = min(sizes[0], 100 * room / tall / 0.98)
    if size < sizes[1]:
        return []
    foot = y + (tall / 2) * size / 100
    levels = (foot - 1.05 * size, foot) if len(rows) > 1 else (foot,)
    return [
        dataclasses.replace(row, size=row.size * size / 100, anchor=(x, level))
        for row, level in zip(set_as, levels, strict=True)
    ]


def beside(on: atlas.MapPanel, grams: Mapping[str, float]) -> charts.Drawn:
    """The figures of countries too small for theirs, out at sea with a line to each; and why one has none."""
    words, lines = [], []
    for code, (place, off) in BESIDE.items():
        word = Setting(f"{grams[code]:,.0f}", 21.0, anchor=(0.0, 0.0), align="middle", face=ROMAN)
        at = on.at(*place)[0]
        words.append(dataclasses.replace(word, anchor=(at[0] + off[0], at[1] + off[1] + 7)))
        way = np.array(off) / np.hypot(*off)
        lines.append(np.array([at + np.array(off) - way * 25, at]))
    left, top, *_ = on.box
    for n, text in enumerate(("Europe, at", "three times", "the scale")):
        words.append(Setting(text, 23.0, anchor=(left + 16, top + 300 + 27 * n), face=ITALIC))
    x, y = on.at(*NO_FIGURE)[0]
    for n, text in enumerate(("no figure", "since 2022")):
        words.append(Setting(text, 22.0, anchor=(x, y + 25 * n), align="middle", face=ITALIC))
    return charts.Drawn(lines=[charts.Inked(lines, "hair", "exact")], words=words)


def at_sea(on: atlas.MapPanel, grams: Mapping[str, float]) -> charts.Drawn:
    """The names and figures of islands, in the sea beside them."""
    words = []
    for code, place in AT_SEA.items():
        x, y = on.at(*place)[0]
        name = Setting(
            on.countries[code].name.upper(),
            19.0,
            anchor=(x, y),
            align="middle",
            face=ROMAN,
            tracking=0.08,
        )
        words += [
            name,
            Setting(f"{grams[code]:.0f}", 22.0, anchor=(x, y + 23), align="middle", face=ROMAN),
        ]
    return charts.Drawn(words=words)


def seas(world: atlas.MapPanel) -> list[Setting]:
    """The oceans' names, spread along the parallels they lie on."""
    out: list[Setting] = []
    for text, lngs, lats, size in (
        ("PACIFIC", (-165, -128), (22, 22), 34.0),
        ("OCEAN", (-160, -128), (11, 11), 26.0),
        ("NORTH ATLANTIC", (-62, -25), (31, 40), 25.0),
        ("SOUTH ATLANTIC", (-31, 4), (-17, -26), 25.0),
        ("INDIAN OCEAN", (60, 97), (-13, -19), 28.0),
    ):
        lng = np.linspace(*lngs, 40)
        lat = np.linspace(*lats, 40) + 2.5 * np.sin(np.linspace(0, np.pi, 40))
        out += spread_along(world.at(lng, lat), Setting(text, size, anchor=(0.0, 0.0), face=ROMAN))
    return out


def title(at: tuple[float, float], wide: float) -> charts.Drawn:
    """The title, its rows about the middle of a place, with the one thing it says and how to read it under them."""
    x, y = at
    words = []
    for text, size, down in TITLE:
        y += down
        capitals = text.isupper()
        words.append(
            Setting(
                text,
                size,
                anchor=(x, y),
                align="middle",
                face=ROMAN if capitals else ITALIC,
                tracking=0.06 * capitals,
            )
        )
    rule = np.array([(x - 90, y + 26), (x + 90, y + 26)])
    pattern = Setting(SENTENCE, 30, anchor=(x, y + 72), align="middle", face=ITALIC)
    said = paragraph(pattern, wide, leading=1.25)
    foot = said[-1].anchor or at
    small = Setting(TOLD, 22.0, anchor=(x - wide / 2, foot[1] + 44), face=ITALIC)
    words += [*said, *paragraph(small, wide, leading=1.24, hang=1.3)]
    spindle = Pen(width_px=4.0, lift_px=80, lift_to=0.12, vary=0.05, ink=0.95)
    return charts.Drawn(lines=[charts.Inked([rule], spindle, "exact")], words=words)


@dataclasses.dataclass(frozen=True)
class GramScale:
    """The key: a column with each step at its true height, from nothing at its foot.

    Attributes:
        at: Its left side and its foot, in full-size pixels.
        steps: Where one step ends and the next begins.
        most: What its head stands for.
        px_each: How tall a gram is.
        wide: How wide it is.
    """

    at: tuple[float, float]
    steps: tuple[float, ...]
    most: float = 900.0
    px_each: float = 0.62
    wide: float = 74.0

    def level(self, grams: float) -> float:
        """How far down the page some grams are."""
        return self.at[1] - self.px_each * grams

    def boxes(self) -> Iterator[np.ndarray]:
        """Each step's box, from the lowest, and last the one for no figure."""
        x, foot = self.at
        for low, high in pairwise((0.0, *self.steps, self.most)):
            yield _box(x, self.level(high), x + self.wide, self.level(low))
        yield _box(x, foot + 26, x + self.wide, foot + 62)

    def drawn(self, grams: Mapping[str, float], whole: float) -> charts.Drawn:
        """The boxes' lines, the figure at each, countries at theirs, and what the whole world comes to."""
        x, foot = self.at
        right = x + self.wide
        lines = [np.concatenate([box, box[:1]]) for box in self.boxes()]
        ticks, words = [], []
        small = Setting("", 22.0, anchor=(0.0, 0.0), face=ROMAN)
        for step in (0.0, *self.steps):
            y = self.level(step)
            ticks.append(np.array([(x - 12, y), (x, y)]))
            words.append(
                dataclasses.replace(
                    small, text=f"{step:.0f}", anchor=(x - 20, y + 7.5), align="end"
                )
            )
        for code, name in ALONG.items():
            y = self.level(grams[code])
            ticks.append(np.array([(right, y), (right + 26, y)]))
            words += _dotted(name, f"{grams[code]:.0f}", (right + 34, y + 7.5), 330.0)
        y = self.level(whole)
        ticks.append(np.array([(x - 70, y), (x, y)]))
        for n, text in enumerate(("The whole", "World")):
            words.append(
                Setting(text, 24.0, anchor=(x - 82, y - 6 + 26 * n), align="end", face=ITALIC)
            )
        words.append(
            Setting(f"{whole:.0f}", 24.0, anchor=(x - 82, y + 46), align="end", face=ROMAN)
        )
        words.append(
            Setting("no figure for 2024", 24.0, anchor=(right + 34, foot + 52), face=ITALIC)
        )
        for n, text in enumerate(("Scale", "in grams of carbon dioxide to a kilowatt-hour")):
            words.append(
                Setting(
                    text,
                    (30.0, 25.0)[n],
                    anchor=(x + 120, self.level(self.most) - 66 + 34 * n),
                    align="middle",
                    face=(ROMAN, ITALIC)[n],
                    small_caps=n == 0,
                )
            )
        slanted = _slanted((x, foot + 26, right, foot + 62))
        return charts.Drawn(
            lines=[charts.Inked(lines, "fine"), charts.Inked([*ticks, *slanted], "hair")],
            words=words,
        )


def _box(left: float, top: float, right: float, foot: float) -> np.ndarray:
    """A box's four corners."""
    return np.array([(left, top), (right, top), (right, foot), (left, foot)])


def _slanted(box: Box, apart: float = 9.0) -> list[np.ndarray]:
    """The slanting lines that `atlas.Shaded` rules over a country with no figure, in a box."""
    left, top, right, foot = box
    lines = []
    for at in np.arange(left + apart, right + foot - top, apart * math.sqrt(2)):
        low, high = max(at - (foot - top), left), min(at, right)
        lines.append(np.array([(low, top + at - low), (high, top + at - high)]))
    return lines


def _dotted(name: str, figure: str, at: tuple[float, float], wide: float) -> list[Setting]:
    """A row of a table: a name, a line of dots, and a figure at its right end."""
    x, y = at
    left = Setting(name, 24.0, anchor=(x, y), face=ITALIC)
    right = Setting(figure, 23.0, anchor=(x + wide, y), align="end", face=ROMAN)
    begin, end = x + measure_setting(left)[0] + 10, x + wide - measure_setting(right)[0] - 8
    dots = [
        Setting(".", 20.0, anchor=(float(at), y), face=ROMAN)
        for at in np.arange(end - 6, begin, -13.0)
    ]
    return [left, *dots, right]


def foot_of(size: tuple[int, int]) -> list[Setting]:
    """Whose figures they are and what it is after, under the frame."""
    w, h = size
    credit = Setting(CREDIT, 23.0, anchor=(90.0, h - 58.0), face=ITALIC)
    return [
        credit,
        dataclasses.replace(credit, text=IMPRINT, anchor=(w - 90.0, h - 58.0), align="end"),
    ]
