"""The iron coat of a cyanotype, brushed on by hand: laps of a broad flat brush, and how each begins and ends.

`coated` gives the coat, 0 where the paper is bare to a little over 1 where one lap lies on another. A lap may stop in a
smooth wet tongue, in a few loose bristles or short of the others, and one from a brush gone dry breaks
up on the tooth of the paper. `streaks` is noise in long marks, as hairs leave it.

It is a helper, not a picture, and exposes nothing to the light.
"""

import dataclasses

import numpy as np
from nature_kit import Plate

from pyntpot.ink import ramp, resized


def streaks(plate: Plate, cell: tuple[float, float], seed: int) -> np.ndarray:
    """Noise from -1 to 1 in long marks: `cell` is how wide and how high each is."""
    h, w, scale = plate.sheet.h, plate.sheet.w, plate.sheet.scale
    wide, high = (max(c * scale, 1.0) for c in cell)
    coarse = np.random.default_rng(seed).normal(size=(int(h / high) + 3, int(w / wide) + 3))
    return np.clip(resized(coarse.astype(np.float32), w=w, h=h) * 0.6, -1.6, 1.6)


@dataclasses.dataclass(frozen=True)
class LapEnd:
    """How a lap of the coat ends.

    `past` is how far it runs beyond the others, `tongue` how far its middle runs on in one smooth piece, `bristles`
    how far a few loose hairs do and `ragged` how its edge strays, in pixels. `dry` is how dry the brush was, 0 to 3.
    """

    past: float
    tongue: float
    bristles: float
    ragged: float
    dry: float


#: The laps' ends at the foot of the sheet, from the left, and at its head, where the brush was full.
FEET = (
    LapEnd(-10, 70, 0, 2.0, 0.6),
    LapEnd(10, 0, 60, 7.0, 3.1),
    LapEnd(-95, 35, 0, 2.5, 0.8),
    LapEnd(5, 0, 105, 5.0, 2.6),
    LapEnd(-20, 95, 0, 1.6, 0.0),
    LapEnd(-118, 25, 40, 5.0, 2.2),
    LapEnd(15, 20, 85, 6.0, 3.3),
    LapEnd(-40, 60, 0, 3.0, 1.0),
    LapEnd(0, 30, 50, 5.0, 2.4),
)
HEADS = (
    LapEnd(0, 20, 0, 1.6, 0.0),
    LapEnd(16, 34, 0, 1.4, 0.0),
    LapEnd(-14, 0, 34, 5.0, 1.4),
    LapEnd(8, 46, 0, 1.6, 0.0),
    LapEnd(20, 12, 0, 2.2, 0.0),
    LapEnd(-46, 26, 18, 2.4, 0.9),
    LapEnd(4, 40, 0, 1.5, 0.0),
    LapEnd(-8, 0, 26, 6.0, 1.6),
    LapEnd(12, 24, 0, 1.8, 0.0),
)


class Bristles:
    """What the hairs of the brush do across the sheet, the same for every lap: each a field in long marks."""

    def __init__(self, plate: Plate) -> None:
        """Draw them."""
        self.x, self.y = plate.whole().grid()
        self.load = 0.6 * streaks(plate, (7, 520), 1) + 0.6 * streaks(plate, (23, 1100), 2)
        self.split = 0.75 * streaks(plate, (4.5, 230), 5) + 0.55 * streaks(plate, (13, 380), 6)
        self.locks = streaks(plate, (10, 2600), 21) + 0.5 * streaks(plate, (41, 2600), 22)
        self.slow = streaks(plate, (110, 2600), 23)
        self.tooth = 2 * plate.sheet.paper - 1 + 0.5 * streaks(plate, (5, 14), 7)

    def reach(self, end: LapEnd, share: np.ndarray) -> np.ndarray:
        """How far past the line a lap runs at each place across it, `share` being 0 at one side and 1 at the other."""
        middle = np.maximum(np.sin(np.pi * np.clip(share, 0, 1)), 0) ** 0.7
        tongue = end.tongue * (middle * (0.75 + 0.5 * self.slow) - 0.35)
        loose = end.bristles * ramp(self.locks, 0.35, 1.15) * (0.7 + 0.5 * self.slow)
        return end.past + tongue + loose + end.ragged * self.split

    def parted(self, end: LapEnd, left: np.ndarray, over: float) -> np.ndarray:
        """Where the drying hairs still touch, `left` being how much of the lap there is to go, in pixels."""
        dry = ramp(-left, -over, 60) * end.dry
        return ramp(self.split - dry * (1 + 0.9 * self.tooth), -2.7, -2.1)


def coated(plate: Plate, seed: int) -> np.ndarray:
    """The iron coat: a broad flat brush drawn down the sheet, lap after lap, and once or twice across it."""
    rng = np.random.default_rng(seed)
    width, high = (n / plate.sheet.scale for n in (plate.sheet.w, plate.sheet.h))
    hairs = Bristles(plate)
    x, y = hairs.x, hairs.y
    coat = np.zeros_like(x)
    at = 88.0
    for head, foot in zip(HEADS, FEET, strict=True):
        wide = min(rng.uniform(270, 325), width - 72 - at)
        lean = rng.normal(0, 0.006) * (y - high / 2) + 7 * np.sin(y / rng.uniform(420, 900))
        across = np.minimum(x - at - lean, at + wide + lean - x) + 5 * hairs.load
        share = (x - at) / wide
        rounds = 26 * np.clip(1 - across / 60, 0, 1) ** 2
        begun = y - 100 + hairs.reach(head, share) - rounds
        left = high - 170 + hairs.reach(foot, share) - rounds - y
        touching = hairs.parted(foot, left, rng.uniform(150, 420)) * hairs.parted(head, begun, 90)
        cover = ramp(across, -2, 7) * ramp(np.minimum(begun, left), -3, 6) * touching
        # A full brush leaves a bead where it stops, and that prints darker.
        bead = 1 + 0.10 * ramp(-np.minimum(begun, left), -20, -6) * (foot.dry < 1)
        load = rng.uniform(0.76, 0.86) * (1 + 0.05 * hairs.load) * bead
        # Where one lap runs over another the coat is a little thicker.
        coat += cover * load * (1 - (1 - rng.uniform(0.04, 0.16)) * np.minimum(coat / 0.8, 1))
        at += wide - rng.uniform(12, 44)
    for level in (0.30, 0.71):
        over = y - high * level - 0.02 * (x - width / 2) + 9 * streaks(plate, (900, 6), 9)
        coat *= 1 + 0.07 * ramp(150 - np.abs(over), 0, 24)
    return np.clip(coat, 0, 1.1).astype(np.float32)
