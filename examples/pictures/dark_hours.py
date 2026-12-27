"""A year of night over Ambleside, as a plate from an almanac: engraved, and tinted by hand.

Each column is a day of 2027, from noon at the head to noon at the foot, so that the nights run whole across the
middle: broad in winter, narrow and never quite dark in June. The colour goes on in coats, as a colourist would lay
them. Straw is day, rose is the Sun near the horizon, and then come four coats of blue, begun when the Sun is 3, 7, 12
and 17 degrees down. They are laid wet on one another with `WetWash`, so they pool and granulate. A night with the Moon
up is left out of the later coats, so its light is the paler wash under them.

The engraver's part is one line for each night, ruled while the Sun is twelve degrees down, with a gap where there is
moonlight. It is drawn with `pyntpot.charts`, and the frame, the hours and the lettering with it. The times are
Ambleside's own, by the clock on the wall: the two steps are the clocks going forward in March and back in October.

The formulas are in `sky_positions.py`, and agree with the published sunrises to three minutes. It takes `size=`, the
picture's width in pixels. Run it with `uv run python examples/pictures/dark_hours.py out/`; it writes
`out/dark-hours.png`.
"""

from datetime import UTC, date, datetime
from pathlib import Path

import numpy as np
from data_by_hand_kit import noise
from painting_kit import layer, paint_from_command
from sky_positions import days, moon_altitude, moon_lit, sun_altitude

from pyntpot import charts
from pyntpot.ink import Pigment, PigmentLayer, Sheet, WetWash, hand_colour, ramp, save_image

SIZE, HIGH = 2600, 1760
SEED = 9
YEAR, DAYS = 2027, 365
#: The days the clocks go forward and back, at one in the morning in universal time.
FORWARD, BACK = date(YEAR, 3, 28), date(YEAR, 10, 31)
#: Where the nights are: north and east, in degrees.
AMBLESIDE = (54.43, -2.96)
#: The plate's field, in full-size pixels.
BOX = (230, 400, 2450, 1500)
MONTHS = "January,February,March,April,May,June,July,August,September,October,November,December"
#: The coats of blue: how far down the Sun is where each begins, the most moonlight it is laid in, and what it is mixed of.
COATS: tuple[tuple[float, float, dict[str | Pigment, float | np.ndarray]], ...] = (
    (3.0, 2.0, {"ultramarine": 0.13}),
    (7.0, 0.80, {"ultramarine": 0.16, "indigo": 0.05}),
    (12.0, 0.50, {"ultramarine": 0.14, "indigo": 0.18}),
    (17.0, 0.22, {"ultramarine": 0.06, "indigo": 0.36}),
)
TITLE = "The Dark Hours\nof every night at Ambleside, in the year 2027"
NOTE = (
    "Each line is a night, ruled while the Sun is twelve degrees down and the Moon gives no light. "
    "The pale bars are moonlight."
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the dark hours into `out_dir`, and return the path of the image, `dark-hours.png`."""
    k = size / SIZE
    field = charts.Panel(BOX, across=charts.Linear(0, DAYS), up=charts.Linear(24, 0))
    firsts = [(date(YEAR, month, 1) - date(YEAR, 1, 1)).days for month in range(1, 13)]
    middles = [(a + b) / 2 for a, b in zip(firsts, [*firsts[1:], DAYS], strict=True)]
    hours = ["Noon", "3", "6", "9", "Midnight", "3", "6", "9", "Noon"]
    parts = [
        charts.Frame(field),
        charts.Drawn(lines=[charts.Inked(_nights(field), "fine")]),
        charts.Drawn(
            lines=[
                charts.Inked(
                    [field.at([day] * 2, [0, 24]) for day in firsts[1:]], "hair", gives_way=True
                )
            ]
        ),
        charts.Drawn(lines=[charts.Inked([field.at([0, DAYS], [12, 12])], "hair")]),
        *(
            charts.Note(field, name, (day, -0.55))
            for day, name in zip(middles, MONTHS.split(","), strict=True)
        ),
        charts.Note(field, "28 March:\nthe clocks go forward", (87, 6.6), off=(130, -130)),
        charts.Note(field, "31 October:\nthe clocks go back", (303, 5.0), off=(-150, -90)),
        charts.Note(field, "in June it is never wholly dark", (172, 5.6)),
        charts.Axis(field, "left", at=range(0, 25, 3), large=(0, 12, 24), texts=hours, ruled=False),
    ]
    chart = charts.Chart((SIZE, HIGH), parts, title=TITLE, note=NOTE)
    layers = charts.chart_layers(chart, scale=k, seed=SEED)
    layers.colour += _tinted(field, layers.sheet)
    path = out_dir / "dark-hours.png"
    save_image(layers.composited(), path, seed=SEED)
    return path


def _sky(rows: int, across: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How high the Sun is, in degrees, and how strong the moonlight, 0 to 1, by the clock on the wall.

    Args:
        rows: How many points there are from noon to the next noon.
        across: The days wanted, counted from the first and in parts of one.

    Returns:
        Two arrays, `(rows, len(across))`. A part of a day is read between that day's nights and the next's, at the same
        time by the clock, but never across a change of the clocks.
    """
    noon = days(datetime(YEAR, 1, 1, 12, tzinfo=UTC))
    clock = noon + np.arange(DAYS) + (np.arange(rows)[:, None] + 0.5) / rows
    forward, back = (days(datetime(d.year, d.month, d.day, 1, tzinfo=UTC)) for d in (FORWARD, BACK))
    summer = (clock - 1 / 24 >= forward) & (clock - 1 / 24 < back)
    when = clock - summer / 24
    sun, moon = sun_altitude(when, AMBLESIDE), moon_altitude(when, AMBLESIDE)
    light = moon_lit(when) ** 2 * ramp(moon, -1, 25)
    place = np.clip(across - 0.5, 0, DAYS - 1)
    first = np.minimum(place.astype(int), DAYS - 2)
    share = np.broadcast_to(place - first, (rows, len(across)))
    share = np.where(summer[:, first] == summer[:, first + 1], share, np.round(share))
    sun, light = (a[:, first] * (1 - share) + a[:, first + 1] * share for a in (sun, light))
    return sun, light


def _nights(field: charts.Panel) -> list[np.ndarray]:
    """A line for each night, in as many pieces as the Moon leaves of its dark hours."""
    rows = 24 * 12
    middles = np.arange(DAYS) + 0.5
    sun, light = _sky(rows, middles)
    dark = np.pad((sun < -COATS[2][0]) & (light < COATS[2][1] / 2), ((1, 1), (0, 0)))
    lines = []
    for day, column in zip(middles, dark.T, strict=True):
        starts, stops = np.flatnonzero(np.diff(column.astype(int))).reshape(-1, 2).T * 24 / rows
        lines += [field.at([day] * 2, ends) for ends in zip(starts, stops, strict=True)]
    return lines


def _tinted(field: charts.Panel, sheet: Sheet) -> list[PigmentLayer]:
    """The coats of colour, straw and rose by hand and the blues wet, over the whole sheet."""
    k = sheet.scale
    left, top, right, bottom = (round(side * k) for side in field.box)
    tall, wide = bottom - top, right - left
    sun, light = _sky(tall, (np.arange(wide) + 0.5) * DAYS / wide)

    def on_sheet(part: np.ndarray) -> np.ndarray:
        out = np.zeros((sheet.h, sheet.w), np.float32)
        out[top:bottom, left:right] = part
        return out

    def strayed(seed: int, by: float) -> np.ndarray:
        """How far a coat's edge is from where it should be, in degrees: slowly, and then a little at every touch."""
        slow, quick = (
            noise((tall, wide), (cell * k, 1.6 * cell * k), seed + cell) - 0.5 for cell in (110, 24)
        )
        return by * (2 * slow + 0.8 * quick)

    day = on_sheet(ramp(sun + strayed(1, 1.0), -3.2, -2.8))
    low = on_sheet(
        ramp(9 - sun + strayed(2, 2.5), -0.3, 0.3) * ramp(sun + strayed(3, 1.0), -5.2, -4.8)
    )
    red = on_sheet(
        ramp(3 - sun + strayed(4, 1.6), -0.2, 0.2) * ramp(sun + strayed(5, 1.0), -7.2, -6.8)
    )
    coats = [
        layer(hand_colour(day, sheet, body=0.08, miss_px=2, seed=1), "yellow_ochre"),
        layer(hand_colour(low, sheet, body=0.13, miss_px=2, seed=2), "yellow_ochre"),
        layer(hand_colour(red, sheet, body=0.18, miss_px=2, seed=3), "quinacridone_rose"),
    ]
    paper = Sheet(w=sheet.w, h=sheet.h, gran_px=3.0, seed=SEED, scale=k, kind="hot")
    wet = WetWash(paper, tilt=(0.0, 0.06), seed=SEED)
    for n, (down, moonlit, mixed) in enumerate(COATS):
        begun = ramp(-sun + strayed(20 + n, 1.0), down - 0.25, down + 0.25)
        kept = ramp(light + 0.12 * strayed(40 + n, 1.0), moonlit - 0.03, moonlit + 0.03)
        wet.fill(on_sheet(begun * (1 - kept)), mixed)
        wet.wait(3)
    return coats + wet.dry()


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
