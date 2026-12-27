"""Where the spots lay on the Sun for a century and a half: a ruled plate after the Maunders' butterfly diagram.

Time runs along the plate and latitude up it. Each dab is all the spots of one turn of the Sun, about 27
days, in one band of latitude two or three degrees deep: 27,885 of them, larger where the spots covered more of the
Sun. A dab stands at a chance place within its band, because the record says no more than the band. The spots of each
cycle come far from the equator and draw in towards it, which is what makes a pair of wings.

The cycles are inked in black and rubbed in red chalk by turns. The record does not say which cycle a spot belongs to:
where two meet, the ones far from the equator are given to the new cycle and the ones near it to the old. The pencil
curve underneath is the whole area of the spots, averaged over thirteen turns.

The record is Greenwich's and its successors'; `astronomy.toml` says where it is. It takes `size=`, the picture's width in
pixels. Run it with `uv run python examples/pictures/butterflies.py out/`; it writes `out/butterflies.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from observatory_kit import GRAPHITE, SANGUINE, THICK_PRINT, THIN_PRINT, Folio, dots
from painting_kit import paint_from_command

from pyntpot.ink import Looseness, Pen, blurred, engraved_border, grid_lines, redraw_line, ruled
from pyntpot.letters import Setting, leader

#: The picture's width and height in pixels.
SIZE, TALL = 3600, 2080
SEED = 1904
DATA = Path(__file__).parent / "data" / "astronomy" / "sunspots.npz"
#: The box of the wings: its left and right, the years there, the equator's height and pixels to a degree.
LEFT, RIGHT, FROM, TO, EQUATOR, DEGREE = 268, 3392, 1874.0, 2027.0, 902, 9.7
#: The latitude at the top and bottom of the box, and the latitudes ruled across it.
MOST, RULED = 45, (-40, -30, -20, -10, 10, 20, 30, 40)
#: The foot of the pencil curve, its height, and the area at its top in millionths of a hemisphere.
CURVE_FOOT, CURVE_TALL, CURVE_MOST = 1770, 330, 4000
#: When each cycle after the first began, to a tenth of a year, by the least area in the record, and its number.
BEGAN = (1878.9, 1890.1, 1901.3, 1913.6, 1923.6, 1933.8, 1944.2, 1954.3, 1964.4, 1976.4, 1986.4, 1996.4, 2008.9, 2019.9)
FIRST_CYCLE = 11
#: At a cycle's start, the latitude that parts the new spots from the old, and how it leans, in years to a degree.
PARTS_AT, LEANS = 17.0, 0.11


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
    sine = edge[band] + (edge[band + 1] - edge[band]) * rng.uniform(0.08, 0.92, len(band))
    year = start[turn] + rng.random(len(turn)) * 27.2753 / 365.25
    held = area[turn, band].astype(np.float64)
    return Spots(year, np.degrees(np.arcsin(sine)), held, start.astype(np.float64), area.sum(1, dtype=np.float64))


def _ruling(page: Folio) -> Folio:
    """The pencil the plate was set out in, the box, the equator, the latitudes and the years."""
    top, foot = EQUATOR - MOST * DEGREE, EQUATOR + MOST * DEGREE
    years = [float(_across(y)) for y in range(1880, 2027, 10)]
    pencil = grid_lines((LEFT, top - 26, RIGHT, CURVE_FOOT + 14), years, ())
    pencil += grid_lines((LEFT - 40, top, RIGHT + 34, foot), (), (EQUATOR - 60 * DEGREE / 2, top - 14, foot + 14))
    page = page.glaze([(0.42 * page.density(ruled(pencil, over_px=26, slack_px=1.0, seed=1), Pen.pencil(1.3), seed=1), GRAPHITE, 0.2)])
    levels = [EQUATOR - v * DEGREE for v in RULED]
    fine = grid_lines((LEFT, top, RIGHT, foot), (), levels)
    fine += grid_lines((LEFT, CURVE_FOOT - CURVE_TALL, RIGHT, CURVE_FOOT), (), [CURVE_FOOT - CURVE_TALL * v / CURVE_MOST for v in (1000, 2000, 3000)])
    print_ink = (THIN_PRINT, THICK_PRINT)
    page = page.ink(ruled(fine, over_px=3, seed=2), dataclasses.replace(Pen.ruling(1.2), skip=0.5), ink=print_ink, body=0.55, seed=2)
    box = grid_lines((LEFT, top, RIGHT, foot), (LEFT, RIGHT), (top, foot, EQUATOR))
    box += grid_lines((LEFT, CURVE_FOOT - CURVE_TALL, RIGHT, CURVE_FOOT), (LEFT, RIGHT), (CURVE_FOOT,))
    ticks = [np.array([[float(_across(y)), at], [float(_across(y)), at + (15 if y % 5 else 26)]]) for y in range(1874, 2028) for at in (foot, CURVE_FOOT)]
    ticks += [np.array([[x, EQUATOR - v * DEGREE], [x + side * 16, EQUATOR - v * DEGREE]]) for v in (0, *RULED) for x, side in ((LEFT, -1), (RIGHT, 1))]
    page = page.ink(ruled(box, over_px=5, slack_px=0.6, seed=3), Pen.ruling(2.6), ink=print_ink, seed=3)
    return page.ink(ruled(ticks, over_px=2.5, slack_px=0.5, seed=4), Pen.ruling(1.5), ink=print_ink, seed=4)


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
    return page.ink(marks, nib, ink=(THIN_PRINT, THICK_PRINT), seed=6, widths=widths)


def _curve(page: Folio, spots: Spots) -> Folio:
    """The area of the spots, turn by turn as pencil flecks and averaged as a pencil line gone over twice."""
    x = _across(spots.turn_year + 0.037)
    each = CURVE_FOOT - CURVE_TALL * np.minimum(spots.turn_area, 1.18 * CURVE_MOST) / CURVE_MOST
    mean = np.convolve(np.pad(spots.turn_area, 6, mode="edge"), np.ones(13) / 13, "valid")
    line = np.stack([x, CURVE_FOOT - CURVE_TALL * mean / CURVE_MOST], 1)
    flecks = [np.array([[a, b - 2.2], [a + 0.6, b + 2.2]]) for a, b in zip(x, each, strict=True)]
    loose = Looseness(sway_px=0.6, sway_cell_px=60, tremor_px=0.25, pull_px=520, pull_gap_px=5, again=0.55, again_px=1.3)
    drawn = redraw_line(line, loose, seed=7)
    # Hatched down to the foot under the curve, slanting, where the hand shaded it.
    ways = np.arange(LEFT + 6, RIGHT - 6, 8.5)
    level = np.interp(ways, x, line[:, 1])
    shade = [np.array([[a + 7, b + 5], [a - 0.12 * (CURVE_FOOT - b), CURVE_FOOT - 2]]) for a, b in zip(ways, level, strict=True) if CURVE_FOOT - b > 12]
    shade = [redraw_line(s, Looseness(shift_px=1.2, ends_px=5), seed=8)[0] for s in shade]
    page = page.glaze([(0.50 * page.density(shade, Pen.pencil(1.5), seed=8), GRAPHITE, 0.2)])
    page = page.glaze([(0.62 * page.density(flecks, Pen.pencil(1.2), seed=9), GRAPHITE, 0.2)])
    return page.glaze([(0.95 * page.density(drawn, Pen.pencil(2.7), seed=10), "#3f3b38", 0.2)])


def _words(page: Folio) -> Folio:
    """The title, the scales, the numbers of the cycles and the notes."""
    foot = EQUATOR + MOST * DEGREE
    title = [Setting("SPOTS UPON THE SUN", 92, anchor=(LEFT, 262), tracking=0.10)]
    under = [
        Setting("their latitude, turn by turn of the Sun, from May 1874 to September 2026", 47, anchor=(LEFT + 4, 336)),
        Setting("in the manner of Annie and Walter Maunder’s diagram of 1904", 36, anchor=(RIGHT, 336), align="end"),
    ]
    scale = [Setting(f"{y}", 34, anchor=(float(_across(y)), at + 62), align="middle") for y in range(1880, 2021, 10) for at in (foot, CURVE_FOOT)]
    for v in (0, *RULED):
        text = f"{abs(v)}°" + ("" if v == 0 else " N" if v > 0 else " S")
        y = EQUATOR - v * DEGREE + 11
        scale += [Setting(text, 32, anchor=(LEFT - 26, y), align="end"), Setting(text, 32, anchor=(RIGHT + 26, y))]
    ends = (*BEGAN, 2031.0)
    cycles = []
    for n, (a, b) in enumerate(zip(ends[:-1], ends[1:], strict=True)):
        at = _across((a + min(b, 2027.6)) / 2 - 0.2)
        cycles.append(Setting(f"{FIRST_CYCLE + 1 + n}", 34, anchor=(float(at), EQUATOR - MOST * DEGREE + 44), align="middle"))
    side = [
        Setting("Area of all the spots,", 30, anchor=(LEFT + 24, CURVE_FOOT - CURVE_TALL - 18)),
        *(Setting(f"{v}", 26, anchor=(LEFT - 16, CURVE_FOOT - CURVE_TALL * v / CURVE_MOST + 9), align="end") for v in (1000, 2000, 3000)),
    ]
    notes = [
        leader(Setting("the greatest patch of all, early in 1947, 25° south", 32, anchor=(1890, 1262)), (float(_across(1947.25)) + 10, EQUATOR + 24.8 * DEGREE + 8), gap_px=9, bend_px=-14),
        leader(Setting("each cycle begins far from the equator, and before the last is done", 32, anchor=(1330, 560), align="middle"), (float(_across(1922.9)), EQUATOR - 27 * DEGREE), gap_px=9),
        leader(Setting("1957: the Sun at its most spotted in the record", 32, anchor=(2200, 1508)), (float(_across(1958.0)), CURVE_FOOT - CURVE_TALL * 0.90), gap_px=9, bend_px=10),
        leader(Setting("1913: fewer than any other year", 32, anchor=(1010, 1580)), (float(_across(1913.5)), CURVE_FOOT - 10), gap_px=9),
    ]
    foot_words = [
        Setting("Each dab is all the spots of one turn of the Sun, 27 days, in one band of latitude two or three degrees deep, and is larger where they covered more of it.", 31, anchor=(LEFT, 1920)),
        Setting("Its place within the band is chance. The cycles, numbered along the top, are black and red by turns; where two meet, a line of latitude parts them.", 31, anchor=(LEFT, 1960)),
    ]
    page = page.letter(title, "engraved", seed=11).letter([*under, *cycles, *scale], "italic", seed=12)
    strokes = [line for note in notes for line in note.lines]
    page = page.glaze([(0.75 * page.density([redraw_line(s, Looseness(sway_px=0.8, sway_cell_px=70), seed=13)[0] for s in strokes], Pen.pencil(1.6), seed=13), GRAPHITE, 0.2)])
    page = page.letter([*side, *(w for note in notes for w in note.words)], "pencil", seed=14)
    return page.letter(foot_words, "italic", seed=15)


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
    border = engraved_border((92 * k, 96 * k, (SIZE - 92) * k, (TALL - 60) * k), page.sheet, heavy_px=6.5, fine_px=1.7, gap_px=9, seed=16)
    page = page.inked(border, ink=(THIN_PRINT, THICK_PRINT))
    page = _words(_curve(_wings(_ruling(page), spots), spots))
    return page.aged(seed=SEED, wet=((0.02, 0.98, 380.0),)).write(out_dir / "butterflies.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
