"""Bamboo in wind, after Wen Tong and Zheng Xie: a tall hanging scroll, most of it empty.

Three stems: a thick near one that leans out of the sheet and sends a branch back into it, a bowed
one that carries the picture, and a thin pale one behind. A stem is one stroke a joint, and some
joints run dry. A leaf is one stroke, pressed and lifted: it leaves its twig the way the twig grows,
and the wind then takes it, so the leaves of one spray start apart and end alike. The paper is raw
`xuan`, and the ink of a full stroke runs into it.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/bamboo_in_wind.py out/`; it writes `out/bamboo-in-wind.png`.
"""

import dataclasses
import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from ink_page_kit import InkPage, seal
from ink_plants_kit import bamboo_branch, bamboo_node
from ink_strokes_kit import Place, frame, hand_for, pairs, seed_from
from painting_kit import paint_from_command

from pyntpot.ink import INK_TONES, BrushStroke, Dip, Tuft

#: The picture's width, and its full size, in pixels.
SIZE = 1500
FULL = (1500, 3500)
SEED = 8
#: The way the wind carries a leaf's tip, in degrees below the horizontal, to the right.
WIND = 14.0
#: The share of leaves that turn over, and of those that are the last of a brushful.
TURNED, SPENT = 0.3, 0.25
#: The share of the full leaves whose ink turns from dark to grey on the way, and how grey.
THINNED, GREYED = 0.4, 0.36
#: A leaf's breadth beside its spray's widest, by its size, and the blacks a spray is painted in.
BREADTHS, BLACKS = (1.12, 0.66, 0.26), (1.03, 0.80, 0.60)
NEAR, MIDDLE, FAR = INK_TONES["scorched"], INK_TONES["thick"], INK_TONES["pale"]


@dataclasses.dataclass(frozen=True)
class Culm:
    """A stem: its joints from the foot up, its width at the foot and at the top, and its tone."""

    joints: tuple[Place, ...]
    widths: tuple[float, float]
    tone: float


@dataclasses.dataclass(frozen=True)
class Spray:
    """Leaves that grow from one twig.

    Attributes:
        twig: The twig, from the stem out; leaves grow along its last part.
        leaves: Each leaf: the way it sets out in degrees, up being 90, and its length in pixels.
        width: A leaf's width when the brush is pressed right down.
        tone: The ink it was loaded with.
    """

    twig: tuple[Place, ...]
    leaves: tuple[tuple[float, float], ...]
    width: float
    tone: float


NEAR_CULM = Culm(
    ((232, 3590), (205, 3330), (158, 2965), (98, 2540), (28, 2090), (-60, 1660)), (74, 66), 0.50
)
BOWED = Culm(
    (
        (500, 3570), (490, 3365), (487, 3100), (494, 2760), (516, 2390), (556, 2000),
        (620, 1640), (708, 1312), (818, 1040), (940, 836), (1058, 706), (1158, 640),
    ),
    (46, 9),
    0.42,
)  # fmt: skip
PALE = Culm(
    ((655, 3560), (640, 3300), (632, 2990), (640, 2640), (668, 2290), (716, 1970), (790, 1700)),
    (22, 9),
    0.20,
)

SPRAYS = (
    # The branch the near stem sends back over the sheet.
    Spray(
        ((-30, 1660), (64, 1520), (150, 1448), (232, 1420)),
        ((26, 500), (-6, 560), (52, 330), (-34, 420), (-66, 280), (71, 210), (8, 380)),
        56,
        NEAR,
    ),
    Spray(((64, 1520), (92, 1390), (150, 1290)), ((58, 350), (14, 470), (-26, 290)), 48, NEAR),
    # The bowed stem's head, one mass.
    Spray(((1158, 640), (1206, 622)), ((22, 230), (-10, 260), (-44, 170)), 26, NEAR),
    Spray(
        ((940, 836), (970, 690), (1028, 590)),
        ((70, 280), (34, 400), (4, 330), (84, 190)),
        40,
        NEAR,
    ),
    Spray(
        ((818, 1040), (864, 880), (944, 770), (1014, 742)),
        ((30, 450), (-4, 610), (62, 320), (-30, 400), (-58, 290), (10, 330)),
        48,
        NEAR,
    ),
    Spray(
        ((818, 1040), (934, 996), (1030, 1010)),
        ((12, 350), (-24, 410), (-52, 250), (-14, 260)),
        42,
        NEAR,
    ),
    Spray(((708, 1312), (766, 1130), (826, 1040)), ((68, 240), (24, 340)), 36, 0.80),
    # A long way down before the next, and those few.
    Spray(((620, 1640), (724, 1568), (800, 1562)), ((24, 330), (-30, 250)), 32, 0.86),
    Spray(((516, 2390), (566, 2300), (610, 2262)), ((48, 200), (-10, 270)), 28, 0.72),
    # The pale stem's leaves, behind: they hang together.
    Spray(
        ((790, 1700), (840, 1610), (930, 1580)),
        ((50, 270), (14, 430), (-18, 460), (-40, 330), (-62, 240)),
        42,
        FAR,
    ),
    Spray(
        ((716, 1970), (800, 1850), (880, 1800)),
        ((66, 210), (30, 340), (-10, 480), (-34, 300)),
        40,
        0.15,
    ),
    Spray(((668, 2290), (690, 2200), (724, 2150)), ((70, 170), (10, 250)), 28, 0.11),
)
#: A leaf the wind has torn off, from its stalk to its tip.
LOOSE = ((1108, 2452), (1140, 2446), (1236, 2474), (1330, 2540), (1366, 2582))


def culm(stem: Culm) -> list[BrushStroke]:
    """A stem: a stroke a joint, from the foot up, and what marks each joint.

    The brush is loaded afresh every second or third joint, so its tone falls and is made good.
    """
    rng = hand_for("culm", SEED, stem.joints)
    spans = pairs(stem.joints)
    widths = np.linspace(*stem.widths, len(spans))
    strokes: list[BrushStroke] = []
    held, since = 1.0, 0
    for (lower, upper), width in zip(spans, widths, strict=True):
        if since == 0:
            held, since = rng.uniform(1.15, 1.45), int(rng.integers(2, 4))
        strokes.append(joint(lower, upper, float(width), stem.tone * held, rng))
        held, since = held * rng.uniform(0.60, 0.74), since - 1
    marks = rng.permutation(np.arange(len(spans) - 1) % 3)
    for (_, at), (_, beyond), width, mark in zip(
        spans[:-1], spans[1:], widths[1:], marks, strict=True
    ):
        strokes += node(at, beyond, float(width), stem.tone, int(mark))
    return strokes


def joint(
    lower: np.ndarray, upper: np.ndarray, width: float, tone: float, rng: np.random.Generator
) -> BrushStroke:
    """One joint of a stem, in one stroke; the paler it is, the less water is left in the brush."""
    along, across, length = frame(lower, upper)
    start = lower + rng.uniform(0.1, 0.3) * width * along
    end = upper - rng.uniform(0.25, 0.6) * width * along
    bow = rng.normal(0.0, 0.010) * length * across
    thirds = [start + (end - start) * share + bow for share in (0.33, 0.66)]
    return BrushStroke(
        points=np.array([start, *thirds, end]),
        tuft=Tuft(width_px=width, length=0.25, split=rng.uniform(0.1, 0.6), grain=0.2),
        dip=Dip(
            ink=min(tone, 0.93),
            belly=min(tone * rng.uniform(0.8, 1.5), 0.93),
            edge=rng.uniform(-0.1, 0.5),
            wet=rng.uniform(0.45, 0.95),
            carry=length / width * rng.uniform(0.9, 2.6),
            ends=rng.uniform(-0.45, 0.3),
        ),
        press=(
            (0, 1.05),
            (0.1, 0.97),
            (rng.uniform(0.4, 0.6), rng.uniform(0.80, 0.93)),
            (0.9, 0.97),
            (1, 1.08),
        ),
        speed=((0, 0.2), (0.5, 0.55), (1, 0.2)),
        lean=rng.uniform(-0.25, 0.25),
        seed=seed_from(rng),
    )


def node(
    at: np.ndarray, beyond: np.ndarray, width: float, tone: float, mark: int
) -> list[BrushStroke]:
    """What marks a joint: nothing but the gap, one short stroke to a side, or the whole bar."""
    if mark == 0:
        return []
    rng = hand_for("node", SEED, np.array([at]))
    dark = min(tone * rng.uniform(1.2, 2.0), 0.93)
    if mark == 1:
        here, there = ((float(x), float(y)) for x, y in (at, beyond))
        return bamboo_node(
            here, there, width_px=width * rng.uniform(0.86, 1.0), tone=dark, seed=SEED
        )
    along, across, _ = frame(at, beyond)
    side = rng.choice((-1.0, 1.0))
    spots = [(-0.62, rng.uniform(0.0, 0.16)), (-0.1, -0.08), (rng.uniform(0.1, 0.45), -0.02)]
    return [
        BrushStroke(
            points=np.array([at + width * (side * x * across + y * along) for x, y in spots]),
            tuft=Tuft(width_px=width * rng.uniform(0.12, 0.22), split=0.4),
            dip=Dip(ink=dark, wet=0.8, carry=12),
            press=((0, 0.9), (0.4, 0.55), (1, 0.08)),
            seed=seed_from(rng),
        )
    ]


def leaf(base: np.ndarray, sets_out: float, length: float, spray: Spray, size: int) -> BrushStroke:
    """One leaf: from its twig the way it grows, then taken by the wind, pressed and lifted.

    `size` is 0 for a full press, 1 for a middling one, 2 for a thread.
    """
    rng = hand_for("leaf", SEED + 360 + round(sets_out), np.array([base]))
    # The wind turns a leaf most of the way, and never quite alike.
    blown = math.radians(WIND - 0.42 * sets_out + rng.normal(0.0, 6.0))
    grown = -math.radians(sets_out)
    out = np.array([math.cos(grown), math.sin(grown)])
    away = np.array([math.cos(blown), math.sin(blown)])
    knee = base + 0.30 * length * out
    points = [base, base + 0.14 * length * out, knee + 0.05 * length * away]
    points += [knee + 0.36 * length * away, knee + 0.70 * length * away]
    widest = rng.uniform(0.40, 0.60)
    press = [(0, 0.10), (0.10, rng.uniform(0.12, 0.24)), (widest, rng.uniform(0.75, 1.05))]
    if rng.random() < TURNED:
        # The leaf turns over: the brush lifts at the turn and is pressed again.
        press += [(widest + 0.16, rng.uniform(0.35, 0.5)), (widest + 0.27, rng.uniform(0.55, 0.75))]
    press += [(0.93, rng.uniform(0.18, 0.34)), (1, 0.03)]
    spent = rng.random() < SPENT
    tone = min(spray.tone * float(rng.choice(BLACKS)), 1.0)
    return BrushStroke(
        points=np.array(points),
        tuft=Tuft(
            width_px=spray.width * BREADTHS[size] * rng.uniform(0.85, 1.15),
            split=rng.uniform(0.2, 0.6),
        ),
        dip=Dip(
            ink=tone,
            belly=tone * rng.uniform(0.6, 1.0),
            edge=rng.uniform(-0.25, 0.25),
            wet=rng.uniform(0.55, 0.7) if spent else rng.uniform(0.85, 1.0),
            carry=rng.uniform(9, 14) if spent else rng.uniform(24, 45),
        ),
        press=press,
        lean=rng.uniform(-0.3, 0.3),
        speed=((0, 0.2), (0.6, 0.4), (1, 0.9)),
        seed=seed_from(rng),
    )


def sprayed(spray: Spray) -> tuple[list[BrushStroke], list[BrushStroke]]:
    """A twig and its leaves, and apart from them the leaves whose ink thins as they go.

    A spray has leaves of every breadth, and a few short ones broken by the wind that cross the rest.
    """
    rng = hand_for("spray", SEED, spray.twig)
    twig = np.asarray(spray.twig, float)
    tone = min(spray.tone * 1.05, 0.93)
    whole = bamboo_branch(twig, width_px=0.16 * spray.width + 1.5, tone=tone, seed=SEED)
    fading = []
    count = len(spray.leaves)
    sizes = [0, *rng.permutation([0, 1, 1, 2, 0, 1, 2])[: count - 1]]
    order = np.argsort([abs(way) for way, _ in spray.leaves])
    for back, which, size in zip(np.linspace(0, 1.35, count), order, sizes, strict=True):
        way, length = spray.leaves[which]
        length *= (1.0, 0.92, 0.7)[size]
        one = leaf(along_twig(twig, back), way, length, spray, int(size))
        (fading if size == 0 and rng.random() < THINNED else whole).append(one)
    for _ in range(int(rng.integers(1, 2 + count // 2))):
        base = along_twig(twig, rng.uniform(0.0, 1.6))
        way = rng.uniform(-75, 80)
        broken = spray.width * rng.uniform(2.2, 4.6)
        whole.append(leaf(base, way, broken, spray, int(rng.choice((1, 2, 2)))))
    return whole, fading


def along_twig(twig: np.ndarray, back: float) -> np.ndarray:
    """A place on a twig, so many of its last joints back from its end."""
    steps = np.arange(len(twig), dtype=float)
    at = max(steps[-1] - back, 0.35)
    return np.array([np.interp(at, steps, axis) for axis in twig.T])


def torn_leaf(points: Sequence[Place]) -> BrushStroke:
    """A leaf in the air, its stalk first."""
    return BrushStroke(
        points=np.asarray(points, float),
        tuft=Tuft(width_px=34, split=0.45),
        dip=Dip(ink=0.70, belly=0.5, edge=0.2, wet=0.75, carry=11),
        press=((0, 0.1), (0.13, 0.12), (0.45, 0.95), (0.7, 0.6), (1, 0.03)),
        speed=0.7,
        seed=SEED,
    )


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the bamboo `size` pixels wide, write it into `out_dir` and return its path."""
    page = InkPage.blank(FULL, size / FULL[0], seed=SEED, tint="#e2d5bb", kind="xuan")
    # Far and near go down apart, so that wet black never runs into wet grey.
    pale, black, fading = culm(PALE), [*culm(BOWED), *culm(NEAR_CULM), torn_leaf(LOOSE)], []
    for spray in SPRAYS:
        whole, spent = sprayed(spray)
        (pale if spray.tone < MIDDLE else black).extend(whole)
        fading += spent
    page.soak(pale, water=0.5)
    page.soak(black, water=0.5)
    for stroke in fading:
        page.lay_fading(stroke, GREYED)
    return page.write(out_dir / "bamboo-in-wind.png", seal(page, (1330, 3180), 74, "leaf"))


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
