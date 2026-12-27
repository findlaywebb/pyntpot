"""The days on which sewage overflows ran into the waters of Windermere in 2025, after John Snow's map of Broad Street.

A lithographed plan in black, its waters tinted by hand. Snow piled a black bar for each death off the house where it
happened. Here a bar is a day on which one of six storm overflows ran, piled off the place where it did: 364 of them. Down the
side the same bars stand against their days.

The overflows, the becks, the shores and the places are in `data/modern/windermere.npz`; `data-by-hand.toml` says where they are
from. It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/windermere_overflows.py out/`; it writes `out/windermere-overflows.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from data_by_hand_kit import Folds, Plate
from history_kit import even
from overflow_map_kit import Waters, chained, filled_in, map_panel, ribbon, water_lines
from overflow_words import days_ran, names_on_map, words_on_map
from painting_kit import paint_from_command

from pyntpot.charts import (
    LITHOGRAPH,
    Axis,
    Categories,
    Chart,
    ChartPart,
    Coloured,
    Colouring,
    Dates,
    Drawn,
    Inked,
    Lines,
    Panel,
    Pens,
    Shapes,
    Tallies,
    chart_layers,
)
from pyntpot.ink import Box, Looseness, Pen, arrow, box_lines
from pyntpot.letters import Setting

SIZE, HIGH = 2400, 3600
SEED = 1854
#: The map, and the strip of days down its right side, in full-size pixels.
MAP = (150.0, 150.0, 1872.0, 3450.0)
DAYS = (1996.0, 400.0, 2230.0, 3434.0)
BLUE = "#6f9fb3"
#: Which way each overflow's stack is piled, over open ground, how far it is slid along its first row, and how far off it begins.
PILED = {
    "Grasmere": (-8.0, -72.0, 39.0),
    "Elterwater": (-52.0, -34.0, 29.0),
    "Ambleside": (184.0, 40.0, 131.0),
    "Hawkshead": (176.0, 6.0, 69.0),
    "Glebe Road": (4.0, 30.0, 117.0),
    "Near Sawrey": (186.0, -112.0, 29.0),
}
#: How far apart a stack's rows lie, how thick a bar is, and how far off its place a stack is led to by a line.
PITCH, THICK, STANDS_OFF = 14.8, 8.2, 90
#: A line on stone is whole, so its pens leave fewer gaps than the ready manner's.
PENS = {
    name: dataclasses.replace(getattr(LITHOGRAPH.pens, name), skip=0.04, vary=0.07, ragged_px=0.2)
    for name in ("hair", "fine", "outline", "heavy")
}
MANNER = dataclasses.replace(
    LITHOGRAPH,
    pens=Pens(**PENS),
    colouring=Colouring(kind="wash", body=0.30, miss_px=3.0),
    hand=Looseness(sway_px=0.5, sway_cell_px=60, tremor_px=0.25, tremor_cell_px=8),
    type_px=27.0,
    damp=0.15,
)
#: What a bar is blacked in with: a pen a third as wide.
BAR = Pen(width_px=3.9, vary=0.10, ragged_px=0.35, skip=0.05, ink=0.97)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    layers = chart_layers(plan(), scale=size / SIZE, seed=SEED)
    plate = Plate(layers.sheet, layers.style, layers.composited(), layers.paper)
    folds = Folds(across=(0.5,), down=(0.335, 0.667), wear=0.9)
    return plate.age(seed=SEED, folds=folds, toned=0.9).write(out_dir / "windermere-overflows.png")


def plan() -> Chart:
    """The whole plan as a chart, before there is any paper."""
    waters = Waters.read()
    on = map_panel(waters, MAP, wide_km=12.11)
    names = [name.split(",")[0] for name in waters.site]
    left, top, _, foot = on.box
    return Chart(
        (SIZE, HIGH),
        [
            _border((left, top, 2250.0, foot)),
            *_waters(on, waters),
            *_stacks(on, waters, names),
            *_days(on, waters, names),
            *names_on_map(on, waters, MANNER),
            *words_on_map(on, MANNER),
        ],
        manner=MANNER,
    )


def _border(box: Box) -> Drawn:
    """A heavy rule with a fine one inside it, both whole, as a line on stone is."""
    heavy = dataclasses.replace(Pen.ruling(6.0), skip=0.06, dip_px=0.0)
    return Drawn(
        lines=[Inked(box_lines(box), heavy), Inked(box_lines(box, -11.0), MANNER.pens.fine)]
    )


def _waters(on: Panel, waters: Waters) -> list[ChartPart]:
    """The lakes tinted and lined, every beck that runs to them, and heavier those that an overflow's water goes by."""
    edge = dataclasses.replace(Pen.ruling(2.7), vary=0.25, skip=0.08, dip_px=0.0)
    beck = dataclasses.replace(Pen.ruling(1.7), vary=0.3, skip=0.1, dip_px=0.0, ink=0.85)
    carried, rest = (chained(reaches) for reaches in waters.parted())
    placed = [on.at(*line.T) for line in carried]
    stripes = [ribbon(line, 15.0, seed=n) for n, line in enumerate(placed)]
    parts: list[ChartPart] = [
        Shapes(on, waters.shore, BLUE, holes=waters.island, pen=edge, gives_way=False),
        Drawn(colours=[Coloured(stripes, BLUE, strength=1.25)]),
        Lines(on, rest, pen=beck),
        Lines(on, carried, pen=dataclasses.replace(edge, width_px=3.6)),
        _flowing(placed),
    ]
    # An engraver's lines get lighter as they go out from the shore.
    lined = water_lines(on, waters, (SIZE, HIGH))
    for n in sorted({n for n, _ in lined}):
        ink = 0.72 - 0.045 * n
        pen = dataclasses.replace(Pen.ruling(1.35), skip=0.16, dip_px=0.0, ink=ink, vary=0.2)
        lines = [line for k, line in lined if k == n]
        parts.append(Drawn(lines=[Inked(lines, pen, "free", gives_way=True)]))
    return parts


def _flowing(becks: list[np.ndarray]) -> Drawn:
    """A small arrow here and there beside the becks that carry an overflow's water, the way it goes."""
    out = []
    for line in becks:
        points = even(line, 4.0)
        onward = 1 if points[-1, 0] > points[0, 0] else -1
        for at in range(30, len(points) - 24, 110):
            a, b = points[at], points[at + 11]
            way = (b - a) / np.hypot(*(b - a))
            side = onward * 17 * np.array([-way[1], way[0]])
            out += arrow(np.array([a + side, a + side + 42 * way]), 11)
    return Drawn(lines=[Inked(out, "fine", "exact")])


def _stacks(on: Panel, waters: Waters, names: list[str]) -> list[Drawn]:
    """The bars, on ground that the becks give way to, and a mark where each overflow is."""
    rng = np.random.default_rng(SEED)
    turn = np.linspace(0, 2 * np.pi, 30)
    bars, clear, marks, ends = [], [], [], []
    for name, at, ran in zip(names, waters.site_at, waters.ran, strict=True):
        away, slide, off = PILED[name]
        stack = Tallies(
            on,
            [at],
            [ran.sum()],
            away=away,
            long_px=34,
            thick_px=PITCH - 5,
            gap_px=5,
            row=5,
            off_px=off,
            slide_px=slide,
        )
        laid = stack.drawn(MANNER)
        bars += [pull for bar in laid.lines[0].lines for pull in filled_in(bar, THICK, 3, rng)]
        clear += laid.clear
        place = on.at(*at)[0]
        marks.append(place + 9.0 * np.stack([np.cos(turn), np.sin(turn)], 1))
        # A stack that stands well off its place is led to it by a line.
        near, far = _ends_of(laid.clear[0], place)
        if off > STANDS_OFF:
            marks.append(np.array([place + 12 * (near - place) / np.hypot(*(near - place)), near]))
        x, y = far + 16 * (far - near) / np.hypot(*(far - near))
        ends.append((float(x), float(y), int(ran.sum()) * (1 if x > place[0] else -1)))
    spots = [place + np.array([[-1.0, 0.0], [1.0, 0.0]]) for place in on.at(*waters.site_at.T)]
    lines = [
        Inked(bars, BAR, "exact"),
        Inked(marks, "fine", "exact"),
        Inked(spots, Pen(width_px=8.0), "exact"),
    ]
    return [Drawn(lines=lines, clear=clear), days_ran(ends, names)]


def _ends_of(ground: np.ndarray, place: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The middle of a stack's side nearest to its place, and of the side over against it."""
    sides = [(ground[:2].mean(axis=0), ground[2:].mean(axis=0))]
    near, far = min(
        (sides[0], sides[0][::-1]), key=lambda pair: float(np.hypot(*(pair[0] - place)))
    )
    return near, far


def _days(on_map: Panel, waters: Waters, names: list[str]) -> list[ChartPart]:
    """The same bars against their days, a column for each overflow, the year running down the sheet."""
    year = Dates("2025-12-31", "2025-01-01")
    on = Panel(DAYS, across=Categories(names), up=year)
    days = np.arange("2025-01-01", "2026-01-01", dtype="datetime64[D]")
    months = year.every("month")
    wide = (DAYS[2] - DAYS[0]) / len(names)
    rng = np.random.default_rng(SEED)
    bars = []
    for name, ran in zip(names, waters.ran, strict=True):
        for x, y in on.at(name, days[ran]):
            half = 0.39 * wide + rng.normal(0, 0.5)
            bar = np.array([(x - half, y), (x + half, y + rng.normal(0, 0.35))])
            bars += filled_in(bar + np.array([0, rng.normal(0, 0.25)]), 5.0, 2, rng)
    # A month's rule stops short of the first bar that lies in its way.
    rules = []
    for month in months:
        n = int(np.flatnonzero(days == np.datetime64(month))[0])
        there = np.flatnonzero(waters.ran[:, max(n - 1, 0) : n + 2].any(axis=1))
        end = DAYS[0] + wide * there[0] - 5 if len(there) else DAYS[2]
        y = float(on.at(names[0], month)[0, 1])
        if end > DAYS[0]:
            rules.append(np.array([(DAYS[0], y), (end, y)]))
    _, top, right, foot = on_map.box
    divide = [np.array([(right + off, top), (right + off, foot)]) for off in (6, 13)]
    lines = [
        Inked(divide, "fine"),
        Inked(rules, "hair"),
        Inked(bars, dataclasses.replace(BAR, width_px=2.9), "exact"),
    ]
    return [
        Drawn(lines=lines, words=_heads(on, names)),
        Axis(on, "left", at=months, ruled=False),
    ]


def _heads(on: Panel, names: list[str]) -> list[Setting]:
    """What the strip is, and over each column its overflow's name on end."""
    top = on.box[1]
    word = Setting("", 25, anchor=(0.0, 0.0), face="engraver-italic")
    middle = (MAP[2] + 13 + 2250) / 2
    out = [
        dataclasses.replace(word, text=text, size=33, anchor=(middle, y), align="middle")
        for text, y in (("The same Bars", MAP[1] + 46), ("by the Day", MAP[1] + 84))
    ]
    for name in names:
        x = float(on.at([name], ["2025-01-01"])[0, 0]) + 8
        out.append(
            dataclasses.replace(
                word, text=name, anchor=None, path=np.array([(x, top - 18), (x, top - 160)])
            )
        )
    return out


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
