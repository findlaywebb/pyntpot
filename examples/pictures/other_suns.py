"""The families of other suns: a round scheme of the heavens, engraved and tinted, with fifteen families of planets.

Printed schemes of the solar system were sold in the eighteenth century: the planets' orbits as rings, a scale of
distance, and a title on a scroll. This is a new sheet in that manner. Each sector is a star and its planets, all on one
scale of distance, and they run clockwise from the closest family to our own.

The scale goes by equal ratios, because the nearest planet here is 800 times nearer its star than Saturn is to the Sun:
each ring is ten times as far out as the last. The strong red ring is Mercury's distance. A shaded globe is a planet
that has been seen to cross its star, which is how its width is known. A broken ring is one found by its pull.

The planets are the NASA Exoplanet Archive's, as it stood on 27 December 2026; `astronomy.toml` says where they are. It takes `size=`, the picture's
width in pixels. Run it with `uv run python examples/pictures/other_suns.py out/`; it writes `out/other-suns.png`.
"""

import dataclasses
import functools
import math
from pathlib import Path

import numpy as np
from families_of_suns import MERCURY, RING, Family, Planet, Scheme, families
from painting_kit import paint_from_command
from scheme_ornament import cartouche, cross, globe, open_ring, rays, ringed
from star_colours import star_paint

from pyntpot.charts import (
    COPPER_ENGRAVING,
    Chart,
    Coloured,
    Drawn,
    Inked,
    Log,
    Striped,
    paint_chart,
)
from pyntpot.ink import save_image
from pyntpot.letters import Setting

#: The picture's width and height in pixels.
SIZE, TALL = 3600, 2700
SEED = 1766
#: A million kilometres in the Earth's distances, which is where the scale begins.
MILLION_KM = 1 / 149.598
#: The middle, where the scale begins and ends, and where the band of names does.
CENTRE, INNER, OUTER, BAND = (1800.0, 1356.0), 205.0, 1100.0, (1112.0, 1216.0)
SCHEME = Scheme(CENTRE, INNER, OUTER, Log(MILLION_KM, 16.0), gap=14.0, sectors=15, earth_px=5.5)
#: The middle disc, which is cut into a slice for each star, and the ends of its rays.
DISC, RAYS = 150.0, (156.0, 196.0)
#: The tints of the families, by turns, and our own.
TINTS, OURS = ("#d9a93c", "#7fa07c", "#7d9fb4"), "#c2596a"
RED = "#a3292c"
#: The fewest points of an arc, four pixels apart, that the stronger edge of a tint is laid along.
SHORTEST = 16
#: Half the width of the smallest planet the colourist left bare.
SMALLEST_BARE = 9.0
#: A quarter of a turn; the most millions of kilometres at which the gap is narrow; how far out it takes large figures.
QUARTER, NARROW, FIGURES = 90.0, 2, 600.0
#: The rings of tens, in millions of kilometres, what is lettered along each, and in which sectors: two are for the
#: line between them.
TENS = (
    (1, "One Million", ((13, 14),)),
    (10, "Ten Million", ((0, 0),)),
    (100, "A Hundred Million", ((1, 1), (3, 3), (5, 5))),
    (1000, "A Thousand Million Kilometres", ((2, 2), (4, 4), (6, 6))),
)
ITALIC, ROMAN = "engraver-italic", "engraver-roman"


def _sector(nth: int, out: float) -> np.ndarray:
    """A sector's outline, from where the scale begins to so far out."""
    first, last = SCHEME.ends(nth)
    return np.concatenate([SCHEME.arc(INNER, first, last), SCHEME.arc(out, last, first)])


type Discs = tuple[tuple[Planet, np.ndarray, float], ...]


@functools.cache
def _discs(family: Family, nth: int) -> Discs:
    """A family's planets, with where each is on the sheet and half its width there."""
    ways = SCHEME.stand(family, nth, seed=SEED)
    return tuple(
        (p, SCHEME.at(SCHEME.out(p.away), way)[0], SCHEME.half_width(p))
        for p, way in zip(family.planets, ways, strict=True)
    )


def _orbits(family: Family, nth: int) -> list[np.ndarray]:
    """The arcs of a family's orbits, broken where a planet stands on them."""
    first, last = SCHEME.ends(nth)
    discs = _discs(family, nth)
    arcs = [SCHEME.arc(SCHEME.out(p.away), first, last) for p in family.planets]
    # Mercury's own orbit is the strong ring.
    kept = [arc for arc, p in zip(arcs, family.planets, strict=True) if p.name != "Mercury"]
    return [piece for arc in kept for piece in _clear(arc, discs, 1.5)]


def _clear(arc: np.ndarray, discs: Discs, by: float) -> list[np.ndarray]:
    """The pieces of an arc that lie at least so many pixels clear of every planet."""
    clear = np.ones(len(arc), bool)
    for _, at, half in discs:
        clear &= np.hypot(*(arc - at).T) > half + by
    cuts = np.flatnonzero(np.diff(clear.astype(int))) + 1
    pieces = zip(np.split(arc, cuts), np.split(clear, cuts), strict=True)
    return [piece for piece, seen in pieces if seen[0] and len(piece) > 1]


def _planets(shown: tuple[Family, ...]) -> Drawn:
    """Every planet: a shaded globe, a broken ring, or a cross where no width is given. Each is lit by its star."""
    whole, broken = [], []
    for nth, family in enumerate(shown):
        for planet, at, half in _discs(family, nth):
            light = math.degrees(math.atan2(CENTRE[1] - at[1], CENTRE[0] - at[0]))
            if math.isnan(planet.wide):
                broken += cross(at, half)
            elif planet.name == "Saturn":
                whole += ringed(at, half, light, lean=-14)
            else:
                whole += globe(at, half, light) if planet.crosses else []
                broken += [] if planet.crosses else open_ring(at, half)
    return Drawn(lines=[Inked(whole, "fine", "exact"), Inked(broken, "outline", "exact")])


def _colours(shown: tuple[Family, ...]) -> Drawn:
    """The tint of each family out to its last planet, with a stronger edge, and the slices of the stars."""
    tints: dict[str, list[int]] = {}
    for nth in range(len(shown)):
        tints.setdefault(OURS if nth == len(shown) - 1 else TINTS[nth % 3], []).append(nth)
    bare = [
        _circle(at, half)
        for nth, family in enumerate(shown)
        for _, at, half in _discs(family, nth)
        if half > SMALLEST_BARE
    ]
    fills, edges = [], []
    for tint, those in tints.items():
        outs = [SCHEME.out(shown[n].reach) for n in those]
        shapes = [_sector(n, o) for n, o in zip(those, outs, strict=True)]
        # Our own sector is the largest, and would shout.
        strength = 0.66 if tint == OURS else 1.0
        fills.append(Coloured(shapes, tint, holes=bare, strength=strength))
        arcs = [
            piece
            for n, o in zip(those, outs, strict=True)
            for piece in _clear(SCHEME.arc(o - 8, *SCHEME.ends(n)), _discs(shown[n], n), 8)
            if len(piece) > SHORTEST
        ]
        edges.append(Striped(arcs, tint, 13))
    slices: dict[str, list[np.ndarray]] = {}
    for nth, family in enumerate(shown):
        colour = star_paint(500 * round(family.heat / 500))[0]
        rim = SCHEME.arc(DISC, *_slice(nth))
        slices.setdefault(colour, []).append(np.concatenate([[CENTRE], rim]))
    stars = [Coloured(parts, colour, strength=2.6) for colour, parts in slices.items()]
    return Drawn(colours=fills + stars, stripes=edges)


def _circle(at: np.ndarray, half: float) -> np.ndarray:
    """A circle."""
    turn = np.linspace(0, 2 * math.pi, 40)
    return np.stack([np.cos(turn), np.sin(turn)], 1) * half + at


def _slice(nth: int) -> tuple[float, float]:
    """Where a star's slice of the middle disc begins and ends: the first and last take up the gap at the head."""
    first, last = SCHEME.ends(nth)
    return (0.0 if nth == 0 else first), (360.0 if nth == SCHEME.sectors - 1 else last)


def _rings(shown: tuple[Family, ...]) -> Drawn:
    """The orbits, the sides of the sectors, the band of names, and the strong ring at Mercury's distance."""
    sides = [SCHEME.gap / 2 + n * SCHEME.each for n in range(SCHEME.sectors + 1)]
    walls = [SCHEME.at(np.array([INNER, BAND[1]]), np.array([w, w])) for w in sides]
    orbits = [arc for nth, family in enumerate(shown) for arc in _orbits(family, nth)]
    first, last = sides[0], sides[-1]
    band = [SCHEME.arc(out, first, last) for out in (*BAND, BAND[1] + 9)]
    cuts = [np.array([CENTRE, SCHEME.at(DISC, _slice(n)[0])[0]]) for n in range(SCHEME.sectors)]
    pens = COPPER_ENGRAVING.pens
    strong = dataclasses.replace(pens.heavy, width_px=4.6)
    every = tuple(disc for nth, family in enumerate(shown) for disc in _discs(family, nth))
    ring, ours = SCHEME.arc(SCHEME.out(MERCURY), first, last), _discs(shown[-1], len(shown) - 1)
    mercury = [piece for arc in _clear(ring, every, 6) for piece in _clear(arc, ours, 14)]
    # The tens stop at our own sector, which has the scale beside it.
    tens = [
        piece
        for millions, _, _ in TENS[1:]
        for piece in _clear(
            SCHEME.arc(SCHEME.out(millions * MILLION_KM), first, sides[-2]), every, 4
        )
    ]
    return Drawn(
        lines=[
            Inked(orbits, "outline", "exact"),
            Inked(tens, "fine", "exact", gives_way=True, dash_px=(3, 9)),
            Inked(mercury, strong, "exact", gives_way=True, colour=RED),
            Inked(walls[1:], "outline", gives_way=True),
            Inked(walls[:1], "outline"),
            Inked([*band[:2], SCHEME.arc(INNER, 0, 360)], "outline", "exact"),
            Inked([band[2], SCHEME.arc(DISC, 0, 360)], "heavy", "exact"),
            Inked(cuts, "fine"),
            Inked(rays(np.array(CENTRE), *RAYS, 90), "fine"),
        ]
    )


def _along(text: str, size: float, out: tuple[float, float], ways: tuple[float, float]) -> Setting:
    """Words set round the scheme, in the middle of two ways, and the right way up over the foot of it.

    `out` is how far out their feet are at the head of the scheme, and at its foot, where they are read from outside.
    """
    first, last = ways
    under = abs((first + last) / 2 - 180) < QUARTER
    path = SCHEME.arc(out[1], last, first) if under else SCHEME.arc(out[0], first, last)
    return Setting(text, size, path=path, align="middle", face=ITALIC)


def _names(shown: tuple[Family, ...]) -> Drawn:
    """The stars in the band, and what each ring is, along it."""
    words = []
    for nth, family in enumerate(shown):
        ways = SCHEME.ends(nth)
        far = f"{len(family.planets)} planets, {family.light_years:,.0f} light years off"
        if not family.light_years:
            far = "Uranus and Neptune are off the plate"
        name = _along(family.name, 43, (1166, 1152), ways)
        words.append(dataclasses.replace(name, face=ROMAN, tracking=0.05))
        words.append(_along(far, 27, (1127, 1197), ways))
    at = SCHEME.out(MERCURY)
    for nth in (1, 3, 5):
        red = _along("Mercury's Distance", 33, (at + 13, at + 33), SCHEME.ends(nth))
        words.append(dataclasses.replace(red, ink=RED))
    for millions, text, places in TENS:
        at = SCHEME.out(millions * MILLION_KM)
        for one, other in places:
            ways = (SCHEME.ends(one)[0], SCHEME.ends(other)[1])
            words.append(_along(text, 26, (at + 9, at + 26), ways))
    return Drawn(words=words + _our_names(shown[-1]))


def _our_names(ours: Family) -> list[Setting]:
    """The names of our own planets, each on its orbit at the side the planet leaves free."""
    nth = SCHEME.sectors - 1
    first, last = SCHEME.ends(nth)
    words = []
    for planet, at, half in _discs(ours, nth):
        way = math.degrees(math.atan2(at[0] - CENTRE[0], CENTRE[1] - at[1])) % 360
        out = SCHEME.out(planet.away)
        wide = math.degrees((half * (RING if planet.name == "Saturn" else 1) + 14) / out)
        side = (way + wide, last - 0.8) if way < (first + last) / 2 else (first + 0.8, way - wide)
        align = "start" if way < (first + last) / 2 else "end"
        path = SCHEME.arc(out + 6, *side)
        words.append(Setting(planet.name, 27, path=path, align=align, face=ITALIC))
    return words


def _kilometres() -> Drawn:
    """The scale up the gap at the head: a tick at every figure, and 1, 2 and 5 of each ten lettered."""
    x = CENTRE[0]
    ticks, words = [np.array([[x, CENTRE[1] - INNER], [x, CENTRE[1] - BAND[1]]])], []
    for millions in (times * 10**power for power in range(4) for times in range(1, 10)):
        out = SCHEME.out(millions * MILLION_KM)
        if out > OUTER:
            break
        y, first = CENTRE[1] - out, int(str(millions)[0])
        lettered = first in {1, 2, 5}
        # At its foot the gap is narrow, and the ticks are short.
        long = 18 if millions > NARROW else 9
        ticks.append(np.array([[x, y], [x + (long if lettered else 9), y]]))
        if lettered:
            size, foot = (31 if out > FIGURES else 26), (y + 9 if millions > 1 else y - 6)
            words.append(Setting(f"{millions:,}", size, anchor=(x + long + 4, foot), face=ROMAN))
    up = [(x - 16, CENTRE[1] - 470), (x - 16, CENTRE[1] - BAND[1])]
    text = "Scale of Millions of Kilometres"
    words.append(Setting(text, 34, path=up, align="middle", face=ITALIC))
    return Drawn(lines=[Inked(ticks, "fine")], words=words)


def _title() -> Drawn:
    """The title in its cartouche."""
    box = (128.0, 204.0, 800.0, 600.0)
    edges, shade = cartouche(box)
    x = (box[0] + box[2]) / 2
    rows = (
        ("The", 42, ITALIC, 282),
        ("FAMILIES of", 68, ROMAN, 353),
        ("OTHER SUNS", 73, ROMAN, 436),
        ("compared with our own", 41, ITALIC, 496),
        ("upon one Scale", 41, ITALIC, 545),
    )
    words = [
        Setting(text, size, anchor=(x, y), align="middle", face=face, tracking=0.04)
        for text, size, face, y in rows
    ]
    left, top, right, bottom = (
        side + step for side, step in zip(box, (34, 14, -34, -14), strict=True)
    )
    tablet = np.array([[left, top], [right, top], [right, bottom], [left, bottom]])
    shell = _circle(np.array([x, box[1] + 6]), 72)
    shell = shell[shell[:, 1] <= box[1] + 7]
    return Drawn(
        colours=[
            Coloured([tablet], TINTS[0], strength=0.55),
            Coloured([shell], OURS, strength=0.8),
        ],
        lines=[Inked(edges, "outline", "exact"), Inked(shade, "fine", "exact")],
        words=words,
    )


def _key() -> Drawn:
    """What each kind of planet is, at the size it is drawn, in the lower left corner."""
    left, top = 150.0, 2166.0
    near, words = (left + 66, left + 150), []
    rows = (
        (3.88, "globe", "seen to cross its star: its width is measured"),
        (3.88, "ring", "found by its pull: its width is reckoned"),
        (math.nan, "cross", "found by its pull: no width given"),
    )
    whole, broken = [], []
    for n, (wide, kind, text) in enumerate(rows):
        at = np.array([near[0], top + 66 * n])
        half = 8.0 if math.isnan(wide) else SCHEME.earth_px * wide
        whole += globe(at, half, 200) if kind == "globe" else []
        broken += {"ring": open_ring, "cross": cross}.get(kind, lambda *_: [])(at, half)
        words.append(Setting(text, 31, anchor=(near[1] - 40, at[1] + 10), face=ITALIC))
    row = top + 284
    for x, wide, name in (
        (left + 30, 1.0, "Earth"),
        (left + 150, 3.88, "Neptune"),
        (left + 320, 11.21, "Jupiter"),
    ):
        whole += globe(np.array([x, row]), SCHEME.earth_px * wide, 200)
        words.append(Setting(name, 29, anchor=(x, row + 98), align="middle", face=ITALIC))
    words.append(Setting("One scale", 31, anchor=(left + 420, row - 8), face=ITALIC))
    words.append(Setting("for them all", 31, anchor=(left + 420, row + 30), face=ITALIC))
    return Drawn(
        lines=[Inked(whole, "fine", "exact"), Inked(broken, "outline", "exact")], words=words
    )


def _notes() -> Drawn:
    """How to read the scheme, in the upper right corner, and what the search misses, in the lower right."""
    right = 3450.0
    read = (
        "Each Sector is a Star and its Planets: the",
        "fourteen Stars to which the NASA Exoplanet",
        "Archive gave six or more on 27 December 2026,",
        "and the Sun. Each Arc is a Planet's mean",
        "Distance; which way it stands is Chance.",
        "The Scale is not even: every dotted Ring",
        "is ten times as far as the last.",
    )
    missed = (
        "Of the 1,084 Stars",
        "with two Planets or more,",
        "738 have them all within Mercury's",
        "Distance, 58 million Kilometres. But the way",
        "of looking shapes the finding. Of Families",
        "found as they crossed their Stars, 89 in 100",
        "are so close; of the rest, 30 in 100. What",
        "is large or close is the soonest found.",
    )
    words = []
    for rows, top in ((read, 226.0), (missed, 2212.0)):
        for n, text in enumerate(rows):
            words.append(Setting(text, 34, anchor=(right, top + 47 * n), align="end", face=ITALIC))
    return Drawn(words=words)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the scheme and return its path.

    Args:
        out_dir: Where it goes.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `other-suns.png`.
    """
    shown = families()
    parts = [
        _colours(shown),
        _rings(shown),
        _planets(shown),
        _names(shown),
        _kilometres(),
        _title(),
        _key(),
        _notes(),
        Drawn(borders=[(84.0, 84.0, SIZE - 84.0, TALL - 84.0)]),
    ]
    chart = Chart((SIZE, TALL), parts, manner=COPPER_ENGRAVING)
    path = out_dir / "other-suns.png"
    save_image(paint_chart(chart, scale=size / SIZE, seed=SEED), path, seed=SEED)
    return path


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
