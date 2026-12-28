"""What is lettered on the map of the Moon's shadow, and where the map is on the page.

`MAP` is the map's panel. `title`, `years_on_map`, `names` and `explanation` are what is lettered, and `clearing` is the
room a word asks of a coast.

Places on the page are full-size pixels, y down. It is a helper, not a picture.
"""

import numpy as np
from eclipse_paths import EAST, NORTH, SOUTH, WEST, towns_at, tracks

from pyntpot.charts import Drawn, Inked, Panel
from pyntpot.letters import Setting, measure_setting, paragraph

ITALIC, ROMAN, SCRIPT = "engraver-italic", "engraver-roman", "copperplate"
#: The map, at 250 pixels a degree of latitude.
MAP = Panel.of_map((290.0, 520.0, 2226.0, 3520.0), (WEST, EAST), (SOUTH, NORTH))
#: What is yet to come; what is said on the bare land; and the name of a water.
RED, PALE, WATER = "#a5302a", "#6b5638", "#6f7f86"
BLACK = "#26211d"
#: White body colour, for what stands in the dark of the oval, and the town that does.
WHITE, IN_THE_DARK = "#fbf5e6", "London"
#: The clear paper left round a word, in pixels, and how far the letters that hang under their feet do so, in sizes.
CLEAR_PX, DEEP, HANGING = 5.0, 0.22, frozenset("gjpqy,")

#: The year this sheet was made: a road after it is still to come.
THIS_YEAR = 2026
#: Where what is said of the years begins.
SAID_X = 2572.0


def clearing(word: Setting) -> np.ndarray:
    """The shape round one row of words that a fine line is left out of: their own box, and a little more."""
    wide, tall = measure_setting(word)
    begins = {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align]
    if word.anchor is None:
        path = np.asarray(word.path, np.float64)
        gone = np.append(0, np.cumsum(np.hypot(*np.diff(path, axis=0).T)))
        first = begins * max(gone[-1] - wide, 0)
        run = np.linspace(first, min(first + wide, gone[-1]), 24)
        feet = np.stack([np.interp(run, gone, path[:, axis]) for axis in (0, 1)], axis=1)
    else:
        feet = np.asarray(word.anchor) + np.array([(-begins * wide, 0), ((1 - begins) * wide, 0)])
    way = np.gradient(feet, axis=0)
    way /= np.hypot(*way.T)[:, None]
    feet[[0, -1]] += way[[0, -1]] * np.array([[-CLEAR_PX], [CLEAR_PX]])
    down = np.stack([-way[:, 1], way[:, 0]], axis=1)
    under = CLEAR_PX + DEEP * word.size * bool(HANGING & set(word.text))
    return np.concatenate([feet - down * (CLEAR_PX + tall), (feet + down * under)[::-1]])


def title() -> list[Setting]:
    """The two rows over the map, across the whole sheet, as Halley's are."""
    x = 3460.0 / 2
    return [
        Setting(
            "The Roads of the Moon's Shadow over Britain and Ireland",
            103.0,
            anchor=(x, 292.0),
            align="middle",
            face=ROMAN,
        ),
        Setting(
            "in every total Eclipse of the Sun from 1700 to 2100, after the Map that Edmond Halley published in 1715",
            56.0,
            anchor=(x, 380.0),
            align="middle",
            face=ITALIC,
        ),
    ]


GAP = ("Two hundred and three years", "without a road upon the land.")
NOTE = """\
A road is where the Moon's shadow went, and where for a minute or two the Sun was wholly hidden. Each \
has one tint, so that what is darker has been crossed more than once. The roads gone by are ruled. Those \
to come are dotted, in red, as Halley dotted the road of 1724 when it was to come. A road with no tint \
kept to the sea."""
SHARES = """\
Of a hundred parts of the land, 46 have no road in the four centuries, 40 have one, 9 have two, and \
between 5 and 6 have three or four."""


def explanation() -> list[Setting]:
    """What the years without a road are, and under it how the map is read."""
    words = [
        Setting(row, 54.0, anchor=(SAID_X, 1130.0 + 66 * n), face=ITALIC)
        for n, row in enumerate(GAP)
    ]
    for text, top in ((NOTE, 1272.0), (SHARES, 1790.0)):
        pattern = Setting(text, 37.0, anchor=(SAID_X, top), face=ITALIC)
        words += paragraph(pattern, 690.0, leading=1.26)
    return words


#: What is said across the bare north, a row at a time, and where the middle of the first row is.
BARE, BARE_AT = ("Scotland's mainland:", "no road in four", "hundred years"), (1291.0, 1435.0)
#: A sea's name, its size, and the line it is written along.
WATERS = (
    ("The North Sea", 58.0, ((1781.0, 1332.0), (1997.0, 1270.0), (2212.0, 1182.0))),
    ("The Irish Sea", 32.0, ((1072.0, 2383.0), (1208.0, 2365.0), (1351.0, 2340.0))),
    ("The Atlantic Ocean", 54.0, ((319.0, 1932.0), (519.0, 1858.0), (778.0, 1720.0))),
)
#: A place's name in the file of the coast, its name here, which way that goes from it, and how far aside and down it
#: begins, in pixels.
PLACES = (
    ("London", "London", "start", 13.0, 10.0),
    ("Penzance", "Penzance", "end", -36.0, -8.0),
    ("Plymouth", "Plymouth", "start", 8.0, 42.0),
    ("Cork", "Cork", "end", -13.0, 6.0),
    ("Galway", "Galway", "start", 13.0, 10.0),
    ("Dublin", "Dublin", "end", -13.0, 10.0),
    ("Belfast", "Belfast", "end", -13.0, 10.0),
    ("Edinburgh", "Edinburgh", "start", 13.0, 14.0),
    ("Aberdeen", "Aberdeen", "start", 13.0, 10.0),
    ("Liverpool", "Liverpool", "start", 13.0, 10.0),
    ("Swansea", "Abertawe", "end", -13.0, 10.0),
)
#: A year on its road or beside it, its size, and how far along the page and down it the middle of its foot is. With no
#: way down it stands clear of the road's northern edge.
ON_ROADS = (
    (1715, 118.0, 2063.0, None),
    (1724, 92.0, 756.0, None),
    (1927, 62.0, 1975.0, None),
    (1999, 56.0, 390.0, 3237.0),
    (2090, 92.0, 448.0, 3035.0),
    (2081, 54.0, 656.0, 3455.0),
    (1954, 38.0, 1979.0, 645.0),
    (1733, 32.0, 2054.0, 570.0),
    (1851, 32.0, 2173.0, 640.0),
    (1925, 48.0, 706.0, 1008.0),
    (2015, 48.0, 505.0, 720.0),
    (1916, 32.0, 390.0, 3403.0),
)
#: How far off a road's edge a year stands, in type sizes.
OFF = 0.2
#: The island of the shortest crossing, which needs no ring, and where its name begins.
ISLAND, ISLAND_AT = "Unst", (1770.0, 590.0)


def years_on_map() -> list[Setting]:
    """Each road's year, leaning as the road does."""
    words = []
    for track in tracks():
        _, size, along, down = next(row for row in ON_ROADS if row[0] == track.year)
        side = track.high if down is None else (track.low + track.high) / 2
        near = np.array([along - 57.0, along, along + 57.0])
        before, at, after = np.stack([near, np.interp(near, *MAP.at(track.lon, side).T)], 1)
        way = (after - before) / np.hypot(*(after - before))
        beside = at + np.array([way[1], -way[0]]) * OFF * size
        foot = beside if down is None else np.array([along, down])
        words.append(
            Setting(
                str(track.year),
                size,
                path=[foot - 3 * size * way, foot + 3 * size * way],
                align="middle",
                face=ROMAN,
                ink=RED if track.year > THIS_YEAR else "label",
            )
        )
    return words


def names() -> Drawn:
    """The waters and what is said of Scotland, pale, and the few towns, each a small ring."""
    x, y = BARE_AT
    bare = [
        Setting(row, 42.0, anchor=(x, y + 50 * n), align="middle", face=ITALIC, ink=PALE)
        for n, row in enumerate(BARE)
    ]
    seas = [
        Setting(
            text,
            size,
            path=line,
            align="middle",
            face=ITALIC,
            tracking=0.12,
            ink=WATER,
        )
        for text, size, line in WATERS
    ]
    bare.append(Setting(ISLAND, 32.0, anchor=ISLAND_AT, face=ITALIC))
    turn = np.linspace(0, 2 * np.pi, 24)
    rings, white_rings, bare_round, towns = [], [], [], []
    where = towns_at()
    for town, text, align, aside, under in PLACES:
        x, y = MAP.at(*where[town])[0]
        round_it = np.stack([np.cos(turn), np.sin(turn)], 1)
        dark = text == IN_THE_DARK
        (white_rings if dark else rings).append(5.5 * round_it + (x, y))
        bare_round.append(10 * round_it + (x, y))
        towns.append(
            Setting(
                text,
                32.0,
                anchor=(x + aside, y + under),
                align=align,
                face=ITALIC,
                ink=WHITE if dark else "label",
            )
        )
    return Drawn(
        lines=[Inked(rings, "heavy", "exact"), Inked(white_rings, "heavy", "exact", colour=WHITE)],
        words=[*bare, *seas, *towns],
        clear=bare_round,
    )
