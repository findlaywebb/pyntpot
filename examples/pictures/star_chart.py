"""The northern sky on a night-blue disc: 3,856 stars, their constellations and the Milky Way.

The pole is in the middle and every star is where it stands in the sky, as you see it looking up:
declination is the distance from the middle, and right ascension runs round it clockwise. A month
stands beside the stars that are due south at midnight halfway through it.

A watercolour cannot paint white, so a painter keeps it: the stars are dots of masking fluid laid
before the night is washed over them. `resist` holds two washes of indigo and ultramarine off the
paper there, and the Milky Way is where those washes are let thin, more where more of its five
brightness outlines overlap. The brighter a star the larger its dot; orange stars and blue ones
are touched in after the fluid is rubbed off. The names of the brightest are written along the
circle each star turns on, set about their middles.

The stars are from d3-celestial; `showpieces.toml` says where it is. It takes `size=`, the picture's width
and height in pixels. Run it with `uv run python examples/pictures/star_chart.py out/`; it writes
`out/star-chart.png`.
"""

import calendar
import math
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import numpy.typing as npt
from painting_kit import Page, layer, paint_from_command
from sky_positions import days, equatorial, sun

from pyntpot.ink import WashOptions, blurred, brush_from_id, ink_lines, resist, rgb, wash
from pyntpot.letters import Setting

#: The picture's width and height in pixels.
SIZE = 2000
SEED = 13
DATA = Path(__file__).parent / "data" / "sky.npz"
#: The disc's radius as a share of the width, and the declination of its rim.
RADIUS, RIM = 0.435, -38.0
#: The faintest star the chart holds, and the ones that are named.
FAINTEST, NAMED = 6.0, 1.8
#: Colour indexes: redder than the first is warm, bluer than the second is cool. A star fainter
#: than the magnitude shows no colour to the eye.
WARM, COOL, COLOURED = 0.95, 0.0, 3.6
#: The creams and blues that show on the night.
STARLIGHT, FIGURES = "#f6eddb", "#c4d3e6"
#: What they show over black as a share of what they show over white: they hide what is under them.
COVERS = 0.95
#: The lines of declination drawn, in degrees.
CIRCLES = (60, 30, 0, -30)
#: The right ascensions between which a circle runs along the lower half of the chart.
LOWER = (90, 270)
#: How near another named star a star goes without its name, as a share of the width, and the
#: most southerly declination a name has room at.
ROOM, SOUTHMOST = 0.045, -31


def _place(ra: npt.ArrayLike, dec: npt.ArrayLike, size: int) -> np.ndarray:
    """Where a right ascension and declination, in degrees, stand on the chart."""
    r = (90 - np.asarray(dec, float)) / (90 - RIM) * RADIUS * size
    a = np.radians(ra)
    return np.stack([size / 2 + r * np.sin(a), size / 2 - r * np.cos(a)], axis=-1)


def _dots(centres: np.ndarray, radii: np.ndarray, size: int) -> np.ndarray:
    """A coverage mask of round dots, each worked in its own small box."""
    out = np.zeros((size, size), np.float32)
    for (x, y), r in zip(centres, radii, strict=True):
        room = math.ceil(r) + 1
        rows = np.arange(max(int(y) - room, 0), min(int(y) + room + 2, size))
        columns = np.arange(max(int(x) - room, 0), min(int(x) + room + 2, size))
        away = np.hypot(columns[None] - x, rows[:, None] - y)
        box = np.ix_(rows, columns)
        out[box] = np.maximum(out[box], np.clip(r - away + 0.5, 0, 1))
    return out


def _milky_way(page: Page, level: np.ndarray) -> np.ndarray:
    """How bright the Milky Way is at each pixel, 0 to 1, read off the grid of half degrees."""
    x, y = page.grid()
    size = page.sheet.w
    right, up = x - size / 2, size / 2 - y
    dec = 90 - np.hypot(right, up) / (RADIUS * size) * (90 - RIM)
    ra = np.degrees(np.arctan2(right, up)) % 360
    row = np.clip(((90 - dec) * 2).astype(int), 0, len(level) - 1)
    bright = level[row, np.minimum((ra * 2).astype(int), level.shape[1] - 1)] / level.max()
    return blurred(bright, 0.006 * size)


def _figures(join: np.ndarray, size: int) -> list[np.ndarray]:
    """The constellation lines, each stopped a little short of the star at either end."""
    a, b = _place(join[:, 0], join[:, 1], size), _place(join[:, 2], join[:, 3], size)
    long = np.hypot(*(b - a).T)[:, None]
    gap = 0.0050 * size
    keep = long[:, 0] > 3 * gap
    way = (b - a) / np.maximum(long, 1e-6)
    return list(np.stack([a + way * gap, b - way * gap], axis=1)[keep])


def _circles(size: int) -> list[np.ndarray]:
    """The circles of declination, dashed, and the hours of right ascension, from 60 degrees out."""
    around = np.linspace(0, 360, 721)
    lines = [
        _place(around, np.full(721, dec), size)[i : i + 6]
        for dec in CIRCLES
        for i in range(0, 720, 10)
    ]
    hours = [_place([ra, ra], [60, RIM + 0.5], size) for ra in range(0, 360, 30)]
    return lines + hours


def _written_round(text: str, ra: float, radius: float, px: float, size: int) -> Setting:
    """A text on a circle round the pole, about a right ascension, the right way up in either half."""
    low = LOWER[0] < ra % 360 < LOWER[1]
    # In the lower half the letters stand inward, so they start a type's height further out.
    r = radius + (0.75 if low else 0.10) * px
    half = np.linspace(-1, 1, 41) * 7 * px / r
    turn = math.radians(ra) + (-half if low else half)
    line = np.c_[size / 2 + r * np.sin(turn), size / 2 - r * np.cos(turn)]
    path = tuple((float(x), float(y)) for x, y in line)
    return Setting(text, px, path=path, align="middle", tracking=0.06)


def _names(star: np.ndarray, name: np.ndarray, size: int) -> list[Setting]:
    """The brightest stars' names, brightest first, leaving out any too near one written already."""
    words: list[Setting] = []
    done: list[np.ndarray] = []
    for nth in np.argsort(star[:, 2]):
        ra, dec, mag, _ = map(float, star[nth])
        here = _place(ra, dec, size)
        crowded = any(np.hypot(*(here - there)) < ROOM * size for there in done)
        if mag < NAMED and dec > SOUTHMOST and name[nth] and not crowded:
            radius = (90 - dec) / (90 - RIM) * RADIUS * size + 0.0085 * size
            words.append(_written_round(str(name[nth]), ra, radius, 0.0150 * size, size))
            done.append(here)
    return words


def _months(size: int) -> list[Setting]:
    """The months round the rim, each by the stars due south at midnight halfway through it."""
    words: list[Setting] = []
    rim = (RADIUS + 0.014) * size
    for month in range(1, 13):
        midnight = np.array(days(datetime(2027, month, 15, tzinfo=UTC)))
        ra = float(equatorial(midnight, sun(midnight))[0]) + 180
        words.append(_written_round(calendar.month_name[month], ra, rim, 0.018 * size, size))
    return words


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the star chart into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width and height in pixels.

    Returns:
        The path of the image, `star-chart.png`.
    """
    k = size / SIZE
    with np.load(DATA) as data:
        star, name, join, level = (data[key] for key in ("star", "name", "join", "milky_way"))
    page = Page.blank(size, size, seed=SEED, wet_share=0.3)
    sheet = page.sheet
    x, y = page.grid()
    away = np.hypot(x - size / 2, y - size / 2) / (RADIUS * size)
    disc = np.clip((1 - away) * RADIUS * size + 0.5, 0, 1)

    places = _place(star[:, 0], star[:, 1], size)
    radii = k * (0.62 + 0.62 * np.clip(FAINTEST - star[:, 2], 0, None) ** 1.35)
    fluid = _dots(places, radii, size)
    thin = _milky_way(page, level) ** 0.5
    thin = np.clip(thin * (0.95 + 0.9 * (sheet.noise(70 * k, 3) - 0.5)), 0, 1)
    options = WashOptions(rim_px=12 * k, gran=0.30, uneven=0.12)
    rim = away.clip(0, 1) ** 3
    bodies = (
        ("indigo", 0.94 * (1 - 0.86 * thin), 0.25),
        ("ultramarine", 0.62 * (1 - 0.42 * thin), 0.20),
        ("indigo", 0.42 * rim * (1 - 0.80 * thin), 0.10),
        ("quinacridone_rose", 0.13 * thin, 0.0),
    )
    night = [
        layer(resist(wash(disc, sheet, body=body, pool=pool, options=options), fluid, sheet), paint)
        for paint, body, pool in bodies
    ]
    seen = star[:, 2] < COLOURED
    warm, cool = seen & (star[:, 3] > WARM), seen & (star[:, 3] < COOL)
    touches = [
        layer(0.40 * _dots(places[warm], radii[warm], size), "raw_sienna"),
        layer(0.16 * _dots(places[cool], radii[cool], size), "ultramarine"),
    ]
    page = page.glaze(night + touches)

    circles = ink_lines(_circles(size), brush_from_id("MAJ6-e", 1.0 * k)[0], sheet, seed=1)
    joined = ink_lines(_figures(join, size), brush_from_id("MAJ6-e", 1.2 * k)[0], sheet, seed=SEED)
    gouache = [
        (0.025 * circles, rgb(STARLIGHT), COVERS),
        (0.13 * joined * (1 - fluid), rgb(FIGURES), COVERS),
    ]
    page = page.glaze(gouache).letter(_names(star, name, size), pen_px=1.35 * k, ink=STARLIGHT)
    page = page.letter(_months(size), pen_px=1.7 * k)
    return page.write(out_dir / "star-chart.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
