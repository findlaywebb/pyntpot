"""Fourteen radiolarians for the plate after Haeckel: how each is built, how large it is and where it lies.

Each is built by the rule of its kind and then disturbed: pores pushed off their places, spines of unequal length and a
little bent, one globe broken open. They are likenesses of genera Haeckel drew, and copy no figure of his.

It is a table for `radiolaria.py`, not a picture. Lengths are in full-size pixels.
"""

import dataclasses
import math
from collections.abc import Sequence

import numpy as np
from lattice_kit import Bell, Shape, Skin, Stand, Tube, ball, spine, spread

type Part = Skin | Tube


@dataclasses.dataclass(frozen=True, eq=False)
class Form:
    """One of them: its genus, its parts, where it stands, half the side of its window, and the tint of each tag."""

    name: str
    parts: Sequence[Part]
    stand: Stand
    half: tuple[float, float]
    tints: dict[int, tuple[str, float]] = dataclasses.field(default_factory=dict)


def _way(lift: float, turn: float) -> np.ndarray:
    """A direction by its height over the middle and its turn, in degrees."""
    a, b = math.radians(lift), math.radians(turn)
    return np.array([math.cos(a) * math.cos(b), math.sin(a), math.cos(a) * math.sin(b)])


def spines(
    ways: np.ndarray, reach: tuple[float, float], width: float, seed: int, *, blades: int = 3
) -> list[Tube]:
    """Spines along the ways from one distance to another, no two quite of a length or quite straight."""
    rng = np.random.default_rng(seed)
    out = []
    for way in ways:
        start, end = way * reach[0], way * reach[1] * rng.uniform(0.86, 1.10)
        bow = rng.normal(0, 0.022, 3) * np.linalg.norm(end - start)
        end = end + rng.normal(0, 0.03, 3) * reach[1]
        out.append(spine(start, end, width * rng.uniform(0.85, 1.15), bow=bow, blades=blades))
    return out


SIX = np.array([_way(4, -3), _way(-3, 92), _way(2, 183), _way(-4, 268), _way(87, 10), _way(-88, 0)])


#: The way the broken side of the great globe faces the eye, how near to it a pore is gone, and how far out from the
#: middle of a flat form its pores are laid last.
BREAK, OPEN, MIDDLE = np.array([0.30, 0.42, 0.86]), 0.86, 0.25


def hexacontium() -> Form:
    """Three globes one in another, on six great spines, the outermost broken open."""
    out, mid, core = spread(210, 0.05, 1), spread(96, 0.06, 2), spread(34, 0.07, 3)
    stand = Stand(x=1240, y=1500, yaw=24, tip=-17, roll=9)
    seen_at = out @ stand.turn.T
    open_ = np.flatnonzero(seen_at @ BREAK > OPEN)
    outer = dataclasses.replace(ball(430, out, bar=11), broken=open_, wide=0.86)
    nodes = spread(70, 0.12, 4)
    small = [w for w in nodes if (w @ stand.turn.T) @ BREAK < OPEN - 0.06]
    parts = [
        outer,
        dataclasses.replace(ball(222, mid, bar=8.5), tag=1),
        dataclasses.replace(ball(92, core, bar=7), tag=2),
        *spines(SIX, (90, 800), 27, 5),
        *spines(np.array(small), (428, 535), 7, 6, blades=0),
    ]
    tints = {2: ("burnt_sienna", 0.55), 1: ("yellow_ochre", 0.34)}
    return Form("Hexacontium", parts, stand, (860, 860), tints)


def podocyrtis() -> Form:
    """A helmet, a chest and a skirt, with a horn above and three feet."""
    knots = [(0, 14), (30, 52), (76, 62), (104, 48), (170, 126), (268, 186), (300, 172), (352, 208)]
    bell = Bell([*knots, (470, 214), (560, 176)], [(0, 9), (104, 11), (300, 22), (560, 26)])
    parts = [bell.skin(bar=7.5, uneven=0.055, seed=11, wide=0.80)]
    parts.append(spine(np.array([4.0, 12, 0]), np.array([-16.0, -210, 10]), 17))
    for n, turn in enumerate((78, 197, 322)):
        a = math.radians(turn)
        out = np.array([math.cos(a), 0, math.sin(a)])
        foot = out * (250 + 26 * n) + np.array([0, 850.0 - 34 * n, 0])
        parts.append(spine(out * 168 + np.array([0, 545.0, 0]), foot, 21, bow=out * 52))
    parts.append(_hoop(172, 556, 9))
    return Form("Podocyrtis", parts, Stand(x=2090, y=430, size=1.06, tip=-12, roll=7), (470, 940))


def _hoop(radius: float, down: float, thick: float, tag: int = 3) -> Tube:
    """A ring about the upright axis."""
    a = np.linspace(0, 2 * np.pi, 120)
    line = np.stack([radius * np.cos(a), np.full_like(a, down), radius * np.sin(a)], 1)
    return Tube(line, np.full(len(a), thick), 0, tag)


def eucyrtidium() -> Form:
    """A cone in seven joints, open below."""
    joints: list[tuple[float, float]] = [(0, 10), (26, 34), (58, 38), (76, 30)]
    y = 76.0
    for n, (deep, broad) in enumerate(
        ((74, 74), (84, 112), (92, 136), (96, 142), (92, 126), (76, 96))
    ):
        joints += [(y + deep * 0.52, broad), (y + deep, broad * (0.86 - 0.02 * n))]
        y += deep
    bell = Bell(joints, [(0, 8), (76, 10), (240, 21), (y, 23)])
    parts = [bell.skin(bar=6.2, uneven=0.05, seed=21, wide=0.74)]
    parts.append(spine(np.array([0.0, 8, 0]), np.array([22.0, -120, 0]), 10))
    return Form("Eucyrtidium", parts, Stand(x=520, y=330, size=1.12, tip=-14, roll=-13), (400, 720))


def _star(arms: int, waist: float, thick: float) -> Shape:
    """A globe pressed flat and drawn out into arms that widen to their ends."""

    def shape(unit: np.ndarray) -> np.ndarray:
        turn = np.arctan2(unit[..., 1], unit[..., 0])
        flat = np.hypot(unit[..., 0], unit[..., 1])
        off = np.abs((turn * arms / (2 * np.pi)) % 1 - 0.5) * 2
        reach = waist + (1 - waist) * np.clip(1.32 * off**2.6, 0, 1) ** 0.8
        lift = unit[..., 2] * (thick + 0.05 * np.cos(9 * flat * reach * 3.4))
        return np.stack([unit[..., 0] * reach, unit[..., 1] * reach, lift], -1)

    return shape


def dictyastrum() -> Form:
    """A flat star of three arms, of rings of small chambers."""
    shape = _star(3, 0.22, 0.13)
    parts: list[Part] = [
        dataclasses.replace(ball(370, _even(shape, 640, 31), bar=6.4, shape=shape), wide=0.72)
    ]
    for k in range(3):
        a = 2 * np.pi * k / 3 + 0.03 * k
        way = np.array([math.cos(a), math.sin(a), 0.02])
        parts += spines(way[None], (350, 470), 9, 32 + k)
    parts.append(dataclasses.replace(ball(62, spread(40, 0.05, 36), bar=6), tag=2))
    stand = Stand(x=2020, y=2520, size=1.22, yaw=14, tip=18, roll=-22)
    return Form("Dictyastrum", parts, stand, (520, 520), {2: ("raw_sienna", 0.42)})


def _even(shape: Shape, count: int, seed: int) -> np.ndarray:
    """Points of a globe that `shape` will leave evenly far apart."""
    rng = np.random.default_rng(seed)
    many = spread(1500, 0.02, seed)
    placed = shape(many)
    kept: list[int] = []
    gap = 1.9 * math.sqrt(1.0 / count)
    for n in np.argsort(rng.uniform(size=len(many)) + 2.0 * (np.hypot(*placed.T[:2]) > MIDDLE)):
        if not kept or np.linalg.norm(placed[kept] - placed[n], axis=1).min() > gap:
            kept.append(int(n))
    return many[kept]


def acanthometra() -> Form:
    """Twenty spines, set by Mueller's law: five rings of four, each ring turned from the last."""
    rings = ((0, 0), (31, 45), (-31, 45), (61, 0), (-61, 0))
    ways = np.array([_way(lift, turn + 90 * k) for lift, turn in rings for k in range(4)])
    parts = [
        *spines(ways, (0, 345), 13, 41, blades=4),
        dataclasses.replace(ball(118, spread(72, 0.05, 42), bar=8.5), wide=0.8),
        dataclasses.replace(ball(58, spread(26, 0.05, 43), bar=8), tag=2),
    ]
    stand = Stand(x=560, y=2430, size=1.08, yaw=20, tip=-16, roll=6)
    return Form("Acanthometra", parts, stand, (430, 430), {2: ("perylene_maroon", 0.40)})


def saturnalis() -> Form:
    """A small globe held by two spines in a ring with teeth."""
    a = np.linspace(0, 2 * np.pi, 160)
    ring = np.stack([262 * np.cos(a), 196 * np.sin(a) + 9 * np.cos(2 * a), 5 * np.sin(3 * a)], 1)
    parts = [Tube(ring, 9.5 + 2.2 * np.sin(5 * a + 1), 0)]
    parts.append(ball(84, spread(86, 0.05, 51), bar=5.4))
    parts.append(dataclasses.replace(ball(40, spread(26, 0.05, 52), bar=5), tag=2))
    parts += [
        spine(np.array([s * 262.0, 0, 0]), np.array([s * 30.0, 4 * s, 0]), 10) for s in (-1, 1)
    ]
    rng = np.random.default_rng(53)
    for k in range(18):
        b = 2 * np.pi * (k + rng.uniform(-0.16, 0.16)) / 18
        at = np.array([262 * math.cos(b), 196 * math.sin(b) + 9 * math.cos(2 * b), 0])
        out = np.array([math.cos(b) / 262, math.sin(b) / 196, 0])
        parts.append(spine(at, at + out / np.linalg.norm(out) * rng.uniform(34, 58), 7, blades=0))
    stand = Stand(x=1240, y=440, size=1.05, yaw=24, tip=22, roll=-9)
    return Form("Saturnalis", parts, stand, (370, 320), {2: ("burnt_sienna", 0.34)})


def heliodiscus() -> Form:
    """A lens with a boss, and rays from its rim."""

    def lens(unit: np.ndarray) -> np.ndarray:
        flat = np.hypot(unit[..., 0], unit[..., 1])
        lift = unit[..., 2] * (0.20 + 0.16 * np.exp(-((flat / 0.42) ** 2)))
        return np.stack([unit[..., 0], unit[..., 1], lift], -1)

    parts: list[Part] = [
        dataclasses.replace(ball(205, _even(lens, 330, 61), bar=5.6, shape=lens), wide=0.76)
    ]
    rng = np.random.default_rng(62)
    turns = 2 * np.pi * (np.arange(13) + rng.uniform(-0.17, 0.17, 13)) / 13
    ways = np.stack([np.cos(turns), np.sin(turns), 0 * turns], 1)
    parts += spines(ways, (196, 330), 13, 63)
    stand = Stand(x=1290, y=2700, size=1.08, yaw=-24, tip=20, roll=12)
    return Form("Heliodiscus", parts, stand, (400, 400))


def calocyclas() -> Form:
    """A bell with a fringe of long flat teeth."""
    knots = [(0, 12), (24, 40), (60, 46), (80, 38), (130, 104), (190, 122), (214, 112), (300, 118)]
    bell = Bell(knots, [(0, 8), (80, 11), (190, 19), (300, 20)])
    parts: list[Part] = [bell.skin(bar=6, uneven=0.05, seed=71, wide=0.8)]
    parts.append(spine(np.array([0.0, 8, 0]), np.array([8.0, -150, 0]), 11))
    rng = np.random.default_rng(72)
    for k in range(15):
        a = 2 * np.pi * (k + rng.uniform(-0.1, 0.1)) / 15
        out = np.array([math.cos(a), 0, math.sin(a)])
        end = out * 132 + np.array([0, 300 + rng.uniform(120, 172), 0])
        parts.append(spine(out * 116 + np.array([0, 294.0, 0]), end, 11, bow=out * 9, blades=0))
    parts.append(_hoop(117, 298, 7.5))
    return Form("Calocyclas", parts, Stand(x=2290, y=1530, size=1.28, tip=-13, roll=11), (300, 560))


def cyrtocalpis() -> Form:
    """A flask with a narrow mouth."""
    knots = [(0, 12), (40, 66), (120, 112), (200, 118), (270, 84), (312, 50), (330, 54)]
    bell = Bell(knots, [(0, 8), (120, 17), (330, 17)])
    parts = [bell.skin(bar=6.2, uneven=0.07, seed=81, wide=0.76), _hoop(54, 330, 7)]
    parts.append(spine(np.array([0.0, 8, 0]), np.array([-20.0, -84, 0]), 9))
    return Form("Cyrtocalpis", parts, Stand(x=385, y=1270, size=1.15, tip=-20, roll=16), (210, 420))


def actinomma() -> Form:
    """A small globe, thick with bristles."""
    parts: list[Part] = [ball(112, spread(74, 0.06, 91), bar=6.6)]
    parts.append(dataclasses.replace(ball(52, spread(30, 0.05, 92), bar=6), tag=1))
    parts += spines(spread(46, 0.1, 93), (108, 196), 6.5, 94, blades=0)
    stand = Stand(x=365, y=1900, size=1.0, yaw=30, tip=24)
    return Form("Actinomma", parts, stand, (240, 240), {1: ("yellow_ochre", 0.34)})


def dictyophimus() -> Form:
    """A small tent on three long legs."""
    bell = Bell([(0, 10), (26, 36), (54, 36), (72, 32), (170, 128)], [(0, 8), (72, 10), (170, 21)])
    parts: list[Part] = [bell.skin(bar=5.6, uneven=0.05, seed=101, wide=0.82)]
    parts.append(spine(np.array([0.0, 6, 0]), np.array([10.0, -110, 0]), 9))
    for n, turn in enumerate((65, 190, 305)):
        a = math.radians(turn)
        out = np.array([math.cos(a), 0, math.sin(a)])
        start, end = out * 34 + np.array([0, 60.0, 0]), out * 240 + np.array([0, 330.0 - 20 * n, 0])
        parts.append(spine(start, end, 12, bow=out * 26))
    return Form(
        "Dictyophimus", parts, Stand(x=1650, y=2800, size=1.12, tip=-15, roll=-9), (330, 430)
    )


def stauralastrum() -> Form:
    """A cross of four arms."""
    shape = _star(4, 0.24, 0.12)
    parts = [dataclasses.replace(ball(190, _even(shape, 300, 111), bar=5, shape=shape), wide=0.72)]
    stand = Stand(x=830, y=3010, size=1.25, yaw=-10, tip=24, roll=20)
    return Form("Stauralastrum", parts, stand, (240, 240))


def haliomma() -> Form:
    """A globe with a smaller inside it."""
    parts: list[Part] = [ball(96, spread(64, 0.06, 121), bar=6)]
    parts.append(dataclasses.replace(ball(44, spread(26, 0.05, 122), bar=5.5), tag=2))
    parts += spines(spread(9, 0.2, 123), (92, 150), 9, 124)
    stand = Stand(x=1650, y=720, size=1.15, yaw=12, tip=30)
    return Form("Haliomma", parts, stand, (190, 190), {2: ("perylene_maroon", 0.36)})


def lithocampe() -> Form:
    """A little spindle of four joints."""
    knots = [
        (0, 8),
        (18, 26),
        (40, 24),
        (70, 50),
        (92, 44),
        (124, 62),
        (150, 52),
        (182, 56),
        (214, 30),
    ]
    parts = [
        Bell(knots, [(0, 7), (70, 13), (214, 14)]).skin(bar=4.6, uneven=0.06, seed=131, wide=0.72)
    ]
    return Form("Lithocampe", parts, Stand(x=1010, y=690, size=1.45, tip=-16, roll=28), (150, 260))


BUILT = (
    hexacontium, podocyrtis, eucyrtidium, dictyastrum, acanthometra, saturnalis, heliodiscus,
    calocyclas, cyrtocalpis, actinomma, dictyophimus, stauralastrum, haliomma, lithocampe,
)  # fmt: skip
