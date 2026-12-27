"""Magic squares: some two hundred uneven squares of watercolour, drifting from night into morning.

Klee painted grids like this through the 1920s, each square a note beside its neighbours, and the composition here is
our own. The grid was ruled freehand in pencil and the squares were laid in no hurry, so each strays from its
lines, leaves a sliver of paper or runs over the next. Colour drifts by place: eleven mixtures stand about the
sheet, and a square takes one that stands near it, or, now and then, one that does not.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/magic_squares.py out/`; it writes `out/magic-squares.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from abstract_kit import Ground
from dab_kit import Brush, Dabs, pencilled
from painting_kit import blurred, layer, paint_from_command, ramp

from pyntpot.ink import charge, rgb

#: The picture's width in pixels, and its height as a share of that.
SIZE, TALL = 2700, 1.06
SEED = 1930
#: The squares across and down, and the box they are ruled in.
ACROSS, DOWN = 15, 15
RULED = (0.070, 0.080, 0.900, 0.920)
#: How wet a square is laid before the last drop off the brush blooms in it.
SOAKED = 0.80
#: How dry it is laid before the hairs of the brush part into streaks.
PARTED = 0.34
#: How often a square is laid a second time.
TWICE = 0.34
#: The vermilion of the few loud squares.
VERMILION = "#c8402a"
#: The mixtures and where each stands: across, down, how far it is heard, and its paints.
MIXTURES: tuple[tuple[float, float, float, dict[str, float]], ...] = (
    (0.05, 0.95, 1.2, {"indigo": 0.95, "ultramarine": 0.35}),
    (0.06, 0.55, 1.0, {"perylene_maroon": 0.85, "indigo": 0.20}),
    (0.42, 1.00, 1.0, {"sap_green": 0.62, "indigo": 0.48}),
    (0.28, 0.76, 0.9, {"ultramarine": 0.85, "quinacridone_rose": 0.16}),
    (0.46, 0.52, 1.0, {"burnt_sienna": 0.85}),
    (0.10, 0.12, 0.9, {"perylene_maroon": 0.42, "burnt_sienna": 0.45}),
    (0.34, 0.16, 0.8, {"quinacridone_rose": 0.48, "yellow_ochre": 0.30}),
    (0.62, 0.22, 1.0, {"yellow_ochre": 0.95, "quinacridone_rose": 0.08}),
    (0.98, 0.08, 1.2, {"yellow_ochre": 0.42}),
    (0.84, 0.58, 1.0, {"cerulean": 0.42, "sap_green": 0.14}),
    (0.72, 0.90, 0.8, {"cerulean": 0.55, "indigo": 0.42}),
)


def _corners(hand: np.random.Generator) -> np.ndarray:
    """Where the ruled lines cross, `(down, across, 2)`, as shares of the width."""
    left, top, right, bottom = RULED
    lines = []
    for count, first, last in ((ACROSS, left, right), (DOWN, top, bottom)):
        wide = hand.uniform(0.58, 1.50, count)
        lines.append(first + (last - first) * np.concatenate([[0], np.cumsum(wide) / wide.sum()]))
    x, y = np.meshgrid(*lines)
    lean = hand.normal(0, 0.0048, (2, *x.shape))
    # Freehand lines lean together: each starts true at the left and top and sags as it goes.
    x = x + 0.055 * np.sin(3.1 * y + 0.6) * (x - 0.2) + lean[0]
    y = y + 0.075 * np.sin(4.0 * x - 0.4) * (y + 0.15) + lean[1]
    return np.stack([x, y], axis=2)


def _patch(hand: np.random.Generator, corners: np.ndarray, spread: float) -> np.ndarray:
    """A square as the brush lays it: its corners missed by a little, and its sides bowed."""
    middle = corners.mean(axis=0)
    missed = (
        middle
        + (corners - middle) * hand.normal(spread, 0.028, (4, 1))
        + hand.normal(0, 0.0014, (4, 2))
    )
    sides = []
    for nth in range(4):
        start, end = missed[nth], missed[(nth + 1) % 4]
        t = np.linspace(0, 1, 9)[:-1, None]
        out = np.array([end[1] - start[1], start[0] - end[0]])
        sides.append((1 - t) * start + t * end + out * 0.035 * hand.normal() * np.sin(np.pi * t))
    return np.concatenate(sides)


def _mixed(hand: np.random.Generator, u: float, v: float) -> dict[str, float]:
    """The paints of a square a share `u` across and `v` down."""
    heard = np.array([far**2 / ((u - x) ** 2 + (v - y) ** 2 + 0.012) for x, y, far, _ in MIXTURES])
    heard = heard**1.7
    chosen = MIXTURES[hand.choice(len(MIXTURES), p=heard / heard.sum())][3]
    light = np.clip(0.62 + 0.45 * v - 0.38 * u, 0.24, 1.05) * hand.uniform(0.55, 1.30)
    return {name: much * light for name, much in chosen.items()}


def _left_bare(hand: np.random.Generator, u: float, v: float) -> bool:
    """Whether a square is never painted: the far edge breaks up, and a few are left anywhere."""
    ragged = np.clip((u - 0.55) / 0.45, 0, 1) ** 2 * (0.15 + 1.0 * v)
    return bool(hand.random() < 0.025 + 0.95 * ragged)


def _squares(hand: np.random.Generator, dabs: Dabs, corners: np.ndarray, size: int) -> None:
    """Every square laid, some twice, and a few in vermilion."""
    loud = {(5, 9), (9, 4), (2, 12)}
    for row, col in hand.permutation([(r, c) for r in range(DOWN) for c in range(ACROSS)]):
        u, v = col / (ACROSS - 1), row / (DOWN - 1)
        ring = corners[[row, row, row + 1, row + 1], [col, col + 1, col + 1, col]]
        if (row, col) in loud:
            dabs.lay(_patch(hand, ring, 0.98) * size, Brush({"vermilion": 0.85}, 0.95, 0.5, 0.2, 5))
            continue
        if _left_bare(hand, u, v):
            continue
        mix, pull = _mixed(hand, u, v), hand.choice([0.0, np.pi / 2, np.pi]) + hand.normal(0, 0.15)
        wet = float(np.clip(hand.normal(0.62, 0.25), 0.05, 1))
        load = float(np.clip(hand.normal(1.06, 0.22) - 0.20 * u, 0.42, 1.3))
        brush = Brush(mix, load, wet, pull, hand.uniform(3, 8))
        if wet > SOAKED:
            brush = dataclasses.replace(brush, bloom=hand.uniform(0.25, 0.6))
        elif wet < PARTED:
            brush = dataclasses.replace(brush, streaks=hand.uniform(0.6, 1), load=min(load, 0.86))
        dabs.lay(_patch(hand, ring, hand.normal(1.0, 0.03)) * size, brush)
        if hand.random() < TWICE:
            again = {name: 0.55 * much for name, much in _mixed(hand, u, v).items()}
            inner = _patch(hand, ring, 0.86) + hand.normal(0, 0.006, 2)
            dabs.lay(inner * size, Brush(again, load * 0.9, 0.45, pull + 1.4, 6))


def _run_over(dabs: Dabs, corners: np.ndarray, size: int) -> None:
    """The mistake: a vermilion square was laid against one still wet, and ran into it."""
    ground, w = dabs.ground, size
    row, col = 9, 4
    x, y = ground.page.grid()
    ring = corners[[row, row, row + 1, row + 1], [col, col + 1, col + 1, col]] * w
    seam = ring[0] + np.linspace(0.12, 0.92, 7)[:, None] * (ring[3] - ring[0])
    drops = np.zeros(ground.shape, np.float32)
    for (sx, sy), wide in zip(
        seam, dabs.hand.uniform(0.004, 0.011, len(seam)).tolist(), strict=True
    ):
        drops = np.maximum(drops, 0.9 * ramp(np.hypot(x - sx, y - sy), wide * w, 0.6 * wide * w))
    side = np.abs(ring[1] - ring[0]).max()
    wet = ramp(ring[0][0] - x, -0.3 * side, 0.1 * side) * ramp(
        y, ring[0][1] - 0.02 * side, ring[0][1] + 0.1 * side
    )
    wet *= ramp(y, ring[3][1] + 0.35 * side, ring[3][1] - 0.05 * side)
    ran = charge(drops, ground.page.sheet, reach_px=150, wet=wet, seed=4, feather=1.4)
    for name, laid in list(dabs.laid.items()):
        if name != "vermilion":
            dabs.laid[name] = laid * (
                1 - 0.55 * np.clip(blurred(ran, 5 * ground.scale) * 1.6, 0, 1)
            )
    dabs.laid["vermilion"] += 0.75 * ran


def _ruled(hand: np.random.Generator, corners: np.ndarray, size: int) -> list[np.ndarray]:
    """The pencil lines, each run on past the last square."""
    lines = []
    for line in (*corners, *corners.transpose(1, 0, 2)):
        over = hand.uniform(0.2, 1.1, 2)
        first = line[0] - over[0] * (line[1] - line[0])
        last = line[-1] + over[1] * (line[-1] - line[-2])
        lines.append(np.array([first, *(line + hand.normal(0, 0.0012, line.shape)), last]) * size)
    return lines


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the squares into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `magic-squares.png`.
    """
    ground = Ground.of(
        size, round(size * TALL), seed=SEED, scale=size / SIZE, tint="#f1e8d3", rough=1.3
    )
    hand = np.random.default_rng(SEED)
    corners = _corners(hand)
    dabs = Dabs(ground, np.random.default_rng(SEED + 1))
    _squares(hand, dabs, corners, size)
    _run_over(dabs, corners, size)
    ruled = _ruled(hand, corners, size)
    drawn = pencilled(ground, hand, ruled, 0.22)
    # Some of the lines were gone over once the grid looked right.
    again = [ruled[nth] for nth in hand.choice(len(ruled), len(ruled) // 3, replace=False)]
    drawn = np.maximum(drawn, pencilled(ground, hand, again, 0.44))
    layers = [
        (np.clip(laid, 0, 1), rgb(VERMILION), 0.15) if name == "vermilion" else layer(laid, name)
        for name, laid in dabs.laid.items()
    ]
    page = ground.page.glaze([(drawn, rgb("#3f3d3b"), 0.1), *layers])
    return page.write(out_dir / "magic-squares.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
