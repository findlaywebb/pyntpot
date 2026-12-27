"""The strokes an ink painter gives rock, earth, moss and water, each made of soft brush strokes.

Every function says where a thing goes, how big it is and in what tone, and returns the list of
`BrushStroke` that draws it, first to last. Places and lengths are both full-size pixels. Nothing
is laid: change a stroke if a picture needs it, then `to_scale` and `lay_strokes`:

    strokes = [*axe_cut((40, 60), (130, 150), width_px=52, tone=INK_TONES["thick"]), *more]
    dens = lay_strokes(dens, to_scale(strokes, sheet), sheet)

What varies from one to the next is drawn from the seed, the function's name and where the thing
begins. So no two are twins, and moving one leaves the others as they were.

`ink_plants_kit.py` holds the plants, drawn the same way, and uses the last five functions here:
the generator for one thing, and a frame to place its strokes in. Both are helpers, not pictures.
"""

import itertools
import math
import zlib
from collections.abc import Sequence

import numpy as np

from pyntpot.ink import BrushStroke, Dip, Sheet, Tuft

type Place = tuple[float, float]
type Places = Sequence[Place] | np.ndarray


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

    A ripple is about `length_px` long and `rise_px` from trough to crest. Crests are to the left
    of the way the points go: draw from left to right for crests at the top.
    """
    rng = hand_for("water_line", seed, points)
    way = np.asarray(points, float)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(way, axis=0).T))])
    ripples = max(1, round(run[-1] / length_px))
    turns = np.cumsum(np.concatenate([[0.0], rng.uniform(0.7, 1.3, 2 * ripples)]))
    turns /= turns[-1]
    crest = np.arange(len(turns)) % 2 == 1
    lift = np.where(crest, rise_px, 0.0) * rng.uniform(0.7, 1.2, len(turns))
    spots = np.stack([np.interp(turns * run[-1], run, axis) for axis in way.T], axis=1)
    ahead = np.gradient(spots, axis=0)
    left = np.stack([ahead[:, 1], -ahead[:, 0]], axis=1) / np.hypot(*ahead.T)[:, None]
    press = np.where(crest, rng.uniform(0.75, 1.0, len(turns)), rng.uniform(0.2, 0.4, len(turns)))
    press[[0, -1]] = 0.12, 0.04
    return [
        BrushStroke(
            points=spots + lift[:, None] * left,
            tuft=Tuft(width_px=width_px, length=1.0, split=0.25),
            dip=Dip(ink=density(tone), wet=0.75, carry=max(26.0, 4 * run[-1] / width_px)),
            press=np.stack([turns, press], axis=1),
            seed=seed_from(rng),
        )
    ]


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
