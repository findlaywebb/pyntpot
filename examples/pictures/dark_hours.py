"""A year of night over Ambleside: how dark every quarter hour of 2027 is, as one wash.

Each column is a day, from noon at the top to noon at the bottom, so that the nights run whole
across the middle: broad in winter, narrow and never quite dark in June. How strong each pigment
is laid at each point is worked out from how high the Sun and the Moon stand at that moment.
Ochre is day; rose is the Sun near the horizon; ultramarine is twilight; indigo comes in once the
Sun is six degrees down and is full at about eighteen, when the sky is as dark as it gets. The pale
bars are moonlight: they come round every month and cross from evening to morning as the Moon turns full.

The two steps are the clocks going forward in March and back in October. The times are Ambleside's
own, by the clock on the wall.

`wash` takes the fields as they are, two of them for the indigo: its body is an array, one density a pixel. The formulas
are in `sky_positions.py`, and agree with the published sunrises to three minutes.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/dark_hours.py out/`; it writes `out/dark-hours.png`.
"""

from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
from painting_kit import Page, layer, paint_from_command
from sky_positions import days, moon_altitude, moon_lit, sun_altitude

from pyntpot.ink import PigmentLayer, WashOptions, brush_from_id, ink_lines, ramp, wash
from pyntpot.letters import Setting

#: The picture's width in pixels, and its height as a share of it.
SIZE, HIGH = 2200, 0.62
SEED = 9
YEAR, DAYS = 2027, 365
#: The days the clocks go forward and back, at one in the morning in universal time.
FORWARD, BACK = date(YEAR, 3, 28), date(YEAR, 10, 31)
#: The panel: its left, top, right and bottom, as shares of the width.
PANEL = (0.085, 0.115, 0.955, 0.545)
MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
#: Where the nights are: north and east, in degrees.
AMBLESIDE = (54.43, -2.96)


def _moments(rows: int) -> np.ndarray:
    """The moment at each point of the panel, in days since the epoch, by the clock on the wall.

    Args:
        rows: How many points there are from noon to the next noon.

    Returns:
        The moments, `(rows, days of the year)`.
    """
    noon = days(datetime(YEAR, 1, 1, 12, tzinfo=UTC))
    clock = noon + np.arange(DAYS) + (np.arange(rows)[:, None] + 0.5) / rows
    hour = 1 / 24
    forward, back = (days(datetime(d.year, d.month, d.day, 1, tzinfo=UTC)) for d in (FORWARD, BACK))
    summer = (clock - hour >= forward) & (clock - hour < back)
    return clock - summer * hour


def _sky(page: Page, panel: tuple[int, int, int, int], k: float) -> list[PigmentLayer]:
    """The five washes, two of them indigo, each as strong at a point as the sky is then."""
    left, top, right, bottom = panel
    box = page.panel(*panel)
    when = _moments(bottom - top)
    column = np.arange(right - left) * DAYS // (right - left)
    sun, moon = sun_altitude(when, AMBLESIDE), moon_altitude(when, AMBLESIDE)
    moonlight = moon_lit(when) ** 2 * ramp(moon, -1, 25) * ramp(-sun, 7, 15)
    options = WashOptions(wobble=1.5, dry=1.0, rim_px=6 * k, gran=0.26, tooth=0.2, uneven=0.25)

    def laid(strength: np.ndarray, name: str) -> PigmentLayer:
        body = np.zeros_like(box)
        body[top:bottom, left:right] = strength[:, column]
        return layer(wash(box, page.sheet, body=body, pool=0.06, options=options), name)

    low = np.exp(-(((sun + 0.5) / 5.5) ** 2))
    return [
        laid(ramp(sun, -4, 5) * (0.44 - 0.34 * ramp(sun, 4, 56)) + 0.20 * low, "yellow_ochre"),
        laid(0.36 * low, "quinacridone_rose"),
        laid(0.70 * ramp(-sun, -1, 11) * (1 - 0.55 * moonlight), "ultramarine"),
        laid(0.96 * ramp(-sun, 6, 18) * (1 - 0.74 * moonlight), "indigo"),
        laid(0.55 * ramp(-sun, 15, 18.5) * (1 - moonlight) ** 2, "indigo"),
    ]


def _words(
    size: int, panel: tuple[float, float, float, float]
) -> tuple[list[Setting], list[np.ndarray]]:
    """The months along the top and the hours down the side, and the ticks between them."""
    left, top, right, bottom = panel
    k = size / SIZE
    words, ticks = [], []
    start = date(YEAR, 1, 1)
    for number, month in enumerate(MONTHS, 1):
        begins = (date(YEAR, number, 1) - start).days / DAYS
        ends = (date(YEAR + number // 12, number % 12 + 1, 1) - start).days / DAYS
        middle = left + (begins + ends) / 2 * (right - left)
        words.append(
            Setting(month, 27 * k, anchor=(middle, top - 17 * k), align="middle", tracking=0.02)
        )
        if number > 1:
            x = left + begins * (right - left)
            ticks.append(np.array([[x, top - 12 * k], [x, top - 34 * k]]))
    for hours in range(0, 25, 3):
        y = top + hours / 24 * (bottom - top)
        clock = (datetime(YEAR, 1, 1, 12, tzinfo=UTC) + timedelta(hours=hours)).strftime("%H:%M")
        words.append(Setting(clock, 27 * k, anchor=(left - 20 * k, y + 9 * k), align="end"))
        ticks.append(np.array([[left - 13 * k, y], [left - 4 * k, y]]))
    return words, ticks


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the dark hours into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `dark-hours.png`.
    """
    k = size / SIZE
    page = Page.blank(size, round(HIGH * size), seed=SEED, wet_share=0.3)
    left, top, right, bottom = (round(share * size) for share in PANEL)
    panel = (left, top, right, bottom)
    page = page.glaze(_sky(page, panel, k))
    words, ticks = _words(size, panel)
    pen = brush_from_id("MAJ6-e", 1.7 * k)[0]
    page = page.glaze([layer(0.8 * ink_lines(ticks, pen, page.sheet, seed=SEED), "indigo")])
    page = page.letter(words, pen_px=1.7 * k)
    title = Setting("The dark hours", 66 * k, anchor=(left, 0.058 * size), tracking=0.02)
    note = "Ambleside, 2027, noon to noon. The pale bars are moonlight; the steps are the clocks changing."
    about = Setting(note, 27 * k, anchor=(left, bottom + 0.030 * size), tracking=0.02)
    page = page.letter([title], pen_px=3.0 * k).letter([about], pen_px=1.7 * k)
    return page.write(out_dir / "dark-hours.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
