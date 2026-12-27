"""SNCF's trains between Paris and Lyon on one day of 2027, as a graph after the one Marey printed in 1885.

The hours run along the sheet and the stations down it, spaced as they are on the line, so a train is a line whose
slope is its speed. The high-speed trains are ruled in red and all the others in black. It is made with
`pyntpot.charts`.

The times are in `data/modern/paris-lyon-trains.json`; `data-by-hand.toml` says where they are from. It takes `size=`,
the picture's width in pixels. Run it with `uv run python examples/pictures/paris_lyon_trains.py out/`; it writes
`out/paris-lyon-trains.png`.
"""

import json
from dataclasses import replace
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from data_by_hand_kit import Folds, Plate
from painting_kit import paint_from_command

from pyntpot import charts
from pyntpot.ink import Pen

type Run = tuple[tuple[int, float], ...]

SIZE, HIGH = 3200, 2340
SEED = 1885
DATA = Path(__file__).parent / "data" / "modern" / "paris-lyon-trains.json"
#: The graph's first and last minute, from midnight.
FIRST, LAST = 240, 1470
HOUR, TEN = 60, 10
NOON, MIDNIGHT = 720, 1440
#: The services that run on the high-speed line for some or all of their way.
FAST = {"TGV INOUI", "OUIGO", "Lyria", "ICE"}
RED = "#b0262c"
#: The stations whose lines are ruled heavier.
CHIEF = ("Paris", "Dijon", "Lyon")
#: Where the sheet was folded into its book.
FOLDS = Folds(across=(0.355, 0.685), wear=0.8)
TITLE = "The Trains between Paris and Lyon\non Tuesday, the 12th of January 2027"
NOTE = (
    "Each Line is a Train. Follow it from left to right: the steeper it is the faster the Train, and where it runs "
    "level the Train is standing. The red are the high-speed Trains, which go from Paris to Lyon in about two Hours; the "
    "black take a little over five, by the old Line through Dijon."
)
ASIDE = (
    "The thirteen stations are our choice. A line is straight from one call to the next, though most of the red trains leave "
    "the old line soon after Paris for a shorter one of their own. Trains that are not in SNCF's timetable are missing."
)
CREDIT = (
    "After the graph that Marey printed in 1885, by Ibry's method. Contains timetable information from SNCF, made available "
    "under the Open Database Licence (ODbL)."
)
STONE = replace(charts.LITHOGRAPH, type_px=34)
#: The ten minutes' lines, the hours' and the stations', a train's and a high-speed train's.
LIGHT = replace(Pen.ruling(1.1), ink=0.34, skip=0.12, dip_px=0.0)
FIRM = replace(Pen.ruling(1.6), ink=0.66, skip=0.1, dip_px=0.0)
TRAIN = replace(Pen.ruling(2.6), ink=0.95, skip=0.06, dip_px=0.0)
SWIFT = replace(TRAIN, width_px=3.1)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    held = json.loads(DATA.read_text())
    where = dict(zip(held["station"], held["km"], strict=True))
    minutes = charts.Linear(FIRST, LAST)
    plate = charts.Panel(
        (465, 455, 2735, 1880), across=minutes, up=charts.Linear(held["km"][-1], 0)
    )
    hours = minutes.every(HOUR)
    tens = [m for m in minutes.every(TEN)[:-1] if m not in hours]
    names, posts = list(where), list(where.values())
    chief = [where[name] for name in CHIEF]
    twelve = [m for m in hours if m in {NOON, MIDNIGHT}]
    slow = _runs(held, fast=False)
    # Both the first train of the day and the last to arrive are black.
    last = max(slow, key=lambda run: run[-1])
    names_of = [{slow[0]: "the first", last: "the last"}.get(run, "") for run in slow]
    parts = [
        charts.Frame(plate),
        _ruled(charts.Grid(plate, across=tens, up=()), LIGHT),
        _ruled(charts.Grid(plate, across=hours[1:], up=posts), FIRM),
        _ruled(charts.Grid(plate, across=twelve, up=chief), FIRM),
        charts.MapLines(plate, slow, names=names_of, name_at=0.62, pen=TRAIN, gives_way=False),
        charts.MapLines(plate, _runs(held, fast=True), pen=SWIFT, colour=RED, gives_way=False),
        *(
            charts.Axis(
                plate, side, at=hours, large=twelve, texts=[_hour(m) for m in hours], ruled=False
            )
            for side in ("head", "foot")
        ),
        *(
            charts.Axis(plate, side, at=posts, large=chief, texts=names, ruled=False)
            for side in ("left", "right")
        ),
        charts.Paragraph(NOTE, (SIZE / 2, 2028), 0.84 * SIZE, size=1.24, align="middle"),
        charts.Paragraph(ASIDE, (SIZE / 2, 2158), 0.84 * SIZE, size=0.8, align="middle"),
    ]
    path = out_dir / "paris-lyon-trains.png"
    chart = charts.Chart((SIZE, HIGH), parts, title=TITLE, credit=CREDIT, manner=STONE)
    laid = charts.chart_layers(chart, scale=size / SIZE, seed=SEED)
    sheet = Plate(laid.sheet, laid.style, laid.composited().astype(np.float32), laid.paper)
    return sheet.age(seed=SEED, folds=FOLDS, toned=0.45).write(path)


def _ruled(grid: charts.Grid, pen: Pen) -> charts.Drawn:
    """A grid in a pen of its own, where the manner has one for every grid."""
    drawn = grid.drawn(STONE)
    return replace(drawn, lines=[replace(each, pen=pen) for each in drawn.lines])


def _runs(held: dict[str, Any], *, fast: bool) -> list[Run]:
    """A line for each train, from its first start to its last stop, the earliest first. Two coupled together are one."""
    km = held["km"]
    out: dict[Run, None] = {}
    for train in held["trains"]:
        if (train["service"] in FAST) == fast:
            # Two calls at one town are at its two stations, which share a line.
            legs = [
                ((leaves, km[one]), (there, km[other]))
                for (one, _, leaves), (other, there, _) in pairwise(train["calls"])
                if one != other
            ]
            out[tuple(point for leg in legs for point in leg)] = None
    return sorted(out)


def _hour(minute: float) -> str:
    """An hour as a clock with twelve of them has it."""
    if minute in {NOON, MIDNIGHT}:
        return "Noon" if minute == NOON else "Midnight"
    return str(int(minute // HOUR) % 12)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
