"""The upright line of years beside the map of the Moon's shadow: 1700 to 2100, true to time, a disc for each eclipse.

`ECLIPSES` is what is said of each, and `line_of_years` the whole of it as a part of a chart. An eclipse that touched
the land is a dark disc with the Sun's light round it, and one that kept to the sea a small ring.

Places on the page are full-size pixels, y down. It is a helper, not a picture.
"""

from dataclasses import dataclass

import numpy as np
from shadow_words import BLACK, ITALIC, RED, ROMAN, SAID_X

from pyntpot.charts import Coloured, Drawn, Inked
from pyntpot.letters import Setting

#: The line of years: where it stands, and where 1700 and 2100 are on it.
LINE_X, YEARS = 2484.0, ((1700, 520.0), (2100, 3520.0))
#: Half the width of an eclipse that touched the land, and of one that kept to the sea.
DISC, RING = 23.0, 8.0
#: How many rays of light there are round a dark disc.
RAYS = 24
#: How far out they reach by turns, in the disc's own size. None is long straight up: two eclipses stand nine years apart.
REACH = (1.5, 1.3, 1.85, 1.3, 1.5, 1.3, 1.36, 1.3, 1.5, 1.3, 1.85, 1.3)
#: Every how many years one is figured.
FIGURED = 50
#: The day this sheet was made, in years.
NOW = 2026.99


@dataclass(frozen=True)
class Eclipse:
    """An eclipse on the line of years.

    Attributes:
        when: Its year, with the month as a part of it.
        head: Its date as it is lettered; empty for one that touched no land.
        said: The rows under the date.
        foot: Where the first row stands on the page, up and down.
        elbow: How far from the line of years its leader turns, in pixels, so that no two leaders meet.
        aside: How far from the line of years it stands, for one that another would hide.
    """

    when: float
    head: str
    said: tuple[str, ...]
    foot: float
    elbow: float = 72.0
    aside: float = 0.0

    @property
    def coming(self) -> bool:
        """Whether it is still to come."""
        return self.when > NOW


#: The twelve, in order, and what is said of each. The seconds are the longest on the land of these islands.
ECLIPSES = (
    Eclipse(
        1715.34,
        "3 May 1715",
        (
            "In the morning, from Scilly to the Humber.",
            "The dark oval is the shadow as it stood at",
            "eight minutes past nine by Greenwich. Halley,",
            "in London, was in it for three minutes and",
            "23 seconds by his own account.",
        ),
        580.0,
    ),
    Eclipse(1724.39, "22 May 1724", ("In the evening, from Galway to Sussex.",), 878.0),
    Eclipse(1733.36, "", ("1733, the North Sea",), 984.0, elbow=58.0),
    Eclipse(1851.57, "", ("1851, the North Sea",), 1665.0),
    Eclipse(1916.09, "", ("1916, the Atlantic",), 2110.0, elbow=58.0),
    Eclipse(1925.07, "", ("1925, the Atlantic",), 2156.0, aside=48.0),
    Eclipse(
        1927.49,
        "29 June 1927",
        ("Soon after sunrise, from Llŷn to Hartlepool.", "Twenty-four seconds."),
        2243.0,
    ),
    Eclipse(1954.5, "30 June 1954", ("In Shetland, on Unst and the north of Yell.",), 2446.0),
    Eclipse(
        1999.61,
        "The last: 11 August 1999",
        ("In Cornwall and the south of Devon.", "Two minutes in Penzance."),
        2744.0,
    ),
    Eclipse(2015.22, "", ("2015, the Atlantic",), 2893.0),
    Eclipse(2081.67, "3 September 2081", ("On Guernsey and Jersey alone.",), 3136.0, elbow=58.0),
    Eclipse(
        2090.73,
        "23 September 2090",
        (
            "The next in Britain and Ireland, toward",
            "sunset: in the south-west of Ireland, and",
            "from Cornwall to Sussex. In Scilly it will",
            "last two minutes 45 seconds. A child born",
            "as this was drawn will be sixty-three.",
        ),
        3282.0,
    ),
)


def _down(year: float) -> float:
    """How far down the page a year is."""
    (first, top), (last, bottom) = YEARS
    return top + (year - first) / (last - first) * (bottom - top)


def _disc(each: Eclipse) -> np.ndarray:
    """An eclipse's circle: a large one where it touched the land, and a small ring where it kept to the sea."""
    turn, half = np.linspace(0, 2 * np.pi, 48), DISC if each.head else RING
    middle = np.array([LINE_X + each.aside, _down(each.when)])
    return middle + half * np.stack([np.cos(turn), np.sin(turn)], 1)


def _rays(each: Eclipse) -> list[np.ndarray]:
    """The Sun's light round a hidden Sun: strokes out from the disc, long by turns and short."""
    out = []
    for n in range(RAYS if each.head else 0):
        turn = 2 * np.pi * n / RAYS
        way = np.array([np.cos(turn), np.sin(turn)])
        ends = DISC * np.array([[1.16], [REACH[n % len(REACH)]]])
        out.append(way * ends + np.array([LINE_X, _down(each.when)]))
    return out


def _leader(each: Eclipse) -> np.ndarray:
    """The line from an eclipse to what is said of it: level, then up or down, then level."""
    y, middle = _down(each.when), each.foot - (17 if each.head else 9)
    start = LINE_X + each.aside + (2.1 * DISC if each.head else 1.6 * RING)
    turn = LINE_X + each.elbow
    return np.array([(start, y), (turn, y), (turn, middle), (SAID_X - 14, middle)])


def _said(each: Eclipse) -> list[Setting]:
    """An eclipse's date and the rows under it; or, for one that touched no land, one small row."""
    ink = RED if each.coming else "label"
    head = Setting(each.head, 52.0, anchor=(SAID_X, each.foot), face=ROMAN, ink=ink)
    size, first = (36.0, each.foot + 47) if each.head else (31.0, each.foot)
    rows = [
        Setting(row, size, anchor=(SAID_X, first + 44 * n), face=ITALIC)
        for n, row in enumerate(each.said)
    ]
    return [head, *rows] if each.head else rows


def _scale() -> Drawn:
    """The upright line, a tick at every ten years, a figure at every fifty, and where this sheet falls."""
    (first, top), (last, bottom) = YEARS
    ticks, words = [], []
    for year in range(first, last + 1, 10):
        figured = year % FIGURED == 0
        ticks.append(
            np.array([(LINE_X - (26 if figured else 13), _down(year)), (LINE_X, _down(year))])
        )
        if figured:
            # The two at the ends stand inside them.
            under = {first: 28, last: 0}.get(year, 14)
            anchor = (LINE_X - 46, _down(year) + under)
            words.append(Setting(str(year), 40.0, anchor=anchor, align="end", face=ROMAN))
    now = _down(NOW)
    text = "This sheet was drawn here, at the end of 2026."
    words.append(Setting(text, 36.0, anchor=(SAID_X, now + 11), face=ITALIC, ink=RED))
    return Drawn(
        lines=[
            Inked(ticks, "fine", gives_way=True),
            Inked([np.array([(LINE_X, top), (LINE_X, bottom)])], "outline", gives_way=True),
            Inked([np.array([(LINE_X - 40, now), (SAID_X - 14, now)])], "fine", colour=RED),
        ],
        words=words,
    )


def line_of_years() -> Drawn:
    """The upright scale from 1700 to 2100 with the eclipses on it, and what is said of each."""
    been = [each for each in ECLIPSES if not each.coming]
    coming = [each for each in ECLIPSES if each.coming]
    scale = _scale()
    return Drawn(
        colours=[
            Coloured([_disc(each) for each in been if each.head], BLACK, strength=5.4, solid=True),
            Coloured([_disc(each) for each in coming], RED, strength=4.0, solid=True),
        ],
        lines=[
            *scale.lines,
            Inked([line for each in been for line in (_disc(each), *_rays(each))], "fine", "exact"),
            Inked(
                [line for each in coming for line in (_disc(each), *_rays(each))],
                "fine",
                "exact",
                colour=RED,
            ),
            Inked([_leader(each) for each in ECLIPSES], "fine"),
        ],
        words=[*scale.words, *(word for each in ECLIPSES for word in _said(each))],
        clear=[_disc(each) for each in been if not each.head],
    )
