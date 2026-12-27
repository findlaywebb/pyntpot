"""The lettering of `where_refugees_live.py`: its title, its key, the names of the countries, and a figure on each band.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Mapping

import numpy as np
from branching_bands_kit import Stretch

from pyntpot import atlas, charts
from pyntpot.ink import Box
from pyntpot.letters import Setting, measure_setting, paragraph

ROMAN, ITALIC = "engraver-roman", "engraver-italic"

TITLE = (
    ("Figurative map of the", 27.0, 0.0),
    ("REFUGEES OF THE WORLD", 45.0, 54.0),
    ("the countries they fled and those where they live", 27.0, 42.0),
    ("AT THE END OF 2025", 29.0, 44.0),
)
SENTENCE = "Nearly two in every three had fled one of six countries."
TOLD = (
    "A band is as wide as the people are many, and the figures are thousands of people. It goes from the country they fled to the "
    "one where they live now. It is not the journeys of one year, for many have lived there a long time, and it is not the road "
    "they took.\n"
    "They are refugees, people who wait for an answer to a claim for asylum, and others who need protection abroad. Those who "
    "fled within their own country are not counted, nor are Palestinians in the care of UNRWA.\n"
    "The fifty greatest groups are drawn, all those of over 150,000. They are {drawn:.0f} million of {whole:.0f} million people."
)
CREDIT = "Data: UNHCR Refugee Population Statistics Database, CC BY 4.0."
IMPRINT = "In the manner of C. J. Minard's map of the world's emigrants, 1862. Painted with pyntpot, 2026."

#: Where names stand, in degrees: the parts of the world, the countries that people fled, and those where they live.
PARTS = {
    "NORTH AMERICA": (-97.0, 42.0),
    "SOUTH AMERICA": (-46.0, -20.5),
    "EUROPE": (44.0, 57.0),
    "ASIA": (84.0, 45.0),
    "AFRICA": (23.5, -20.0),
}
FLED = {
    "VENEZUELA": (-54.4, 6.2),
    "UKRAINE": (40.0, 50.0),
    "SYRIA": (44.9, 36.7),
    "AFGHANISTAN": (69.0, 37.6),
    "SUDAN": (36.6, 18.4),
    "SOUTH\nSUDAN": (26.5, 5.5),
    "MYANMAR": (89.6, 16.4),
    "D. R. CONGO": (18.2, -5.6),
    "SOMALIA": (51.6, 4.2),
    "CENTRAL\nAFRICAN\nREPUBLIC": (14.1, 10.5),
    "MALI": (-1.0, 19.6),
    "NIGERIA": (2.6, 7.6),
    "ERITREA": (43.0, 16.0),
    "HAITI": (-73.2, 17.2),
    "NICARAGUA": (-78.2, 13.8),
    "RWANDA": (34.6, -4.0),
    "BURKINA FASO": (-3.6, 10.2),
    "WESTERN\nSAHARA": (-18.4, 25.4),
}
LIVE = {
    "Colombia": (-75.4, 11.4),
    "Ecuador {ECU}": (-86.0, -3.4),
    "Peru": (-81.4, -12.6),
    "Chile": (-75.6, -33.0),
    "Argentina": (-62.4, -37.0),
    "Brazil": (-47.0, -14.4),
    "Spain": (-4.6, 37.6),
    "United States": (-88.0, 36.4),
    "Mexico": (-109.0, 19.6),
    "Guatemala {GTM}": (-98.8, 12.9),
    "Honduras {HND}": (-83.4, 16.3),
    "Costa Rica": (-92.0, 8.6),
    "Canada": (-77.6, 47.6),
    "Germany": (2.9, 50.3),
    "Czechia {CZE}": (13.3, 50.0),
    "Poland": (16.0, 55.0),
    "Britain": (-3.6, 55.0),
    "Romania": (26.2, 44.5),
    "Türkiye": (27.4, 40.4),
    "Lebanon {LBN}": (29.4, 32.6),
    "Iran": (52.6, 29.6),
    "Pakistan": (63.6, 26.2),
    "Bangladesh": (84.4, 21.6),
    "Malaysia": (100.6, 1.6),
    "Chad": (16.4, 17.4),
    "Egypt": (25.6, 28.6),
    "Libya": (16.0, 29.0),
    "Uganda": (35.0, -1.7),
    "Kenya": (42.6, -3.0),
    "Ethiopia": (39.8, 10.0),
    "Mauritania": (-12.8, 16.2),
    "Algeria": (1.4, 29.6),
    "Niger": (12.8, 19.2),
    "Cameroon": (7.6, 2.6),
    "Iraq": (47.4, 31.6),
    "Jordan {JOR}": (41.0, 29.6),
}


#: The bands too short for a figure, by where they end, and whose they are; the figure stands after the name.
BY_THE_NAME = {
    "LBN": ("SYR", "LBN"),
    "JOR": ("SYR", "JOR"),
    "ECU": ("VEN", "ECU"),
    "CZE": ("UKR", "CZE"),
    "HND": ("HND", "USA"),
    "GTM": ("GTM", "USA"),
}
#: A band with its figure on an earlier stretch than its last, by where that stretch ends.
EARLIER = {"DEU of AFG": "sofia"}
#: Where along its band a figure stands, 0 to 1, if not at 0.6; and the narrow bands that have it under them and not over.
ALONG = {
    "TUR": 0.55,
    "sofia": 0.3,
    "DEU": 0.45,
    "POL": 0.5,
    "DEU of SYR": 0.35,
    "GBR": 0.75,
    "UGA": 0.5,
    "PER": 0.5,
    "BGD": 0.45,
    "CHL": 0.7,
    "COL of USA": 0.4,
}
UNDER = {"DEU of SYR", "KEN", "GBR", "CMR", "COD of CAF", "ETH", "COL of USA"}


def title(box: Box) -> charts.Drawn:
    """The title in its box, and the one thing the map says."""
    left, top, right, _ = box
    x, y = (left + right) / 2, top + 50
    words = []
    for text, size, down in TITLE:
        y += down
        face, wide = (ROMAN, 0.06) if text.isupper() else (ITALIC, 0.0)
        words.append(Setting(text, size, anchor=(x, y), align="middle", face=face, tracking=wide))
    words.append(Setting(SENTENCE, 28.0, anchor=(x, y + 56), align="middle", face=ITALIC))
    return charts.Drawn(words=words)


def told(box: Box, px_each: float, drawn: float, whole: float) -> charts.Drawn:
    """What the bands are and whom they leave out, in a box, with three widths over it."""
    left, top, right, _ = box
    boxes, words = [], []
    x = left + 26
    for people, text in ((1e5, "100,000"), (1e6, "1,000,000"), (5e6, "5,000,000 people")):
        wide = people * px_each
        boxes.append(_box(x, top + 66 - wide / 2, x + 60, top + 66 + wide / 2))
        word = Setting(text, 22.0, anchor=(x + 70, top + 73), face=ROMAN)
        words.append(word)
        x += 70 + measure_setting(word)[0] + 26
    pattern = Setting(
        TOLD.format(drawn=drawn / 1e6, whole=whole / 1e6),
        22.0,
        anchor=(left + 26, top + 142),
        face=ITALIC,
    )
    words += paragraph(pattern, right - left - 52, leading=1.25, hang=1.3)
    return charts.Drawn(
        lines=[charts.Inked([np.concatenate([b, b[:1]]) for b in boxes], "fine")], words=words
    )


def names(on: atlas.MapPanel, figures: Mapping[str, str]) -> charts.Drawn:
    """The names on the map: the parts of the world, the countries people fled in capitals, those where they live in italic.

    A name with a code in braces has the figure of the band that ends there after it.
    """
    words = []
    for some, size, face, wide in (
        (PARTS, 27.0, ROMAN, 0.6),
        (FLED, 20.0, ROMAN, 0.12),
        (LIVE, 22.0, ITALIC, 0.02),
    ):
        for text, place in some.items():
            x, y = on.at(*place)[0]
            for n, row in enumerate(text.format_map(figures).split("\n")):
                words.append(
                    Setting(
                        row,
                        size,
                        anchor=(x, y + 1.15 * size * n),
                        align="middle",
                        face=face,
                        tracking=wide,
                    )
                )
    return charts.Drawn(words=words)


def figure_on(stretch: Stretch, size: float = 22.0) -> Setting:
    """A stretch's thousands of people, written along it where it is broad and beside it where it is narrow."""
    end = stretch.way[-1]
    leftward = stretch.middle[-1, 0] < stretch.middle[0, 0]
    line = stretch.middle[::-1] if leftward else stretch.middle
    share = ALONG.get(end, 0.6)
    word = Setting(f"{stretch.amount / 1000:,.0f}", size, anchor=(0.0, 0.0), face=ROMAN)
    wide, _ = measure_setting(word)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    middle = run[-1] * (1 - share if leftward else share)
    near = np.array(
        [
            [np.interp(middle + off, run, line[:, a]) for a in (0, 1)]
            for off in (-wide / 2, 0, wide / 2)
        ]
    )
    way = near[2] - near[0]
    way /= max(float(np.hypot(*way)), 1e-6)
    if stretch.width > 0.85 * size:
        down = 0.36 * size
    elif end in UNDER:
        down = stretch.width / 2 + 0.72 * size + 4
    else:
        down = -stretch.width / 2 - 5
    foot = near[1] + np.array([-way[1], way[0]]) * down
    path = np.stack([foot - way * (wide / 2 + 1), foot + way * (wide / 2 + 1)])
    return dataclasses.replace(word, anchor=None, path=path, align="middle")


@dataclasses.dataclass(frozen=True)
class ColourKey:
    """The key in its box: a sample of each colour with the country it is for.

    Attributes:
        box: Where it is ruled off.
        colours: Each country's name and colour, and how many people had fled it.
    """

    box: Box
    colours: Mapping[str, tuple[str, float]]

    def drawn(self) -> charts.Drawn:
        """The heading, and the samples with a dotted line to each."""
        left, top, right, _ = self.box
        middle = (left + right) / 2
        words = [
            Setting(
                "KEY", 30.0, anchor=(middle, top + 44), align="middle", face=ROMAN, tracking=0.1
            ),
            Setting(
                "The colours show which country people had fled,",
                23.0,
                anchor=(middle, top + 78),
                align="middle",
                face=ITALIC,
            ),
            Setting(
                "with how many had, in thousands.",
                23.0,
                anchor=(middle, top + 107),
                align="middle",
                face=ITALIC,
            ),
        ]
        colours, lines, dots = [], [], []
        y = top + 130
        for name, (colour, people) in self.colours.items():
            sample = _box(right - 236, y, right - 110, y + 30)
            colours.append(charts.Coloured([sample], colour))
            lines.append(np.concatenate([sample, sample[:1]]))
            word = Setting(name, 23.0, anchor=(left + 30, y + 23), face=ROMAN)
            words += [
                word,
                Setting(
                    f"{people / 1000:,.0f}",
                    23.0,
                    anchor=(right - 26, y + 23),
                    align="end",
                    face=ROMAN,
                ),
            ]
            dots.append(
                np.array([(left + 40 + measure_setting(word)[0], y + 19), (right - 246, y + 19)])
            )
            y += 41
        return charts.Drawn(
            colours=colours,
            lines=[charts.Inked(lines, "fine"), charts.Inked(dots, "hair", dash_px=(2.0, 6.0))],
            words=words,
        )


def _box(left: float, top: float, right: float, foot: float) -> np.ndarray:
    """A box's corners."""
    return np.array([(left, top), (right, top), (right, foot), (left, foot)])


def foot_of(size: tuple[int, int]) -> list[Setting]:
    """Whose figures they are and what it is after, under the frame."""
    w, h = size
    credit = Setting(CREDIT, 23.0, anchor=(90.0, h - 58.0), face=ITALIC)
    return [
        credit,
        dataclasses.replace(credit, text=IMPRINT, anchor=(w - 90.0, h - 58.0), align="end"),
    ]
