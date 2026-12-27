"""A breaking wave drawn in line alone: the lines down its back and its hollow, and its claws.

A `Wave` is a tip and a size. Its lines are darkest at the crest behind the tip and go pale to
nothing away from it, and the back's lines begin clear of the face, so the wave's edge is bare silk.
`claws` gives the broken crest and the drops thrown before it.

It is a helper, not a picture: `water_studies.py` is the picture.
"""

import dataclasses
import math
from collections.abc import Iterator, Sequence

import numpy as np
from water_lines_kit import between, evenly, hook

from pyntpot.ink import BrushStroke, Dip, Tuft

_SEED = 26


@dataclasses.dataclass(frozen=True)
class Wave:
    """A breaking wave: where its tip is, how large it is beside the largest, and how it is drawn.

    Attributes:
        tip: The point its crest is thrown to, on its left.
        size: Its size as a share of a wave as high as the leaf.
        width, tone: The brush and the ink of its lines, at the crest.
        count: How many lines run down its back; its hollow has two thirds as many.
    """

    tip: tuple[float, float]
    size: float
    width: float
    tone: float
    count: int

    def placed(self, shape: Sequence[tuple[float, float]]) -> np.ndarray:
        """Places given from the tip, for a wave of size 1, a little out of true for each wave."""
        rng = np.random.default_rng([_SEED, round(self.tip[0])])
        loose = rng.normal(0, 9, (len(shape), 2))
        loose[0] = 0
        return np.array(self.tip) + self.size * (np.array(shape, float) + loose)

    def lines(self) -> Iterator[tuple[np.ndarray, float]]:
        """The lines down its back to the right, and down its hollow to the left."""
        back = self.placed(
            [
                (0, 0),
                (60, -52),
                (170, -84),
                (330, -50),
                (520, 40),
                (740, 150),
                (1000, 250),
                (1200, 290),
            ]
        )
        lee = self.placed(
            [
                (130, 330),
                (230, 372),
                (360, 410),
                (510, 440),
                (680, 490),
                (840, 540),
                (1020, 600),
                (1200, 640),
            ]
        )
        hollow = self.placed(
            [
                (0, 0),
                (40, 44),
                (86, 120),
                (84, 220),
                (10, 310),
                (-140, 372),
                (-350, 396),
                (-620, 380),
            ]
        )
        trough = self.placed(
            [
                (150, 400),
                (120, 470),
                (40, 535),
                (-90, 580),
                (-240, 604),
                (-400, 612),
                (-540, 604),
                (-700, 580),
            ]
        )
        rng = np.random.default_rng([_SEED, round(self.tip[0]), 1])
        face = evenly(hollow, 6.0)
        face = face[: int(np.argmax(face[:, 1] > self.tip[1] + 300 * self.size))]
        for line, across in between(back, lee, self.count, seed=_SEED, power=1.35):
            # A line down the back begins clear of the face, so bare silk shows the wave's edge.
            way = evenly(line, 6.0)
            edge = np.interp(way[:, 1], face[:, 1], face[:, 0])
            clear = self.size * (4 + 70 * across * rng.uniform(0.4, 1.3))
            begins = int(np.argmax(way[:, 0] > edge + clear))
            yield way[begins:], across
        yield from between(hollow, trough, 2 * self.count // 3, seed=_SEED, power=0.8)

    def shade(self, x: float, y: float) -> float:
        """How dark a line is: darkest at the crest behind the tip, and pale to nothing away from it."""
        off = (np.array([x, y]) - self.tip) / self.size - (150, -40)
        return self.tone * (0.16 + 1.15 * math.exp(-((off[0] / 330) ** 2) - (off[1] / 170) ** 2))

    def skyline(self, wide: int) -> np.ndarray:
        """How high it stands at each column, from 100 pixels left of the leaf: what it hides."""
        top = np.full(wide, np.inf)
        for line, _ in self.lines():
            x = np.linspace(0, len(line) - 1, 4 * wide)
            at = [np.interp(x, range(len(line)), axis) for axis in line.T]
            column = np.clip(at[0] + 100, 0, wide - 1).astype(int)
            np.minimum.at(top, column, at[1])
        return top


def claws(wave: Wave, rng: np.random.Generator) -> list[BrushStroke]:
    """The broken edge of a wave: claws thrown forward from its crest, and spray before them."""
    edge = wave.placed([(0, 0), (60, -52), (170, -84), (330, -50)])
    strokes: list[BrushStroke] = []
    for share in np.sort(rng.beta(0.8, 1.9, round(3 + 5 * wave.size))):
        x, y = (
            float(np.interp(share * (len(edge) - 1), range(len(edge)), axis)) for axis in edge.T
        )
        reach = wave.size * rng.uniform(34, 118) * (1.2 - 0.7 * share)
        way = math.pi * (1.03 + 0.10 * share) + rng.normal(0, 0.07)
        to = x + reach * math.cos(way), y + reach * math.sin(way)
        width = wave.width * rng.uniform(0.8, 1.5)
        strokes.append(hook((x, y + 5), to, width_px=width, tone=0.95 * wave.tone, seed=_SEED))
    for _ in range(round(14 * wave.size)):
        # A drop is the tip of the brush, set down.
        x = wave.tip[0] - wave.size * rng.gamma(2.0, 45)
        y = wave.tip[1] + wave.size * rng.normal(10, 55)
        strokes.append(
            BrushStroke(
                points=np.array([(x, y), (x - rng.uniform(1, 5), y + rng.uniform(0, 3))]),
                tuft=Tuft(width_px=rng.uniform(3, 8) * wave.size**0.5, split=0.3),
                dip=Dip(ink=wave.tone * rng.uniform(0.5, 1.0), wet=0.8, carry=8),
                press=(0.7, 0.9),
                hidden=(True, False),
                seed=int(rng.integers(1 << 30)),
            )
        )
    return strokes
