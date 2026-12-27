"""The Milky Way unrolled: the whole of it on one long sheet of black paper, in pastel and chalk, after Easton.

Cornelis Easton drew it by eye in 1893, patch by patch, with its dark lanes. This is drawn from a survey of its
stars in the same way: the stick is pressed as hard as the sky is bright, and where dust hides the stars it is not
set down at all, so that every dark lane is the paper. The brighter stars are put in from the catalogue.
"""

import dataclasses
from pathlib import Path

import numpy as np
from chalk_kit import CHALKED, body, dab, gouache, toned_page
from painting_kit import Page, paint_from_command

from pyntpot.ink import (
    Looseness,
    Pen,
    blurred,
    filled,
    ink_lines,
    pastel,
    ramp,
    redraw_line,
    resized,
    rise_angle,
)
from pyntpot.letters import Setting, inscribe, paragraph

DATA = Path(__file__).resolve().parent / "data" / "astronomy"
WIDTH, HEIGHT, SEED = 3600, 1230, 1893
#: Pixels to a degree, where the middle of the Galaxy is on the sheet, and the latitudes shown.
PITCH, CENTRE, SOUTH, NORTH = 9.4, np.array([1800.0, 400.0]), -49.0, 37.0
#: The map's shade that is bare paper, and its brightest.
BARE, BRIGHTEST = 37.0, 215.0
#: How far the light beside a place counts in how bright it is drawn.
LANES = 1.1
#: The north pole of the Galaxy and the longitude of the Earth's, in degrees, for the stars' places.
GALACTIC_POLE, EARTH_POLE = (192.85948, 27.12825), 122.93192
FAINTEST = 2.6
#: The stars named, and how each name stands off its star.
NAMED = {"Vega": (14, -8), "Antares": (8, -70), "Sirius": (14, 66),
         "Betelgeuse": (12, 28), "Rigel": (16, 8), "Capella": (-10, -70), "Aldebaran": (-14, 22), "Canopus": (16, 8),
         "Procyon": (14, -8), "Pollux": (-14, -6)}  # fmt: skip
#: What is named from a way off, over the light: what is written, and its galactic longitude and latitude.
PLACES = (("the Coal Sack", 302.5, -20.0), ("the Great Cloud", 280.5, -40.0), ("the Small Cloud", 296.0, -47.6),
          ("the Rift", 27.0, 22.6), ("Altair", 47.7, -23.0), ("Deneb", 84.3, 14.0), ("Rigil Kentaurus", 315.7, 22.0))  # fmt: skip
#: The lines that lead from those names to their places: from and to, in longitude and latitude.
LEADERS = (((302.5, -16.8), (302.4, -1.4)), ((27.0, 21.2), (26.0, 6.0)), ((47.7, -19.8), (47.7, -10.2)),
           ((84.3, 13.2), (84.3, 3.4)), ((315.7, 21.2), (315.7, 0.8)))  # fmt: skip
NOTE = "notebook-cursive"
NOTES = (
    "Once round the sky, with the middle of the Galaxy in the middle of the sheet, north up and longitude running to the "
    "left. The chalk is as thick as the sky is bright, from a survey of its stars; the lanes are brought out as an eye "
    "brings them out, and they are bare paper. The single stars are those to magnitude 2.6."
)


def on_sheet(longitude: np.ndarray | float, latitude: np.ndarray | float) -> np.ndarray:
    """Where a place in galactic degrees is on the sheet."""
    west = (180 - np.asarray(longitude, float)) % 360 - 180
    return CENTRE + PITCH * np.stack(np.broadcast_arrays(west, -np.asarray(latitude, float)), -1)


def galactic(ra: np.ndarray, dec: np.ndarray) -> np.ndarray:
    """Right ascension and declination as galactic longitude and latitude, in degrees."""
    ra, dec = np.radians(ra - GALACTIC_POLE[0]), np.radians(dec)
    pole = np.radians(GALACTIC_POLE[1])
    lat = np.arcsin(np.sin(dec) * np.sin(pole) + np.cos(dec) * np.cos(pole) * np.cos(ra))
    turn = np.arctan2(
        np.cos(dec) * np.sin(ra),
        np.sin(dec) * np.cos(pole) - np.cos(dec) * np.sin(pole) * np.cos(ra),
    )
    return np.stack([(EARTH_POLE - np.degrees(turn)) % 360, np.degrees(lat)], -1)


def brightness(page: Page) -> np.ndarray:
    """How bright the sky is over the sheet, 0 for bare paper to 1, by equal ratios as the eye has it."""
    sheet, scale = page.sheet, page.sheet.scale
    shade = np.load(DATA / "milky-way.npz")["galactic"].astype(np.float32)
    rows = slice(round((90 - NORTH) * 512 / 180), round((90 - SOUTH) * 512 / 180))
    wide, high = round(360 * PITCH * scale), round((NORTH - SOUTH) * PITCH * scale)
    laid = resized(shade[rows], w=wide, h=high)
    out = np.zeros((sheet.h, sheet.w), np.float32)
    left = round((CENTRE[0] - 180 * PITCH) * scale)
    top = round((CENTRE[1] - NORTH * PITCH) * scale)
    out[top : top + high, left : left + wide] = np.log(np.maximum(laid, BARE) / BARE) / np.log(
        BRIGHTEST / BARE
    )
    # The drawing gives out before the edge of the survey does, raggedly.
    y, x = np.mgrid[0 : sheet.h, 0 : sheet.w].astype(np.float32) / scale
    side = np.minimum(x - left / scale, (left + wide) / scale - x)
    end = np.minimum(side, np.minimum(y - top / scale, (top + high) / scale - y))
    stray = 70 * (sheet.noise(60.0, 3, np.random.default_rng(SEED)) - 0.5)
    # An eye at the sky sees a dark lane by the light beside it, so what is near counts as well as what is there.
    out = np.clip(out + LANES * (out - blurred(out, 48 * scale)), 0, 1)
    return out * ramp(end + stray, 5, 60)


def touches(bright: np.ndarray, scale: float) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Short strokes of the stick, most where it is brightest, each along the edge of the light it is in."""
    rng = np.random.default_rng(SEED + 1)
    step = max(round(4 * scale), 1)
    small = bright[::step, ::step]
    share = np.where(small > 0.12, small, 0).astype(np.float64).ravel() ** 1.3  # noqa: PLR2004
    along = rise_angle(blurred(bright, 9 * scale))[::step, ::step] + np.pi / 2
    lines, widths = [], []
    for n in rng.choice(share.size, 3800, p=share / share.sum()):
        row, column = divmod(int(n), small.shape[1])
        way = along[row, column]
        way = (0.0 if not np.isfinite(way) else way) + rng.normal(0, 0.35)
        half = 0.5 * rng.lognormal(3.4, 0.5) * scale
        middle = (np.array([column, row]) + rng.uniform(0, 1, 2)) * step
        bend = rng.normal(0, 0.12) * half
        t = np.linspace(-1, 1, 7)
        lines.append(
            middle
            + np.outer(t * half, [np.cos(way), np.sin(way)])
            + np.outer(bend * t**2, [-np.sin(way), np.cos(way)])
        )
        widths.append(np.array([0.5, 1, 1, 0.8, 0.3]) * rng.lognormal(0, 0.45))
    return lines, widths


def light(page: Page, bright: np.ndarray) -> Page:
    """The light of it: a blue-grey smeared along with the finger, strokes of white over that, and the brightest warm."""
    sheet, scale = page.sheet, page.sheet.scale
    whole = (bright > 0).astype(np.float32)
    press = np.clip(0.74 * bright**0.9, 0, 1)
    page = page.glaze(
        [body(pastel(whole, sheet, pressure=press, rub=0.4, rub_angle=0.05, seed=1), "#a9b9cd")]
    )
    lines, widths = touches(bright, scale)
    stick = ink_lines(lines, Pen(width_px=11.0, vary=0.3), sheet, seed=2, widths=widths)
    press = np.clip(0.95 * bright**1.35, 0, 1)
    page = page.glaze(
        [body(pastel(stick, sheet, pressure=press, rub=0.15, seed=3), "chinese_white")]
    )
    press = np.clip(0.8 * ramp(bright, 0.55, 1.05), 0, 1)
    return page.glaze(
        [body(pastel(whole, sheet, pressure=press, rub=0.25, rub_angle=0.05, seed=4), "#f5e6c4")]
    )


def stars(page: Page) -> tuple[Page, list[Setting]]:
    """The single stars, each touched on with the point of a brush, and the names of a few."""
    sheet, scale = page.sheet, page.sheet.scale
    rng = np.random.default_rng(SEED + 2)
    file = np.load(DATA / "bright-stars.npz")
    star = file["star"].astype(float)
    place = galactic(star[:, 0], star[:, 1])
    shown = (star[:, 2] < FAINTEST) & (place[:, 1] > SOUTH) & (place[:, 1] < NORTH)
    shapes: list[np.ndarray] = []
    names: list[Setting] = []
    for name, (_, _, light_), at in zip(
        file["name"][shown], star[shown], place[shown], strict=True
    ):
        spot = on_sheet(*at)
        shapes.append(dab(spot, 5.4 * 10 ** (-0.13 * (light_ - 2)), rng) * scale)
        if str(name) in NAMED:
            off = np.array(NAMED[str(name)])
            names.append(Setting(str(name), 27 * scale, anchor=tuple((spot + off) * scale), face=NOTE,
                                 align="end" if off[0] < 0 else "start"))  # fmt: skip
    dots = gouache(filled(shapes, w=sheet.w, h=sheet.h), sheet, thick=1.0, seed=5)
    return page.glaze([body(dots, "titanium_white")]), names


def rule(page: Page) -> tuple[Page, list[Setting]]:
    """The longitudes, ticked in pencil under the drawing."""
    scale = page.sheet.scale
    foot = CENTRE[1] - SOUTH * PITCH + 24
    ends = [np.array([[on_sheet(179.9, 0)[0], foot], [on_sheet(180.1, 0)[0], foot]])]
    figures = []
    for longitude in range(0, 360, 30):
        x = on_sheet(longitude, 0)[0]
        ends.append(np.array([[x, foot - 11], [x, foot + 11]]))
        figures.append(
            Setting(
                f"{longitude}\N{DEGREE SIGN}",
                25 * scale,
                anchor=((x + 9) * scale, (foot + 30) * scale),
                face=NOTE,
            )
        )
    ends += [on_sheet(*np.array(leader).T) for leader in LEADERS]
    how = Looseness(sway_px=1.0, sway_cell_px=300, ends_px=5)
    lines = [part * scale for n, line in enumerate(ends) for part in redraw_line(line, how, seed=n)]
    return page.glaze(
        [body(0.6 * ink_lines(lines, Pen.pencil(2.1), page.sheet, seed=6), "#a3a39f")]
    ), figures


def main(out_dir: Path, size: int = WIDTH) -> Path:
    """Paint the scroll."""
    page = toned_page((WIDTH, HEIGHT), "black", seed=SEED, scale=size / WIDTH)
    scale = page.sheet.scale
    page = light(page, brightness(page))
    page, names = stars(page)
    page, figures = rule(page)
    for text, longitude, latitude in PLACES:
        names.append(
            Setting(
                text,
                27 * scale,
                anchor=tuple(on_sheet(longitude, latitude) * scale),
                align="middle",
                face=NOTE,
            )
        )
    title = Setting(
        "The Milky Way", 92 * scale, anchor=(110 * scale, 1050 * scale), face="copperplate"
    )
    note = Setting(NOTES, 31 * scale, anchor=(900 * scale, 1006 * scale), face=NOTE)
    below = [title, *paragraph(note, 2580 * scale, leading=1.34)]
    image = inscribe(page.image, [*names, *figures, *below], page.sheet, CHALKED, seed=SEED)
    return dataclasses.replace(page, image=image).write(out_dir / "milky-way.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", WIDTH)
