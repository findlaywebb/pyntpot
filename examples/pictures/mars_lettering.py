"""What is drawn and written on the picture of Mars once the paint is dry: the pencil, the names on the map, the title and the note.

`lettered` does all of it. The names are those of the Gazetteer of Planetary Nomenclature, each at its own place on the
map, or near it with a pencil line between; a name on dark ground is written in body colour.

It is a helper, not a picture.
"""

import dataclasses

import numpy as np
from chalk_kit import body
from mars_kit import Chart, Look
from painting_kit import Page, layer

from pyntpot.ink import Colour, Looseness, Pen, ink_lines, redraw_line
from pyntpot.letters import PENNED, Setting, inscribe, paragraph

NOTE = "notebook-cursive"
Names = dict[str, tuple[tuple[float, float], tuple[float, float]]]
#: Names on the map as the Gazetteer of Planetary Nomenclature has them: the west longitude and latitude of each place, and where
#: its name is written, with a pencil line between where that is some way off.
PALE_NAMES: Names = {
    "Mare Cimmerium": ((220, -19.8), (215, -27)), "Mare Tyrrhenum": ((255, -19.8), (256, -18)), "Syrtis Major": ((290, 9.9), (291, 4)),
    "Mare Erythraeum": ((40, -24.7), (37, -27)), "Mare Acidalium": ((30, 44.7), (31, 45)),
    "Hellas": ((290, -39.7), (283, -39.7)),
}  # fmt: skip
DARK_NAMES: Names = {
    "Mare Sirenum": ((155, -29.7), (156, -9)), "Sinus Sabaeus": ((340, -7.9), (345, 8)), "Solis Lacus": ((90, -27.7), (95, -10)),
    "Amazonis": ((140, 0), (141, 6)), "Elysium": ((210, 24.7), (210, 24.7)),
    "Arabia": ((330, 19.8), (322, 21)), "Tharsis": ((100, 0), (101, 6)),
}  # fmt: skip
#: How far a name is written from its place before a line leads to it, in degrees.
LED = 12
#: The pens of the note and of the pale names: even, so that no word is fainter than the next.
WRITTEN = dataclasses.replace(PENNED, fade=0.15, hairline_fade=0.0)
PALE = dataclasses.replace(WRITTEN, ink=Colour("#fbf4e3"), strength=0.96, spread_px=0.6)
NOTES = (
    "Midnight by Greenwich, 12 September; south is at the top, as in the telescope. Light and dark are the ground's own "
    "brightness, since measured, and loosened to what an eye might hold; the cap, the haze and the clouds are by eye. "
    "Beneath is the planet unrolled from 70° S. to 60° N., the bracket over the part of its equator seen above."
)


def pencil(page: Page, look: Look, chart: Chart) -> Page:
    """The ends of the axis past the disc, in chalk; and on the paper the map's frame, its meridians and the bracket over what is seen."""
    middle = np.asarray(look.middle)
    pole = np.radians(look.pole)
    north = np.array([np.sin(pole), np.cos(pole)])
    axis = [
        middle + side * north * np.array([[look.radius + 20], [look.radius + 78]])
        for side in (-1, 1)
    ]
    (left, _), (right, _) = chart.on_page(
        np.array([look.earth[0] - 90, look.earth[0] + 90]), np.zeros(2)
    )
    (x0, y0), (x1, y1) = (
        chart.corner,
        (chart.corner[0] + chart.breadth, chart.corner[1] + chart.height),
    )
    frame = [np.array(ends, float) for ends in (
        [[x0 - 12, y0], [x1 + 10, y0]], [[x1, y0 - 8], [x1, y1 + 12]], [[x1 + 14, y1], [x0 - 9, y1]], [[x0, y1 + 9], [x0, y0 - 12]],
    )]  # fmt: skip
    led = []
    lines = [np.array([[x, y0], [x, y1 + 16]]) for x in meridians(chart).values()]
    lines += [
        np.array([[x0, y], [x1, y]])
        for y in (chart.on_page(0, lat)[1] for lat in (-60, -30, 0, 30))
    ]
    for place, written in DARK_NAMES.values():
        if abs(place[1] - written[1]) > LED:
            (x, y), (_, foot) = chart.on_page(*place), chart.on_page(*written)
            lines_to = np.array([[x, y], [chart.on_page(*written)[0], foot - 58]])
            led.append(lines_to)
    bracket = [np.array([[left, y0 - 14], [left, y0 - 44], [right, y0 - 44], [right, y0 - 14]])]
    loose = Looseness(sway_px=1.2, sway_cell_px=240)
    scale, sheet = page.sheet.scale, page.sheet
    drawn = [[part * scale for n, line in enumerate(group) for part in redraw_line(line, loose, seed=n)]
             for group in (axis, [*frame, *bracket, *led], lines)]  # fmt: skip
    page = page.glaze([body(0.7 * ink_lines(drawn[0], Pen.pencil(3.2), sheet, seed=3), "#efe6d2")])
    page = page.glaze(
        [layer(0.75 * ink_lines(drawn[1], Pen.pencil(2.8), sheet, seed=4), "#4a4038")]
    )
    return page.glaze(
        [layer(0.34 * ink_lines(drawn[2], Pen.pencil(1.9), sheet, seed=5), "#4a4038")]
    )


def meridians(chart: Chart) -> dict[str, float]:
    """The longitudes told along the map's foot, and how far across the sheet each is."""
    return {
        f"{west % 360}°": chart.corner[0] + (west - chart.west) * chart.degree
        for west in range(150, 480, 30)
    }


def named(names: Names, chart: Chart, scale: float) -> list[Setting]:
    """Names on the map, a word to a line."""
    out: list[Setting] = []
    for name, (_, written) in names.items():
        x, y = chart.on_page(*written)
        parts = name.split()
        out += [Setting(part, 40 * scale, anchor=(x * scale, (y + 12 + 42 * (n - (len(parts) - 1) / 2)) * scale),
                        align="middle", face=NOTE) for n, part in enumerate(parts)]  # fmt: skip
    return out


def words(chart: Chart, scale: float) -> list[Setting]:
    """The names in dark ink; the longitudes, the title and the note."""
    foot = chart.corner[1] + chart.height
    out = [Setting(told, 36 * scale, anchor=(x * scale, (foot + 58) * scale), align="middle", face=NOTE)
           for told, x in meridians(chart).items()]  # fmt: skip
    title = Setting(
        "Mars from Madeira, 1877",
        104 * scale,
        anchor=(150 * scale, 3150 * scale),
        face="copperplate",
    )
    note = Setting(
        NOTES, 39 * scale, anchor=(156 * scale, 3226 * scale), face=NOTE, word_space=0.28
    )
    return [
        *named(DARK_NAMES, chart, scale),
        *out,
        title,
        *paragraph(note, 2290 * scale, leading=1.32),
    ]


def lettered(page: Page, look: Look, chart: Chart, *, seed: int) -> Page:
    """The page with its pencil and its words on it."""
    page, scale = pencil(page, look, chart), page.sheet.scale
    image = inscribe(page.image, words(chart, scale), page.sheet, WRITTEN, seed=seed)
    image = inscribe(image, named(PALE_NAMES, chart, scale), page.sheet, PALE, seed=seed)
    return dataclasses.replace(page, image=image)
