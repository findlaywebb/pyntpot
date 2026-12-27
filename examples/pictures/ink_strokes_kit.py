"""The strokes an ink painter gives rock, earth, moss and water, each made of soft brush strokes.

Every function says where a thing goes, how big it is and in what tone, and returns the list of
`BrushStroke` that draws it, first to last. Places and lengths are both full-size pixels. Nothing
is laid: change a stroke if a picture needs it, then `to_scale` and `lay_strokes`:

    strokes = [*axe_cut((40, 60), (130, 150), width_px=52, tone=INK_TONES["thick"]), *more]
    dens = lay_strokes(dens, to_scale(strokes, sheet), sheet)

What varies from one to the next is drawn from the seed, the function's name and where the thing
begins. So no two are twins, and moving one leaves the others as they were.

`ink_plants_kit.py` holds the plants and `ink_plum_kit.py` the flowers of the plum, drawn the same
way, and both use the last five functions here: the generator for one thing, and a frame to place
its strokes in. All three are helpers, not pictures.
"""

import itertools
import math
import zlib
from collections.abc import Sequence

import numpy as np

from pyntpot.ink import BrushStroke, Dip, Sheet, Tuft

type Place = tuple[float, float]
type Places = Sequence[Place] | np.ndarray

#: How often a line of water, when the brush leaves it, goes on behind where it left.
_DOUBLED = 0.35
#: With less than this share of a ripple left to go, a line of water ends.
_SHORTEST = 0.4


def to_scale(strokes: Sequence[BrushStroke], sheet: Sheet) -> list[BrushStroke]:
    """The strokes with their points in the sheet's own pixels, ready to lay."""
    return [stroke.scaled(sheet.scale) for stroke in strokes]


def axe_cut(
    start: Place, end: Place, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A face of rock struck with the side of the brush: broad and square, then dragged thin.

    Its firm edge is on the left of the way it goes, and it breaks up towards the right.
    """
    rng = hand_for("axe_cut", seed, [start])
    along, across, length = frame(np.asarray(start, float), np.asarray(end, float))
    hollow = -rng.uniform(0.05, 0.16) * length
    middle = np.asarray(start, float) + 0.5 * length * along + hollow * across
    return [
        BrushStroke(
            points=np.array([start, middle, end]),
            tuft=Tuft(width_px=width_px, length=1.1, split=0.8, grain=0.2),
            dip=Dip(
                ink=density(tone), belly=density(tone * rng.uniform(0.75, 1)), wet=0.55, carry=6
            ),
            press=((0, 0.9), (0.35, rng.uniform(0.75, 0.95)), (1, 0.12)),
            lean=-rng.uniform(0.7, 0.9),
            speed=0.9,
            seed=seed_from(rng),
        )
    ]


def hemp_fibre(points: Places, *, width_px: float, tone: float, seed: int = 0) -> list[BrushStroke]:
    """One slack line down an earthen slope, half dry, as loose hemp hangs."""
    rng = hand_for("hemp_fibre", seed, points)
    heavy = rng.uniform(0.15, 0.4)
    return [
        BrushStroke(
            points=np.asarray(points, float),
            tuft=Tuft(width_px=width_px, length=1.2, split=0.5),
            dip=Dip(
                ink=density(tone), belly=density(0.8 * tone), wet=0.45, carry=rng.uniform(14, 30)
            ),
            press=((0, 0.4), (heavy, rng.uniform(0.7, 1)), (0.7, rng.uniform(0.45, 0.7)), (1, 0.1)),
            speed=((0, 0.3), (1, 0.7)),
            seed=seed_from(rng),
        )
    ]


def raindrops(
    places: Places, way: Place, *, size_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """Short stabs that roughen a cliff, one at each place, all falling the same `way`.

    `way` is a direction, as `(x, y)`, and `size_px` is a stab's length. It is lightest where it
    lands and pressed at its foot.
    """
    along, across, _ = frame(np.zeros(2), np.asarray(way, float))
    strokes = []
    for place in np.asarray(places, float):
        rng = hand_for("raindrops", seed, [place])
        size = size_px * rng.uniform(0.7, 1.25)
        turned = along + rng.normal(0.0, 0.14) * across
        strokes.append(
            BrushStroke(
                points=np.array([place, place + 0.72 * size * turned]),
                tuft=Tuft(width_px=0.55 * size, length=0.9, split=0.4),
                dip=Dip(
                    ink=density(tone * rng.uniform(0.75, 1.1)), wet=rng.uniform(0.5, 0.9), carry=8
                ),
                press=((0, 0.2), (0.6, 0.8), (1, rng.uniform(0.85, 1.05))),
                hidden=(False, True),
                seed=seed_from(rng),
            )
        )
    return strokes


def moss_dots(places: Places, *, size_px: float, tone: float, seed: int = 0) -> list[BrushStroke]:
    """A dot at each place, no two of a size: most of them wet, and some nearly dry."""
    strokes = []
    for place in np.asarray(places, float):
        rng = hand_for("moss_dots", seed, [place])
        size = size_px * rng.uniform(0.6, 1.3)
        angle = rng.uniform(0.0, 0.9)
        across = rng.uniform(0.15, 0.55) * size * np.array([math.cos(angle), math.sin(angle)])
        strokes.append(
            BrushStroke(
                points=np.array([place - across / 2, place + across / 2]),
                tuft=Tuft(width_px=0.9 * size, split=0.4),
                dip=Dip(
                    ink=density(tone * rng.uniform(0.8, 1.05)), wet=rng.uniform(0.35, 1), carry=5
                ),
                press=((0, 0.6), (0.5, 1), (1, 0.7)),
                hidden=(True, True),
                seed=seed_from(rng),
            )
        )
    return strokes


def water_line(
    points: Places, *, rise_px: float, length_px: float, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """One line of ripples along the points, rising and falling, pressed at each crest.

    A ripple is about `length_px` long, some half that and some twice it, and `rise_px` from
    trough to crest. In some troughs the brush leaves the paper; it lands again further on, or
    behind where it left and a little lower, so that one ripple lies over the next. Crests are to
    the left of the way the points go: draw from left to right for crests at the top.
    """
    rng = hand_for("water_line", seed, points)
    way = np.asarray(points, float)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))])
    weight = rng.uniform(0.7, 1.2)
    strokes: list[BrushStroke] = []
    start, low = 0.0, 0.0
    while start < run[-1] - _SHORTEST * length_px or not strokes:
        turns, lift, press = _ripples(rng, length_px, run[-1] - start)
        press[1::2] = np.minimum(weight * press[1::2], 1.0)
        strokes.append(
            BrushStroke(
                points=_beside(way, run, start + turns, rise_px * (lift - low)),
                tuft=Tuft(width_px=width_px, length=1.0, split=0.25),
                dip=Dip(
                    ink=density(tone * rng.uniform(0.82, 1.05)),
                    wet=0.8,
                    carry=max(26.0, 4 * turns[-1] / width_px),
                ),
                press=np.stack([turns / turns[-1], press], axis=1),
                seed=seed_from(rng),
            )
        )
        start += turns[-1]
        doubled = rng.random() < _DOUBLED and start < run[-1] - 1.5 * length_px
        low = rng.uniform(0.25, 0.5) if doubled else 0.0
        step = -rng.uniform(0.25, 0.6) if doubled else rng.uniform(0.1, 0.7)
        start += step * length_px
    return strokes


def water_lines(
    box: tuple[float, float, float, float],
    *,
    rise_px: float,
    width_px: float,
    tone: float,
    gap_px: float,
    seed: int = 0,
) -> list[BrushStroke]:
    """Water over a box `(left, top, right, bottom)`, its lines gathered into swells.

    Two to five lines lie close and move together, about `gap_px` apart, and then the paper is
    left bare for two or three times that. In each swell the first line is the longest and the
    heaviest; those under it start later, leave sooner and are slighter. Ripples are about seven
    times as long as `rise_px`.
    """
    left, top, right, bottom = box
    rng = hand_for("water_lines", seed, [(left, top)])
    strokes: list[BrushStroke] = []
    down = top
    while down < bottom:
        lines = int(rng.integers(2, 6))
        long = rng.uniform(0.5, 0.95) * (right - left)
        first = left + rng.uniform(0.0, 1.0) * (right - left - long)
        swell = rng.normal(0.0, 0.5, 5) * gap_px
        for sunk in np.arange(lines) / lines:
            starts, stops = rng.uniform(0.0, 0.45, 2) * sunk * long
            across = np.linspace(first + starts, first + long - stops, 5)
            drop = down + swell * (1 - 0.5 * sunk) + rng.normal(0.0, 0.08, 5) * gap_px
            strokes += water_line(
                np.stack([across, drop], axis=1),
                rise_px=rise_px * (1 - 0.45 * sunk),
                length_px=rise_px * rng.uniform(5.5, 8.5),
                width_px=width_px * (1 - 0.45 * sunk),
                tone=tone * (1 - 0.2 * sunk),
                seed=seed_from(rng),
            )
            down += gap_px * rng.uniform(0.7, 1.2)
        down += gap_px * rng.uniform(1.0, 2.0)
    return strokes


def _ripples(
    rng: np.random.Generator, length_px: float, room_px: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One to four ripples, no more than there is room for, as a trough, a crest and so on.

    They come as how far along each turn is, how high it is as a share of the rise, and how hard
    the brush is pressed there.
    """
    long = length_px * np.exp(rng.normal(0.0, 0.35, int(rng.integers(1, 5))))
    fit = max(1, int((np.cumsum(long) <= room_px).sum()))
    long = long[:fit] * min(1.0, room_px / long[0])
    lead = rng.uniform(0.4, 0.62, fit)
    turns = np.cumsum(np.stack([long * lead, long * (1 - lead)], axis=1).ravel())
    lift = np.zeros(2 * fit + 1)
    lift[1::2] = np.clip(long / length_px, 0.4, 1.3) * rng.uniform(0.7, 1.1, fit)
    press = rng.uniform(0.12, 0.34, 2 * fit + 1)
    press[1::2] = rng.uniform(0.6, 0.95, fit)
    press[[0, -1]] = 0.1, 0.03
    return np.concatenate([[0.0], turns]), lift, press


def _beside(way: np.ndarray, run: np.ndarray, places: np.ndarray, lift: np.ndarray) -> np.ndarray:
    """The places so far along a way, each lifted to the left of it."""
    spots, before, after = (
        np.stack([np.interp(np.clip(at, 0, run[-1]), run, axis) for axis in way.T], axis=1)
        for at in (places, places - 0.01 * run[-1], places + 0.01 * run[-1])
    )
    ahead = after - before
    left = np.stack([ahead[:, 1], -ahead[:, 0]], axis=1) / np.hypot(*ahead.T)[:, None]
    return spots + lift[:, None] * left


def hand_for(name: str, seed: int, places: Places) -> np.random.Generator:
    """The generator for one thing: from the seed, what it is and where it begins."""
    x, y = np.asarray(places, float)[0]
    word = f"{name} {x:.1f} {y:.1f}".encode()
    return np.random.default_rng([seed, zlib.crc32(word)])


def seed_from(rng: np.random.Generator) -> int:
    """A seed for one stroke."""
    return int(rng.integers(2**31))


def density(tone: float) -> float:
    """The density of a tone, no darker than ink can be."""
    return float(min(tone, 1.0))


def pairs(points: Places) -> list[tuple[np.ndarray, np.ndarray]]:
    """Each point with the one after it."""
    way = np.asarray(points, float)
    return list(itertools.pairwise(way))


def frame(start: np.ndarray, end: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """The way from one place to another, the way across it to the right, and how far it is."""
    step = end - start
    length = float(np.hypot(*step))
    along = step / length
    return along, np.array([-along[1], along[0]]), length
