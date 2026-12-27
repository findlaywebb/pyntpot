"""Weather: a colour beginning, in the manner of J. M. W. Turner.

Turner (1775 to 1851) kept hundreds of sheets on which he had laid nothing but the colours of a picture, wet into
wet, and some went no further. This one is ours and copies none of his. The whole sheet is wetted, and the
colours of the sky and the storm go on together. The rose, the orange and the heart of the storm are dropped in
before any of it dries. The brush goes round the light, and what runs into it is lifted out with a thirsty one.
The sea is laid over a sky that is dry, which is why its far edge is hard. It was laid thin under the light, and
is lost there.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/colour_beginning.py out/`; it writes `out/colour-beginning.png`.
"""

import dataclasses
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from abstract_kit import sampled
from painting_kit import paint_from_command
from wet_kit import BOARD, Easel, Paper

from pyntpot.ink import ramp

#: The picture's width in pixels, and its paper, which is smooth as Turner's often was.
SIZE = 2400
PAPER = Paper(full=SIZE, tall=0.68, kind="hot", tint="#f3ead8")
SEED = 1819
#: Where the light is, and how far down the horizon.
LIGHT, HORIZON = (0.662, 0.338), 0.452
#: Where each of the eight passes across the sheet ran out of paint, from the top, and how dry the brush was by then.
STOPS = (0.956, 0.966, 0.951, 0.962, 0.938, 0.957, 0.968, 0.953)
DRY = (0.7, 1.0, 0.55, 0.9, 1.0, 0.5, 0.85, 0.65)
#: The touches that lift the light: how bright a place each reaches out to, and how much it takes.
TOUCHES = ((0.35, 0.3), (0.50, 0.5), (0.65, 0.8), (0.80, 0.95))
#: A stroke less broad than this is made with the side of the brush, and is uneven.
THIN = 0.078
#: The pigments, by the letters the strokes are written with.
TUBES = {
    "O": "yellow_ochre",
    "R": "quinacridone_rose",
    "S": "burnt_sienna",
    "G": "paynes_grey",
    "C": "cerulean",
}


@dataclasses.dataclass(frozen=True)
class Stroke:
    """One pass of a big brush: its middle, its angle, its length and breadth, its bow, and what is in it.

    Places and lengths are shares of the picture's width and the angle is in radians, down to the right.
    """

    x: float
    y: float
    angle: float
    long: float
    broad: float
    bow: float
    load: Mapping[str, float]


#: The light and the clear sky.
CLEAR = (
    Stroke(0.600, 0.215, -0.14, 0.46, 0.18, 0.5, {"O": 0.25}),
    Stroke(0.690, 0.140, 0.12, 0.32, 0.11, 0.6, {"O": 0.15}),
    Stroke(0.810, 0.255, 0.24, 0.36, 0.08, -0.3, {"O": 0.14}),
    Stroke(0.500, 0.300, -0.75, 0.26, 0.09, 0.0, {"O": 0.12}),
    Stroke(0.525, 0.405, -0.33, 0.30, 0.050, 0.3, {"R": 0.15, "S": 0.08}),
    Stroke(0.880, 0.335, 0.15, 0.30, 0.056, -0.3, {"R": 0.15, "O": 0.16, "S": 0.08}),
    Stroke(0.920, 0.225, 0.24, 0.24, 0.055, 0.3, {"R": 0.10, "G": 0.05}),
    Stroke(0.655, 0.098, 0.10, 0.30, 0.040, 0.8, {"R": 0.10, "S": 0.05}),
    Stroke(0.860, 0.428, 0.07, 0.30, 0.036, 0.0, {"G": 0.13, "R": 0.04}),
    Stroke(0.850, 0.075, 0.12, 0.42, 0.13, 0.3, {"C": 0.27}),
    Stroke(0.900, 0.115, 0.20, 0.26, 0.05, 0.0, {"C": 0.12}),
    Stroke(0.620, 0.055, 0.00, 0.30, 0.06, 0.2, {"C": 0.09}),
)
#: The storm: two great washes, one over the other, and the rain.
STORM = (
    Stroke(0.160, 0.270, -0.92, 0.62, 0.30, 0.2, {"G": 0.24}),
    Stroke(0.250, 0.115, -0.20, 0.60, 0.15, 0.2, {"G": 0.25, "S": 0.04}),
    Stroke(0.075, 0.310, -0.90, 0.36, 0.075, 0.25, {"G": 0.17, "S": 0.02}),
    Stroke(0.185, 0.300, -1.00, 0.40, 0.100, 0.25, {"G": 0.15, "S": 0.02}),
)
#: What is let into the yellow while it is wet: orange at the right, and rose along its lower side.
WARMED = (
    Stroke(0.800, 0.225, 0.20, 0.26, 0.070, 0.3, {"S": 0.17, "O": 0.10, "R": 0.05}),
    Stroke(0.745, 0.165, 0.30, 0.16, 0.040, 0.3, {"S": 0.10, "R": 0.05}),
    Stroke(0.490, 0.300, -0.62, 0.22, 0.050, 0.3, {"R": 0.09, "S": 0.07}),
    Stroke(0.560, 0.345, -0.30, 0.16, 0.035, 0.3, {"R": 0.07, "S": 0.06}),
)
#: What is dropped into the storm while it is wet: its heart, and the last of the rain.
DROPPED = (
    Stroke(0.150, 0.115, -0.27, 0.36, 0.080, 0.25, {"G": 0.50, "R": 0.03, "S": 0.05}),
    Stroke(0.315, 0.085, -0.16, 0.26, 0.050, 0.25, {"G": 0.28, "S": 0.04}),
    Stroke(0.275, 0.330, -1.08, 0.32, 0.035, 0.25, {"G": 0.20, "R": 0.02, "S": 0.03}),
    Stroke(0.345, 0.270, -1.00, 0.30, 0.055, 0.25, {"G": 0.13, "R": 0.02}),
)


@dataclasses.dataclass(frozen=True)
class Reach:
    """Where the brush went on the sheet, and how dry it was there: it ran out before the right-hand side."""

    page: np.ndarray
    dryness: np.ndarray

    @classmethod
    def of(cls, easel: Easel) -> "Reach":
        """Nearly straight at the top, the foot and the left, and dragged out to streaks at the right."""
        x, y = easel.x, easel.y
        streaks = sampled(easel.clouds(190, 2), x * BOARD * 0.05, y * BOARD)
        slow = sampled(easel.clouds(5, 2), x * 0 + 40, y * BOARD)
        # The brush went across eight times, and ran out at another place each time.
        nth = np.clip(8 * (y - 0.004 * slow) / PAPER.tall, 0, 7).astype(int)
        stop = 0.004 * streaks + np.array(STOPS, np.float32)[nth]
        dry = np.array(DRY, np.float32)[nth] * ramp(x - stop + 0.105, 0, 0.09)
        dry += 0.30 * streaks * ramp(x - stop + 0.16, 0, 0.08)
        inside = np.minimum(np.minimum(x - 0.029 - 0.003 * np.sin(7 * y), stop - x), y - 0.018)
        inside = np.minimum(inside, PAPER.tall - 0.018 - y)
        inside += 0.0013 * easel.clouds(9) + 0.0006 * easel.clouds(40)
        return cls(easel.edged(inside), np.clip(dry, 0, 0.98))


def _brushed(
    easel: Easel, strokes: Sequence[Stroke], rng: np.random.Generator
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Where some strokes wet the page, and how much of each pigment they leave."""
    x = easel.x + 0.009 * easel.clouds(5) + 0.007 * easel.clouds(15)
    y = easel.y + 0.009 * easel.clouds(5) + 0.007 * easel.clouds(15)
    # A thin stroke is not as broad all the way along.
    uneven = np.roll(x - easel.x, BOARD // 3, axis=1) / 0.011
    wet, loads = np.zeros_like(x), {}
    for one in strokes:
        c, s = np.cos(one.angle), np.sin(one.angle)
        along = (x - one.x) * c + (y - one.y) * s
        off = (y - one.y) * c - (x - one.x) * s - one.bow * along**2
        mark = ramp(one.long / 2 - np.abs(along), 0, 0.05)
        broad = one.broad * (1 + (one.broad < THIN) * 0.45 * uneven)
        mark *= ramp(broad / 2 - np.abs(off), 0, 0.5 * one.broad)
        for letter, much in one.load.items():
            name = TUBES[letter]
            loads[name] = loads.get(name, 0) + much * rng.uniform(0.85, 1.15) * mark
        wet = np.maximum(wet, mark)
    return wet - 0.02, loads


def _bright(easel: Easel) -> np.ndarray:
    """How bright the light makes each place, 0 to about 1: it reaches up, eats the yellow at its left, and falls."""
    x, y = easel.x - LIGHT[0], easel.y - LIGHT[1]
    ragged = 1 + 0.09 * easel.clouds(9) + 0.07 * easel.clouds(24)
    round_it = np.hypot(x / 0.036, y / np.where(y < 0, 0.060, 0.040))
    bite = np.hypot((x + 0.050 - 0.4 * y) / 0.042, (y + 0.040) / 0.044) + 0.35
    fall = np.abs(x - 0.12 * y) / (0.012 + 0.10 * np.clip(y, 0, 1)) + 9 * (y < 0) + 0.25
    # The three run into one another, as a sum of what each gives and not as the nearest.
    return sum(np.exp(-((part / ragged) ** 2)) for part in (round_it, bite, fall))


def _sky(easel: Easel, reach: Reach, rng: np.random.Generator) -> None:
    """Everything that is wet at once: a pale veil, the light, the storm, the rain, and the light lifted out."""
    x, y, page = easel.x, easel.y, reach.page
    light = _bright(easel)
    # The brush goes round the light, and leaves less and less as it comes near.
    spared = np.clip(1 - 1.05 * light**0.7, 0, 1)
    storm = ramp(0.62 - x + 0.3 * (0.3 - y), 0, 0.6)
    warm = 0.07 * (1 - 0.6 * storm)
    wash = easel.wash(tilt=(0.02, 0.07))
    _, loads = _brushed(easel, CLEAR + STORM, rng)
    loads["yellow_ochre"] += warm
    loads["paynes_grey"] += 0.07 * storm
    loads = {name: much * spared for name, much in loads.items()}
    easel.fill(wash, page, loads, water=1.2, dryness=reach.dryness)
    wash.wait(0.10)
    wet, loads = _brushed(easel, WARMED + DROPPED, rng)
    loads = {name: much * spared for name, much in loads.items()}
    easel.fill(wash, np.minimum(easel.edged(wet), page), loads, water=0.9, dryness=reach.dryness)
    wash.wait(0.09)
    # What has run into its heart is lifted, and clean water goes back, or the wet round it would run in.
    for least, strength in TOUCHES:
        touch = easel.edged((light - least) * 0.03)
        wash.lift(touch, strength=strength)
        easel.fill(wash, touch, {}, water=0.5 * strength)
        wash.wait(0.02)
    easel.layers += wash.dry()


def _sea(easel: Easel, reach: Reach) -> None:
    """The sea over the dry sky, deepest under the storm, and a dark bar dropped in along its far edge."""
    x, y = easel.x, easel.y
    broken = sampled(easel.clouds(5), x * BOARD * 0.35, (y + 0.1 * x) * BOARD * 2.6 % (len(y) - 2))
    far = y - HORIZON - 0.0016 * easel.clouds(6)
    sea = np.minimum(easel.edged(far), reach.page)
    shine = np.exp(-(((x - LIGHT[0] - 0.008) / (0.046 + 0.42 * np.clip(far, 0, 1))) ** 2))
    shoal = ramp(y + 0.03 * x + 0.012 * easel.clouds(4), 0.555, 0.635)
    deep = 0.42 + 0.40 * ramp(0.72 - x, 0, 0.65) + 0.10 * np.clip(broken, -1.2, 1.2)
    deep = deep * (1 - shine) * (1 - 0.75 * shoal)
    loads = {
        "ultramarine": 0.36 * deep,
        "indigo": 0.30 * deep**1.5,
        "yellow_ochre": (0.10 + 0.22 * shine) * ramp(y, 0.46, 0.60),
    }
    wash = easel.wash(tilt=(0.0, 0.10), seed=1)
    easel.fill(wash, sea, loads, water=0.9, dryness=reach.dryness)
    wash.wait(0.04)
    bar = np.exp(-(((y - 0.470 - 0.004 * easel.clouds(4)) / 0.0085) ** 2))
    bar *= ramp(0.43 - x, 0, 0.22) * ramp(x, 0.04, 0.10)
    easel.fill(wash, np.minimum(easel.edged(bar - 0.02), sea), {"indigo": 0.55 * bar}, water=0.5)
    easel.layers += wash.dry()


def _buoy(easel: Easel) -> None:
    """One short level stroke of red with the point of the brush."""
    x, y = easel.x - 0.352, easel.y - 0.487
    # The point comes down round at the left, and is drawn off to the right.
    long = np.where(x < 0, 0.0058, 0.0125)
    broad = 0.0024 * np.clip(1 - 45 * x, 0.35, 1)
    inside = 1 - np.hypot(x / long, (y - 0.06 * x) / broad) + 0.10 * easel.clouds(110, 2)
    wash = easel.wash(seed=2)
    red = {"cinnabar": 0.80, "perylene_maroon": 0.30}
    easel.fill(wash, easel.edged(0.0024 * inside), red, water=0.6, dryness=0.75 * ramp(x, 0, 0.010))
    easel.layers += wash.dry()


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the weather into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `colour-beginning.png`.
    """
    easel, rng = Easel.of(PAPER, size, seed=SEED), np.random.default_rng(77)
    reach = Reach.of(easel)
    _sky(easel, reach, rng)
    _sea(easel, reach)
    _buoy(easel)
    return easel.write(out_dir / "colour-beginning.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
