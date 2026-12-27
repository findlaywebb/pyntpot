"""A total eclipse of the Sun, in chalk and gouache on blue-black paper, after Trouvelot's plate of 1882.

Where the Sun, the Moon and the planets stood is computed, for Creston in Wyoming at the last seconds of totality
on 29 July 1878, and so are the size of the Moon's disc, the way the Sun's axis leaned and which limb was laid bare.
The corona is not: it is drawn by eye from what Trouvelot wrote of it, two long wings along the Sun's
equator, delicate rays from the poles between them, and a pale greenish light.
"""

import dataclasses
from pathlib import Path

import numpy as np
from chalk_kit import CHALKED, body, dab, gouache, toned_page
from corona_kit import PITCH, SEED, SUN, corona
from eclipse_sky_kit import DEGREE, Moment, seen_whole, stars
from painting_kit import Page, paint_from_command

from pyntpot.ink import Looseness, Pen, filled, ink_lines, ramp, redraw_line
from pyntpot.letters import Setting, inscribe, paragraph

WIDTH, HEIGHT = 3000, 2300
#: How far from the small sketch's Sun its light is drawn, in his radii.
REACH = 24
#: The faintest star on the small sketch, and the widest a planet is drawn on it, in pixels.
FAINTEST, WIDEST = 1.7, 19.0
#: The moment drawn, a few seconds before the Sun came back, as a place in the file's minutes.
MOMENT = 86 + 8 / 60
#: The flames on the bare limb: degrees along it from its middle, a breadth, a height in seconds, and which way
#: it hooks over at the top, and how far.
FLAMES = (
    (-30, 2.2, 70, 1.0),
    (-26.5, 1.0, 34, -0.3),
    (3, 2.8, 96, -1.0),
    (6.5, 1.5, 48, 0.3),
    (27, 1.6, 58, 0.7),
)
#: The small sketch: the azimuth it faces, where that meets the horizon on the sheet, and pixels to a degree.
FACING, HORIZON, SMALL = 254.5, np.array([610.0, 2060.0]), 10.4
#: Where a name stands off its star when it cannot stand to the right.
OFF = {
    "Mercury": (-12, -8),
    "Regulus": (-10, 24),
    "Mars": (12, 16),
    "Pollux": (-12, 10),
    "Castor": (12, -4),
}
#: The hand the notes are written in, and what they say.
NOTE = "notebook-cursive"
NOTES = (
    "The zenith is at the top. It is 22h 26m at Greenwich, a few seconds before the Sun comes back. The two discs, the "
    "lean of the Sun and the planets are computed. The corona and the flames are drawn by eye from Trouvelot's account. "
    "A square is a quarter of a degree. On the left, the same sky without the telescope: he had the wings reach "
    "twelve of the Sun's diameters."
)


def squares(page: Page) -> Page:
    """The squares he drew against, a quarter of a degree each, in a hard pencil and half rubbed out."""
    sheet, scale = page.sheet, page.sheet.scale
    step = DEGREE / 4 * PITCH
    left, right, top, foot = -4, 4, -3, 2
    lines = [np.array([[n, top - 0.2], [n, foot + 0.15]]) for n in range(left, right + 1)]
    lines += [np.array([[left - 0.15, n], [right + 0.2, n]]) for n in range(top, foot + 1)]
    how = Looseness(sway_px=1.2, sway_cell_px=300, ends_px=14)
    drawn = [
        part * scale
        for k, line in enumerate(lines)
        for part in redraw_line(SUN + step * line, how, seed=k)
    ]
    pencil = ink_lines(drawn, Pen.pencil(2.2), sheet, seed=3)
    rubbed = ramp(sheet.noise(260.0, 2, np.random.default_rng(SEED + 5)), 0.25, 0.75)
    return page.glaze([body(pencil * (0.12 + 0.34 * rubbed), "#8d95a6")])


def bare_limb(page: Page, sky: Moment) -> Page:
    """The Sun's rosy edge where the Moon has drawn off it, and the flames on it, in gouache."""
    sheet, scale = page.sheet, page.sheet.scale
    rng = np.random.default_rng(SEED + 7)
    east, north = -sky.moon_off
    middle = np.degrees(np.arctan2(east, north))
    radius = sky.moon_radius * PITCH
    moon = SUN + PITCH * sky.on_page(*sky.moon_off)

    def limb(angle: np.ndarray, up: np.ndarray | float) -> np.ndarray:
        lean = np.radians(angle - sky.zenith)
        return moon + (radius + np.asarray(up))[..., None] * np.column_stack(
            [-np.sin(lean), -np.cos(lean)]
        )

    # The rosy line gives out once on its way along the limb, and is taken up again.
    lines = []
    for start, stop in ((-44, -11), (-6, 41)):
        arc = np.linspace(middle + start, middle + stop, 50)
        stray = np.interp(arc, np.linspace(arc[0], arc[-1], 8), rng.normal(1.5, 0.9, 8))
        lines.append(limb(arc, stray) * scale)
    rose = ink_lines(
        lines, Pen(width_px=5.0, vary=0.8, lift_px=120, lift_to=0.05, ragged_px=0.8), sheet, seed=8
    )
    # A flame goes up from the limb and hooks over: one touch of a pointed brush, or two.
    t = np.linspace(0, 1, 26)
    touches, breadths = [], []
    for at, wide, high, hook in FLAMES:
        over = hook * np.clip(t - 0.45, 0, 1) ** 1.6 * 3.4
        rise = (
            high
            * PITCH
            * (1 - 0.55 * np.clip(t - 0.72, 0, 1) / 0.28 * abs(hook))
            * np.sin(np.minimum(t / 0.72, 1) * np.pi / 2)
        )
        touches.append(limb(middle + at + over + 0.25 * np.sin(5 * t), rise - 2) * scale)
        breadths.append(wide * np.interp(t, [0, 0.12, 0.5, 1], [1.5, 0.9, 0.62, 0.22]))
    flame = ink_lines(
        touches, Pen(width_px=5.0, vary=0.2, ragged_px=0.7), sheet, seed=9, widths=breadths
    )
    laid = np.maximum(0.8 * rose, gouache(flame, sheet, thick=0.98, seed=1))
    hearts = ink_lines(
        [touch[2:14] for touch in touches],
        Pen(width_px=2.6, vary=0.4, lift_px=6, lift_to=0.2),
        sheet,
        seed=10,
    )
    return page.glaze([body(laid, "#d98983")]).glaze([body(0.7 * hearts, "#f4d6c6")])


def sketched(at: np.ndarray) -> np.ndarray:
    """Where an azimuth and a height are on the small sketch."""
    return HORIZON + SMALL * seen_whole(at, FACING)


def small_sun(page: Page, sky: Moment) -> np.ndarray:
    """The corona as the naked eye had it, on the small sketch: how hard the chalk is pressed."""
    sun = sketched(sky.place["Sun"][2:])
    y, x = np.mgrid[0 : page.sheet.h, 0 : page.sheet.w].astype(np.float32) / page.sheet.scale
    dx, dy = x - sun[0], y - sun[1]
    r = np.hypot(dx, dy) / (sky.moon_radius / DEGREE * SMALL)
    turn = np.degrees(np.arctan2(-dx, -dy)) + sky.zenith - sky.pole
    along = np.abs(np.sin(np.radians(turn)))
    return np.clip(1.3 * np.exp(-np.maximum(r - 1.6, 0) / (1.0 + 9.5 * along**14)), 0, 1) * (
        r < REACH
    )


def small_sketch(page: Page, sky: Moment) -> tuple[Page, list[Setting]]:
    """The same moment with the naked eye: the Sun small over the horizon, and the planets where they stood."""
    sheet, scale = page.sheet, page.sheet.scale
    rng = np.random.default_rng(SEED + 9)
    line = sketched(np.column_stack([np.linspace(205, 302, 60), np.zeros(60)]))
    ground = [
        part * scale
        for part in redraw_line(line, Looseness(sway_px=2.2, pull_px=420, ends_px=8), seed=5)
    ]
    chalk = ink_lines(ground, Pen.crayon(3.6), sheet, seed=22)
    page = page.glaze([body(0.6 * chalk, "#e3ebe0")])
    moon = [dab(sketched(sky.place["Sun"][2:]), 7.0, rng) * scale]
    page = page.glaze([body(filled(moon, w=sheet.w, h=sheet.h), "#20263a")])
    touches: list[np.ndarray] = []
    words: list[Setting] = []
    for name, light, at in stars(sky, FAINTEST):
        if not (FACING - 47 < at[0] < FACING + 45 and at[1] > 4):  # noqa: PLR2004 (the sketch's frame)
            continue
        spot = sketched(at)
        breadth = min(6.8 * 10 ** (-0.15 * (light - 1)), WIDEST)
        touches.append(dab(spot, breadth, rng) * scale)
        off = OFF.get(name, (breadth * 0.5 + 9, 9))
        words.append(Setting(name, 30 * scale, anchor=tuple((spot + off) * scale), face=NOTE,
                             align="end" if off[0] < 0 else "start"))  # fmt: skip
    dots = gouache(filled(touches, w=sheet.w, h=sheet.h), sheet, thick=1.0, seed=3)
    page = page.glaze([body(dots, "titanium_white")])
    sun = sketched(sky.place["Sun"][2:])
    words.append(
        Setting("the Sun", 30 * scale, anchor=tuple((sun + np.array([26, -26])) * scale), face=NOTE)
    )
    for name, azimuth in (("S.W.", 225), ("W.", 270)):
        words.append(
            Setting(
                name,
                30 * scale,
                anchor=tuple((sketched(np.array([azimuth, 0.0])) + np.array([0, 42])) * scale),
                align="middle",
                face=NOTE,
            )
        )
    return page, words


def words(scale: float) -> list[Setting]:
    """The title and the note."""
    title = Setting(
        "Total eclipse of the Sun",
        92 * scale,
        anchor=(1290 * scale, 1880 * scale),
        face="copperplate",
    )
    under = Setting(
        "29 July 1878, from Creston in Wyoming",
        50 * scale,
        anchor=(1296 * scale, 1956 * scale),
        face="copperplate",
    )
    note = Setting(NOTES, 32 * scale, anchor=(1298 * scale, 2034 * scale), face=NOTE)
    return [title, under, *paragraph(note, 1540 * scale, leading=1.32)]


def main(out_dir: Path, size: int = WIDTH) -> Path:
    """Paint the drawing."""
    page = toned_page((WIDTH, HEIGHT), "night", seed=SEED, scale=size / WIDTH)
    sky = Moment.read(MOMENT)
    page = bare_limb(corona(squares(page), sky, small_sun(page, sky)), sky)
    page, names = small_sketch(page, sky)
    image = inscribe(page.image, [*names, *words(page.sheet.scale)], page.sheet, CHALKED, seed=SEED)
    return dataclasses.replace(page, image=image).write(out_dir / "eclipse-1878.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", WIDTH)
