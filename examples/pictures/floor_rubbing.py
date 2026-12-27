"""Rubbing of a floor: paper laid on old boards, with string and sacking slipped under it, and rubbed with crayon.

Nothing here is drawn. There is a floor, a field of heights, and there are strokes, a field of pressure, and the
crayon marks the paper where the two together are enough. So the grain of a board shows only as far as the arm
went, and shows best where it leaned. Paper bridges the step beside a thing that stands up, which leaves a
pale line round the string and the nails. The sheet moved between the first rubbing and the red one.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/floor_rubbing.py out/`; it writes `out/floor-rubbing.png`.
"""

import dataclasses
from itertools import pairwise
from pathlib import Path

import numpy as np
from abstract_kit import Ground, clouds, grain, tiled
from painting_kit import paint_from_command
from PIL import Image, ImageDraw

from pyntpot.ink import blurred, ramp, resized, rgb

#: The picture's width in pixels, and its height as a share of that.
SIZE, TALL = 2400, 1.2
SEED = 1925
#: Where the boards meet, across the sheet, and how far they lean.
JOINTS, LEAN = (-0.2, 0.235, 0.565, 0.86, 1.3), 0.045
#: The knots: across, down, how wide, how long, and how many rings the grain is pushed aside.
KNOTS = (
    (0.13, 0.66, 0.030, 0.085, 6.0),
    (0.41, 0.93, 0.040, 0.120, 8.5),
    (0.47, 0.40, 0.022, 0.060, -4.5),
    (0.70, 0.74, 0.026, 0.075, 5.0),
)
#: Nails and washers: across, down, the radius, and the radius of the hole.
ROUNDS = (
    (0.275, 1.075, 0.0085, 0.0),
    (0.520, 1.083, 0.0080, 0.0),
    (0.205, 1.070, 0.0085, 0.0),
    (0.340, 0.585, 0.0270, 0.0115),
    (0.395, 0.622, 0.0170, 0.0080),
)
#: The string, as places it passes through.
STRING = (
    (0.02, 0.50), (0.13, 0.45), (0.25, 0.50), (0.33, 0.70), (0.25, 0.85), (0.14, 0.80),
    (0.17, 0.66), (0.33, 0.61), (0.50, 0.66), (0.60, 0.80), (0.72, 0.84), (0.90, 0.72),
)  # fmt: skip


@dataclasses.dataclass(frozen=True)
class Rub:
    """One go with the crayon: back and forth over a patch, from the elbow.

    `x`, `y`, `long` and `deep` are shares of the picture's width, `way` is the strokes' direction in radians,
    and `press` is how hard the hand leans.
    """

    x: float
    y: float
    long: float
    deep: float
    way: float
    press: float


#: The black rubbing in the order it was done, and the red one after the sheet had moved.
BLACK = (
    Rub(0.13, 1.06, 0.44, 0.26, -0.50, 0.98),
    Rub(0.42, 1.00, 0.36, 0.30, -0.62, 0.86),
    Rub(0.08, 0.76, 0.36, 0.28, -0.38, 0.95),
    Rub(0.36, 0.72, 0.32, 0.27, -0.55, 0.80),
    Rub(0.15, 0.51, 0.32, 0.21, -0.70, 0.74),
    Rub(0.62, 0.92, 0.26, 0.20, -0.42, 0.66),
    Rub(0.43, 0.45, 0.20, 0.22, -0.85, 0.58),
    Rub(0.06, 0.31, 0.21, 0.17, -0.60, 0.56),
    Rub(0.27, 0.27, 0.13, 0.09, -0.75, 0.40),
)
RED = (Rub(0.62, 0.70, 0.27, 0.17, 0.42, 0.86), Rub(0.76, 0.79, 0.17, 0.10, 0.30, 0.60))
#: How far the sheet had moved, in full-size pixels.
MOVED = (17, -11)


def _boards(ground: Ground, hand: np.random.Generator, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The height of the bare floor: hard rings that stand up, soft wood worn down between, and open joints."""
    height = np.full(ground.shape, -1.6, np.float32)
    size = ground.shape[1]
    whole = x + LEAN * y, y
    for nth, (left, right) in enumerate(pairwise(JOINTS)):
        # A board leans, so it is looked for a little to the left of where it meets the top of the sheet.
        near = slice(max(round((left - LEAN * TALL) * size), 0), max(round(right * size), 0))
        height[:, near] = np.maximum(
            height[:, near], _board(hand, nth, whole[0][:, near], whole[1][:, near])
        )
    return height


def _board(hand: np.random.Generator, nth: int, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The height of one board, and of the open joint round it. `x` is measured along the lean of the floor."""
    left, right = JOINTS[nth : nth + 2]
    slow, quick, fibre = (clouds(hand, (700, 700), across, 2) for across in (7, 20, 60))
    rings = (x - left) * hand.uniform(62, 88)
    rings += 1.5 * tiled(slow, x * 900, y * 210)
    rings += 0.22 * tiled(quick, x * 1100, y * 300)
    for across, down, wide, long, push in KNOTS:
        if left < across < right:
            away = ((x - across - LEAN * down) / wide) ** 2 + ((y - down) / long) ** 2
            rings += push * np.exp(-away / 2)
    hard = np.exp(-2.4 * (1 - np.cos(2 * np.pi * rings)))
    # Between two hard rings lies a finer one, where the summer was short.
    short = tiled(quick, x * 300, y * 90) > 0
    hard += 0.45 * np.exp(-9 * (1 - np.cos(2 * np.pi * (rings + 0.38)))) * short
    worn = 0.75 + 0.35 * tiled(slow, x * 500, y * 260)
    wood = 1.7 * hard * worn - 0.75 + 0.30 * tiled(fibre, x * 5200, y * 330)
    ragged = 0.0012 * tiled(quick, y * 900, x * 0 + 9)
    inside = ramp(np.minimum(x - left, right - x) + ragged, 0.0012, 0.0042)
    return -1.6 + inside * (wood + 1.6)


def _string(
    hand: np.random.Generator, x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """How far each pixel is from the string, and how far along it the nearest place is, in shares."""
    knots = np.array(STRING) + hand.normal(0, 0.004, (len(STRING), 2))
    t = np.linspace(0, len(knots) - 1, 420)
    path = np.stack([np.interp(t, np.arange(len(knots)), knots[:, axis]) for axis in (0, 1)])
    for _ in range(90):
        path[:, 1:-1] += 0.5 * ((path[:, 2:] + path[:, :-2]) / 2 - path[:, 1:-1])
    run = np.cumsum([0, *np.hypot(*np.diff(path))])
    step = 4
    near = np.full(x[::step, ::step].shape, np.inf, np.float32)
    along = np.zeros_like(near)
    for (ax, ay), (bx, by), start in zip(path.T[:-1], path.T[1:], run, strict=False):
        long = np.hypot(bx - ax, by - ay)
        u = (bx - ax) / long, (by - ay) / long
        dx, dy = x[::step, ::step] - ax, y[::step, ::step] - ay
        at = np.clip(dx * u[0] + dy * u[1], 0, long)
        away = np.hypot(dx - at * u[0], dy - at * u[1])
        closer = away < near
        near, along = np.where(closer, away, near), np.where(closer, start + at, along)
    high, wide = x.shape
    return resized(near, w=wide, h=high), resized(along, w=wide, h=high)


def _raised(height: np.ndarray, off: np.ndarray, top: np.ndarray | float) -> np.ndarray:
    """A thing laid on the floor: `off` is the distance outside its edge. The paper bridges the step beside it."""
    height = height - 2.4 * np.exp(-np.clip(off, 0, None) / 0.0032) * (off > 0)
    return np.where(off <= 0, top, height)


def _sacking(
    hand: np.random.Generator, x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """A scrap of coarse cloth: how far outside it each pixel is, and the height of its weave."""
    slow, quick = (clouds(hand, (500, 500), across, 2) for across in (8, 40))
    c, s = np.cos(0.31), np.sin(0.31)
    u, v = (x - 0.60) * c + (y - 0.735) * s, (y - 0.735) * c - (x - 0.60) * s
    u = u + 0.0016 * tiled(slow, x * 800, y * 800)
    v = v + 0.0016 * tiled(slow, y * 800, x * 800 + 90)
    one, two = u / 0.0092, v / 0.0098
    over = np.cos(np.pi * np.floor(one)) * np.cos(np.pi * np.floor(two))
    warp, weft = (np.sin(np.pi * (n % 1)) ** 0.8 for n in (one, two))
    weave = np.where(over > 0, warp * (0.6 + 0.4 * weft), weft * (0.6 + 0.4 * warp))
    # The threads at the cut edges have come out by different lengths.
    frayed = 0.010 * tiled(quick, np.floor(two) * 9.0, np.floor(two) * 0 + 7)
    parted = 0.007 * tiled(quick, np.floor(one) * 9.0, np.floor(one) * 0 + 70)
    off = np.maximum(np.abs(u) - 0.098 + frayed, np.abs(v) - 0.066 + parted)
    return off, 1.9 * weave - 0.75


def _pressed(ground: Ground, hand: np.random.Generator, rubs: tuple[Rub, ...]) -> np.ndarray:
    """How hard the crayon went over each pixel, every stroke of every go.

    The strokes are drawn on boards of one size whatever the picture's, or a small proof would have thinner ones.
    """
    h, w = ground.shape
    across = SIZE // 2
    boards = [Image.new("L", (across, round(across * TALL))) for _ in range(3)]
    total = np.zeros((h, w), np.float32)
    for rub in rubs:
        for board in boards:
            board.paste(0, (0, 0, *board.size))
        pens = [ImageDraw.Draw(board) for board in boards]
        c, s = np.cos(rub.way), np.sin(rub.way)
        at, nth = -rub.deep / 2, 0
        while at < rub.deep / 2:
            # The patch is a lens and not a box: the arm reaches least at its first and last strokes.
            half = rub.long / 2 * np.sqrt(max(1 - (2 * at / rub.deep) ** 4, 0.12))
            ends = (-1) ** nth * half * hand.uniform(0.80, 1.14, 2)
            t = np.linspace(-ends[0], ends[1], 14)
            bow = at + 0.55 * t**2 + hand.uniform(-0.002, 0.002) + np.linspace(0, 0.005, 14)
            path = np.stack([rub.x + t * c - bow * s, rub.y + t * s + bow * c], axis=1) * across
            lean = rub.press * hand.uniform(0.72, 1.12) * np.sin(np.linspace(0.45, 2.75, 13)) ** 0.5
            wide = max(round(hand.uniform(0.0085, 0.0125) * across), 1)
            for start, end, shade in zip(path[:-1], path[1:], lean, strict=True):
                pens[nth % 3].line([*start, *end], fill=int(min(shade, 1) * 200), width=wide)
            at, nth = at + hand.uniform(0.0048, 0.0085), nth + 1
        for board in boards:
            total += (
                resized(blurred(np.asarray(board, np.float32) / 255, 0.0016 * across), w=w, h=h)
                * 0.55
            )
    return total


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the rubbing into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `floor-rubbing.png`.
    """
    k = size / SIZE
    ground = Ground.of(size, round(size * TALL), seed=SEED, scale=k, tint="#f0eadb", rough=0.8)
    rng, page, hand = ground.rng, ground.page, np.random.default_rng(SEED)
    x, y = (at / np.float32(size) for at in page.grid())
    floor = _boards(ground, hand, x, y)
    off, weave = _sacking(hand, x, y)
    floor = _raised(floor, off, weave)
    for across, down, radius, hole in ROUNDS:
        away = np.hypot(x - across, y - down)
        floor = _raised(
            floor, np.maximum(away - radius, hole - away), 1.0 - 0.5 * (hole == 0) * away / radius
        )
    near, along = _string(hand, x, y)
    twist = np.sin(2 * np.pi * along / 0.0112 + 340 * near + 0.8 * np.sin(along / 0.021))
    floor = _raised(floor, near - 0.0046, 1.15 - 0.9 * (near / 0.0046) ** 2 + 0.50 * twist)
    layers = []
    for rubs, colour, moved in ((BLACK, "#2b2a2c", (0, 0)), (RED, "#a4442c", MOVED)):
        press = _pressed(ground, hand, rubs)
        felt = np.roll(floor, [round(n * k) for n in moved], axis=(1, 0))
        bite = 1.05 * press + 0.42 * blurred(felt, 0.9 * k) + 0.13 * ground.tooth - 0.37
        wax = ramp(bite, 0.0, 0.75) * ramp(press, 0.02, 0.22)
        wax *= 0.86 + 0.08 * grain(rng, ground.shape, 3 * k) + 0.05 * ground.clouds(9)
        # The heel of the hand went over it and left a grey bloom.
        bloom = 0.055 * ramp(blurred(press, 14 * k), 0.1, 1.1)
        layers.append((np.clip(wax + bloom, 0, 0.97), rgb(colour), 0.12))
    return page.glaze(layers).write(out_dir / "floor-rubbing.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
