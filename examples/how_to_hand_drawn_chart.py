"""How-to: draw a chart by hand, as an engraver and a colourist would have made it in 1786.

The chart is how long the day and the dark are at Ambleside through a year: two lines that cross twice,
with the paper between them coloured for which of the two is longer. Its form is William
Playfair's, whose charts of trade colour the space between imports and exports.

Each step is a function here and a step in the guide: `lines` works out what is drawn, `coloured` lays
the washes, with white lines kept out of the darker one, `inked` rules, frames and draws, and `main`
puts them on paper and letters them.

Public names it uses: from `pyntpot.ink`, `ruled`, `grid_lines`, `redraw_line`, `ink_lines` with a
`Pen`, `engraved_border`, `arrow`, `hand_colour` and `resist`; from `pyntpot.letters`, `axis`, `leader`
and `inscribe`.

It writes one file into the directory it is given, `chart.png`. Every seed is fixed.

Run it with:

    uv run python examples/how_to_hand_drawn_chart.py out/
"""

import argparse
import calendar
import logging
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    Canvas,
    Looseness,
    PaperStyle,
    Pen,
    Sheet,
    arrow,
    composite,
    engraved_border,
    filled,
    grid_lines,
    hand_colour,
    ink_lines,
    paper_plate,
    redraw_line,
    resist,
    rgb,
    ruled,
    save_image,
)
from pyntpot.letters import Setting, TickStyle, axis, inscribe, leader

logger = logging.getLogger(__name__)

#: The picture's width and height in pixels, and the border's box: left, top, right, bottom.
W, H = 960, 720
BORDER = (44, 80, 884, 650)
#: The paper between the border's outer line and the chart.
INSET = 12
SEED = 4
#: Ambleside's latitude, in degrees.
LATITUDE = 54.43
#: How high the Sun's middle is at sunset, in degrees: the air lifts it by 34 minutes, and it is 16 from middle to edge.
SUNSET = -(34 + 16) / 60
#: The hours the chart runs from and to.
LEAST, MOST = 6, 18
INK = "#2e2621"
#: Outlines are drawn with a pen of the first width, and what divides them with one of the second.
OUTLINE_PX, DIVISION_PX = 1.6, 0.7
#: How far a brush of colour strays from the line it follows: more than the pen did.
LOOSE = Looseness(sway_px=1.5, sway_cell_px=70, shift_px=0.8)


@dataclass(frozen=True)
class Lines:
    """What is drawn, in pixels: the two curves, a point a day, and where hours and days fall."""

    day: np.ndarray
    dark: np.ndarray
    months: list[float]
    hours: list[float]


def daylight(days: np.ndarray) -> np.ndarray:
    """The hours from sunrise to sunset at Ambleside, on days counted from 1 January 2025."""
    # How far round its yearly path the Sun is, faster in January than in July, and how far north.
    path = 280.9 + 0.98565 * days + 1.915 * np.sin(np.radians(0.9856 * days - 2.5))
    tilt = np.arcsin(np.sin(np.radians(23.44)) * np.sin(np.radians(path)))
    place = np.radians(LATITUDE)
    turn = (np.sin(np.radians(SUNSET)) - np.sin(place) * np.sin(tilt)) / (
        np.cos(place) * np.cos(tilt)
    )
    return 24 / np.pi * np.arccos(turn)


def across(days: np.ndarray | float) -> np.ndarray:
    """Where a day falls across the picture."""
    left, right = BORDER[0] + INSET, BORDER[2] - INSET
    return left + np.asarray(days) / 365 * (right - left)


def down(hours: np.ndarray | float) -> np.ndarray:
    """Where a number of hours falls down the picture."""
    top, bottom = BORDER[1] + INSET, BORDER[3] - INSET
    return bottom - (np.asarray(hours) - LEAST) / (MOST - LEAST) * (bottom - top)


def lines() -> Lines:
    """The year's day and dark as two curves, and the places of the months and hours."""
    days = np.arange(366)
    light = daylight(days)
    starts = np.cumsum([0, *(calendar.monthrange(2025, m)[1] for m in range(1, 13))])
    return Lines(
        day=np.stack([across(days), down(light)], axis=1),
        dark=np.stack([across(days), down(24 - light)], axis=1),
        months=[float(across(s)) for s in starts],
        hours=[float(down(h)) for h in range(LEAST, MOST + 1)],
    )


def coloured(drawn: Lines, sheet: Sheet) -> list[tuple[np.ndarray, np.ndarray]]:
    """The colour between the curves, for the longer of the two, and a broad line of it beside each."""
    longer = drawn.day[:, 1] < drawn.dark[:, 1]
    first, last = np.flatnonzero(longer)[[0, -1]]
    parts = [slice(0, first), slice(first, last + 1), slice(last + 1, None)]
    winter, summer, autumn = (
        filled([np.concatenate([drawn.day[part], drawn.dark[part][::-1]])], w=W, h=H)
        for part in parts
    )
    light = hand_colour(summer, sheet, body=0.26, miss_px=3, seed=1)
    dark = hand_colour(np.maximum(winter, autumn), sheet, body=0.32, miss_px=3, seed=2)
    slant = [[(x, 0), (x - 0.6 * H, H)] for x in range(0, W + H, 11)]
    white = ink_lines(ruled(slant, slack_px=0.4, seed=3), Pen.ruling(1.8), sheet, seed=3)
    dark = resist(dark, white, sheet)
    broad = replace(Pen.ruling(5), skip=0.05, vary=0.18)
    day, night = (
        ink_lines(redraw_line(line - (2, 2), LOOSE, seed=n), broad, sheet, seed=n)
        for n, line in enumerate((drawn.day, drawn.dark))
    )
    return [
        (light, rgb(PAINTERS_PIGMENTS["yellow_ochre"])),
        (dark, rgb(PAINTERS_PIGMENTS["indigo"])),
        (0.75 * day, rgb(PAINTERS_PIGMENTS["burnt_sienna"])),
        (0.6 * night, rgb(PAINTERS_PIGMENTS["ultramarine"])),
    ]


def inked(drawn: Lines, sheet: Sheet) -> np.ndarray:
    """Every ruled and drawn line but the axes' ticks, as one density."""
    box = (drawn.months[0], drawn.hours[-1], drawn.months[-1], drawn.hours[0])
    division, noon = Pen.ruling(DIVISION_PX), float(down(12))
    # A curve is pushed as often as it is pulled: a nib that swells less keeps its weight both ways.
    outline = replace(Pen.pointed(OUTLINE_PX), swell=0.15, speed=0.05)
    grid = ruled(grid_lines(box, drawn.months[1:-1], drawn.hours[1:-1]), over_px=2, seed=5)
    equal = ruled([[(box[0], noon), (box[2], noon)]], over_px=3, seed=6)
    hand = Looseness(sway_px=0.7, pull_px=320, pull_gap_px=2)
    both = (drawn.day, drawn.dark)
    curves = [stroke for line in both for stroke in redraw_line(line, hand, seed=7)]
    fine = ink_lines(grid, division, sheet, seed=5)
    level = ink_lines(equal, Pen.ruling(OUTLINE_PX), sheet, seed=6)
    drawn_over = ink_lines(curves, outline, sheet, seed=7)
    frame = engraved_border(BORDER, sheet, seed=8)
    return np.maximum.reduce([fine, level, drawn_over, frame])


def main(out_dir: Path) -> Path:
    """Draw the chart, write it into `out_dir` and return its path.

    Args:
        out_dir: The directory the image is written into.

    Returns:
        The path of the finished image, `chart.png`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    style = PaperStyle()
    sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, damp=0.15)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    drawn = lines()

    words = Setting("", 19, anchor=(0, 0), face="engraver-italic")
    right, bottom = BORDER[2] + 4, BORDER[3] + 4
    middles = np.convolve(drawn.months, [0.5, 0.5], "valid") - drawn.months[0]
    months = axis(
        list(zip(middles, calendar.month_abbr[1:], strict=True)),
        [(drawn.months[0], bottom), (drawn.months[-1], bottom)],
        words,
        ticks_at=[x - drawn.months[0] for x in drawn.months],
        style=TickStyle(tick_px=7),
    )
    hours = axis(
        [(drawn.hours[0] - y, f"{LEAST + n}") for n, y in enumerate(drawn.hours)],
        [(right, drawn.hours[0]), (right, drawn.hours[-1])],
        words,
        style=TickStyle(tick_px=5),
    )
    x, y = drawn.day[np.argmin(np.abs(drawn.day[:100, 1] - down(12)))]
    note = replace(words, text="Day & dark are equal", anchor=(x - 8, y + 246), align="middle")
    led = leader(note, (x, y + 14), bend_px=9)
    beside = TickStyle(side=-1, tick_px=0, gap_px=8, turned="along")
    names = [
        *axis([(170, "Line of the Day")], drawn.day[90:], words, style=beside).words,
        *axis([(170, "Line of the Dark")], drawn.dark[270:], words, style=beside).words,
    ]
    ticks = ruled(months.ticks + hours.ticks, over_px=1, slack_px=0.2, seed=9)
    short = ink_lines(ticks, Pen.ruling(1.0), sheet, seed=9)
    pointer = ink_lines(arrow(led.rules[0], 9), Pen.pointed(1.2), sheet, seed=10)
    black = np.maximum.reduce([inked(drawn, sheet), short, pointer])
    out = composite([*coloured(drawn, sheet), (0.93 * black, rgb(INK))], paper, style)

    title = Setting(
        "The Hours of Day & of Dark at Ambleside",
        29,
        anchor=((BORDER[0] + BORDER[2]) / 2, 56),
        align="middle",
        face="engraver-roman",
    )
    out = inscribe(out, [title, *months.words, *hours.words, *led.words, *names], sheet, seed=SEED)
    path = out_dir / "chart.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Draw a chart by hand and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the image into")
    logging.basicConfig(level=logging.INFO)
    main(parser.parse_args().out_dir)
