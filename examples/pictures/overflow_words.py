"""The words on the map of Windermere's overflows: its waters' names, its places, its title and its notes.

`names_on_map` letters what is there: waters in italic along their own lines, towns in roman, villages in italic.
`words_on_map` is what the lithographer says of it: the title, what a bar is, the scale, the north point and whose data it is.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np
from history_kit import runs_outside
from overflow_map_kit import Waters, chained, middle_of_lake, spaced_along

from pyntpot.charts import ChartPart, Drawn, Inked, Lines, Manner, Panel, Paragraph, ScaleBar
from pyntpot.ink import Pen
from pyntpot.letters import Align, Setting

ITALIC, ROMAN = "engraver-italic", "engraver-roman"
SHEET = (2400, 3600)
#: The title: each row, its size, whether it is in capitals, and how far its foot is over the map's.
TITLE = (
    ("Windermere", 88, True, 1010),
    ("and the Waters that run to it", 46, False, 940),
    ("Sewage Overflows", 58, True, 838),
    ("shewn by the Days on which they ran", 40, False, 778),
    ("in the Year 2025", 46, True, 712),
)
NOTES = (
    (
        "Each black bar is a day of 2025 on which the overflow at that place ran, be it for a minute or for the "
        "whole twenty-four hours. They are piled five in a row. A bar does not say how much ran."
    ),
    (
        "An overflow runs when rain has filled the sewer, and what comes out is rain and sewage together. The "
        "times are the water company's own returns."
    ),
    (
        "The becks by which their water goes down to the lake are tinted blue. Down the side the same 364 bars "
        "stand against their days. On 126 days of the year one overflow at the least was running."
    ),
    (
        "The bars are piled as Dr. John Snow piled the deaths from cholera round Broad Street, on his plan of the "
        "outbreak of 1854. No beck is drawn beneath."
    ),
)
BATHING = "The lake has four bathing waters: Lakeside YMCA, Millerground Landing, Rayrigg Meadow and Fellfoot. All were classed Excellent in 2025."
CREDIT = (
    "Contains Environment Agency information © Environment Agency and database right 2026. Contains OS data © Crown "
    "copyright and database right 2026. Licensed under the Open Government Licence v3.0."
)
#: An engraver's short rule, fat in the middle and drawn out to a point at each end.
SPINDLE = Pen(width_px=5.0, lift_px=140, lift_to=0.12, vary=0.05, ink=0.95)
#: The becks that are named, each with how far down it the name stands, its size, and how far it is moved, right and down.
BECKS = {
    "River Brathay": (0.62, 28, (0, 0)),
    "Great Langdale Beck": (0.25, 26, (22, -34)),
    "Trout Beck": (0.60, 28, (0, 0)),
    "Black Beck": (0.36, 25, (16, -2)),
    "Cunsey Beck": (0.55, 27, (3, -9)),
    "Stock Ghyll": (0.4, 23, (0, 0)),
    "Scandale Beck": (0.45, 23, (0, 0)),
    "Rydal Beck": (0.5, 23, (0, 0)),
    "Easedale Beck": (0.5, 23, (18, 8)),
    "Hol Beck": (0.4, 23, (0, 0)),
    "Blelham Beck": (0.5, 23, (0, 0)),
}
#: The smaller lakes that are named, and where the middle of the name's foot is, in shares of the lake's box.
WATERS = {
    "Rydal Water": (0.79, 0.44),
    "Elter Water": (0.03, 0.60),
    "Blelham Tarn": (-0.78, 0.98),
    "Easedale Tarn": (2.05, 0.72),
}
#: Where each place's name stands from its dot, right and down in pixels, and whether it starts or ends there.
PLACES: dict[str, tuple[float, float, Align]] = {
    "Ambleside": (14, 42, "start"),
    "Bowness-on-Windermere": (16, -34, "start"),
    "Windermere": (0, 46, "middle"),
    "Grasmere": (-16, 8, "end"),
    "Rydal": (16, 4, "start"),
    "Elterwater": (-14, 26, "end"),
    "Chapel Stile": (-18, 66, "end"),
    "Hawkshead": (18, 97, "end"),
    "Near Sawrey": (12, -12, "start"),
    "Far Sawrey": (-12, 26, "end"),
    "Troutbeck": (-14, 8, "end"),
    "Newby Bridge": (-16, 8, "end"),
    "Lakeside": (-16, 8, "end"),
    "Storrs": (14, 8, "start"),
    "Little Langdale": (0, -16, "middle"),
    "Fell Foot": (16, 8, "start"),
    "Cunsey": (-12, -10, "end"),
    "Skelwith Bridge": (0, 68, "middle"),
    "Outgate": (-14, 8, "end"),
    "High Wray": (-14, 24, "end"),
    "Waterhead": (16, 10, "start"),
    "Troutbeck Bridge": (16, 14, "start"),
}


def names_on_map(on: Panel, waters: Waters, manner: Manner) -> list[Drawn]:
    """The names of the waters and of the places, and a dot for each place."""
    lake = middle_of_lake(on, waters, SHEET, (0.10, 0.488))
    word = Setting("WINDERMERE", 60, anchor=(0.0, 0.0), face=ITALIC)
    words = spaced_along(lake, word, off_px=20)
    for name, (share, size, shift) in BECKS.items():
        found = [
            piece
            for line in chained(waters.named(name))
            for piece in runs_outside(on.at(*line.T), lambda x, y: _outside(on, x, y), step=4)
        ]
        # Two becks may share a name: it is written on the one that an overflow runs into.
        near = [line for line in found if _least(line, on.at(*waters.site_at.T)) < 60]  # noqa: PLR2004 - at its mark
        line = max(near or found, key=len) + np.array(shift)
        words += _along(on, line, (name, share, size), manner)
    words += _lakes_named(on, waters, manner)
    dots = []
    for name, (kind, at) in waters.place.items():
        if name not in PLACES:
            continue
        x, y = on.at(*at)[0]
        right, down, align = PLACES[name]
        town = kind == "Town"
        rows = tuple(name.replace("on-W", "on-\nW").split("\n")) if town else (name,)
        words.append(
            Setting(
                name if len(rows) == 1 else "",
                35 if town else 28 if kind == "Village" else 24,
                anchor=(x + right, y + down),
                align=align,
                face=ROMAN,
                tracking=0.04 if town else 0.0,
                lines=rows if len(rows) > 1 else (),
            )
        )
        dots.append(np.array([(x - 0.5, y), (x + 0.5, y)]))
    return [Drawn(lines=[Inked(dots, "heavy", "exact")], words=words)]


def _along(
    on: Panel, line: np.ndarray, named: tuple[str, float, float], manner: Manner
) -> list[Setting]:
    """A name along a line on the sheet, a share of the way down it, in a size of its own."""
    name, share, size = named
    if line[-1, 0] < line[0, 0]:
        line, share = line[::-1], 1 - share
    part = Lines(on, [np.stack(on.read(line), axis=1)], [name], name_at=share)
    return list(part.drawn(dataclasses.replace(manner, type_px=size)).words)


def _lakes_named(on: Panel, waters: Waters, manner: Manner) -> list[Setting]:
    """The names of the smaller lakes, set beside them, and two along straight lines: Esthwaite Water's and the Rothay's."""
    out = []
    for name, share in WATERS.items():
        ring = on.at(*waters.lake(name).T)
        x, y = ring.min(axis=0) + np.array(share) * np.ptp(ring, axis=0)
        out.append(Setting(name, 25, anchor=(float(x), float(y)), align="middle", face=ITALIC))
    ring = on.at(*waters.lake("Esthwaite Water").T)
    (left, top), (right, foot) = ring.min(axis=0), ring.max(axis=0)
    shore = np.array(
        [(left + 70, top - 30), (left + 120, (top + foot) / 2), (right + 26, foot + 30)]
    )
    out += _along(on, shore, ("Esthwaite Water", 0.5, 29), manner)
    ambleside = on.at(*waters.site_at[waters.site.index("Ambleside")])[0]
    bank = ambleside + np.array([(30, -50), (50, 140)])
    return out + _along(on, bank, ("River Rothay", 0.5, 25), manner)


def _outside(on: Panel, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Whether places on the sheet lie off the map."""
    left, top, right, foot = on.box
    return (x < left) | (x > right) | (y < top) | (y > foot)


def _least(line: np.ndarray, places: np.ndarray) -> float:
    """How near a line comes to the nearest of some places."""
    return float(np.hypot(*(line[:, None] - places[None]).transpose(2, 0, 1)).min())


def days_ran(ends: Sequence[tuple[float, float, int]], names: Sequence[str]) -> Drawn:
    """Which overflow each stack is, and how many days it ran.

    `ends` is where each stack's name begins, or where it stops if the stack goes on to the left, and its count,
    under 0 for a stack that does.
    """
    words = [
        Setting(
            "",
            31,
            anchor=(x, y - 8),
            align="start" if count > 0 else "end",
            face=ITALIC,
            lines=(name, f"{abs(count)} days"),
        )
        for (x, y, count), name in zip(ends, names, strict=True)
    ]
    return Drawn(words=words)


def words_on_map(on: Panel, manner: Manner) -> list[ChartPart]:
    """The title, the note, the scale, the north point, and whose data it is."""
    left, top, right, foot = on.box
    middle = left + 372
    return [
        Drawn(words=[_titled(row, middle, foot) for row in TITLE]),
        Drawn(lines=[Inked(_spindle(middle, foot - 640, 140), SPINDLE, "exact")]),
        *_column(NOTES, Paragraph("", (left + 62, foot - 580), 640, size=28 / 27, hang=1), manner),
        *_column(
            (BATHING, CREDIT),
            Paragraph("", (right - 512, foot - 372), 470, size=23 / 27, hang=1),
            manner,
        ),
        ScaleBar(on, 2, "kilometres", (right - 505, foot - 440)),
        _north((left + 175, top + 1100)),
    ]


def _titled(row: tuple[str, float, bool, float], x: float, foot: float) -> Setting:
    """One row of the title, about its middle."""
    text, size, capitals, over = row
    face, tracking = (ROMAN, 0.09) if capitals else (ITALIC, 0.0)
    return Setting(
        text,
        size,
        anchor=(x, foot - over),
        align="middle",
        face=face,
        small_caps=capitals,
        tracking=tracking,
    )


def _spindle(x: float, y: float, half: float) -> list[np.ndarray]:
    """An engraver's short rule: two pulls from the middle, each drawn out to a point."""
    return [
        np.stack([np.linspace(x - side * 6, x + side * half, 30), np.full(30, y)], axis=1)
        for side in (-1, 1)
    ]


def _column(texts: Sequence[str], pattern: Paragraph, manner: Manner) -> list[Paragraph]:
    """Paragraphs one under another, a little paper between them, the first where the pattern is."""
    x, y = pattern.at
    size = manner.type_size(pattern.size)
    out = []
    for text in texts:
        part = dataclasses.replace(pattern, text=text, at=(x, y))
        out.append(part)
        y += (1.3 * len(part.drawn(manner).words) + 0.38) * size
    return out


def _north(at: tuple[float, float]) -> Drawn:
    """A north point: a long shaft with one side of its head black, and a letter over it."""
    x, y = at
    shaft = np.array([(x, y + 300), (x, y)])
    head = [np.array([(x, y - 4), (x - 17, y + 74), (x, y + 56)])]
    black = [
        np.array([(x + k, y + 6 + 4.2 * k), (x + k, y + 58 + 0.9 * k)]) for k in range(1, 17, 2)
    ]
    cross = np.array([(x - 62, y + 190), (x + 62, y + 190)])
    feather = [
        np.array([(x, y + 300 - d), (x + side * 15, y + 318 - d)])
        for d in (0, 14, 28)
        for side in (-1, 1)
    ]
    letter = Setting("N", 46, anchor=(x, y - 26), align="middle", face=ROMAN)
    return Drawn(
        lines=[
            Inked([shaft, cross, *feather], "fine"),
            Inked(head, "outline"),
            Inked(black, Pen(width_px=2.6), "exact"),
        ],
        words=[letter],
    )
