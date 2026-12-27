"""The plants an ink painter practises: bamboo, orchid, plum and pine, in soft brush strokes.

Every function says where a part goes, how wide it is and in what tone, and returns the list of
`BrushStroke` that draws it, in full-size pixels, as those of `ink_strokes_kit.py` do; lay them
with its `to_scale`. No two parts are twins, and moving one leaves the others as they were.

It is a helper, not a picture. A picture copied elsewhere needs it and `ink_strokes_kit.py`.
"""

import math

import numpy as np
from ink_strokes_kit import Place, Places, density, frame, hand_for, pairs, seed_from

from pyntpot.ink import BrushStroke, Dip, Tuft

#: One node in this many has lost each of its two ticks.
_NODES_A_LOST_TICK = 10
#: How far to each side of the middle a fan of pine needles opens, in radians.
_FAN = 1.25


def bamboo_stem(
    joints: Places, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A stem of bamboo: a stroke from each joint to the next, stopping short of both.

    Each is a little wider at its ends than between them, darker at one edge, and pale where the
    brush landed and left.
    """
    rng = hand_for("bamboo_stem", seed, joints)
    strokes = []
    for lower, upper in pairs(joints):
        along, across, length = frame(lower, upper)
        start = lower + 0.23 * width_px * along
        end = upper - 0.49 * width_px * along
        bow = rng.normal(0.0, 0.012) * length * across
        thirds = [start + (end - start) * share + bow for share in (0.33, 0.66)]
        strokes.append(
            BrushStroke(
                points=np.array([start, *thirds, end]),
                tuft=Tuft(width_px=width_px, length=0.22, split=0.08),
                dip=Dip(
                    ink=density(tone * rng.uniform(0.9, 1.1)),
                    belly=density(tone * rng.uniform(1.0, 1.25)),
                    edge=rng.uniform(0.1, 0.35),
                    wet=0.8,
                    ends=-0.5,
                ),
                press=((0, 1.04), (0.12, 0.97), (0.5, 0.91), (0.88, 0.97), (1, 1.05)),
                speed=0.35,
                seed=seed_from(rng),
            )
        )
    return strokes


def bamboo_node(
    at: Place, toward: Place, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """The mark at a joint: a bar turned up at its ends, and a tick above each end.

    `toward` is a place further up the stem, and `width_px` is the stem's width. Every node has a
    slope, a thickness and ticks of its own, and now and then one tick is missing.
    """
    rng = hand_for("bamboo_node", seed, [at])
    along, across, _ = frame(np.asarray(at, float), np.asarray(toward, float))

    def spot(side: float, up: float, loose: float = 0.03) -> np.ndarray:
        """A place by half widths across the stem and along it, as near as a hand gets."""
        side, up = side + rng.normal(0.0, loose), up + rng.normal(0.0, 0.03)
        return np.asarray(at, float) + width_px / 2 * (side * across + up * along)

    def touch(spots: list[np.ndarray], press: Places, share: float) -> BrushStroke:
        """One stroke of the small brush a node is written with."""
        return BrushStroke(
            points=np.array(spots),
            tuft=Tuft(width_px=width_px * share, length=0.9, split=0.45),
            dip=Dip(ink=density(tone), belly=density(0.95 * tone), wet=0.95, carry=16),
            press=press,
            speed=0.5,
            seed=seed_from(rng),
        )

    left, right = rng.uniform(0.7, 1.3, 2)
    middle = [spot(-1.12, 0.02), spot(-0.6, -0.14), spot(0, -0.17), spot(0.62, -0.12)]
    bar = [spot(-1.32, 0.3 * left, 0.06), *middle, spot(1.1, 0.06), spot(1.34, 0.12 * right, 0.06)]
    waist = rng.uniform(0.22, 0.42)
    ends = rng.uniform(0.7, 1.0, 2)
    strokes = [
        touch(
            bar,
            (
                (0, 0.15),
                (0.12, ends[0]),
                (0.3, 0.5),
                (0.52, waist),
                (0.72, 0.5),
                (0.9, ends[1]),
                (1, 0.55),
            ),
            0.24,
        )
    ]
    lost = int(rng.integers(0, _NODES_A_LOST_TICK))
    if lost != 0:
        tick = [spot(-0.84, 0.62 * left, 0.08), spot(-0.86, 0.36), spot(-1.02, 0.16)]
        strokes.append(touch(tick, ((0, 0.35), (0.45, 1), (1, 0.5)), rng.uniform(0.17, 0.26)))
    if lost != 1:
        tick = [spot(0.8, 0.74 * right, 0.08), spot(0.88, 0.4), spot(1.08, 0.16)]
        strokes.append(touch(tick, ((0, 0.4), (0.5, 1), (1, 0.6)), rng.uniform(0.17, 0.27)))
    return strokes


def bamboo_leaf(
    base: Place, tip: Place, *, width_px: float, tone: float, bend: float = 0.0, seed: int = 0
) -> list[BrushStroke]:
    """A leaf of bamboo in one stroke, pressed to its widest short of half way and lifted to a hair.

    `bend` bows it to the right of the way it grows, as a share of its length; under 0, to the left.
    """
    rng = hand_for("bamboo_leaf", seed, [base])
    along, across, length = frame(np.asarray(base, float), np.asarray(tip, float))
    share = np.array([0.0, 0.2, 0.5, 0.8, 1.0])
    bow = bend * np.sin(math.pi * share)
    points = np.asarray(base, float) + length * (share[:, None] * along + bow[:, None] * across)
    widest = rng.uniform(0.36, 0.5)
    return [
        BrushStroke(
            points=points,
            tuft=Tuft(width_px=width_px, length=1.0, split=0.4),
            dip=Dip(
                ink=density(tone),
                belly=density(tone * rng.uniform(0.86, 1)),
                carry=rng.uniform(10, 24),
            ),
            press=(
                (0, 0.16),
                (0.07, 0.3),
                (0.2, 0.72),
                (widest, 1),
                (0.7, 0.8),
                (0.9, 0.36),
                (1, 0.05),
            ),
            speed=((0, 0.25), (0.6, 0.5), (1, 0.95)),
            seed=seed_from(rng),
        )
    ]


def bamboo_branch(
    points: Places, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A twig of bamboo: a stroke between each two points, pressed at both ends, each finer."""
    rng = hand_for("bamboo_branch", seed, points)
    return [
        BrushStroke(
            points=np.array(
                [lower, (lower + upper) / 2 + rng.normal(0.0, 0.08 * width_px, 2), upper]
            ),
            tuft=Tuft(width_px=width_px * 0.88**number, length=0.8, split=0.4),
            dip=Dip(ink=density(tone), wet=0.8, carry=30),
            press=((0, 0.85), (0.2, 0.6), (0.8, 0.55), (1, 0.95)),
            seed=seed_from(rng),
        )
        for number, (lower, upper) in enumerate(pairs(points))
    ]


def orchid_leaf(
    points: Places, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A blade of an orchid in one long stroke, pressed and lifted twice, so that it turns over."""
    rng = hand_for("orchid_leaf", seed, points)
    turn = rng.uniform(0.42, 0.56)
    first, second = rng.uniform(0.75, 1.0), rng.uniform(0.6, 0.9)
    return [
        BrushStroke(
            points=np.asarray(points, float),
            tuft=Tuft(width_px=width_px, length=1.2, split=0.3),
            dip=Dip(
                ink=density(tone), belly=density(tone * rng.uniform(0.8, 1)), wet=0.9, carry=45
            ),
            press=(
                (0, 0.3),
                (0.05, 0.42),
                (turn / 2, first),
                (turn, rng.uniform(0.14, 0.26)),
                (turn + 0.17, second),
                (0.88, 0.24),
                (1, 0.03),
            ),
            speed=((0, 0.35), (0.6, 0.55), (1, 0.95)),
            seed=seed_from(rng),
        )
    ]


def plum_branch(
    points: Places, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A bough of plum: the brush half dry and leaning, stopped and pressed at every turn.

    It is a stroke from each point to the next, each begun inside the last, so its turns are angles.
    It narrows to a third of its width by the end.
    """
    rng = hand_for("plum_branch", seed, points)
    spans = pairs(points)
    strokes = []
    for number, (lower, upper) in enumerate(spans):
        along, across, length = frame(lower, upper)
        narrow = 1.0 - 0.66 * number / max(len(spans) - 1, 1)
        width = width_px * narrow
        sway = rng.normal(0.0, 0.03, 2) * length
        thirds = [
            lower + length * share * along + off * across
            for share, off in zip((0.35, 0.7), sway, strict=True)
        ]
        strokes.append(
            BrushStroke(
                points=np.array([lower, *thirds, upper]),
                tuft=Tuft(width_px=width, length=0.9, split=0.7, grain=0.3),
                dip=Dip(
                    ink=density(tone),
                    belly=density(tone * rng.uniform(0.45, 0.8)),
                    wet=rng.uniform(0.35, 0.6),
                    carry=max(rng.uniform(5, 9), 1.3 * length / width),
                ),
                press=(
                    (0, 0.8),
                    (0.15, 0.95),
                    (0.5, rng.uniform(0.55, 0.75)),
                    (0.9, 0.8),
                    (1, 0.7),
                ),
                lean=float(rng.choice((-1.0, 1.0)) * rng.uniform(0.2, 0.5)),
                speed=((0, 0.2), (0.5, 0.8), (1, 0.3)),
                hidden=(number > 0, number < len(spans) - 1),
                seed=seed_from(rng),
            )
        )
    return strokes


def plum_petal(
    base: Place, tip: Place, *, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A petal of plum blossom in outline: a line up each side from its base, heaviest at the turn.

    `width_px` is the line's width. The petal is as broad as it is long.
    """
    rng = hand_for("plum_petal", seed, [base])
    along, across, length = frame(np.asarray(base, float), np.asarray(tip, float))
    strokes = []
    for side in (-1.0, 1.0):
        broad = side * rng.uniform(0.44, 0.56)
        shape = [
            (0.03, 0.05),
            (0.58 * broad, 0.3),
            (broad, 0.66),
            (0.62 * broad, 0.97),
            (-0.03 * side, 0.96),
        ]
        loose = rng.normal(0.0, 0.015, (len(shape), 2))
        places = [length * (x * across + y * along) for x, y in np.array(shape) + loose]
        strokes.append(
            BrushStroke(
                points=np.asarray(base, float) + np.array(places),
                tuft=Tuft(width_px=width_px, length=1.1, split=0.2),
                dip=Dip(ink=density(tone), wet=0.9, carry=60),
                press=(
                    (0, 0.25),
                    (0.3, 0.5),
                    (rng.uniform(0.55, 0.75), 1),
                    (0.88, 0.45),
                    (1, 0.12),
                ),
                seed=seed_from(rng),
            )
        )
    return strokes


def pine_needles(
    at: Place, toward: Place, *, count: int, width_px: float, tone: float, seed: int = 0
) -> list[BrushStroke]:
    """A tuft of pine needles: a fan opened about the way to `toward`, pressed at its root.

    The middle ones are as long as the way there, and those at the sides a little shorter.
    """
    rng = hand_for("pine_needles", seed, [at])
    root = np.asarray(at, float)
    along, _, length = frame(root, np.asarray(toward, float))
    middle = math.atan2(along[1], along[0])
    strokes = []
    for place in np.linspace(-1.0, 1.0, count):
        angle = middle + _FAN * place + rng.normal(0.0, 0.9 * _FAN / count)
        reach = length * (1 - 0.22 * place**2) * rng.uniform(0.86, 1.06)
        way = np.array([math.cos(angle), math.sin(angle)])
        side = np.array([-way[1], way[0]]) * reach * rng.normal(0.05 * place, 0.02)
        start = root + rng.normal(0.0, 0.6 * width_px, 2)
        strokes.append(
            BrushStroke(
                points=np.array([start, start + way * reach / 2 + side, start + way * reach]),
                tuft=Tuft(width_px=width_px, length=1.0, split=0.2),
                dip=Dip(ink=density(tone * rng.uniform(0.85, 1.05)), wet=0.8, carry=60),
                press=((0, rng.uniform(0.7, 1)), (0.3, 0.6), (1, 0.06)),
                speed=0.6,
                seed=seed_from(rng),
            )
        )
    return strokes
