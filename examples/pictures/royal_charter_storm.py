"""The Royal Charter storm at six in the morning of 26 October 1859, after the charts of FitzRoy and Galton.

A sea chart of the British Isles on which someone has drawn the weather: isobars in blue, a wash that deepens
band by band towards the middle of the storm, an arrow at every other degree that flies with the wind, and in red the way the middle
went. The chart has been to sea. It has been folded in eight, salt water has dried on it, and the ink has run where the
drops fell.

The pressure and the wind are a modern reanalysis, `data/history/royal-charter.npz`; the coast and the towns are in
`data/history/coast.npz`. `data-by-hand.toml` says where they are from. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/royal_charter_storm.py out/`; it writes
`out/royal-charter-storm.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from contour_kit import level_lines
from data_by_hand_kit import Folds, Plate
from history_kit import brush_line, dry_plate, even, graver, runs_outside
from painting_kit import paint_from_command
from sea_chart_kit import compass, degree_border, salted
from storm_colour import land, tinted
from storm_weather import (
    CHART,
    DATA,
    FIRST_RING,
    HOUR,
    TITLE,
    TOWNS,
    Box,
    Weather,
    feathers,
    figure_places,
    hours,
    kept_clear,
    names,
    winds,
)

from pyntpot.ink import (
    Looseness,
    Pen,
    arrow,
    edge_distance,
    redraw_line,
    ruled,
)
from pyntpot.letters import ENGRAVED, PENNED, Setting, paragraph

SIZE, HIGH = 2800, 2930
SEED = 26
#: The inks: a chart printed in black, and what was drawn on it in blue, brown-black and red.
BLACK, ISOBAR, WIND, RED = "#2a231d", "#26456b", "#2d231c", "#a32a22"
#: The isobars, in hectopascals, and those drawn heavier.
LEVELS = range(988, 1020, 2)
TENS = 10


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint it."""
    weather = Weather.read()
    coast = np.load(DATA / "coast.npz")
    shores = np.split(coast["coast"].astype(float), coast["coast_start"][1:])
    towns = dict(zip(coast["place"].tolist(), coast["place_at"].astype(float), strict=True))
    plate = dry_plate(SIZE, HIGH, scale=size / SIZE, seed=SEED, tint="#e9dcc0")
    plate = tinted(plate, shores, weather)
    plate = _printed(plate, shores, towns)
    kept = kept_clear(weather, towns)
    plate = _drawn(plate, weather, towns, kept)
    plate = _words(plate, towns)
    plate = salted(plate, seed=SEED)
    plate = plate.age(
        seed=SEED, folds=Folds(across=(0.26, 0.5, 0.745), down=(0.5,), wear=1.25), toned=1.45
    )
    return plate.write(out_dir / "royal-charter-storm.png")


def _printed(plate: Plate, shores: list[np.ndarray], towns: dict[str, np.ndarray]) -> Plate:
    """What was engraved: the graticule, the coast and its shading, the towns, the compass and the border."""
    meridians, parallels = CHART.graticule()
    clear = [piece for line in (*meridians, *parallels) for piece in runs_outside(line, _in_title)]
    hair = dataclasses.replace(graver(1.2), ink=0.42)
    plate = plate.ink(ruled(clear, seed=2), hair, BLACK, seed=2)
    lines = [
        piece
        for shore in shores
        for piece in CHART.cut(shore)
        if len(piece) > 2 and np.ptp(piece, axis=0).max() > 5  # noqa: PLR2004 - no more than a dot
    ]
    how = Looseness(sway_px=0.9, sway_cell_px=60, tremor_px=0.5, tremor_cell_px=7, simplify_px=1.2)
    coast = [stroke for n, line in enumerate(lines) for stroke in redraw_line(line, how, seed=n)]
    pen = dataclasses.replace(Pen.pointed(2.5), swell=0.35, vary=0.3, skip=0.05, dip_px=2500)
    plate = plate.ink(coast, pen, BLACK, seed=3)
    plate = plate.ink(
        _shore_lines(plate, shores), dataclasses.replace(graver(1.15), ink=0.7), BLACK, seed=4
    )
    spots = [np.array([CHART.at(at)]) for name, at in towns.items() if name in TOWNS]
    plate = plate.ink(spots, Pen(width_px=7.5, vary=0.2, ragged_px=0.5), BLACK, seed=5)
    fine, heavy = compass(CHART.at((-14.1, 51.35)), 190)
    clear = [piece for line in fine for piece in CHART.trimmed(line)]
    plate = plate.ink(clear, dataclasses.replace(graver(1.2), ink=0.62), BLACK, seed=6)
    plate = plate.ink(heavy, dataclasses.replace(graver(1.8), ink=0.9), BLACK, seed=7)
    return degree_border(plate, CHART, BLACK, seed=8)


def _in_title(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Whether a place is where the title stands."""
    left, top, right, foot = TITLE
    return (x > left) & (x < right) & (y > top) & (y < foot)


def _shore_lines(plate: Plate, shores: list[np.ndarray]) -> list[np.ndarray]:
    """Short level lines out from the shore, as an engraver shades water: no two of a length."""
    k = plate.sheet.scale
    out_at = -edge_distance(land(plate, shores)) / k
    rng = np.random.default_rng(SEED)
    left, top, right, foot = CHART.frame
    out = []
    for y in np.arange(top + 3, foot - 2, 4.6):
        row = out_at[min(round(y * k), plate.shape[0] - 1)]
        x = np.arange(left, right, 1.0)
        d = np.interp(x * k, np.arange(plate.shape[1]), row)
        reach = 15 + 8 * np.interp(x, np.arange(0, SIZE, 40.0), rng.uniform(-1, 1, SIZE // 40))
        kept = (d > 1.0) & (d < reach)
        for piece in np.split(
            np.flatnonzero(kept), np.flatnonzero(np.diff(np.flatnonzero(kept)) > 1) + 1
        ):
            if len(piece) > 4:  # noqa: PLR2004 - too short to cut
                level = y + rng.normal(0, 0.5)
                out.append(
                    np.array([(x[piece[0]], level), (x[piece[-1]], level + rng.normal(0, 0.4))])
                )
    return out


def _drawn(plate: Plate, weather: Weather, towns: dict[str, np.ndarray], kept: list[Box]) -> Plate:
    """What was drawn on the chart by hand: isobars, winds, the way of the storm, and the wreck."""
    plate, figures = _isobars(plate, weather, kept)
    plate = plate.letter(figures, dataclasses.replace(PENNED, ink=ISOBAR, fade=0.2), seed=11)
    light, strong = [], []
    for n, (tail, head, speed) in enumerate(winds(weather, kept)):
        shaft = redraw_line(
            np.array([tail, head]), Looseness(sway_px=0.8, sway_cell_px=30, ends_px=2), seed=n
        )
        strokes = arrow(even(shaft[0], 4), head_px=11 + 0.35 * speed)
        (strong if speed > 9 else light).extend([*strokes, *feathers(tail, head, speed)])  # noqa: PLR2004 - m/s
    pen = dataclasses.replace(Pen.pointed(2.0), swell=0.3, blob=0.5, skip=0.05, dip_px=700)
    plate = plate.ink(light, pen, WIND, seed=12)
    plate = plate.ink(strong, dataclasses.replace(pen, width_px=2.7), WIND, seed=13)
    way = CHART.at(weather.track[FIRST_RING:])
    smooth = _through(way)
    plate = plate.paint([(brush_line(plate, smooth, 4.6, body=0.75, seed=14), RED, 0.1)])
    rings = [
        at + 11 * np.stack([np.cos(t), np.sin(t)], 1)
        for at in way
        for t in [np.linspace(-1.2, 5.3, 30)]
    ]
    wreck = CHART.at(towns["Royal Charter"])
    cross = [wreck + np.array([(-17, -15), (16, 17)]), wreck + np.array([(16, -17), (-15, 15)])]
    plate = plate.letter(hours(way), dataclasses.replace(PENNED, ink=RED, fade=0.2), seed=17)
    red = dataclasses.replace(Pen.pointed(3.4), swell=0.4, skip=0.0)
    plate = plate.ink(rings, dataclasses.replace(red, width_px=2.6), RED, seed=15)
    return plate.ink(cross, dataclasses.replace(red, width_px=5.5), RED, seed=16)


def _through(points: np.ndarray) -> np.ndarray:
    """A smooth line through some points (Catmull and Rom)."""
    ends = np.concatenate([[2 * points[0] - points[1]], points, [2 * points[-1] - points[-2]]])
    t = np.linspace(0, 1, 16, endpoint=False)[:, None]
    out = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:], strict=False):
        out.append(
            0.5
            * (
                2 * b
                + (c - a) * t
                + (2 * a - 5 * b + 4 * c - d) * t**2
                + (3 * b - a - 3 * c + d) * t**3
            )
        )
    return np.concatenate([*out, points[-1:]])


def _isobars(plate: Plate, weather: Weather, kept: list[Box]) -> tuple[Plate, list[Setting]]:
    """The isobars in blue ink, pulled a hand's breadth at a time, each broken where its figure stands."""
    wide, step = weather.smooth()
    thin: list[np.ndarray] = []
    thick: list[np.ndarray] = []
    figures: list[Setting] = []
    middle = CHART.at(weather.track[HOUR])
    for level in LEVELS:
        pieces = [
            cut
            for line in level_lines(wide, float(level))
            for cut in CHART.cut(weather.places(line, step))
            if len(cut) > 30  # noqa: PLR2004 - a scrap at the edge
        ]
        for piece in pieces:
            line = even(piece, 5)
            chosen = figure_places(line, middle, level, kept)
            spots = [line[i] for i in chosen]
            for i in chosen:
                run = line[max(i - 9, 0) : i + 10]
                run = run if run[-1, 0] >= run[0, 0] else run[::-1]
                figures.append(
                    Setting(
                        str(level),
                        27,
                        path=run + np.array([0, 9]),
                        align="middle",
                        face="engraver-italic",
                    )
                )

            def blocked(
                x: np.ndarray, y: np.ndarray, spots: list[np.ndarray] = spots
            ) -> np.ndarray:
                near = [np.hypot(x - at[0], y - at[1]) < 36 for at in spots]  # noqa: PLR2004 - a figure's half width
                return np.logical_or.reduce([_in_title(x, y), *near])

            how = Looseness(
                sway_px=1.5, sway_cell_px=110, tremor_px=0.35, pull_px=420, pull_gap_px=2.5
            )
            for n, run in enumerate(runs_outside(line, blocked)):
                (thin if level % TENS else thick).extend(redraw_line(run, how, seed=level + n))
    pen = dataclasses.replace(
        Pen.pointed(2.3), swell=0.25, vary=0.22, skip=0.05, dip_px=900, drain=0.4
    )
    plate = plate.ink(thin, pen, ISOBAR, seed=9)
    return plate.ink(thick, dataclasses.replace(pen, width_px=3.6), ISOBAR, seed=10), figures


def _words(plate: Plate, towns: dict[str, np.ndarray]) -> Plate:
    """The engraved names, the title, and the notes in another hand."""
    engraved = names(towns)
    left, top, right, _ = TITLE
    cx = (left + right) / 2
    title = Setting(
        "The Storm",
        76,
        anchor=(cx, top + 92),
        align="middle",
        face="engraver-roman",
        small_caps=True,
        tracking=0.08,
    )
    engraved += [
        title,
        dataclasses.replace(
            title,
            text="of the Royal Charter",
            size=66,
            anchor=(cx, top + 172),
            face="copperplate",
            small_caps=False,
            tracking=0,
        ),
        dataclasses.replace(
            title, text="26 October 1859", size=44, anchor=(cx, top + 244), tracking=0.06
        ),
        dataclasses.replace(
            title,
            text="at six in the morning",
            size=36,
            anchor=(cx, top + 296),
            face="engraver-italic",
            small_caps=False,
            tracking=0,
        ),
    ]
    plate = plate.letter(engraved, dataclasses.replace(ENGRAVED, ink=BLACK), seed=SEED)
    foot = CHART.frame[3]
    note = Setting("", 31, anchor=(CHART.left, foot + 118), face="engraver-italic")
    key = paragraph(
        dataclasses.replace(
            note,
            text=(
                "The blue lines join places where the barometer stood alike, in hectopascals. Each arrow flies with the wind, and is as long as the "
                "wind was strong. The red line is the way the middle of the storm went, from the evening of the 25th to midnight on the 26th, with a ring for every six hours. The cross is where the ship was lost."
            ),
        ),
        1120,
        hang=1.2,
    )
    plate = plate.letter(key, dataclasses.replace(ENGRAVED, ink=BLACK), seed=SEED + 1)
    said = paragraph(
        Setting(
            "“the Royal Charter, Australian trader and passenger ship, Homeward bound, that struck here on the terrible morning of the twenty-sixth of this October”",
            50,
            anchor=(1480, foot + 126),
            face="quick-cursive",
        ),
        1090,
        leading=1.12,
    )
    who = Setting(
        "Charles Dickens, at Moelfre",
        40,
        anchor=(2570, foot + 126 + 56 * len(said) + 6),
        align="end",
        face="quick-cursive",
    )
    return plate.letter([*said, who], dataclasses.replace(PENNED, ink="#43301f"), seed=SEED + 2)


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
