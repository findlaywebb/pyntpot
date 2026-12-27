"""The roads of the Moon's shadow over Britain and Ireland, 1700 to 2100, after Edmond Halley's map of 1715.

In a total eclipse the Moon's shadow goes over the ground in a band, and only there is the Sun wholly hidden. Halley
drew the band of 3 May 1715 on a map of England before it came. This is a new map in that manner, with every such band
of four centuries on it. Two broad roads came nine years apart, and then none on land for 203 years.

A road that has been is ruled along its length, and one still to come is dotted in red: Halley ruled 1715, and dotted
1724 when it was to come. Each road that touches the land has one tint, laid once, so two crossings are darker than
one. The dark oval is the shadow as it stood at eight minutes past nine on the morning of 3 May 1715.

The paths are worked out from NASA's elements of the eclipses, and `astronomy.toml` says how they were checked. It takes
`size=`, the picture's width in pixels. Run it with `uv run python examples/pictures/moon_shadow.py out/`; it writes
`out/moon-shadow.png`.
"""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np
from eclipse_paths import SOUTH, WEST, shadow_at
from painting_kit import paint_from_command
from shadow_roads import (
    FIRST,
    SIZE,
    across,
    clear_of,
    minutes,
    on_map,
    ours,
    road,
    ruled_along,
    shallows,
    shores,
    sides,
    track_of,
)
from shadow_words import (
    BLACK,
    ITALIC,
    MAP,
    RED,
    ROMAN,
    WHITE,
    explanation,
    names,
    title,
    years_on_map,
)
from shadow_years import line_of_years

from pyntpot.charts import (
    COPPER_ENGRAVING,
    Chart,
    Coloured,
    Drawn,
    Inked,
    chart_layers,
)
from pyntpot.ink import Pen, save_image
from pyntpot.letters import Setting, scale_bar

W, H = SIZE
SEED = 1718
#: The tint of the land, of a road that has been, and of the shadow itself.
LAND, SHADE, UMBRA = "#dfb765", "#5d6a78", "#2c2a2e"
#: The roads that touched the land, those that kept to the sea, and those to come.
BEEN, AT_SEA, COMING = (1715, 1724, 1927, 1954, 1999), (1733, 1851, 1916, 1925, 2015), (2081, 2090)
#: How far apart the rulings of a road are, in pixels, and the length of a dot and of the gap after it.
RULED_PX, DOTS_PX = 12.0, (2.4, 9.5)
#: Every how many minutes one is figured on the road of 1715.
FIGURED = 4
#: How many pixels a kilometre is.
KM_PX = 250 / 111.2
#: Where that measure begins, in the open sea.
KM_AT = (1688.0, 958.0)
#: The minute past nine, by Greenwich, at which the oval is drawn.
SHOWN = 8
RULING = replace(Pen.ruling(1.4), skip=0.06, dip_px=0.0)
DOT = replace(Pen.ruling(2.3), dip_px=0.0)
WATERLINE = replace(Pen.ruling(1.3), ink=0.7, skip=0.1, dip_px=0.0)
SHORE = replace(COPPER_ENGRAVING.pens.outline, width_px=2.8)
MANNER = replace(
    COPPER_ENGRAVING, colouring=replace(COPPER_ENGRAVING.colouring, body=0.16, miss_px=3.0)
)


def roads(words: Sequence[Setting]) -> Drawn:
    """Every road: a tint where it touches the land, and lines or dots along it. Its edges stop at the words."""
    been = [track_of(year) for year in BEEN]
    coming = [track_of(year) for year in COMING]
    ruled = [ln for year in (*BEEN, *AT_SEA) for ln in ruled_along(track_of(year), RULED_PX)]
    dotted = [line for track in coming for line in ruled_along(track, RULED_PX)]
    lead, ahead = sides(track_of(FIRST)), [side for track in coming for side in sides(track)]
    edges = [side for year in (*BEEN[1:], *AT_SEA) for side in sides(track_of(year))]
    return Drawn(
        colours=[
            *(Coloured([road(track)], SHADE) for track in been),
            *(Coloured([road(track)], RED, strength=0.55) for track in coming),
        ],
        lines=[
            Inked(ruled, RULING, "exact", gives_way=True),
            Inked(dotted, DOT, "exact", gives_way=True, dash_px=DOTS_PX, colour=RED),
            Inked(clear_of(edges, words), "fine", "exact"),
            Inked(clear_of(lead, words), "heavy", "exact"),
            Inked(clear_of(ahead, words), "outline", "exact", colour=RED),
        ],
    )


def shadow() -> Drawn:
    """The shadow itself as it stood at one moment, dark enough to be the first thing seen, with the land showing through."""
    ring = on_map(shadow_at(FIRST, 9 + SHOWN / 60)[1])
    return Drawn(
        colours=[Coloured([ring], UMBRA, strength=1.6)],
        lines=[
            Inked(across(ring, 50.0, 9.0), RULING, "exact", gives_way=True),
            Inked([ring], "outline", "exact"),
        ],
    )


def clock() -> Drawn:
    """The middle of Halley's road, marked at every minute."""
    middle, marks = minutes()
    ticks, words = [], []
    for minute, at, way in marks:
        side = np.array([way[1], -way[0]])
        long = 20 if minute % FIGURED == 0 else 11
        ticks.append(np.array([at - side * long, at + side * long]))
        if minute % FIGURED == 0:
            foot = at - side * 54
            path = [foot - way * 60, foot + way * 60]
            text = str(minute or "IX")
            ink = WHITE if minute == SHOWN else "label"
            words.append(Setting(text, 40.0, path=path, align="middle", face=ROMAN, ink=ink))
    left, top, right, bottom = MAP.box
    on = (
        (middle[:, 0] > left)
        & (middle[:, 0] < right)
        & (middle[:, 1] > top)
        & (middle[:, 1] < bottom)
    )
    (_, start, way), up = marks[0], np.array([marks[0][2][1], -marks[0][2][0]])
    foot = start + up * 24.0
    words.append(Setting("Minutes past nine", 34.0, path=[foot, foot + way * 300], face=ITALIC))
    return Drawn(
        lines=[Inked([middle[on]], "outline", "exact"), Inked(ticks, "outline")], words=words
    )


def frame() -> Drawn:
    """The map's edge, its degrees blacked in by turns, and a rule round the title and the sheet."""
    left, top, right, bottom = MAP.box
    deep, solid, words = 16.0, [], []
    for n, lat in enumerate(range(49, 61)):
        (_, low), (_, high) = MAP.at(WEST, np.array([lat, lat + 1]))
        if n % 2 == 0:
            for a in (left - deep, right):
                solid.append(np.array([(a, high), (a + deep, high), (a + deep, low), (a, low)]))
        if lat > SOUTH:
            words.append(
                Setting(str(lat), 30.0, anchor=(left - 24, low + 10), align="end", face=ROMAN)
            )
    for n, lng in enumerate(range(-11, 3)):
        (a, _), (b, _) = MAP.at(np.array([lng, min(lng + 1, 2.5)]), SOUTH)
        if n % 2 == 0:
            for y in (top - deep, bottom):
                solid.append(np.array([(a, y), (b, y), (b, y + deep), (a, y + deep)]))
        if lng > WEST:
            words.append(
                Setting(str(abs(lng)), 30.0, anchor=(a, bottom + 50), align="middle", face=ROMAN)
            )
    boxes = [
        np.array([(a, b), (c, b), (c, d), (a, d), (a, b)])
        for a, b, c, d in (MAP.box, (left - deep, top - deep, right + deep, bottom + deep))
    ]
    rule = [np.array([(198.0, y), (W - 198.0, y)]) for y in (418.0, 427.0)]
    return Drawn(
        colours=[Coloured(solid, BLACK, strength=5.4)],
        lines=[Inked(boxes, "outline"), Inked(rule, "fine")],
        words=words,
    )


def foot() -> list[Setting]:
    """Whose the figures are."""
    text = (
        "The roads are worked out for this sheet from the elements of the eclipses.  Eclipse Predictions by Fred "
        "Espenak, NASA's GSFC.  The coast is Natural Earth's."
    )
    return [Setting(text, 33.0, anchor=(W / 2, H - 196.0), align="middle", face=ITALIC)]


def chart() -> Chart:
    """The whole sheet as one chart."""
    on_land = names()
    years = years_on_map()
    marks = clock()
    words = [*years, *on_land.words, *marks.words]
    kilometres = scale_bar(
        [(KM_PX * km, text) for km, text in ((0, "0"), (50, "50"), (100, "100"), (200, "200 km"))],
        KM_AT,
        Setting("0", 30.0, anchor=(0.0, 0.0), face=ROMAN),
    )
    parts = [
        Drawn(colours=[Coloured(ours(), LAND, strength=1.25)]),
        roads(words),
        shadow(),
        Drawn(lines=[Inked(clear_of(shallows(SEED), words), WATERLINE, "exact")]),
        Drawn(lines=[Inked(clear_of(shores(), words), SHORE, "exact")]),
        marks,
        frame(),
        Drawn.of(kilometres),
        on_land,
        Drawn(words=[*years, *title(), *explanation(), *foot()]),
        line_of_years(),
    ]
    return Chart(size=SIZE, parts=parts, manner=MANNER)


def main(out_dir: Path, size: int = W) -> Path:
    """Draw the map into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `moon-shadow.png`.
    """
    layers = chart_layers(chart(), scale=size / W, seed=SEED)
    path = out_dir / "moon-shadow.png"
    save_image(layers.composited(), path)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", W)
