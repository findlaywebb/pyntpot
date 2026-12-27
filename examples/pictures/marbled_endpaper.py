"""A marbled endpaper: stone, comb and curl on one sheet, and the ghost it left on the leaf that faces it.

Colours were flicked on a bath, first dark and then pale, each pushing the last aside. A rake was drawn down and
back, then across, then a fine comb was lowered part of the way down the bath, so the top is still the
stone pattern. A stylus wound a few curls into the foot. The sheet was laid by hand from the left: it
stuttered once, trapped a bubble, and did not take at a corner where the alum was thin. All of that stayed.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/marbled_endpaper.py out/`; it writes `out/marbled-endpaper.png`.
"""

from pathlib import Path

import numpy as np
from abstract_kit import Ground, clouds, eased, grain
from marbling_kit import BARE, Drops, Stroke, carried, comb, curl, taken
from painting_kit import blurred, paint_from_command, ramp

from pyntpot.ink import rgb

#: The picture's width in pixels, and its height as a share of that.
SIZE, TALL = 3000, 0.76
SEED = 1845
#: The bath's colours, as a full-strength film of each shows on paper, and how far each hides it.
INKS: tuple[tuple[str, float], ...] = (
    ("#23262b", 0.10),
    ("#1f3d5c", 0.12),
    ("#8e2a22", 0.16),
    ("#c0902f", 0.24),
    ("#ece0c6", 0.55),
    ("#6d8480", 0.30),
)
#: Each throw of the brush: the ink, how many drops, and the smallest and largest.
THROWS: tuple[tuple[int, int, float, float], ...] = (
    (0, 70, 0.024, 0.050),
    (1, 110, 0.022, 0.052),
    (3, 90, 0.012, 0.034),
    (2, 130, 0.016, 0.046),
    (5, 50, 0.010, 0.026),
    (0, 70, 0.008, 0.022),
    (2, 110, 0.010, 0.032),
    (4, 170, 0.004, 0.015),
    (1, 80, 0.008, 0.024),
    (4, 160, 0.002, 0.008),
)
#: How high the grain of the dust stands before a speck of it shows, in spreads of the grain.
DUST = 3.35
#: Where the marbled sheet ends and the plain leaf begins, as a share of the width.
FOLD = 0.635
#: The curls: where each is, and how wide.
CURLS = (
    (0.085, 0.640, 0.034),
    (0.190, 0.628, 0.036),
    (0.288, 0.648, 0.031),
    (0.395, 0.622, 0.037),
    (0.496, 0.640, 0.033),
)


def _thrown(rng: np.random.Generator) -> tuple[Drops, np.ndarray]:
    """Every drop on the bath, first to last, and the ink of each."""
    x, y, radius, ink = [], [], [], []
    for which, count, low, high in THROWS:
        x.append(rng.uniform(-0.04, FOLD + 0.04, count))
        y.append(rng.uniform(-0.04, TALL + 0.04, count))
        radius.append(low + (high - low) * rng.beta(1.2, 2.6, count))
        ink.append(np.full(count, which))
    return Drops(*map(np.concatenate, (x, y, radius))), np.concatenate(ink)


def _worked(rng: np.random.Generator) -> list[Stroke]:
    """The strokes drawn through the bath, first to last."""
    lowered = rng.uniform(0, 2 * np.pi, 2)

    def rake(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The rake goes in a hand's breadth from the top, further down toward the fold."""
        return ramp(y - 0.16 - 0.10 * x - 0.018 * np.sin(9 * x + lowered[0]), 0, 0.10)

    def fine(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The fine comb goes in below it."""
        return ramp(y - 0.25 - 0.13 * x - 0.012 * np.sin(14 * x + lowered[1]), 0, 0.03)

    down, along = np.pi / 2, 0.0
    slack = [0.0024 * clouds(rng, (380, 500), 11, 3) for _ in range(2)]
    strokes = [
        carried(*slack),
        comb(rng, angle=down, gap=0.061, pull=0.045, grip=0.017, held=rake),
        comb(rng, angle=along, gap=0.036, pull=0.13, grip=0.010, held=rake),
        comb(rng, angle=along + 0.03, gap=0.038, pull=-0.13, grip=0.010, held=rake),
        comb(rng, angle=down + 0.03, gap=0.0125, pull=0.021, grip=0.0042, held=fine),
    ]
    return strokes + [
        curl(x, y, reach=reach, turns=rng.uniform(0.85, 1.15)) for x, y, reach in CURLS
    ]


def _laid(ground: Ground, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How much of the film the sheet took at each place, 0 where it took none."""
    rng, k = ground.rng, ground.scale
    took = (
        1 + 0.07 * ground.clouds(7) + 0.05 * grain(rng, ground.shape, 7 * k) - 0.06 * ground.tooth
    )
    # It was let down from the left, and stopped twice on the way.
    lean = x + 0.05 * y + 0.0022 * ground.clouds(5)
    for at, much in ((0.236, 0.34), (0.2415, -0.20), (0.248, 0.22), (0.470, 0.16), (0.4745, -0.12)):
        took -= much * np.exp(-(((lean - at) / 0.0016) ** 2))
    # Air under it: one large bubble, and a few it broke into.
    for bx, by, wide in ((0.418, 0.232, 0.0125), (0.437, 0.246, 0.0042), (0.4445, 0.2405, 0.0021)):
        away = np.hypot((x - bx) / 1.3, y - by + 0.3 * (x - bx)) / wide
        away += 0.09 * ground.clouds(40) + 0.03 * ground.clouds(200)
        took = took * ramp(away, 0.93, 1.02) + 0.35 * np.exp(-(((away - 1.08) / 0.07) ** 2))
    # The alum was thin at the foot, by the fold, and the film slid off there.
    poor = ramp(np.hypot((x - 0.60) / 1.2, y - 0.735) + 0.018 * ground.clouds(14), 0.125, 0.03)
    slid = poor * (1.5 + 0.30 * ground.tooth + 0.35 * ground.clouds(45))
    took *= 1 - 0.94 * ramp(slid, 0.45, 1.1)
    # Dust, and the edge a knife trimmed.
    took *= grain(rng, ground.shape, 5 * k) < DUST
    return np.clip(took, 0, 1.3) * (x + 0.004 * y + 0.0004 * ground.clouds(40) < FOLD)


def _ghost(ground: Ground, film: np.ndarray) -> np.ndarray:
    """What came off a film on to the leaf that has faced it since."""
    w = ground.shape[1]
    fold = round(FOLD * w)
    facing = np.zeros_like(film)
    wide = min(w - fold, fold)
    facing[:, fold : fold + wide] = blurred(film, 5 * ground.scale)[:, fold - wide : fold][:, ::-1]
    pressed = np.clip(0.5 + 0.35 * ground.clouds(3), 0, 1)
    return 0.075 * facing * pressed * np.clip(0.75 + 0.35 * ground.tooth, 0, 1.6)


def _gutter(ground: Ground, x: np.ndarray) -> np.ndarray:
    """The dirt and shade of the fold."""
    away = x - FOLD + 0.0007 * ground.clouds(5)
    shade = np.where(away > 0, 0.20 * np.exp(-away / 0.012), 0.16 * np.exp(away / 0.010))
    line = 0.34 * np.exp(-((away / 0.0006) ** 2)) * np.clip(1 + 0.6 * ground.clouds(26), 0, 2)
    return np.clip(shade * (1 + 0.25 * ground.clouds(12)) + line, 0, 1)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the endpaper into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `marbled-endpaper.png`.
    """
    k = size / SIZE
    ground = Ground.of(size, round(size * TALL), seed=SEED, scale=k, tint="#efe3c8", rough=0.8)
    rng, page = ground.rng, ground.page
    # The bath has a generator of its own, so that a small proof is of the same picture.
    hand = np.random.default_rng(SEED)
    drops, ink = _thrown(hand)
    x, y = (at / np.float32(size) for at in page.grid())
    fray = 0.5 / SIZE
    # The leaf past the fold was never on the bath.
    wet = round((FOLD + 0.01) * size)
    drop, out = np.full(ground.shape, BARE, np.int16), np.zeros(ground.shape, np.float32)
    drop[:, :wet], out[:, :wet] = taken(
        drops,
        _worked(hand),
        (x + fray * grain(rng, ground.shape, 2.0))[:, :wet],
        (y + fray * grain(rng, ground.shape, 2.0))[:, :wet],
    )
    strong = np.clip(hand.normal(0.80, 0.12, len(ink)), 0.4, 1)[drop]
    film = strong * (0.80 + 0.26 * out**3) * _laid(ground, x, y)
    ink_at = np.where(drop == BARE, BARE, ink[drop])
    films = [eased(film * (ink_at == nth)) for nth in range(len(INKS))]
    page = page.glaze(
        [
            (np.clip(f + _ghost(ground, f), 0, 1), rgb(c), clear)
            for f, (c, clear) in zip(films, INKS, strict=True)
        ]
    )
    page = page.glaze([(_gutter(ground, x), rgb("#4a3521"), 0.05)])
    return page.write(out_dir / "marbled-endpaper.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
