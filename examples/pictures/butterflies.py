"""Where the spots lay on the Sun for a century and a half: a ruled plate after the Maunders' butterfly diagram.

Time runs along the plate and latitude up it. Each dab is all the spots of one turn of the Sun, about 27
days, in one band of latitude two or three degrees deep: 27,885 of them, larger where the spots covered more of the
Sun. A dab stands at a chance place within its band, because the record says no more than the band. The spots of each
cycle come far from the equator and draw in towards it, which is what makes a pair of wings.

The cycles are inked in black and rubbed in red chalk by turns. The record does not say which cycle a spot belongs to:
where two meet, the ones far from the equator are given to the new cycle and the ones near it to the old. The pencil
curve underneath is the whole area of the spots, averaged over thirteen turns. The Sun at the head is stippled as thickly at
each latitude as all the spots of the record lay there.

The record is Greenwich's and its successors'; `astronomy.toml` says where it is. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/butterflies.py out/`; it writes `out/butterflies.png`.
"""

import dataclasses
import itertools
import math
from pathlib import Path

import numpy as np
from observatory_kit import SANGUINE, THICK_PRINT, THIN_PRINT, Folio, dots
from painting_kit import paint_from_command

from pyntpot.ink import (
    Looseness,
    Pen,
    blurred,
    engraved_border,
    filled,
    grid_lines,
    misfit,
    redraw_line,
    ruled,
    stipple,
    wash,
)
from pyntpot.letters import LabelledLines, Setting, leader, paragraph

#: The picture's width and height in pixels.
SIZE, TALL = 3600, 2240
SEED = 1904
DATA = Path(__file__).parent / "data" / "astronomy" / "sunspots.npz"
#: The box of the wings: its left and right, the years there, the equator's height and pixels to a degree.
LEFT, RIGHT, FROM, TO, EQUATOR, DEGREE = 268, 3354, 1874.0, 2027.0, 1050, 9.7
#: The latitude at the top and bottom of the box, and the latitudes ruled across it.
MOST, RULED = 45, (-40, -30, -20, -10, 10, 20, 30, 40)
#: The foot of the pencil curve, its height, and the area at its top in millionths of a hemisphere.
CURVE_FOOT, CURVE_TALL, CURVE_MOST = 1918, 330, 4000
#: The middle of the Sun drawn at the head, and its radius.
SUN, SUN_RADIUS = (3066.0, 324.0), 186.0
#: How far out its dots go, as a share of the radius, and the least height of curve that is hatched.
WITHIN, SHADED = 0.985, 12
#: When each cycle after the first began, to a tenth of a year, by the least area in the record, and its number.
BEGAN = (
    1878.9,
    1890.1,
    1901.3,
    1913.6,
    1923.6,
    1933.8,
    1944.2,
    1954.3,
    1964.4,
    1976.4,
    1986.4,
    1996.4,
    2008.9,
    2019.9,
)
FIRST_CYCLE = 11
#: At a cycle's start, the latitude that parts the new spots from the old, and how it leans, in years to a degree.
PARTS_AT, LEANS = 17.0, 0.11
#: The printer's black, thin and thick.
PRINT = (THIN_PRINT, THICK_PRINT)


def _across(year: np.ndarray | float) -> np.ndarray:
    """Where a year lies along the plate."""
    return LEFT + (RIGHT - LEFT) * (np.asarray(year, np.float64) - FROM) / (TO - FROM)


def _cycle(year: np.ndarray, latitude: np.ndarray) -> np.ndarray:
    """The number of the cycle each spot is given to."""
    leaned = year + LEANS * np.clip(np.abs(latitude) - PARTS_AT, -12, 18)
    return FIRST_CYCLE + np.searchsorted(np.array(BEGAN), leaned)


@dataclasses.dataclass(frozen=True)
class Spots:
    """Every dab: its year, latitude and area, and the whole area of each turn of the Sun."""

    year: np.ndarray
    latitude: np.ndarray
    area: np.ndarray
    turn_year: np.ndarray
    turn_area: np.ndarray


def _spots() -> Spots:
    """The record as dabs, each at a chance place in its own turn and band."""
    rng = np.random.default_rng(SEED)
    with np.load(DATA) as data:
        area, start, edge = (data[k] for k in ("area", "rotation_start", "sine_edge"))
    turn, band = np.nonzero(area)
    sine = edge[band] + (edge[band + 1] - edge[band]) * rng.random(len(band))
    year = start[turn] + rng.random(len(turn)) * 27.2753 / 365.25
    held = area[turn, band].astype(np.float64)
    return Spots(
        year,
        np.degrees(np.arcsin(sine)),
        held,
        start.astype(np.float64),
        area.sum(1, dtype=np.float64),
    )


def _ruling(page: Folio) -> Folio:
    """The pencil the plate was set out in, the box, the equator, the latitudes and the years."""
    top, foot = EQUATOR - MOST * DEGREE, EQUATOR + MOST * DEGREE
    head = CURVE_FOOT - CURVE_TALL
    decades = [float(_across(year)) for year in range(1880, 2027, 10)]
    pencil = grid_lines((LEFT, top - 26, RIGHT, CURVE_FOOT + 14), decades, ())
    pencil += grid_lines((LEFT - 40, top, RIGHT + 34, foot), (), (top - 14, foot + 14))
    page = page.pencil(ruled(pencil, over_px=26, slack_px=1.0, seed=1), strength=0.36, seed=1)
    fine = grid_lines((LEFT, top, RIGHT, foot), (), [EQUATOR - v * DEGREE for v in RULED])
    thousands = [CURVE_FOOT - CURVE_TALL * v / CURVE_MOST for v in (1000, 2000, 3000)]
    fine += grid_lines((LEFT, head, RIGHT, CURVE_FOOT), (), thousands)
    hair = dataclasses.replace(Pen.ruling(1.3), skip=0.08)
    page = page.ink(ruled(fine, over_px=3, seed=2), hair, ink=PRINT, body=0.55, seed=2)
    box = grid_lines((LEFT, top, RIGHT, foot), (LEFT, RIGHT), (top, foot, EQUATOR))
    box += grid_lines((LEFT, head, RIGHT, CURVE_FOOT), (LEFT, RIGHT), (CURVE_FOOT,))
    page = page.ink(ruled(box, over_px=5, slack_px=0.6, seed=3), Pen.ruling(2.6), ink=PRINT, seed=3)
    ticks = []
    for year in range(1874, 2028):
        x, long = float(_across(year)), 15 if year % 5 else 26
        ticks += [np.array([[x, at], [x, at + long]]) for at in (foot, CURVE_FOOT)]
    for v in (0, *RULED):
        y = EQUATOR - v * DEGREE
        ticks += [np.array([[x, y], [x + out, y]]) for x, out in ((LEFT, -16), (RIGHT, 16))]
    pen = Pen.ruling(1.5)
    return page.ink(ruled(ticks, over_px=2.5, slack_px=0.5, seed=4), pen, ink=PRINT, seed=4)


def _sun(page: Folio, spots: Spots) -> Folio:
    """The Sun at the head of the plate, stippled as thickly at each latitude as all the spots lay there."""
    counted, edges = np.histogram(spots.latitude, np.arange(-60, 61, 2.5), weights=spots.area)
    share = np.convolve(counted / counted.max(), (0.25, 0.5, 0.25), "same")
    r = SUN_RADIUS
    down, across = np.mgrid[-r : r + 1, -r : r + 1] / r
    away = np.hypot(across, down)
    latitude = np.degrees(np.arcsin(np.clip(-down, -1, 1)))
    # A band seen on a ball is crowded where the ball turns away, at its edge.
    tone = 0.80 * np.interp(latitude, (edges[1:] + edges[:-1]) / 2, share) + 0.12 * away**8
    tone = np.clip(tone, 0.012, 1) * (away < WITHIN)
    places = np.concatenate(stipple(tone, spacing_px=(3.5, 21), seed=20)) + np.array(SUN) - r
    rng = np.random.default_rng(SEED + 3)
    marks, widths = dots(places, np.exp(rng.normal(0.22, 0.22, len(places))), seed=21)
    turn = np.linspace(0, 2 * np.pi, 240) - 2
    rim = np.array(SUN) + r * np.stack([np.cos(turn), np.sin(turn)], 1)
    k = page.sheet.scale
    disc = misfit(filled([rim * k], w=page.sheet.w, h=page.sheet.h), miss_px=4, scale=k, seed=22)
    warm = wash(disc, page.sheet, body=0.20 * (0.6 + 0.8 * page.noise((40, 120), 23)), pool=0.12)
    page = page.glaze([(warm, "#d9a441", 0.12)])
    levels = []
    for v in (0, *RULED):
        half, y = r * math.cos(math.radians(v)), SUN[1] - r * math.sin(math.radians(v))
        levels.append(np.array([[SUN[0] - half, y], [SUN[0] + half, y]]))
    fine = dataclasses.replace(Pen.ruling(1.3), skip=0.08)
    page = page.ink(ruled(levels, over_px=3, seed=24), fine, ink=PRINT, body=0.6, seed=24)
    page = page.ink(marks, Pen(width_px=1, ink=0.95, ragged_px=0.5), ink=PRINT, widths=widths)
    loose = Looseness(sway_px=0.6, sway_cell_px=70, ends_px=10)
    return page.ink(redraw_line(rim, loose, seed=25), Pen.pointed(2.6), ink=PRINT, seed=25)


def _wings(page: Folio, spots: Spots) -> Folio:
    """The dabs, red chalk first and black ink over it."""
    places = np.stack([_across(spots.year), EQUATOR - spots.latitude * DEGREE], 1)
    rng = np.random.default_rng(SEED + 1)
    radius = (0.78 + 0.185 * np.sqrt(spots.area)) * np.exp(rng.normal(0, 0.16, len(places)))
    red = _cycle(spots.year, spots.latitude) % 2 == 1
    chalk = dataclasses.replace(Pen.crayon(1), ink=0.95, vary=0.3)
    marks, widths = dots(places[red], 1.22 * radius[red], seed=5)
    rubbed = page.density(marks, chalk, seed=5, widths=widths)
    # Chalk comes off on the hand: a little of it lies about where it was rubbed.
    dust = 0.09 * blurred(rubbed, max(7 * page.sheet.scale, 1)) * (0.4 + 1.2 * page.sheet.paper)
    page = page.glaze([(dust, SANGUINE, 0.2), (0.93 * rubbed, SANGUINE, 0.25)])
    marks, widths = dots(places[~red], radius[~red], seed=6)
    nib = Pen(width_px=1, vary=0.2, ink=0.95, ragged_px=0.7, dip_px=700, drain=0.45, skip=0.3)
    return page.ink(marks, nib, ink=PRINT, seed=6, widths=widths)


def _curve(page: Folio, spots: Spots) -> Folio:
    """The area of the spots, turn by turn as pencil flecks and averaged as a pencil line gone over twice."""
    x = _across(spots.turn_year + 0.037)
    each = CURVE_FOOT - CURVE_TALL * np.minimum(spots.turn_area, 1.18 * CURVE_MOST) / CURVE_MOST
    mean = np.convolve(np.pad(spots.turn_area, 6, mode="edge"), np.ones(13) / 13, "valid")
    line = np.stack([x, CURVE_FOOT - CURVE_TALL * mean / CURVE_MOST], 1)
    flecks = [np.array([[a, b - 2.2], [a + 0.6, b + 2.2]]) for a, b in zip(x, each, strict=True)]
    loose = Looseness(
        sway_px=0.6,
        sway_cell_px=60,
        tremor_px=0.25,
        pull_px=520,
        pull_gap_px=5,
        shift_px=0.7,
    )
    drawn = redraw_line(line, loose, seed=7) + redraw_line(line, loose, seed=17)
    # Hatched down to the foot under the curve, slanting, where the hand shaded it.
    ways = np.arange(LEFT + 6, RIGHT - 6, 8.5)
    level = np.interp(ways, x, line[:, 1])
    shade = [
        np.array([[a + 7, b + 5], [a - 0.12 * (CURVE_FOOT - b), CURVE_FOOT - 2]])
        for a, b in zip(ways, level, strict=True)
        if CURVE_FOOT - b > SHADED
    ]
    shade = [redraw_line(s, Looseness(shift_px=1.2, ends_px=5), seed=8)[0] for s in shade]
    page = page.pencil(shade, 1.5, strength=0.34, seed=8).pencil(flecks, 1.2, strength=0.5, seed=9)
    return page.glaze([(0.95 * page.density(drawn, Pen.pencil(2.7), seed=10), "#3f3b38", 0.2)])


def _scales() -> list[Setting]:
    """The years, the latitudes, the areas and the numbers of the cycles."""
    head, foot = EQUATOR - MOST * DEGREE, EQUATOR + MOST * DEGREE
    words: list[Setting] = []
    for year in range(1880, 2021, 10):
        x = float(_across(year))
        words += [
            Setting(f"{year}", 38, anchor=(x, at + 66), align="middle") for at in (foot, CURVE_FOOT)
        ]
    for v in (0, *RULED):
        text = f"{abs(v)}°" + ("" if v == 0 else " N" if v > 0 else " S")
        y = EQUATOR - v * DEGREE + 12
        words.append(Setting(text, 35, anchor=(LEFT - 26, y), align="end"))
        words.append(Setting(text, 35, anchor=(RIGHT + 26, y)))
    for v in (1000, 2000, 3000):
        y = CURVE_FOOT - CURVE_TALL * v / CURVE_MOST + 10
        words.append(Setting(f"{v:,}", 31, anchor=(LEFT - 16, y), align="end"))
    for n, (start, stop) in enumerate(itertools.pairwise((*BEGAN, 2028.0))):
        x = float(_across((start + min(stop, TO + 0.6)) / 2 - 0.2))
        words.append(Setting(f"{FIRST_CYCLE + 1 + n}", 40, anchor=(x, head + 48), align="middle"))
    return words


def _notes() -> list[LabelledLines]:
    """What an observer would have noted on it, each with a line to what it is about."""

    def note(
        text: str, at: tuple[float, float], to: tuple[float, float], bend: float
    ) -> LabelledLines:
        """One note, and where its line goes."""
        return leader(Setting(text, 37, anchor=at), to, gap_px=10, bend_px=bend)

    x1947, x1957, x1913, x1922 = (
        float(_across(year)) for year in (1947.25, 1958.0, 1913.5, 1922.6)
    )
    return [
        note(
            "the largest patch of all, early in 1947, 25° south",
            (1800, EQUATOR + 427),
            (x1947 + 10, EQUATOR + 24.8 * DEGREE + 9),
            -14,
        ),
        note(
            "1957, the most spotted year of all",
            (2150, CURVE_FOOT - 272),
            (x1957 + 12, CURVE_FOOT - 0.9 * CURVE_TALL),
            8,
        ),
        note("1913, the fewest", (1092, CURVE_FOOT - 190), (x1913 + 4, CURVE_FOOT - 14), 12),
        note(
            "the new ones come far out before the old have done",
            (1330, EQUATOR - MOST * DEGREE - 30),
            (x1922, EQUATOR - 26.5 * DEGREE),
            10,
        ),
    ]


def _words(page: Folio) -> Folio:
    """The title, the scales, the notes and what the plate shows."""
    title = [Setting("SPOTS UPON THE SUN", 118, anchor=(LEFT, 300), tracking=0.11)]
    plain = [
        Setting(
            "their latitude, turn by turn of the Sun, from 1874 to 2026", 54, anchor=(LEFT + 4, 394)
        ),
        Setting(
            "in the manner of Annie and Walter Maunder's diagram of 1904",
            40,
            anchor=(LEFT + 4, 456),
        ),
        Setting(
            "All of them together,",
            38,
            anchor=(SUN[0] - SUN_RADIUS - 44, SUN[1] + 104),
            align="end",
        ),
        Setting("by latitude", 38, anchor=(SUN[0] - SUN_RADIUS - 24, SUN[1] + 150), align="end"),
        Setting(
            "the area of all the spots, in millionths of the Sun's visible half",
            34,
            anchor=(LEFT + 24, CURVE_FOOT - CURVE_TALL + 46),
        ),
    ]
    foot = Setting(
        "Each dab is all the spots of one turn of the Sun, 27 days, in one band of latitude two or three degrees deep; it is larger where they covered more, and its place within the band is chance. "
        "The cycles, numbered along the top, are black and red by turns. The record does not divide them: where two meet, the spots far from the equator are given to the new one.",
        36,
        anchor=(LEFT, 2076),
        face="engraver-italic",
    )
    page = page.letter(title, "engraved", seed=11)
    page = page.letter(
        [*plain, *_scales(), *paragraph(foot, RIGHT - LEFT, leading=1.25)], "italic", seed=12
    )
    notes = _notes()
    loose = Looseness(sway_px=0.8, sway_cell_px=70)
    strokes = [redraw_line(line, loose, seed=13)[0] for note in notes for line in note.lines]
    page = page.pencil(strokes, 1.7, strength=0.75, seed=13)
    return page.letter([word for note in notes for word in note.words], "pencil", seed=14)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the butterfly diagram into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `butterflies.png`.
    """
    spots = _spots()
    page = Folio.blank(SIZE, TALL, scale=size / SIZE, seed=SEED, tint="#f1e8d2")
    k = page.sheet.scale
    border = engraved_border(
        (92 * k, 96 * k, (SIZE - 92) * k, (TALL - 60) * k),
        page.sheet,
        heavy_px=6.5,
        fine_px=1.7,
        gap_px=9,
        seed=16,
    )
    page = page.inked(border, ink=PRINT)
    page = _sun(_wings(_ruling(page), spots), spots)
    page = _words(_curve(page, spots))
    return page.aged(seed=SEED, wet=((0.02, 0.98, 380.0),)).write(out_dir / "butterflies.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
