"""The stars known to have planets, by colour and brightness, in dabs of body colour on buff paper.

This is the plot that Hertzsprung and Russell made of the stars about 1911: hot blue stars at the left, cool red
ones at the right, faint at the foot and bright at the head. But it holds only the stars about which somebody has
found a planet, so the crowd in it is a crowd of searches: they looked hardest at stars like the Sun, and at near
red dwarfs. It is not typical of the sky, and the plate says so.

Each dab is one star, in the colour of its heat, and larger for a larger star though not to scale: a dab of body colour,
or a touch of crayon for a dwarf. The pencil
lines join stars of one size, which follow from heat and brightness by the law of Stefan and Boltzmann. The trial
dabs along the top are the scale of colour.

The stars are the NASA Exoplanet Archive's; `astronomy.toml` says where they are. It takes `size=`, the picture's
width in pixels. Run it with `uv run python examples/pictures/planet_hosts.py out/`; it writes
`out/planet-hosts.png`.
"""

import dataclasses
import math
from pathlib import Path

import numpy as np
from observatory_kit import GRAPHITE, Folio, bowed, dots
from painting_kit import paint_from_command

from pyntpot.ink import (
    Looseness,
    Pen,
    WashOptions,
    dashes,
    filled,
    grid_lines,
    redraw_line,
    ruled,
    wash,
)
from pyntpot.letters import Align, Setting, paragraph

#: The picture's width and height in pixels.
SIZE, TALL = 2760, 3520
SEED = 1911
DATA = Path(__file__).parent / "data" / "astronomy" / "exoplanet-hosts.npz"
#: The box of the plot, the heats at its sides in kelvins, and the brightness at its foot and head, as powers of ten Suns.
LEFT, TOP, RIGHT, FOOT = 372, 740, 2590, 3066
HOTTEST, COOLEST, FAINTEST, BRIGHTEST = 12_000.0, 2_250.0, -4.4, 3.6
SUN_HEAT = 5772.0
#: The colour of a star of each heat, and how far that paint hides what is under it. White is body colour.
COLOURS = (
    (12_000, "#466fa6", 0.35),
    (9_000, "#7f9fc4", 0.45),
    (7_400, "#dfe5e6", 0.90),
    (6_500, "#f6f0d6", 0.88),
    (5_900, "#f4d968", 0.78),
    (5_300, "#e8b030", 0.55),
    (4_700, "#d98431", 0.40),
    (4_000, "#c3532c", 0.35),
    (3_400, "#9a3324", 0.30),
    (2_700, "#6b211d", 0.25),
)
#: How many colours are mixed for the stars, from the coolest to the hottest.
SHADES = 18
#: Which stars are rubbed in crayon, by their widths in widths of the Sun. A white dwarf is under them all, and is brushed.
DWARFS = (0.05, 0.86)
#: The heats and the powers of ten that are lettered, with how the brightness is written.
HEATS = (12_000, 10_000, 8_000, 7_000, 6_000, 5_000, 4_000, 3_000)
POWERS = {3: "1,000", 2: "100", 1: "10", 0: "1", -1: "0.1", -2: "0.01", -3: "0.001", -4: "0.0001"}
#: The sizes ruled in pencil, in widths of the Sun, and what is written along each.
SIZES = {
    0.01: "a hundredth as wide",
    0.1: "a tenth as wide as the Sun",
    1.0: "as wide as the Sun",
    10.0: "ten times as wide as the Sun",
    100.0: "a hundred times as wide",
}
#: The sizes lettered at their cool end, where the plot is empty.
COOL = (1.0, 100.0)
#: The stars named: the name in the file, the name written, and where the words stand from the star.
NAMED: tuple[tuple[str, str, float, float, Align], ...] = (
    ("alf Tau", "Aldebaran", 210, 40, "start"),
    ("HD 62509", "Pollux", -190, -70, "end"),
    ("bet Pic", "Beta Pictoris", 40, -120, "start"),
    ("kap And", "Kappa Andromedae", 66, -76, "start"),
    ("HR 8799", "HR 8799", -150, 130, "end"),
    ("51 Peg", "51 Pegasi, 1995", -420, 236, "end"),
    ("tau Cet", "Tau Ceti", -270, 330, "end"),
    ("Proxima Cen", "Proxima, the nearest", -190, 66, "end"),
    ("TRAPPIST-1", "TRAPPIST-1, seven planets", -130, 112, "end"),
    ("WD 1856+534", "a white dwarf, WD 1856+534", 84, 32, "start"),
)


def _along(heat: np.ndarray | float) -> np.ndarray:
    """Where a heat lies along the plot, by its logarithm, hot at the left."""
    share = np.log(HOTTEST / np.asarray(heat, np.float64)) / math.log(HOTTEST / COOLEST)
    return LEFT + (RIGHT - LEFT) * share


def _up(power: np.ndarray | float) -> np.ndarray:
    """Where a brightness lies, given as a power of ten Suns."""
    share = (np.asarray(power, np.float64) - FAINTEST) / (BRIGHTEST - FAINTEST)
    return FOOT - (FOOT - TOP) * share


@dataclasses.dataclass(frozen=True)
class Stars:
    """The stars that have both a heat and a brightness and are on the sheet, each once however many planets it has."""

    name: np.ndarray
    heat: np.ndarray
    power: np.ndarray
    #: How many there are in all: a few are too hot or too cool for the sheet.
    known: int

    @property
    def radius(self) -> np.ndarray:
        """How wide each is, in widths of the Sun."""
        return np.sqrt(10**self.power) * (SUN_HEAT / self.heat) ** 2

    @property
    def dwarf(self) -> np.ndarray:
        """Which are dwarfs, and rubbed in crayon."""
        return (self.radius > DWARFS[0]) & (self.radius < DWARFS[1])

    @property
    def places(self) -> np.ndarray:
        """Where each is on the sheet."""
        return np.stack([_along(self.heat), _up(self.power)], 1)

    def at(self, name: str) -> np.ndarray:
        """Where a star is on the sheet."""
        n = int(np.flatnonzero(self.name == name)[0])
        return self.places[n]


def _stars() -> Stars:
    """The stars of the archive, one row a star."""
    with np.load(DATA) as data:
        _, first = np.unique(data["hostname"], return_index=True)
        name, heat, power = (data[k][first] for k in ("hostname", "st_teff", "st_lum"))
    known = ~(np.isnan(heat) | np.isnan(power))
    shown = known & (heat <= HOTTEST) & (heat >= COOLEST)
    kept = (heat[shown].astype(np.float64), power[shown].astype(np.float64))
    return Stars(name[shown], *kept, int(known.sum()))


def _paint(heat: float) -> tuple[str, float]:
    """The paint mixed for a heat, between the two colours nearest it, and how far it hides."""
    hot = np.log([h for h, _, _ in COLOURS])[::-1]
    mixes = [[int(c[i : i + 2], 16) for i in (1, 3, 5)] + [255 * v] for _, c, v in COLOURS]
    mixed = [float(np.interp(math.log(heat), hot, column)) for column in np.array(mixes)[::-1].T]
    return "#" + "".join(f"{round(v):02x}" for v in mixed[:3]), mixed[3] / 255


def _one_size(size: float) -> np.ndarray:
    """The line of the stars of one size across the plot, from hot to cool."""
    heats = np.geomspace(HOTTEST, COOLEST, 90)
    line = [_along(heats), _up(2 * math.log10(size) + 4 * np.log10(heats / SUN_HEAT))]
    across = np.stack(line, 1)
    return across[(across[:, 1] > TOP + 6) & (across[:, 1] < FOOT - 10)]


def _ground(page: Folio) -> Folio:
    """The pencil the plot was set out in, the lines of equal size, and the box and its ticks in ink."""
    levels = [float(_up(v)) for v in POWERS]
    ways = [float(_along(v)) for v in HEATS[1:]]
    pencil = grid_lines((LEFT - 50, TOP - 40, RIGHT + 44, FOOT + 40), ways, levels)
    page = page.pencil(ruled(pencil, over_px=22, slack_px=1.2, seed=1), 1.8, strength=0.3, seed=1)
    broken = dashes([_one_size(s) for s in SIZES], pattern_px=(26, 13), vary=0.35, seed=2)
    loose = Looseness(sway_px=0.5)
    broken = [redraw_line(s, loose, seed=2)[0] for s in broken]
    page = page.pencil(broken, 2.0, strength=0.6, seed=2)
    ticks = []
    for v in range(2500, 12_001, 500):
        x = float(_along(v))
        ticks.append(np.array([[x, FOOT], [x, FOOT + (13 if v % 1000 else 26)]]))
    for power in POWERS:
        for tenth in range(1, 10):
            y = float(_up(power + math.log10(tenth)))
            if y > TOP:
                ticks.append(np.array([[LEFT, y], [LEFT - (13 if tenth > 1 else 28), y]]))
    box = grid_lines((LEFT, TOP, RIGHT, FOOT), (LEFT,), (FOOT,))
    page = page.ink(ruled(box, over_px=9, slack_px=0.8, seed=3), Pen.ruling(2.8), seed=3)
    return page.ink(ruled(ticks, over_px=3, slack_px=0.6, seed=4), Pen.ruling(1.7), seed=4)


type Touch = tuple[tuple[slice, slice], np.ndarray, np.ndarray]


def _dab(reach: float, at: np.ndarray, rng: np.random.Generator) -> Touch:
    """One touch of the brush: where it falls in the raster, its thickness there, and its rim.

    It is not round, its rim dries darker, and the paint settles to one side of it.
    """
    half = int(reach * 1.4) + 2
    left, top = (int(v) for v in np.floor(at))
    y, x = np.mgrid[-half : half + 1, -half : half + 1].astype(np.float32)
    x, y = x - (at[0] - left), y - (at[1] - top)
    way = np.arctan2(y, x)
    turns = rng.uniform(0, 2 * np.pi, 4)
    edge = 1 + 0.10 * np.sin(2 * way + turns[0]) + 0.05 * np.sin(3 * way + turns[1])
    inside = reach * (edge + 0.03 * np.sin(5 * way + turns[2])) - np.hypot(x, y)
    settled = 0.17 * (x * np.cos(turns[3]) + y * np.sin(turns[3])) / max(reach, 1)
    cover = np.clip(inside + 0.5, 0, 1)
    rim = cover * np.exp(-((np.maximum(inside, 0) / max(0.13 * reach, 0.8)) ** 2))
    thickness = cover * (rng.uniform(0.50, 0.80) + settled) + 0.28 * rim
    place = (slice(top - half, top + half + 1), slice(left - half, left + half + 1))
    return place, thickness.astype(np.float32), rim.astype(np.float32)


def _brushed(page: Folio, stars: Stars, shade: np.ndarray, colours: np.ndarray) -> Folio:
    """The stars that are not dwarfs, in dabs, large ones first, in two goes so that colours lie over and under."""
    rng = np.random.default_rng(SEED)
    k = page.sheet.scale
    order = np.argsort(-np.sqrt(stars.radius) + rng.normal(0, 0.35, len(stars.heat)))
    order = order[~stars.dwarf[order]]
    places = stars.places * k
    reach = 4.8 * stars.radius**0.42 * np.exp(rng.normal(0, 0.13, len(places)))
    reach = np.maximum(reach, 5.0) * k
    grain = 0.72 + 0.56 * page.sheet.gran
    for go in np.array_split(order, 2):
        for n, heat in enumerate(colours):
            laid, rims = np.zeros((2, *page.shape), np.float32)
            for star in go[shade[go] == n]:
                place, thickness, rim = _dab(float(reach[star]), places[star], rng)
                laid[place] = np.maximum(laid[place], thickness)
                rims[place] = np.maximum(rims[place], rim)
            colour, hides = _paint(float(heat))
            # White on buff paper is lost without an edge, so the pale ones are drawn round.
            pale = float(np.clip((hides - 0.79) / 0.09, 0, 1))
            drawn = ((0.12 + 0.40 * pale) * rims, "#8a6f42", 0.2)
            page = page.glaze([(np.clip(laid * grain, 0, 1), colour, hides), drawn])
    return page


def _rubbed(page: Folio, stars: Stars, shade: np.ndarray, colours: np.ndarray) -> Folio:
    """The dwarfs, smaller than the Sun but for the white one: each a touch of coloured crayon, dragged as it was lifted."""
    rng = np.random.default_rng(SEED + 2)
    crayon = dataclasses.replace(Pen.crayon(1), ink=1.0, vary=0.3)
    dwarfs = np.flatnonzero(stars.dwarf)
    for n in range(0, len(colours), 2):
        own = dwarfs[shade[dwarfs] // 2 == n // 2]
        if not len(own):
            continue
        reach = np.maximum(5.2 * stars.radius[own] ** 0.40, 4.0)
        marks, widths = dots(stars.places[own], reach * rng.lognormal(0, 0.15, len(own)), seed=n)
        colour, hides = _paint(float(np.sqrt(colours[n] * colours[min(n + 1, len(colours) - 1)])))
        rubbed = page.density(marks, crayon, seed=n, widths=widths)
        page = page.glaze([(0.95 * rubbed, colour, hides)])
    return page


def _dabs(page: Folio, stars: Stars) -> Folio:
    """Every star in its colour: the dwarfs in crayon, and the rest with a brush."""
    rng = np.random.default_rng(SEED + 3)
    edges = np.geomspace(COOLEST, HOTTEST * 1.001, SHADES + 1)
    # The brush goes back to the last colour for a star that is nearly the next, so no colour ends at a line.
    leaned = stars.heat * np.exp(rng.normal(0, 0.022, len(stars.heat)))
    shade = np.clip(np.searchsorted(edges, leaned, side="right") - 1, 0, SHADES - 1)
    colours = np.sqrt(edges[1:] * edges[:-1])
    return _brushed(_rubbed(page, stars, shade, colours), stars, shade, colours)


def _trial(page: Folio) -> Folio:
    """The row of trial dabs over the plot: each colour brushed out where its heat is."""
    strip, first = page.rows(TOP - 190, TOP - 20, seed=SEED)
    dry = dataclasses.replace(strip.sheet, damp=0.2)
    rng = np.random.default_rng(SEED + 1)
    a = np.linspace(0, 2 * np.pi, 60)
    layers = []
    for heat, colour, hides in COLOURS:
        x, y = float(_along(min(heat, 11_400))), TOP - 100 + rng.normal(0, 5)
        wobble = 1 + 0.10 * np.sin(2 * a + rng.uniform(0, 6))
        wobble += 0.06 * np.sin(5 * a + rng.uniform(0, 6))
        blob = np.stack([x + 52 * wobble * np.cos(a), y + 36 * wobble * np.sin(a)], 1)
        cover = filled([blob * page.sheet.scale - (0, first)], w=strip.sheet.w, h=strip.sheet.h)
        body = np.clip(0.55 + 0.5 * strip.noise((50, 60), int(heat)), 0, 1)
        options = WashOptions(rim_px=6, gran=0.35, uneven=0.4)
        layers.append((wash(cover, dry, body=body, pool=0.5, options=options), colour, hides))
    return page.put_back(strip.glaze(layers), first)


def _named(page: Folio, stars: Stars) -> tuple[Folio, list[Setting]]:
    """The named stars and the Sun, each with a pencil line to its name, and the names."""
    words: list[Setting] = []
    strokes: list[np.ndarray] = []
    for name, said, dx, dy, align in NAMED:
        star = stars.at(name)
        words.append(Setting(said, 38, anchor=(star[0] + dx, star[1] + dy), align=align))
        start = star + np.array([dx + (-10 if align == "start" else 10), dy - 9])
        end = star - (star - start) / np.hypot(*(star - start)) * 13
        strokes.append(bowed(start, (start + end) / 2 + np.array([0, 14]), end))
    sun = np.array([float(_along(SUN_HEAT)), float(_up(0.0))])
    note = sun + np.array([560, -150])
    words.append(Setting("the Sun, for comparison", 38, anchor=(note[0] + 12, note[1] + 10)))
    strokes.append(bowed(note, sun + np.array([220, -80]), sun + np.array([15, -7])))
    a = np.linspace(0, 2 * np.pi + 0.3, 40)
    ring = sun + 12.5 * np.stack([np.cos(a), np.sin(a)], 1)
    page = page.ink([ring, sun + np.array([[-1.5, 0], [1.5, 0]])], Pen.pointed(3.0), seed=7)
    loose = Looseness(sway_px=1.0, sway_cell_px=60)
    strokes = [redraw_line(line, loose, seed=8)[0] for line in strokes]
    return page.glaze(
        [(0.8 * page.density(strokes, Pen.pencil(2.0), seed=8), GRAPHITE, 0.2)]
    ), words


def _words(page: Folio, stars: Stars) -> Folio:
    """The title, the scales, the sizes, and what the plate is not."""
    title = [Setting("STARS KNOWN TO HAVE PLANETS", 96, anchor=(200, 226), tracking=0.08)]
    said = (
        "set out by their colour and their brightness. They are not typical of the sky: planets have "
        "been looked for most about stars like the Sun, and about near red ones."
    )
    foot = (
        f"{len(stars.heat):,} stars, each a dab in the colour of its heat, larger for a larger star but not to scale. "
        f"The archive has {stars.known:,} with both measured, and {stars.known - len(stars.heat)} are too hot or too cool for the sheet. "
        "The pencil lines join stars of one size. From the NASA Exoplanet Archive."
    )
    face = "engraver-italic"
    plain = [*paragraph(Setting(said, 50, anchor=(204, 308), face=face), 2300, leading=1.26)]
    plain += paragraph(Setting(foot, 38, anchor=(204, TALL - 190), face=face), 2350, leading=1.3)
    side = [(LEFT - 214, FOOT - 700), (LEFT - 214, TOP + 700)]
    plain += [
        Setting("heat, in kelvins", 42, anchor=((LEFT + RIGHT) / 2, FOOT + 136), align="middle"),
        Setting("brightness, in Suns", 42, path=side, align="middle"),
    ]
    for v in HEATS:
        plain.append(Setting(f"{v:,}", 38, anchor=(float(_along(v)), FOOT + 72), align="middle"))
    for power, text in POWERS.items():
        plain.append(Setting(text, 38, anchor=(LEFT - 42, float(_up(power)) + 13), align="end"))
    large = [
        Setting("Giants", 66, anchor=(1580, 1080), tracking=0.22, align="end"),
        Setting("Dwarfs", 66, anchor=(1650, 2260), tracking=0.22, align="end"),
    ]
    page, names = _named(page, stars)
    sizes = []
    for size, text in SIZES.items():
        line = _one_size(size) - np.array([0, 9])
        sizes.append(Setting(text, 36, path=line, align="end" if size in COOL else "start"))
    page = page.letter(title, "engraved", seed=11).letter([*plain, *names], "italic", seed=12)
    return page.letter(large, "italic", ink="#6a4a33", seed=13).letter(sizes, "pencil", seed=14)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the stars into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `planet-hosts.png`.
    """
    stars = _stars()
    page = Folio.blank(SIZE, TALL, scale=size / SIZE, seed=SEED, tint="#dfcba3")
    page = _words(_trial(_dabs(_ground(page), stars)), stars)
    return page.aged(seed=SEED, wet=((0.97, 1.0, 360.0),)).write(out_dir / "planet-hosts.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
