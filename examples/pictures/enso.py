"""An enso: a circle in one stroke and one breath, on a sheet left empty.

A brush as wide as a hand is set down at the foot, full, and goes round once, faster as it goes. From
the top it begins to run out of ink and the paper shows through it, which is called flying white. The
ink gives out before the ring can close.

`breath` draws a whole stroke from one seed: where it starts, how far round it goes, how the circle
is out of true, how the brush leans and when it runs dry. Thirty-two were painted and one was chosen,
number 26: its start is round and full, the white opens in it slowly, and it stops with the ring still
open. None was corrected. It is after no one painter.

The stroke is one `BrushStroke` on a sheet of `xuan`. Where the brush is full its edge is given to a
`WetWash`, and feathers; where the brush is dry there is no water, and each hair stays sharp.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/enso.py out/`; it writes `out/enso.png`.
"""

import dataclasses
import math
from pathlib import Path

import numpy as np
from ink_page_kit import InkPage, seal
from painting_kit import paint_from_command

from pyntpot.ink import BrushStroke, Dip, Tuft

#: The picture's width, and its full size, in pixels.
SIZE = 2600
FULL = (2600, 2500)
#: Where the middle of the ring is, and how far the hand is from it, in full-size pixels.
MIDDLE, REACH = (1270, 1190), 800.0
#: The breath that was chosen.
CHOSEN = 26


def breath(seed: int) -> BrushStroke:
    """One circle, in one stroke. A seed is one attempt."""
    rng = np.random.default_rng([37, seed])
    begins = math.radians(rng.uniform(98, 176))
    goes = math.radians(rng.uniform(312, 350))
    share = np.linspace(0, 1, 15)
    turn = begins + goes * share
    # A hand is no compass: the ring is an oval, it opens as it goes, and it flattens in places.
    tilt = rng.uniform(0, math.pi)
    oval = 1 + rng.uniform(0.02, 0.07) * np.cos(2 * (turn - tilt))
    opens = 1 + rng.uniform(-0.03, 0.11) * (share - 0.4)
    slips = 1 + np.convolve(rng.normal(0, 0.024, 17), (0.3, 0.4, 0.3), mode="valid")
    reach = REACH * oval * opens * slips
    points = np.array(MIDDLE) + reach[:, None] * np.stack([np.cos(turn), np.sin(turn)], axis=1)
    width = rng.uniform(270, 360)
    round_it = goes * REACH / width
    thin, heavy = rng.uniform(0.62, 0.82), rng.uniform(0.85, 1.05)
    return BrushStroke(
        points=points,
        tuft=Tuft(
            width_px=width,
            length=rng.uniform(0.9, 1.3),
            split=rng.uniform(0.55, 0.9),
            grain=rng.uniform(0.4, 0.65),
        ),
        dip=Dip(
            ink=0.95,
            belly=rng.uniform(0.80, 0.93),
            edge=rng.uniform(-0.12, 0.12),
            wet=rng.uniform(0.8, 0.98),
            carry=round_it * rng.uniform(0.75, 1.25),
        ),
        press=(
            (0, rng.uniform(0.72, 0.9)),
            (0.05, rng.uniform(1.05, 1.25)),
            (rng.uniform(0.12, 0.3), thin),
            (rng.uniform(0.5, 0.65), heavy),
            (0.86, rng.uniform(0.55, 0.8)),
            (1, rng.uniform(0.05, 0.4)),
        ),
        lean=((0, 0.0), (0.3, rng.uniform(-0.5, 0.5)), (1, rng.uniform(-0.7, 0.7))),
        speed=((0, 0.1), (0.25, 0.45), (0.7, 0.8), (1, 1.0)),
        hidden=(True, False),
        seed=seed,
    )


def thrown(stroke: BrushStroke) -> list[BrushStroke]:
    """Three drops a full brush throws as it is set down, each drawn out the way it flew."""
    rng = np.random.default_rng([37, stroke.seed, 1])
    x, y = np.asarray(stroke.points)[0]
    drops = []
    for size in (17.0, 8.0, 5.0):
        far, way = 190 + rng.gamma(1.6, 90), rng.uniform(0.35, 1.75)
        flew = np.array([math.cos(way), math.sin(way)])
        at = np.array([x, y]) + far * flew
        drops.append(
            BrushStroke(
                points=np.array([at, at + size * rng.uniform(1.2, 3.0) * flew]),
                tuft=Tuft(width_px=size, length=0.8, split=0.4),
                dip=Dip(ink=0.86, wet=0.9, carry=8),
                press=((0, 1.0), (0.35, 0.8), (1, 0.06)),
                hidden=(True, False),
                seed=int(rng.integers(1 << 30)),
            )
        )
    return drops


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the circle `size` pixels wide, write it into `out_dir` and return its path."""
    page = InkPage.blank(FULL, size / FULL[0], seed=40, tint="#e9e0cb", kind="xuan")
    # A clean sheet: a stain anywhere near the ring would be a second thing to look at.
    page.style = dataclasses.replace(page.style, paper_worn=0.0, paper_vignette=0.12)
    stroke = breath(CHOSEN)
    page.soak([stroke, *thrown(stroke)], water=0.8)
    return page.write(out_dir / "enso.png", seal(page, (2290, 2210), 84, "mountain"))


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
