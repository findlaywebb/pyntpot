"""Deaths in England and Wales by month, March 2020 to February 2022, in Florence Nightingale's form.

In 1858 she drew two years of the army's deaths as two circles of twelve wedges, each cause laid over the
next from the centre. Here the 24 months go once round, so that a month stands opposite the same month a year
later, and the causes stand end to end: what is seen of each tint is its deaths, and the edge is all of them.
Laid over one another, 975 deaths a day would hide the like of 1,793 and seem to be a part of them.

Nothing in it is there to strike the eye. There are two tints, one broken line for the usual, and the words.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/deaths_by_month.py out/`; it writes `out/deaths-by-month.png`.
"""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
from painting_kit import paint_from_command

from pyntpot.charts import (
    LITHOGRAPH,
    Chart,
    Coloured,
    Colouring,
    Dial,
    Drawn,
    Inked,
    Key,
    Note,
    Paragraph,
    Title,
    Wedges,
    paint_chart,
)
from pyntpot.ink import save_image

DATA = Path(__file__).parent / "data" / "modern" / "deaths-by-month.json"
#: The picture's width in pixels, and its height.
SIZE, HEIGHT = 3480, 2560
#: The tints for COVID-19 and for all other causes, the ink of the lines between the months, and bare paper.
COVID, OTHER, DIVISION, BARE = "#50627a", "#bfb9a8", "#857f72", "#f4ecdc"
STONE = replace(LITHOGRAPH, type_px=34.0, colouring=Colouring(kind="crayon", body=0.6, miss_px=2.0))
USUAL = replace(STONE.pens.outline, width_px=4.0)
DIVIDING = replace(STONE.pens.hair, width_px=1.3)
READING = """\
Each wedge is a month. They begin at the top with March 2020 and go round as the hands of a clock do, so \
that a month of the second year stands opposite the same month of the first.

The area of a wedge, measured from the centre, is the number of deaths a day: the month's deaths shared \
over its days, so that February is not made small.

The dark part is the deaths of which COVID-19 was the underlying cause. The pale part is the deaths from \
all other causes. Neither lies over the other, and the two together are all the deaths.

The broken line is the usual number of deaths a day in that month, the mean of 2015 to 2019. Where the \
pale part stops short of it there were fewer deaths from other causes than usual, and where it goes past \
it, more.

In these two years there were 1,193,288 deaths, and COVID-19 was the underlying cause of 148,529."""
SOURCE = "Source: Office for National Statistics licensed under the Open Government Licence v3.0."
#: What is written beside the dial: the words, the turn and the deaths a day they are about, and how far off.
NOTES = (
    ("29,256 deaths\nfrom COVID-19,\n975 a day", (1.9 / 24, 2300), (230, -160)),
    ("10,541 more deaths\nthan usual from\nother causes", (1.9 / 24, 1720), (296, -90)),
    ("30,584 deaths\nfrom COVID-19,\n987 a day", (10.1 / 24, 2100), (252, 60)),
    (
        "From December to March,\nabout 26,000 fewer deaths\nthan usual from other causes",
        (13 / 24, 1480),
        (-280, 180),
    ),
    (
        "From July to December,\nmore deaths than usual from\nother causes in every month",
        (16.1 / 24, 1345),
        (-250, 135),
    ),
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the diagram, `size` pixels wide, and return its path."""
    held = json.loads(DATA.read_text(encoding="utf-8"))
    covid, other, usual = (
        np.array(held[key]) / held["days"] for key in ("covid", "other", "usual")
    )
    deaths = covid + other
    dated = zip(held["month"], held["year"], strict=True)
    names = [f"{m} {year}" if m in ("January", "March") else m for m, year in dated]
    dial = Dial((2270, 1290), radius=1130, most=float(deaths.max()))
    wedges = Wedges(dial, [deaths, other], [COVID, OTHER])
    dark = [Coloured([wedges.wedge(0, n)], COVID, [wedges.wedge(1, n)]) for n in range(len(deaths))]
    # The pale tint runs a little way under the dark, as a printer lets it, so that no paper shows where they meet.
    inner, outer = dial.radius_of(other), dial.radius_of(deaths)
    under = inner + np.minimum(5, (outer - inner) / 3)
    # It is one tint for all the months, as one stone would print it: a tint each made slices of them.
    beneath = Wedges(dial, dial.most * (under / dial.radius) ** 2, [OTHER]).drawn(STONE).colours
    pale = Coloured([each.shapes[0] for each in beneath], OTHER, strength=0.62)
    # Only the outer edge has a line, in the dark tint, so that the rim of a month of few deaths is not lost.
    spokes, *edge = Wedges(dial, deaths).drawn(STONE).lines
    lines = [replace(line, colour=COVID) for line in edge]
    lines.append(
        Inked(
            [short(line, n, dial) for n, line in enumerate(spokes.lines)], DIVIDING, colour=DIVISION
        )
    )
    # The names go round whichever is further out, the deaths or the usual.
    months = Wedges(dial, np.maximum(deaths, usual), names=names).drawn(STONE).words
    chart = Chart(
        size=(SIZE, HEIGHT),
        parts=[
            Drawn(colours=[pale, *dark], lines=lines, words=months),
            Drawn(lines=usual_line(wedges, usual)),
            Drawn(lines=[Inked([np.array([(430, 415), (980, 415)])], "fine")]),
            Title(
                "Deaths in England and Wales\nby month, March 2020 to February 2022",
                (705, 290),
                size=0.78,
            ),
            Paragraph(READING, (160, 590), wide_px=1090, size=1.2, hang=1.5),
            Paragraph(SOURCE, (160, 2420), wide_px=1700),
            Key(wedges, 500, "This area is 500 deaths a day", (160, 2060)),
            *(Note(dial, text, to=to, off=off, size=1.12) for text, to, off in NOTES),
        ],
        manner=STONE,
    )
    path = out_dir / "deaths-by-month.png"
    save_image(paint_chart(chart, scale=size / SIZE, seed=2020), path, seed=2020)
    return path


def short(spoke: np.ndarray, n: int, dial: Dial) -> np.ndarray:
    """A line between two months, stopped short of the centre: every other one sooner, so that they do not knot."""
    (way,), _ = dial.read(spoke[-1:])
    return np.concatenate([dial.at(way, (80, 16)[n % 2]), spoke[-1:]])


def usual_line(wedges: Wedges, usual: np.ndarray) -> list[Inked]:
    """The usual deaths as one broken line round the dial, black, and bare paper where it crosses the dark tint."""
    dial, (deaths, other) = wedges.on, np.asarray(wedges.amounts)
    out = dial.radius_of(usual)
    crosses = (out > dial.radius_of(other) + 4) & (out < dial.radius_of(deaths) - 4)
    lines: dict[bool, list[np.ndarray]] = {False: [], True: []}
    for n, (first, last) in enumerate(wedges.turns()):
        lines[bool(crosses[n])].append(dial.arc(first, last, usual[n]))
        step = dial.at(first, [usual[n - 1], usual[n]])
        middle = (usual[n - 1] + usual[n]) / 2
        inside = any(other[m] < middle < deaths[m] for m in (n - 1, n))
        lines[bool(inside and (crosses[n] or crosses[n - 1]))].append(step)
    return [
        Inked(lines[bare], USUAL, "exact", dash_px=(17, 9), colour=BARE if bare else "")
        for bare in (False, True)
    ]


if __name__ == "__main__":
    paint_from_command(main, __doc__, SIZE)
