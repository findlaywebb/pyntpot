"""A chrysanthemum in two manners: its petals in outline, its leaves and stem boneless.

`Bloom` is a flower as a set of petals, the front ones first. Each petal is a pull up either side,
heaviest where the two meet at a notched tip, and a line stops where a nearer petal covers it.
`leaf` is a leaf without an outline: a fat wet stroke for each lobe, and the veins in black over it.

It is a helper, not a picture: `flower_album.py` is the picture.
"""

import dataclasses
import math

import numpy as np
from ink_strokes_kit import Place, hand_for, seed_from
from PIL import Image, ImageDraw
from water_lines_kit import evenly

from pyntpot.ink import BrushStroke, Dip, Tuft

#: The rings of petals from the middle outward: where they begin and end as a share of the flower's
#: reach, how many there are, and how broad each is, as a share of its reach.
_RINGS = (
    (0.02, 0.17, 7, 0.040),
    (0.09, 0.32, 10, 0.055),
    (0.19, 0.48, 13, 0.068),
    (0.31, 0.66, 16, 0.076),
    (0.44, 0.84, 19, 0.082),
    (0.58, 1.02, 21, 0.084),
)
#: Places along each side of a petal, and the fewest of them that make a line.
_PLACES, _FEWEST = 26, 5
#: How often a leaf has lost a lobe.
_TORN = 0.09


@dataclasses.dataclass(frozen=True)
class Petal:
    """One petal: a spine from its base to its tip, how far that bows, and half its breadth."""

    base: np.ndarray
    tip: np.ndarray
    bow: float
    half: float

    def side(self, which: float) -> np.ndarray:
        """The outline up one side, from the base to the notch at the tip."""
        t = np.linspace(0, 1, _PLACES)
        along = self.tip - self.base
        across = np.array([-along[1], along[0]]) / max(float(np.hypot(*along)), 1e-6)
        spine = self.base + t[:, None] * along + (self.bow * np.sin(math.pi * t))[:, None] * across
        # Broadest two thirds of the way up, then round to a small notch.
        broad = self.half * np.sin(math.pi * np.clip(0.06 + 0.86 * t**1.25, 0, 1)) ** 0.8
        return spine + which * broad[:, None] * across

    def outline(self) -> np.ndarray:
        """All round it."""
        return np.concatenate([self.side(1.0), self.side(-1.0)[::-1]])


@dataclasses.dataclass(frozen=True)
class Bloom:
    """A flower.

    Attributes:
        at: Its middle.
        reach: How far its longest petals go, in pixels.
        flat: How much of its height is seen: 1 full face, less when it is turned away.
        turn: Which way it is tipped, in radians.
        tone: The ink of its lines.
    """

    at: tuple[float, float]
    reach: float
    flat: float
    turn: float
    tone: float

    def petals(self) -> list[Petal]:
        """Its petals, the nearest first."""
        rng = hand_for("bloom", 1, [self.at])
        c, s = math.cos(self.turn), math.sin(self.turn)
        lean = np.array([[c, -s], [s, c]])
        petals: list[Petal] = []
        for number, (begins, ends, count, half) in enumerate(_RINGS):
            swirl = 0.62 - 0.11 * number
            ring = []
            for one in range(count):
                around = math.tau * (one + rng.uniform(-0.28, 0.28)) / count + 0.7 * number
                far = ends * rng.uniform(0.86, 1.1)
                base = begins * np.array([math.cos(around - swirl), math.sin(around - swirl)])
                tip = far * np.array([math.cos(around), math.sin(around)])
                # A flower turned away shows its near petals long and its far ones short.
                tip[1] *= 1 + 0.35 * (1 - self.flat) * math.copysign(1.0, tip[1])
                low, high = (
                    np.array(self.at) + self.reach * lean @ (place * (1.0, self.flat))
                    for place in (base, tip)
                )
                bow = self.reach * rng.normal(0.035, 0.022)
                ring.append(Petal(low, high, bow, self.reach * half * rng.uniform(0.8, 1.2)))
            petals += [ring[one] for one in rng.permutation(count)]
        return petals

    def shadow(self, shape: tuple[int, int], scale: float) -> np.ndarray:
        """1 where the flower is and 0 elsewhere, at the page's own size: what it hides."""
        drawn = Image.new("L", (shape[1], shape[0]))
        pen = ImageDraw.Draw(drawn)
        for petal in self.petals():
            pen.polygon([tuple(place) for place in petal.outline() * scale], fill=255)
        return np.asarray(drawn, np.float32) / 255

    def strokes(self) -> list[BrushStroke]:
        """Its petals in line."""
        rng = hand_for("petals", 1, [self.at])
        w, h = (int(v) for v in np.ceil(np.array(self.at) + 1.6 * self.reach))
        hidden = Image.new("L", (w, h))
        pen = ImageDraw.Draw(hidden)
        strokes: list[BrushStroke] = []
        for petal in self.petals():
            taken = np.asarray(hidden)
            for which in rng.permutation((-1.0, 1.0)):
                line = petal.side(float(which))
                rows = np.clip(line[:, 1].astype(int), 0, h - 1)
                columns = np.clip(line[:, 0].astype(int), 0, w - 1)
                strokes += self._seen(line, taken[rows, columns] == 0, rng)
            pen.polygon([tuple(place) for place in petal.outline()], fill=255)
        return strokes

    def _seen(
        self, line: np.ndarray, seen: np.ndarray, rng: np.random.Generator
    ) -> list[BrushStroke]:
        """The parts of a side that no nearer petal covers: thin at the base, heavy at the tip."""
        strokes = []
        cuts = np.flatnonzero(np.diff(seen.astype(int))) + 1
        for part in np.split(np.arange(len(line)), cuts):
            if not seen[part[0]] or len(part) < _FEWEST:
                continue
            t = part / (len(line) - 1)
            heavy = rng.uniform(0.74, 0.9)
            press = 0.24 + 0.86 * np.exp(-(((t - heavy) / rng.uniform(0.12, 0.24)) ** 2))
            strokes.append(
                BrushStroke(
                    points=line[part] + rng.normal(0, 0.5, (len(part), 2)),
                    tuft=Tuft(width_px=0.032 * self.reach * rng.uniform(0.75, 1.25), split=0.2),
                    dip=Dip(ink=min(self.tone * rng.uniform(0.6, 1.25), 0.95), wet=0.85, carry=45),
                    press=np.stack([np.linspace(0, 1, len(part)), press], axis=1),
                    seed=seed_from(rng),
                )
            )
        return strokes


def leaf(base: Place, tip: Place, *, tone: float, seed: int = 0) -> list[BrushStroke]:
    """A leaf without an outline: a wet stroke for each of its lobes, and black veins over them.

    The lobes stand a few pixels apart, so that the wet ink leaves a pale line between them.
    """
    rng = hand_for("leaf", seed, [base])
    root = np.asarray(base, float)
    along = np.asarray(tip, float) - root
    long = float(np.hypot(*along))
    along /= long
    across = np.array([-along[1], along[0]])
    bend, whole = rng.normal(0, 0.10), rng.uniform(0.8, 1.15)

    def at(place: Place) -> np.ndarray:
        up, off = np.asarray(place, float)
        return root + long * (up * along + (off + bend * math.sin(math.pi * up)) * across)

    # Each lobe: where it leaves the middle and where it ends, up the leaf and to a side; its breadth.
    lobes = (
        ((0.44, 0.0), (1.0, rng.normal(0, 0.03)), 0.28),
        ((0.34, 0.07), (0.72, 0.40), 0.26),
        ((0.32, -0.07), (0.66, -0.42), 0.26),
        ((0.12, 0.06), (0.30, 0.42), 0.25),
        ((0.12, -0.06), (0.24, -0.40), 0.25),
    )
    strokes: list[BrushStroke] = []
    veins = [evenly(np.array([at((-0.12, 0)), at((0.2, 0)), at((0.55, 0))]), long / 12)]
    for start, end, broad in lobes:
        if strokes and rng.random() < _TORN:
            continue
        ends = np.array(end) * rng.uniform(0.84, 1.12, 2)
        middle = 0.5 * (np.array(start) + ends) + (0.05, 0.12 * ends[1])
        load = tone * whole * rng.uniform(0.6, 1.3)
        strokes.append(
            BrushStroke(
                points=evenly(np.array([at(start), at(middle), at(ends)]), long / 14),
                tuft=Tuft(width_px=long * broad * rng.uniform(0.85, 1.2), length=0.8, split=0.35),
                dip=Dip(ink=min(load * 1.25, 0.95), belly=0.55 * load, wet=0.9, carry=9),
                press=((0, 0.45), (0.45, 1.0), (0.8, rng.uniform(0.6, 0.85)), (1, 0.14)),
                lean=float(rng.uniform(-0.45, 0.45)),
                speed=0.35,
                seed=seed_from(rng),
            )
        )
        veins.append(evenly(np.array([at(start), at(middle), at(0.88 * ends)]), long / 12))
    return strokes + [
        BrushStroke(
            points=way + rng.normal(0, 1.0, way.shape),
            tuft=Tuft(width_px=0.030 * long * rng.uniform(0.7, 1.2), split=0.3),
            dip=Dip(ink=min(1.5 * tone + 0.12, 0.93), wet=0.7, carry=60),
            press=((0, 0.9), (0.5, 0.6), (1, 0.05)),
            seed=seed_from(rng),
        )
        for way in veins
    ]
