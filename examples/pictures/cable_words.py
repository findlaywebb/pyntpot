"""What is lettered on the map of electricity by cable: its title, its note, its table, and the names and figures on it.

`on_band` sets words on a band, wherever it goes, and `edges` are its two sides. The rest are `Setting`s at places on the
page, in full-size pixels, for one part of a chart each.

It is a helper, not a picture.
"""

from dataclasses import replace

import numpy as np
from cable_map import SIZE, Cables

from pyntpot.charts import Drawn, FlowBand, Inked
from pyntpot.letters import Align, Setting, measure_setting, mixed_line, paragraph

ITALIC, ROMAN, SCRIPT = "engraver-italic", "engraver-roman", "copperplate"
#: The ink of a country's name, which lies under everything else in a reader's eye.
PALE = "#958a7b"
#: The ink of a water's.
WATER = "#7b8078"
#: How far a letter's feet are from the middle of its height, in type sizes.
FEET = 0.33
#: How far the letters that hang under their feet do so, in type sizes; and which those are.
DEEP, HANGING = 0.22, frozenset("gjpqy,")
#: The clear paper left round a word, in pixels.
CLEAR_PX = 5.0

TITLE = (
    ("Figurative Map ", 88.0),
    ("of the Electricity that came into ", 58.0),
    ("Great Britain", 76.0),
    (", and went out of it, by Cable in ", 58.0),
    ("2025.", 76.0),
)
UNDER_TITLE = "Drawn from the half-hourly records of the National Energy System Operator."

NOTE = """\
The quantities of electricity are represented by the widths of the coloured bands, one millimetre for every \
400 gigawatt-hours, the sheet being 55 centimetres wide. They are also written on the bands, in thousands of \
gigawatt-hours. The red is what came into Great Britain, the blue what went out of it; the two ways of one \
cable lie side by side, each keeping to its left.
Nearly all of it came in by the south and the east, and half from France. Of what went out, near half went \
west, to the two parts of Ireland, and the rest went back by the cables that had brought it. The \
Netherlands came nearest to even, with 2.9 in and 2.5 out. In every month more came in than went out.
The three French cables lie so close together that they had to be set apart, and the Strait of Dover \
is drawn at twice the scale of the rest. The bands do not follow the cables on the sea bed, and they run on a \
little way inland. A band too thin to be seen has a fine line along it, which stands for no quantity."""

#: A country's name, its size, where the middle of its foot is, and its spacing.
COUNTRIES = (
    ("GREAT", 62.0, (1684.0, 1812.0), 0.24),
    ("BRITAIN", 62.0, (1684.0, 1886.0), 0.24),
    ("FRANCE", 100.0, (2836.0, 2680.0), 0.30),
    ("NORWAY", 56.0, (2846.0, 640.0), 0.20),
    ("DENMARK", 38.0, (2918.0, 1000.0), 0.12),
    ("THE", 34.0, (2878.0, 1858.0), 0.16),
    ("NETHERLANDS", 44.0, (2878.0, 1912.0), 0.16),
    ("BELGIUM", 44.0, (2718.0, 2170.0), 0.20),
    ("IRELAND", 58.0, (996.0, 1640.0), 0.20),
)
#: A sea's name, its size, and the line it is written along.
WATERS = (
    ("North Sea", 66.0, ((2108, 1420), (2278, 1370), (2448, 1280), (2598, 1170))),
    ("English Channel", 44.0, ((1190, 2530), (1360, 2546), (1560, 2524))),
    ("Irish Sea", 34.0, ((1258, 1640), (1348, 1636), (1428, 1640))),
)
#: A place, where its name begins or ends, and which of the two.
PLACES: tuple[tuple[str, tuple[float, float], Align], ...] = (
    ("Folkestone", (1896.0, 2118.0), "end"),
    ("Sangatte", (2348.0, 2222.0), "start"),
    ("Folkestone,", (1820.0, 2186.0), "end"),
    ("by the Tunnel", (1820.0, 2219.0), "end"),
    ("Peuplingues", (2050.0, 2446.0), "end"),
    ("Lee-on-the-Solent", (1486.0, 2212.0), "end"),
    ("Merville-Franceville-Plage", (1568.0, 2782.0), "start"),
    ("Pegwell Bay", (2128.0, 2077.0), "start"),
    ("Zeebrugge", (2392.0, 2172.0), "start"),
    ("Isle of Grain", (1808.0, 2026.0), "end"),
    ("Maasvlakte", (2510.0, 1974.0), "start"),
    ("Sandilands", (1754.0, 1610.0), "end"),
    ("Houstrup Strand", (2762.0, 1212.0), "end"),
    ("Cambois", (1594.0, 1478.0), "end"),
    ("Kvilldal", (2726.0, 498.0), "start"),
    ("Auchencrosh", (1428.0, 1362.0), "start"),
    ("Ballycronan More", (1245.0, 1552.0), "end"),
    ("Prestatyn", (1568.0, 1730.0), "start"),
    ("Rush", (1230.0, 1682.0), "start"),
    ("Freshwater West", (1352.0, 2122.0), "end"),
    ("Baginbun", (1135.0, 2050.0), "end"),
)


def edges(band: FlowBand) -> tuple[np.ndarray, np.ndarray]:
    """A band's left and right edge, each from one end of it to the other."""
    left, right = (np.concatenate(side) for side in zip(*band.edges(), strict=True))
    moves = np.append(True, np.hypot(*np.diff(left + right, axis=0).T) > 0)
    return left[moves], right[moves]


def on_band(
    band: FlowBand, share: float, text: str, size: float, *, off: FlowBand | None = None
) -> Setting:
    """Words on a band: along it, or across it where that is nearer to level and there is room.

    Args:
        band: The band.
        share: How far along its way the middle of the words is, 0 to 1.
        text: The words.
        size: The type size.
        off: The band beside it, when the words stand clear of this one, on the side away from that.
    """
    left, right = edges(band)
    middle = (left + right) / 2
    gone = np.append(0, np.cumsum(np.hypot(*np.diff(middle, axis=0).T)))
    word = Setting(text, size, anchor=(0.0, 0.0), align="middle", face=ITALIC)
    half = 0.56 * measure_setting(word)[0]
    here = share * gone[-1]

    def at(run: np.ndarray) -> np.ndarray:
        return np.stack([np.interp(run, gone, middle[:, axis]) for axis in (0, 1)], axis=1)

    (start, end), (place,) = at(np.array([here - 4, here + 4])), at(np.array([here]))
    way = (end - start) / np.hypot(*(end - start))
    room = np.hypot(*(left - right).T).max()
    along = abs(way[0]) >= abs(way[1]) or (off is None and 2 * half > room)
    if along:
        line = at(np.linspace(here - half, here + half, 24))
    else:
        line = place + np.array([-way[1], way[0]]) * np.array([[-half], [half]])
    line = line[::-1] if line[0, 0] > line[-1, 0] else line
    turn = np.gradient(line, axis=0)
    feet = np.stack([-turn[:, 1], turn[:, 0]], axis=1) / np.hypot(*turn.T)[:, None]
    line = line + feet * FEET * size
    if off is not None:
        near = int(np.argmin(np.abs(gone - here)))
        other = edges(off)
        aside = middle[near] - (other[0] + other[1])[near] / 2
        clear = np.hypot(*(left - right)[near]) / 2 + (0.62 * size if along else half + 0.1 * size)
        line = line + aside / np.hypot(*aside) * clear
    return Setting(text, size, path=line, align="middle", face=ITALIC)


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


def figure(amount: float) -> str:
    """Gigawatt-hours as they are written on a band: in thousands, to a tenth, or to a hundredth under one."""
    thousands = amount / 1000
    return f"{thousands:.1f}" if thousands >= 1 else f"{thousands:.2f}"


def title() -> list[Setting]:
    """The title over the map, in one line of two sizes, and the row under it."""
    first = Setting(
        TITLE[0][0], TITLE[0][1], anchor=(SIZE[0] / 2, 206.0), align="middle", face=SCRIPT
    )
    row = mixed_line([replace(first, text=text, size=size) for text, size in TITLE])
    under = Setting(UNDER_TITLE, 38.0, anchor=(SIZE[0] / 2, 278.0), align="middle", face=ITALIC)
    return [*row, under]


def note() -> list[Setting]:
    """The explanation, in the Atlantic."""
    pattern = Setting(NOTE, 35.0, anchor=(136.0, 420.0), face=ITALIC)
    return list(paragraph(pattern, 830.0, leading=1.28, indent=1.4))


def names() -> list[Setting]:
    """The countries, large and pale, and the waters between them."""
    lands = [
        Setting(text, size, anchor=at, align="middle", face=ROMAN, tracking=apart, ink=PALE)
        for text, size, at, apart in COUNTRIES
    ]
    lands += [
        Setting(text, 29.0, anchor=(1054.0, y), align="middle", face=ROMAN, tracking=0.1, ink=PALE)
        for text, y in (("NORTHERN", 1450.0), ("IRELAND", 1490.0))
    ]
    seas = [
        Setting(text, size, path=line, align="middle", face=ITALIC, tracking=0.16, ink=WATER)
        for text, size, line in WATERS
    ]
    places: list[Setting] = [
        Setting(text, 29.0, anchor=at, align=align, face=ITALIC) for text, at, align in PLACES
    ]
    return lands + seas + places


def sums(held: Cables) -> list[Setting]:
    """What came in and went out under the names of Great Britain, France and Ireland."""
    france = np.array([country == "France" for country in held.country])
    ireland = np.array([country == "Ireland" for country in held.country])
    every = np.ones(len(held.name), bool)
    said = (
        (f"{figure(held.came[every].sum())} came in,", 1684.0, 1935.0),
        (f"{figure(held.went[every].sum())} went out", 1684.0, 1974.0),
        (
            f"{figure(held.came[france].sum())} came from it, {figure(held.went[france].sum())} went to it",
            2836.0,
            2746.0,
        ),
        (f"{figure(held.went[ireland].sum())} went to it", 1003.0, 1688.0),
    )
    return [Setting(text, 34.0, anchor=(x, y), align="middle", face=ITALIC) for text, x, y in said]


def table(held: Cables) -> Drawn:
    """Every cable's quantities, ruled and added up, in the corner under Ireland."""
    left, top, row = 136.0, 2330.0, 43.0
    columns = (left, left + 250, left + 660, left + 850)
    heads = ("Cable", "To or from", "Came in", "Went out")
    words = [
        Setting("The quantities, in gigawatt-hours.", 36.0, anchor=(left, top), face=ITALIC),
        *_row(heads, columns, top + 62, 29.0),
    ]
    first = top + 62 + 1.25 * row
    rows = zip(held.name, held.country, held.came, held.went, strict=True)
    for n, (name, country, came, went) in enumerate(rows):
        cells = (name, country, f"{came:,.0f}", f"{went:,.0f}")
        words += _row(cells, columns, first + n * row, 32.0)
    last = first + len(held.name) * row + 0.3 * row
    sums = ("In all", "", f"{held.came.sum():,.0f}", f"{held.went.sum():,.0f}")
    words += _row(sums, columns, last, 32.0)
    levels = (top + 62 + 0.36 * row, last - 0.98 * row, last + 0.42 * row)
    rules = [np.array([(left, y), (columns[-1], y)]) for y in levels]
    middle = columns[2] - 156
    rules += [np.array([(middle, top + 34), (middle, last + 0.42 * row)])]
    return Drawn(lines=[Inked(rules, "hair", "ruled")], words=words)


def _row(
    cells: tuple[str, ...], columns: tuple[float, ...], y: float, size: float
) -> list[Setting]:
    """One row of the table: two cells from the left, and two up to the right."""
    return [
        Setting(cell, size, anchor=(x, y), align="start" if n < 2 else "end", face=ITALIC)  # noqa: PLR2004
        for n, (cell, x) in enumerate(zip(cells, columns, strict=True))
        if cell
    ]


def imprint() -> list[Setting]:
    """Under the border: whose data it is, and that the sheet is new."""
    y = SIZE[1] - 56.0
    credit = Setting(
        "Supported by National Energy SO Open Data", 31.0, anchor=(100.0, y), face=ITALIC
    )
    ours = "In the manner of C. J. Minard's map of English coal sent abroad in 1864. Painted with pyntpot, 2026."
    return [credit, replace(credit, text=ours, anchor=(SIZE[0] - 100.0, y), align="end")]
