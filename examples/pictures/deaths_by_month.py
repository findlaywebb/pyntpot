"""Deaths in England and Wales by month, March 2020 to February 2022, in Florence Nightingale's form of 1858."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
from painting_kit import paint_from_command

from pyntpot.charts import LITHOGRAPH, Chart, Coloured, Colouring, Dial, Drawn, Inked, Key, Note, Title, Wedges, paint_chart
from pyntpot.ink import save_image
from pyntpot.letters import Setting, paragraph

DATA = Path(__file__).parent / "data" / "modern" / "deaths-by-month.json"
W, H = 3480, 2560
COVID, OTHER = "#50627a", "#a8b0ad"
STONE = replace(LITHOGRAPH, type_px=34.0, colouring=Colouring(kind="crayon", body=0.6, miss_px=3.0))
SOURCE = "Source: Office for National Statistics licensed under the Open Government Licence v3.0."
READING = (
    "Each wedge is a month. They begin at the top with March 2020 and go round as the hands of a clock do, so that a month "
    "of the second year stands opposite the same month of the first.",
    "The area of a wedge, measured from the centre, is the number of deaths a day: the month's deaths shared over its days, so that "
    "February is not made small.",
    "The dark part is the deaths of which COVID-19 was the underlying cause. The pale part is the deaths from all other causes. "
    "Neither lies over the other, and the two together are all the deaths.",
    "The broken line is the usual number of deaths a day in that month, the mean of 2015 to 2019. Where the pale part stops "
    "short of it there were fewer deaths from other causes than usual, and where it goes past it, more.",
    "In these two years there were 1,193,288 deaths, and COVID-19 was the underlying cause of 148,529.",
)


def main(out_dir: Path, size: int = W) -> Path:
    """Paint the diagram, `size` pixels wide."""
    held = json.loads(DATA.read_text(encoding="utf-8"))
    covid, other, usual = (np.array(held[key]) / held["days"] for key in ("covid", "other", "usual"))
    total = covid + other
    names = [
        f"{month} {year}" if month in ("January", "March") else month
        for month, year in zip(held["month"], held["year"], strict=True)
    ]
    dial = Dial((2270, 1290), radius=1130, most=float(total.max()))
    wedges = Wedges(dial, [total, other], [COVID, OTHER])
    # A tint for each wedge: one tint over the whole dial tires across it, and equal numbers come out of unequal darkness.
    laid = wedges.drawn(STONE).colours
    tints = [Coloured([one], each.colour, each.holes) for each in laid for one in each.shapes]
    # Only the outer edge has a line, and it is of the dark tint: with one, the rim of a month of few deaths is not lost.
    edge = [
        line if line.pen == "hair" else replace(line, colour=COVID) for line in Wedges(dial, total).drawn(STONE).lines
    ]
    months = Wedges(dial, np.maximum(total, usual), names=names).drawn(STONE)
    steps = [dial.arc(*turn, n) for turn, n in zip(wedges.turns(), usual, strict=True)]
    chart = Chart(
        size=(W, H),
        parts=[
            Drawn(colours=tints, lines=[*edge, Inked([[(430, 415), (980, 415)]], "fine")]),
            Drawn(lines=[Inked([np.concatenate([*steps, steps[0][:1]])], "outline", "exact", dash_px=(15, 8))]),
            Drawn(words=months.words),
            Title("Deaths in England and Wales\nby month, March 2020 to February 2022", (705, 290), size=0.78),
            Drawn(words=reading((160, 590))),
            Key(wedges, 500, "500 deaths a day", (160, 2060)),
            Note(dial, "29,256 deaths\nfrom COVID-19,\n975 a day", to=(1.9 / 24, 2300), off=(230, -160), size=1.12),
            Note(dial, "10,541 more deaths\nthan usual from\nother causes", to=(1.9 / 24, 1720), off=(296, -90), size=1.12),
            Note(dial, "30,584 deaths\nfrom COVID-19,\n987 a day", to=(10.1 / 24, 2100), off=(252, 60), size=1.12),
            Note(dial, "From December to March,\nabout 26,000 fewer deaths\nthan usual from other causes", to=(13 / 24, 1480), off=(-280, 180), size=1.12),
            Note(dial, "From July to December,\nmore deaths than usual from\nother causes in every month", to=(16.1 / 24, 1345), off=(-250, 135), size=1.12),
            Drawn(words=[Setting(SOURCE, 33, anchor=(160, 2420), face="engraver-roman")]),
        ],
        manner=STONE,
    )
    path = out_dir / "deaths-by-month.png"
    save_image(paint_chart(chart, scale=size / W, seed=2020), path, seed=2020)
    return path


def reading(at: tuple[float, float]) -> list[Setting]:
    """How to read it, a paragraph a sentence or two, with a hanging indent."""
    rows, (x, y) = [], at
    for text in READING:
        rows += paragraph(Setting(text, 41, anchor=(x, y), face="engraver-italic"), 1080, leading=1.3, hang=1.5)
        y = rows[-1].anchor[1] + 74
    return rows


if __name__ == "__main__":
    paint_from_command(main, __doc__, W)
