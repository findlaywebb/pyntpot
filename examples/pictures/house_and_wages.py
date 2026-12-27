"""The price of a house in England against a year's wages in Great Britain, 1968 to 2025, after William Playfair.

Playfair's chart of 1821 set the price of wheat, as bars, over a workman's wages, as a line, under the reigns of the
monarchs. This is his plan with a house for the wheat and prime ministers for the monarchs, and one thing he did not
do: a bar turns red at four years' wages, about what a house cost until 1998. It is made with `pyntpot.charts`, so
the script is little more than a list of what the chart shows.

The figures are in `data/modern/house-and-wages.json`; `data-by-hand.toml` says where they are from. It takes `size=`, the
picture's width in pixels. Run it with `uv run python examples/pictures/house_and_wages.py out/`; it writes
`out/house-and-wages.png`.
"""

import json
from pathlib import Path

import numpy as np
from painting_kit import paint_from_command

from pyntpot import charts
from pyntpot.ink import save_image

SIZE, HIGH = 3200, 2080
SEED = 1821
DATA = Path(__file__).parent / "data" / "modern" / "house-and-wages.json"
FIRST, LAST = 1968, 2027
#: How many years' wages a bar turns red at, and the years whose own number is written over them.
FAIR, TOLD = 4, {1973: "5.6 years' wages", 1989: "5.8", 2007: "8.2", 2022: "8.8", 2025: "7.6"}
WHEAT, RED, BLUE, DEEP = "#e0a838", "#b3243c", "#4f86a0", "#27506e"
#: The ministers' tints, which are no party's.
MINISTERS = ("#6f9d6b", "#e0a838", "#8a6aa0")
TITLE = "The Price of a House\nin England, set against\na Year's Wages\nin Great Britain, from 1968 to 2025"
NOTE = (
    "Each Bar is the average Price of a House, yellow up to four Years' Wages and red beyond them. The blue is one Year's. "
    "Playfair drew Wheat this way in 1821, to show it had never been so cheap beside a Workman's Wages: "
    "a House is the other way about."
)
CREDIT = (
    "In the money of 2025, by the consumer prices index. Contains HM Land Registry data © Crown copyright and database "
    "right 2026. Sources: Office for National Statistics; Bank of England. Licensed under the Open Government Licence v3.0."
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    held = json.loads(DATA.read_text())
    year, level = np.array(held["year"]), np.array(held["prices"]) * 1000
    house, wage = np.array(held["price"]) / level, np.array(held["wage_year"]) / level
    fair, told = FAIR * wage, year[-1] + 1
    beyond = np.where(house > fair, house, np.nan)
    years, pounds = charts.Linear(FIRST, LAST), charts.Linear(0, 360)
    plate = charts.Panel((200, 400, 2860, 1690), across=years, up=pounds)
    # A year's wages stand at the middle of its bar, and the line runs on level to the first bar's side and the last's.
    middles, ends = [FIRST, *year + 0.5, told], [wage[0], *wage, wage[-1]]
    wages = charts.Curve(plate, middles, ends, colour=DEEP)
    fives, tens, twenties, hundreds = (
        years.every(5),
        years.every(10),
        pounds.every(20),
        pounds.every(100),
    )
    ministers = held["prime_ministers"]
    names = [each["name"].split()[-1] for each in ministers]
    starts, stops = ([_when(each[side]) for each in ministers] for side in ("start", "end"))
    # The strip stops with the last bar, and a term that began before it or is not over is left open there.
    strip = charts.Panel((200, 190, plate.at(told, 0)[0, 0], 350), charts.Linear(FIRST, told))
    parts = [
        charts.Frame((160, 150, 3040, 1722)),
        charts.Grid(plate, across=fives, up=twenties, strong=(tens, hundreds)),
        charts.Bars(plate, year, np.minimum(house, fair), wide=1, foot=wages, colour=WHEAT),
        charts.Bars(plate, year, beyond, wide=1, foot=fair, colour=RED),
        charts.Between(wages, 0, BLUE),
        wages,
        charts.Spans(strip, names, starts, stops, MINISTERS),
        charts.Axis(plate, "foot", at=fives, large=tens, gap_px=50, ruled=False),
        charts.Axis(plate, "right", at=twenties, large=hundreds, name="£1,000", ruled=False),
        charts.Title(TITLE, (960, 570), size=1.3),
        *(
            charts.Note(plate, text, (y + 0.5, house[y - FIRST]), off=(0, -64), size=1.3)
            for y, text in TOLD.items()
        ),
        charts.Note(plate, "a year's wages", (2011.5, 13), size=1.3),
    ]
    path = out_dir / "house-and-wages.png"
    chart = charts.Chart((SIZE, HIGH), parts, note=NOTE, credit=CREDIT)
    save_image(charts.paint_chart(chart, scale=size / SIZE, seed=SEED), path, seed=SEED)
    return path


def _when(day: str) -> float:
    """A date as a year and a part of one."""
    year, month, date = (int(part) for part in day.split("-"))
    return year + (month - 1 + date / 31) / 12


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
