"""The rocks under the road from the summit of Yr Wyddfa to St Paul's, as a hand-coloured section after William Smith.

Smith put a small section from Snowdon to London on his map of 1815 and published a long one in 1817. This is the same
road from today's figures: the ground from the Shuttle radar's heights, and the rock under each of 801 points from the
British Geological Survey's map. The land and the rock at the surface are measured. How the beds lie below is not: it is
drawn by a rule, which `section_beds.py` gives, and the plate says so.

It is an engraving with its colour put on by hand. The engraver's lines follow the foot of each bed, close together
there and wider above, and say what it is made of: dots for sandstone, long strokes for clay, joints for limestone.
They break up as they go down, where nobody has looked, and `section_lines.py` rules them. The colour is strongest along the same edge.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/geological_section.py out/`; it writes `out/geological-section.png`.
"""

from dataclasses import replace
from pathlib import Path

import numpy as np
from painting_kit import paint_from_command
from section_beds import Section, coloured, necks_coloured, section, shaded
from section_lines import engraved

from pyntpot import charts
from pyntpot.ink import Pen, filled, save_image
from pyntpot.letters import Setting

SIZE, HIGH = 3600, 1560
SEED = 1817
HEIGHTS = (0, 250, 500, 750, 1000)
#: The section's box, how far down the page the sea is, and how much greater heights are drawn than distances.
BOX, SEA, STEEPER = (236.0, 380.0, 3250.0, 1210.0), 740.0, 30
LONG = 321.0
METRE = STEEPER * (BOX[2] - BOX[0]) / (1000 * LONG)
#: What stands within six kilometres of the line, by how far along it is, in kilometres; and which have no church
#: drawn: the hills, and two towns in valleys narrower than one.
PLACES = {
    12.3: "Blaenau Ffestiniog",
    27.8: "Arenig Fawr",
    36.5: "Y Bala",
    63.6: "Llanfyllin",
    77.1: "Y Trallwng",
    101.1: "the Long Mynd",
    111.5: "Wenlock Edge",
    119.1: "Brown Clee",
    141.5: "Bewdley",
    157.5: "Droitwich",
    176.4: "Alcester",
    187.2: "Stratford-upon-Avon",
    200.1: "Shipston-on-Stour",
    216.2: "Banbury",
    236.8: "Bicester",
    253.4: "Waddesdon",
    261.5: "Aylesbury",
    269.0: "Wendover",
    279.7: "Chesham",
    292.2: "Rickmansworth",
    304.4: "Harrow",
}
BARE = (
    "Blaenau Ffestiniog",
    "Arenig Fawr",
    "Y Bala",
    "the Long Mynd",
    "Wenlock Edge",
    "Brown Clee",
)
#: The names on the beds: which bed, where along it the middle is in kilometres, and whether it is a period's.
NAMES = (
    ("Precambrian", 0, 103.6, True),
    ("Lower Ordovician", 2, 18.0, False),
    ("Ordovician", 3, 61.0, True),
    ("Silurian", 5, 125.0, True),
    ("Devonian", 7, 146.0, True),
    ("Carboniferous", 8, 166.0, True),
    ("Permian", 9, 184.0, True),
    ("Triassic", 11, 216.0, True),
    ("Red Marl", 11, 184.0, False),
    ("Jurassic", 12, 262.0, True),
    ("Cretaceous", 18, 301.0, True),
)
#: The names beside the beds that reach the section's end, on the paper there.
BESIDE = {
    12: "Lias",
    13: "Oolite",
    14: "Oxford Clay",
    15: "Kimmeridge Clay",
    17: "Gault",
    18: "Chalk",
    19: "London Clay",
}
#: The beds too crumpled for a name to follow them: theirs is level, so far over the foot.
LEVEL = {0: 136.0, 2: 150.0, 3: 330.0}
#: A leader or a piece of a line shorter than this is left out, in full-size pixels.
SHORTEST = 5
#: How steeply the places' names go up, and what stands for a town and for London, in full-size pixels from the ground.
SLANT = np.radians(62)
CHURCH = [
    np.array(line, float)
    for line in (
        [[3, 3], [3, -11], [18, -11], [18, 3]],
        [[3, -11], [6, -17], [16, -17], [18, -11]],
        [[-7, 3], [-7, -19], [3, -19], [3, 3]],
        [[-8, -19], [-2, -36], [4, -19]],
        [[-1, -3], [-1, -15]],
        [[1, 2], [1, -17]],
    )
]
DOME = np.linspace(np.pi, 0, 15)
ST_PAULS = [
    np.array(line, float)
    for line in (
        [[-36, 3], [-36, -21], [36, -21], [36, 3]],
        [[-36, -13], [36, -13]],
        [[-13, -21], [-13, -36], [13, -36], [13, -21]],
        np.stack([14 * np.cos(DOME), -36 - 19 * np.sin(DOME)], 1),
        [[-3, -54], [-3, -63], [3, -63], [3, -54]],
        [[0, -63], [0, -76]],
        [[-4, -71], [4, -71]],
        [[25, -21], [25, -38], [29, -46], [33, -38], [33, -21]],
        *([[x, -21], [x, -35]] for x in (-9, -4, 1, 6, 10)),
        *([[x, 1], [x, -12]] for x in (-30, -22, -14, 14, 22, 30)),
        *([[x, -37], [0.6 * x, -51]] for x in (5, 9)),
    )
]
TITLE = "Geological Section\nfrom the summit of Yr Wyddfa to St Paul's in London"
NOTE = (
    "Heights are drawn thirty times as great as distances. The ground and the rock at its surface are measured. The "
    "shape of the beds below is not: it is drawn from the order in which they come to the surface, at slopes chosen "
    "for the drawing, and was never surveyed."
)
CREDIT = (
    "After William Smith, 1817. Contains British Geological Survey materials \u00a9 UKRI 2026. Heights: NASA, Shuttle Radar "
    "Topography Mission."
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the section into `out_dir`, and return the path of the image, `geological-section.png`."""
    drawn = section(BOX, SEA, METRE)
    left, top, right, foot = BOX
    up = charts.Linear((SEA - foot) / METRE, (SEA - top) / METRE)
    land = charts.Panel(BOX, across=charts.Linear(0, LONG), up=up)
    staff = charts.Panel((left - 24, top, right, foot), across=charts.Linear(0, LONG), up=up)
    ground = np.stack([left + np.arange(len(drawn.land)), drawn.land], 1)
    sides = [
        np.array([[side, drawn.land[n]], [side, foot]]) for side, n in ((left, 0), (right, -1))
    ]
    parts = [
        charts.Drawn(lines=engraved(drawn, SEA)),
        charts.Drawn(
            lines=[
                charts.Inked([ground], Pen.ruling(3.4), hand="exact"),
                charts.Inked(sides, "fine"),
            ]
        ),
        charts.Drawn(lines=[charts.Inked([np.array([[left, foot], [right, foot]])], "heavy")]),
        charts.Drawn(
            lines=[charts.Inked([np.array([[left, SEA], [right, SEA]])], "fine", gives_way=True)]
        ),
        charts.Drawn(lines=_staff()),
        _places(drawn),
        charts.Drawn(words=[*_names(drawn), *_beside(drawn)]),
        charts.Axis(
            staff,
            "left",
            at=HEIGHTS,
            name="metres",
            texts=("the sea", *map(str, HEIGHTS[1:])),
            ruled=False,
        ),
        charts.Axis(
            land, "foot", at=range(0, 301, 25), name="kilometres from the summit", ruled=False
        ),
    ]
    chart = charts.Chart((SIZE, HIGH), parts, title=TITLE, note=NOTE, credit=CREDIT)
    layers = charts.chart_layers(chart, scale=size / SIZE, seed=SEED)
    sheet = layers.sheet
    layers.colour += coloured(drawn, sheet)
    necks = filled([neck * sheet.scale for neck in drawn.necks], w=sheet.w, h=sheet.h)
    layers.colour += necks_coloured(drawn, sheet, necks) + shaded(drawn, sheet)
    path = out_dir / "geological-section.png"
    save_image(layers.composited(), path, seed=SEED)
    return path


def _staff() -> list[charts.Inked]:
    """The height staff, ruled in blocks of fifty metres, black and white by turns, as Smith's is."""
    middle, half = BOX[0] - 15, 4.5
    ends = SEA - METRE * np.arange(0, 1101, 50.0)
    across = np.arange(-half, half + 0.1, 1.8) + middle
    blacks = [
        np.array([[x, low], [x, high]])
        for low, high in zip(ends[:-1:2], ends[1::2], strict=True)
        for x in across
    ]
    sides = [np.array([[x, ends[0]], [x, ends[-1]]]) for x in (middle - half, middle + half)]
    rungs = [np.array([[middle - half, y], [middle + half, y]]) for y in ends]
    whole = replace(Pen.ruling(2.3), skip=0.0)
    return [charts.Inked(blacks, whole, hand="exact"), charts.Inked([*sides, *rungs], "hair")]


def _slanted(name: str, start: tuple[float, float], size: float = 36) -> Setting:
    """A name that goes up from a point as Smith's hills have theirs, leaning over to the right."""
    along = np.array([np.cos(SLANT), -np.sin(SLANT)])
    first = np.array(start) + 0.33 * size * np.array([np.sin(SLANT), np.cos(SLANT)])
    path = np.stack([first, first + 560 * along])
    return Setting(name, size, path=path, align="start", face="engraver-italic", ink="label")


def _places(drawn: Section) -> charts.Drawn:
    """The places: a church for a town, St Paul's for London, and each name going up from its own."""
    leaders, towns, words = [], [], []
    for far, name in PLACES.items():
        n = round(far / LONG * (len(drawn.land) - 1))
        x, ground = drawn.left + n, drawn.land[n]
        tall = 6.0
        if name not in BARE:
            ground = float(drawn.land[max(n - 7, 0) : n + 4].min()) + 3
            towns += _behind(drawn, [line + np.array([x, ground]) for line in CHURCH])
            tall = 40.0
        clear = min(ground - tall, drawn.land[max(n - 14, 0) : n + 24].min() - 14)
        if ground - tall - clear > SHORTEST:
            leaders.append(np.array([[x, ground - tall], [x, clear]]))
        words.append(_slanted(name, (x, clear - 12)))
    at_london = np.array([BOX[2] - 40, drawn.land[-40:].max()])
    towns += _behind(drawn, [line + at_london for line in ST_PAULS])
    words.append(_slanted("St Paul's", (BOX[2] - 40, at_london[1] - 86)))
    words.append(_slanted("Yr Wyddfa, 1,085 m", (drawn.left + 8, drawn.land[0] - 22), 40))
    return charts.Drawn(
        lines=[charts.Inked(leaders, "hair"), charts.Inked(towns, Pen.ruling(1.9), hand="exact")],
        words=words,
    )


def _behind(drawn: Section, lines: list[np.ndarray]) -> list[np.ndarray]:
    """The parts of a drawing that stand over the ground, for what is behind the turf."""
    out = []
    for line in lines:
        gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        # Every corner is kept, and the points between them are under a pixel apart.
        steps = np.unique(np.concatenate([gone, np.arange(0, gone[-1], 0.8)]))
        fine = np.stack([np.interp(steps, gone, line[:, 0]), np.interp(steps, gone, line[:, 1])], 1)
        over = fine[:, 1] < np.interp(
            fine[:, 0] - drawn.left, np.arange(len(drawn.land)), drawn.land
        )
        cuts = np.flatnonzero(np.diff(over.astype(int))) + 1
        kept = over[np.concatenate([[0], cuts])]
        out += [
            piece
            for piece, whole in zip(np.split(fine, cuts), kept, strict=True)
            if whole and len(piece) > SHORTEST
        ]
    return out


def _beside(drawn: Section) -> list[Setting]:
    """The names of the beds that reach the end of the section, on the paper beside each."""
    out = [
        Setting(
            "PALAEOGENE",
            23,
            anchor=(BOX[2] + 20, SEA - 4),
            face="engraver-roman",
            tracking=0.14,
            ink="label",
        )
    ]
    for n, name in BESIDE.items():
        middle = (min(drawn.base[n][-1], drawn.foot) + drawn.base[n + 1][-1]) / 2
        out.append(
            Setting(
                name, 29, anchor=(BOX[2] + 20, middle + 10), face="engraver-italic", ink="label"
            )
        )
    return out


def _names(drawn: Section) -> list[Setting]:
    """The names of the beds and of the periods, each along the middle of its bed and small enough to stand in it."""
    out = []
    for name, n, far, period in NAMES:
        base, top = np.minimum(drawn.base[n], drawn.foot), drawn.base[n + 1]
        middle = np.full(len(base), drawn.foot - LEVEL[n]) if n in LEVEL else (base + top) / 2
        at = round(far / LONG * (len(middle) - 1))
        x = np.arange(max(at - 80, 0), min(at + 80, len(middle)), 4)
        slope = np.polyfit(x, middle[x], 1)
        room = float((base - top)[at] / np.hypot(1, slope[0]))
        size = min(0.74 * room, 40) if period else min(0.80 * room, 34)
        half = min(320, at - 4, len(middle) - 4 - at)
        reach = np.linspace(at - half, at + half, 60)
        line = np.stack([reach + drawn.left, np.polyval(slope, reach) + 0.33 * size], 1)
        face = "engraver-roman" if period else "engraver-italic"
        text, track = (name.upper(), 0.16) if period else (name, 0.02)
        out.append(
            Setting(text, size, path=line, align="middle", face=face, tracking=track, ink="label")
        )
    return out


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
