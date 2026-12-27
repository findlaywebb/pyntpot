"""Ink dropped in water: rings of ink and of clear water, blown out of shape and lifted on a sheet.

Two brushes touch the water in turn at one place, one with ink and one with clear water and a little
gall, and each touch pushes the last outward, so the rings are as fine as the hand is patient. Then someone breathes on the
water. A breath is a jet with its water coming back round both sides, the flow of a pair of eddies, and
each here is followed backward in small steps on a coarse grid, which is then read for every pixel.
Suminagashi is the Japanese name, floating ink, and it is older than marbling.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/ink_in_water.py out/`; it writes `out/ink-in-water.png`.
"""

from pathlib import Path

import numpy as np
from abstract_kit import Ground, clouds, eased, grain, hairs, sampled
from marbling_kit import Drops, Stroke, carried, taken
from painting_kit import blurred, paint_from_command, ramp

from pyntpot.ink import rgb

#: The picture's width in pixels, and its height as a share of that.
SIZE, TALL = 2400, 1.25
SEED = 1151
#: The three inks: pine soot, the same let down with indigo, and a touch of cinnabar.
INKS = ("#1d1f22", "#2c4862", "#a23a24")
#: Where the brushes touched: the place, the ink, how many times, and how wide a pair of rings is.
TOUCHES = (
    (0.33, 0.84, 0, 27, 0.0118),
    (0.64, 0.60, 1, 11, 0.0125),
    (0.47, 0.78, 0, 9, 0.0100),
    (0.80, 0.25, 0, 6, 0.0085),
    (0.36, 0.80, 2, 2, 0.0070),
)
#: Each breath: where it struck, which way it went, how wide it was and how far it pushed.
BREATHS = (
    (0.50, 0.88, -0.60, 0.17, 0.30),
    (0.28, 0.66, -1.80, 0.13, 0.20),
    (0.70, 0.60, -2.25, 0.11, 0.20),
    (0.72, 0.36, -0.95, 0.09, 0.10),
)
#: The grid a breath is followed on, across and down, and in how many steps.
GRID, STEPS = (640, 800), 14


def _touched(hand: np.random.Generator) -> tuple[Drops, np.ndarray, np.ndarray]:
    """Every touch in order: the drops, the ink of each, and how strong it is; clear water has none."""
    x, y, radius, ink, strong = [], [], [], [], []
    for cx, cy, which, count, wide in TOUCHES:
        for nth in range(count):
            # The first touch ends outermost, so it needs the most ink to be as wide as the last.
            area = 2 * wide**2 * (count - nth)
            drained = 0.40 + 0.60 * np.sin(0.4 + 0.47 * nth) ** 2
            sway = hand.normal(0, 0.35 * wide, 2)
            share = hand.uniform(0.16, 0.62)
            for part, tone in ((share, drained * hand.uniform(0.65, 1.0)), (1 - share, 0.0)):
                x.append(cx + sway[0])
                y.append(cy + sway[1])
                radius.append(np.sqrt(area * part * hand.uniform(0.7, 1.3)))
                ink.append(which)
                strong.append(tone)
    return Drops(np.array(x), np.array(y), np.array(radius)), np.array(ink), np.array(strong)


def _eddies(hand: np.random.Generator) -> list[tuple[np.ndarray, np.ndarray]]:
    """The water's speed in each breath, right and down, on the grid."""
    wide, high = GRID
    y, x = (np.mgrid[0:high, 0:wide] / wide).astype(np.float32)
    flows = []
    for bx, by, way, reach, push in BREATHS:
        dx, dy = x - bx, y - by
        across = dy * np.cos(way) - dx * np.sin(way)
        along = dx * np.cos(way) + dy * np.sin(way)
        stream = push * across * np.exp(-(across**2) / reach**2 - along**2 / (2.2 * reach) ** 2)
        stream += 0.0009 * clouds(hand, (high, wide), 5, 3)
        down, right = np.gradient(stream * wide)
        flows.append((right * 0 + down, -right))
    return flows


def _breathed(flows: list[tuple[np.ndarray, np.ndarray]]) -> Stroke:
    """All the breaths as one shift of the water."""
    wide, high = GRID
    y0, x0 = np.mgrid[0:high, 0:wide].astype(np.float32)
    x, y = x0.copy(), y0.copy()
    for right, down in reversed(flows):
        for _ in range(STEPS):
            x, y = (
                x - wide / STEPS * sampled(right, x, y),
                y - wide / STEPS * sampled(down, x, y),
            )
    return carried((x0 - x) / wide, (y0 - y) / wide)


def _dried(
    ground: Ground, laid: np.ndarray, x: np.ndarray, y: np.ndarray, spread: np.ndarray
) -> np.ndarray:
    """An ink once the sheet is lifted: crisp in places, and spoiled where the sheet slipped and dripped."""
    k = ground.scale
    soft = ramp(np.sin(7 * x + 3 * y) + np.sin(11 * y - 5 * x), -0.6, 1.4)
    crisp = eased(laid)
    ink = crisp + soft * (blurred(laid, 1.6 * k) - crisp)
    # The far corner touched the water a moment early, a little to one side.
    slip = [round(n * k) for n in (13, 21)]
    early = ramp(x + 0.55 * y, 1.06, 1.22) * 0.38
    ink = np.maximum(ink, early * np.roll(crisp, slip, axis=(0, 1)))
    # Water ran off the hand while the print was wet, and carried the ink to its own edge.
    away = np.hypot(x - 0.66, 1.25 * (y - 0.84)) / 0.046 + spread
    near = np.hypot(x - 0.725, y - 0.795) / 0.017 + 0.7 * spread
    away = np.minimum(away, near)
    wet = ramp(away, 1.04, 0.80)
    ran = 0.55 * blurred(laid, 6 * k) + 0.45 * blurred(laid, 26 * k)
    ink += wet * (ran * (0.45 + 0.35 * np.clip(away, 0, 1) ** 3) + 0.22 * crisp - ink)
    edge = np.exp(-(((away - 1.0) / 0.030) ** 2)) * ramp(
        np.sin(4 * np.arctan2(y - 0.84, x - 0.66)), -0.7, 0.5
    )
    return ink + 0.55 * blurred(laid, 26 * k) * edge


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the ink into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `ink-in-water.png`.
    """
    k = size / SIZE
    ground = Ground.of(size, round(size * TALL), seed=SEED, scale=k, tint="#f1ebdd", rough=0.6)
    rng, page = ground.rng, ground.page
    hand = np.random.default_rng(SEED)
    drops, ink, strong = _touched(hand)
    skin = carried(*(0.0007 * clouds(hand, (750, 600), 30, 3) for _ in range(2)))
    x, y = (at / np.float32(size) for at in page.grid())
    fray = 0.6 / SIZE
    x += fray * grain(rng, ground.shape, 2.4 * k)
    y += fray * grain(rng, ground.shape, 2.4 * k)
    drop, out = taken(drops, [skin, _breathed(_eddies(hand))], x, y)
    film = np.where(drop < 0, 0, strong[drop]) * (0.36 + 0.64 * out**1.6)
    fibres = hairs(rng, ground.shape, 1500, 210 * k)
    took = np.clip(0.92 + 0.26 * ground.clouds(4) + 0.13 * ground.clouds(22), 0.18, 1.5)
    took *= (1.12 - 0.42 * x) * (1 - 0.72 * ramp(ground.clouds(26, 4), 1.35, 2.3))
    took *= 1 + 0.10 * grain(rng, ground.shape, 5 * k) - 0.09 * ground.tooth - 0.45 * fibres
    spread = 0.10 * ground.clouds(16) + 0.03 * ground.clouds(90)
    layers = []
    for nth, colour in enumerate(INKS):
        laid = film * (ink[drop] == nth) * (drop >= 0) * took
        layers.append((np.clip(_dried(ground, laid, x, y, spread), 0, 1), rgb(colour), 0.05))
    page = page.glaze([(0.06 * blurred(fibres, 1), rgb("#6b5a3c"), 0.1), *layers])
    return page.write(out_dir / "ink-in-water.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
