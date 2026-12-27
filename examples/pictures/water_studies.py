"""Studies of water: six waters in line alone, a subject Ma Yuan made his own about 1222.

Six album leaves on one mount: still water under wind, a wide river, breaking waves, a whirlpool,
ripples in moonlight and a rapid. The painter of these did not have his album to look at, and copies
no leaf of it. The line, grey and trembling, was studied from the stream in a scroll given to him at
the Cleveland Museum of Art, 1967.145. There is no wash, no rock and no shore: a rock is where the
lines part, and mist is where they stop. Each leaf has a way of its own to say what its water does,
and all of them share one line, from `water_lines_kit.py`.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/water_studies.py out/`; it writes `out/water-studies.png`.
"""

import dataclasses
import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
from ink_page_kit import InkPage, seal
from painting_kit import blurred, paint_from_command
from water_lines_kit import hook, pulled
from water_waves_kit import Wave, claws

from pyntpot.ink import BrushStroke, Dip, Tuft

#: The picture's width, its full size, and one leaf's, in pixels.
SIZE = 3240
FULL = (3240, 3110)
LEAF = (1480, 930)
#: Where the leaves lie on the mount: the left edges, and the tops.
LEFT, TOP = (90, 1670), (90, 1090, 2090)
SEED = 26
#: How often a line of a rapid lies close to the last, and a far ripple catches the moon.
CROWDED, SELDOM = 0.66, 0.16

type Strokes = list[BrushStroke]
type Rock = tuple[float, float, float]


def wind_on_still_water() -> Strokes:
    """Small ripples like the scales of a fish, large and near below, dying away above.

    A gust has crossed it: the ripples stand in a band, and beside the band the water is calm.
    """
    rng = np.random.default_rng([SEED, 1])
    strokes: Strokes = []
    y, row = 250.0, 0
    while y < LEAF[1] + 30:
        near = (y - 250) / 700
        long, deep = 34 + 118 * near, 7 + 27 * near
        x = -rng.uniform(0, long)
        while x < LEAF[0]:
            reach = long * rng.uniform(0.75, 1.3)
            gust = math.exp(-(((x - 420 - 0.98 * (y - 250)) / (300 + 400 * near)) ** 2))
            lull = 0.17 * math.sin(x / 170 + y / 90) * math.sin(y / 120 - x / 410)
            # The far end of the gust dies out raggedly, and no ripple stands alone.
            edge = float(np.clip(rng.normal(0.42, 0.12), 0.32, 0.7)) + 0.45 * math.exp(-near / 0.07)
            if gust + lull > edge - 0.12 * near:
                lift = 0.25 * deep * math.sin(x / 210 + row * 0.7)
                strokes.append(scale_of_water((x, y + lift, reach), deep, near, rng))
            x += reach
        y += (12 + 40 * near) * rng.uniform(0.85, 1.15)
        row += 1
    return strokes


def scale_of_water(
    at: tuple[float, float, float], deep: float, near: float, rng: np.random.Generator
) -> BrushStroke:
    """One ripple, from `at`'s x and y for its third length: down from a crest and up to the next."""
    x, y, long = at
    deep *= rng.uniform(0.7, 1.2)
    shape = np.array(
        [(0, -0.5), (0.2, 0.12), (rng.uniform(0.4, 0.62), 0.5), (0.84, 0.08), (1, -0.55)]
    )
    line = np.array([x, y]) + shape * (long, deep) + rng.normal(0, 0.05 * deep + 0.4, shape.shape)
    return BrushStroke(
        points=line,
        tuft=Tuft(width_px=(2.6 + 5.0 * near) * rng.uniform(0.8, 1.3), length=1.0, split=0.3),
        dip=Dip(ink=(0.18 + 0.28 * near) * rng.uniform(0.6, 1.35), wet=0.8, carry=40),
        press=(
            (0, rng.uniform(0.7, 1.1)),
            (0.5, rng.uniform(0.25, 0.5)),
            (0.9, rng.uniform(0.4, 1.0)),
            (1, 0.1),
        ),
        seed=int(rng.integers(1 << 30)),
    )


def wide_river() -> Strokes:
    """A river too wide for its far bank: long low swells, and a drift of mist across them."""
    rng = np.random.default_rng([SEED, 2])
    x = np.linspace(-40, 1520, 90)
    strokes: Strokes = []
    y = 170.0
    while y < LEAF[1] + 70:
        near = (y - 170) / 760
        long, rise = 70 + 250 * near, 1.5 + 17 * near
        swell = np.interp(x, np.linspace(-40, 1520, 9), rng.uniform(0.5, 1.5, 9))
        # A crest is narrower than the trough beside it.
        wave = np.abs(np.sin(x / long * math.pi + rng.uniform(0, 6.3))) ** 1.5
        bend = (20 + 90 * near) * ((x - 300) / 1200) ** 2
        line = np.stack([x, y + bend - rise * swell * wave], axis=1)
        for part in clear_of_mist(line, rng):
            strokes += pulled(
                part,
                width_px=2.6 + 4.6 * near,
                tone=0.20 + 0.28 * near,
                seed=SEED,
                gaps=0.5,
                pull_px=260 + 260 * near,
            )
        y += (9 + 44 * near) * rng.uniform(0.75, 1.3)
    return strokes


def clear_of_mist(line: np.ndarray, rng: np.random.Generator) -> list[np.ndarray]:
    """The parts of a river line outside the mist that lies across the middle of the leaf."""
    x, y = line.T
    bank = 470 + 0.10 * (x - 200) + 34 * np.sin(x / 190)
    deep = 96 * np.exp(-(((x - 470) / 560) ** 2)) + rng.normal(0, 14)
    shown = np.abs(y - bank) > deep
    cuts = np.flatnonzero(np.diff(shown.astype(int))) + 1
    parts = zip(np.split(line, cuts), np.split(shown, cuts), strict=True)
    return [part for part, seen in parts if seen[0] and len(part) > 1]


def breaking_waves() -> Strokes:
    """Three waves rearing to the left, the nearest over the others, each with its crest in claws."""
    rng = np.random.default_rng([SEED, 3])
    waves = (
        Wave((545, 232), 1.0, 7.2, 0.66, 13),
        Wave((1105, 262), 0.55, 4.6, 0.36, 8),
        Wave((120, 330), 0.42, 3.6, 0.26, 6),
    )
    strokes: Strokes = []
    nearer = np.full(LEAF[0] + 200, 2.0 * LEAF[1])
    for wave in waves:
        for line, across in wave.lines():
            seen = line[
                line[:, 1] < nearer[np.clip(line[:, 0] + 100, 0, len(nearer) - 1).astype(int)]
            ]
            if len(seen) > 1:
                strokes += pulled(
                    seen,
                    width_px=1.5 * wave.width * (1.15 - 0.5 * across),
                    tone=wave.shade,
                    seed=SEED,
                    gaps=0.35,
                    pull_px=300,
                )
        strokes += claws(wave, rng)
        nearer = np.minimum(nearer, wave.skyline(len(nearer)) - 8)
    return strokes


def whirlpool() -> Strokes:
    """Water going round and down, seen from the side of it, its middle left of the leaf's own.

    All of it lies on five arms that wind inward together, so that every line leads to the middle.
    """
    rng = np.random.default_rng([SEED, 4])
    strokes: Strokes = []
    for arm in range(5):
        begins = 2 * math.pi * (arm + rng.uniform(-0.2, 0.2)) / 5
        for beside in np.cumsum(rng.uniform(0.06, 0.24, 5)):
            turn = begins + np.linspace(0, 19, 420) + beside
            far = 1500 * (1 - 0.5 * beside) * np.exp(-0.19 * (turn - begins))
            line = down_the_hole(far, turn)
            at = rng.integers(0, 50)
            while at < len(turn) - 90:
                long = int(rng.uniform(26, 90))
                near = min(float(far[at]) / 700, 1.0)
                strokes += pulled(
                    line[at : at + long],
                    width_px=(3.8 + 3.6 * near) * rng.uniform(0.6, 1.25),
                    tone=(0.50 - 0.24 * near) * rng.uniform(0.6, 1.3),
                    seed=SEED,
                    gaps=0.2,
                    pull_px=900,
                )
                at += long + int(rng.gamma(1.4, 24))
    return strokes


def down_the_hole(far: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """Places on the whirlpool, by how far from its middle and which way: its middle is sunk."""
    ripple = 1 + 0.02 * np.sin(4 * turn + far / 50)
    x, y = far * ripple * np.cos(turn), 0.44 * far * ripple * np.sin(turn)
    sunk = 52 * np.exp(-far / 120) + 0.04 * far
    return np.stack([570 + x - 0.10 * y, 480 + y + 0.06 * x + sunk], axis=1)


def moonlight() -> Strokes:
    """The moon as one thin ring, and under it the few ripples that catch its light."""
    rng = np.random.default_rng([SEED, 5])
    turn = np.linspace(-2.2, 3.75, 60)
    ring = np.stack([1096 + 66 * np.cos(turn), 196 + 65 * np.sin(turn)], axis=1)
    strokes = pulled(ring, width_px=4.0, tone=0.26, seed=SEED, gaps=0.0, pull_px=900)
    y = 452.0
    while y < LEAF[1] - 30:
        near = (y - 452) / 450
        for _ in range(int(rng.integers(0, 3))):
            x = 1090 - 60 * near + rng.normal(0, 28 + 115 * near)
            long = rng.uniform(0.35, 1.3) * (70 + 170 * near)
            strokes += ripple((x, y, long), 3.0 + 5.2 * near, 0.62 + 0.2 * near, rng)
        if rng.random() < SELDOM:
            x, long = rng.uniform(-60, 760), rng.uniform(160, 480)
            strokes += ripple((x, y, long), 2.4 + 2.2 * near, 0.20, rng)
        y += (13 + 24 * near) * rng.uniform(0.7, 1.5)
    return strokes


def ripple(
    at: tuple[float, float, float], width: float, tone: float, rng: np.random.Generator
) -> Strokes:
    """A low ripple by itself, its middle at `at`'s x and y and its length the third."""
    x, y, long = at
    share = np.linspace(0, 1, 14)
    rise = (2.5 + 0.03 * long) * np.sin(math.pi * share) ** 0.8
    rise += 0.35 * width * np.sin(share * rng.uniform(6, 14) + rng.uniform(0, 6))
    line = np.stack([x + long * (share - 0.5), y - rise], axis=1)
    return pulled(line, width_px=width, tone=tone, seed=SEED, gaps=0.15, pull_px=long * 1.2)


def rapid() -> Strokes:
    """A river falling away to the right, parted by rocks that are only left out."""
    rng = np.random.default_rng([SEED, 6])
    # Each rock is some rounds that lean together, so that none of them is a round.
    rocks: tuple[Rock, ...] = (
        (400, 318, 70), (470, 352, 84), (548, 398, 46), (800, 640, 96), (900, 668, 128),
        (1010, 742, 70), (1240, 356, 52), (1290, 386, 40),
    )  # fmt: skip
    strokes: Strokes = []
    lane, last = -560.0, LEAF[1] + 150
    while lane < last:
        way = [np.array([-60.0, lane])]
        for _ in range(190):
            way.append(way[-1] + 9.0 * current(way[-1], rocks))
        line = np.array(way)
        line[:, 1] += 3.5 * np.sin(line[:, 0] / rng.uniform(34, 60) + lane)
        strokes += pulled(
            line,
            width_px=rng.gamma(9, 0.85),
            tone=tongue,
            seed=SEED,
            gaps=0.6,
            pull_px=300,
        )
        # Lines gather where the water is quick, and leave it bare where it is white.
        lane += rng.uniform(9, 24) if rng.random() < CROWDED else rng.uniform(34, 92)
    for rock in (rocks[2], rocks[5], rocks[7]):
        strokes += foam_below((rock[0], rock[1], 1.6 * rock[2]), rng)
    return strokes


def tongue(x: float, y: float) -> float:
    """How dark the rapid is: one tongue of quick water between its rocks, and grey everywhere else."""
    middle = 262 + 0.40 * x + 26 * math.sin(x / 190)
    return 0.13 + 0.60 * math.exp(-(((y - middle) / 74) ** 2) - ((x - 760) / 620) ** 2)


def current(at: np.ndarray, rocks: tuple[Rock, ...]) -> np.ndarray:
    """The way the water goes at a place: down to the right, and round each rock."""
    way = np.array([0.90, 0.34 + 0.16 * math.sin(at[0] / 260)])
    flow = way.copy()
    for x, y, size in rocks:
        off = (at - (x, y)) * (1.0, 1.25)
        far = max(float(off @ off), 0.7 * size**2)
        flow += size**2 / far * (way - 2 * (way @ off) * off / far)
    return flow / max(float(np.hypot(*flow)), 1e-6)


def foam_below(rock: Rock, rng: np.random.Generator) -> Strokes:
    """Where the parted water meets again behind a rock: a few claws, all leaning downstream."""
    x, y, size = rock
    strokes: Strokes = []
    for away in np.linspace(0.95, 1.9, 3) + rng.normal(0, 0.08, 3):
        side = rng.normal(0, 0.2) * size
        at = x + size * 0.92 * away - 0.36 * side, y + size * 0.40 * away + 0.92 * side
        reach = rng.uniform(0.4, 0.75) * size
        to = at[0] + reach, at[1] + rng.uniform(0.12, 0.3) * reach
        strokes.append(hook(at, to, width_px=8.0, tone=0.42, seed=SEED))
    return strokes


@dataclasses.dataclass(frozen=True)
class Leaf:
    """One leaf of the album: what is on it, how it was cut, and the colour its silk has gone.

    Attributes:
        water: What draws its lines.
        trim: How much wider and higher than the others it was cut, in pixels.
        askew: How far it was pasted off its place.
        tint: The colour of its silk.
    """

    water: Callable[[], Strokes]
    trim: tuple[int, int]
    askew: tuple[int, int]
    tint: str


#: The leaves, in the order they lie.
LEAVES = (
    Leaf(wind_on_still_water, (0, -10), (4, 6), "#d5c5a0"),
    Leaf(wide_river, (-26, 8), (10, -6), "#d0be97"),
    Leaf(breaking_waves, (14, 0), (-6, 0), "#c8b289"),
    Leaf(whirlpool, (-8, -18), (0, 9), "#d2c097"),
    Leaf(moonlight, (-18, 12), (9, -4), "#d3c4a2"),
    Leaf(rapid, (6, -6), (-5, 3), "#c4ad84"),
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the six leaves on their mount, `size` pixels wide; write it and return its path."""
    scale = size / FULL[0]
    mount = InkPage.blank(FULL, scale, seed=SEED, tint="#e8dfcb")
    image = mount.painted()
    for number, leaf in enumerate(LEAVES):
        cut = LEAF[0] + leaf.trim[0], LEAF[1] + leaf.trim[1]
        page = InkPage.blank(cut, scale, seed=SEED + 1 + number, tint=leaf.tint)
        page.lay(leaf.water())
        paste = seal(page, (90, 800), 58, "mountain") if leaf.water is moonlight else None
        x = round((LEFT[number % 2] + leaf.askew[0]) * scale)
        y = round((TOP[number // 2] + leaf.askew[1]) * scale)
        h, w = page.sheet.h, page.sheet.w
        # The silk has a thickness: it throws a thin shadow on the mount, below and to the right.
        thrown = np.zeros(image.shape[:2], np.float32)
        drop = max(round(5 * scale), 1)
        thrown[y + drop : y + h + drop, x + drop : x + w + drop] = 0.30
        image *= 1 - blurred(thrown, 3.5 * scale)[..., None]
        image[y : y + h, x : x + w] = page.painted(paste)
    return mount.save(image, out_dir / "water-studies.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
