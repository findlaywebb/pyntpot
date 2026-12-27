"""Orchid, plum and chrysanthemum: three leaves of an album, boneless and in outline.

The two manners are shown together. The orchid is boneless: every leaf and petal is one stroke. The
plum is a boneless bough with its flowers in outline, and black moss dotted along its upper edge, as
Wang Shishen painted it about 1739. The chrysanthemum has petals in outline, heaviest at the tip, as
Chen Hongshou drew them in the first half of the 1600s, over leaves that have no outline at all.

The paper is raw `xuan`: the full strokes run into it a little, and the lines do not.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/flower_album.py out/`; it writes `out/flower-album.png`.
"""

import dataclasses
import itertools
import math
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
from chrysanthemum_kit import Bloom, leaf
from ink_page_kit import Figure, InkPage, seal
from ink_plum_kit import View, plum_flower
from ink_strokes_kit import Places, hand_for, seed_from
from painting_kit import paint_from_command
from water_lines_kit import evenly

from pyntpot.ink import BrushStroke, Dip, Tuft, blurred

#: The picture's width, its full size, and one leaf's, in pixels.
SIZE = 3480
FULL = (3480, 1640)
LEAF = (1060, 1440)
#: Where the leaves' left edges and their top are on the mount.
LEFT, TOP = (90, 1210, 2330), 100
SEED = 52
#: Beyond this share of a twig, its flowers are still in bud.
BUDS = 0.9
#: How much of the bough is off the paper, or too near its edge for moss.
_CUT = 0.09

type Strokes = list[BrushStroke]
type Point = tuple[float, float]


def blade(points: Places, width_px: float, tone: float) -> BrushStroke:
    """A leaf of the orchid in one stroke: pressed and lifted twice, then drawn out to a hair."""
    rng = hand_for("blade", SEED, points)
    turn, again = rng.uniform(0.34, 0.48), rng.uniform(0.60, 0.72)
    way = evenly(points, 18.0)
    long = len(way) * 18.0 / width_px
    return BrushStroke(
        points=way,
        tuft=Tuft(width_px=width_px, length=1.2, split=0.45, grain=0.4),
        dip=Dip(
            ink=tone,
            belly=tone * rng.uniform(0.6, 0.9),
            wet=0.8,
            carry=long * rng.uniform(1.1, 1.9),
        ),
        press=(
            (0, 0.35),
            (0.5 * turn, rng.uniform(0.8, 1.0)),
            (turn, rng.uniform(0.16, 0.3)),
            (again, rng.uniform(0.7, 1.0)),
            (0.88, 0.3),
            (1, 0.02),
        ),
        lean=float(rng.uniform(-0.3, 0.3)),
        speed=((0, 0.3), (0.6, 0.6), (1, 0.95)),
        seed=seed_from(rng),
    )


def orchid(page: InkPage) -> None:
    """An orchid with no ground under it: long leaves that cross, and pale flowers among them."""
    page.soak(
        [
            blade([(352, 1150), (470, 900), (640, 730), (840, 690), (985, 750)], 24, 0.30),
            blade([(318, 1160), (262, 1000), (190, 905), (95, 870)], 20, 0.34),
        ],
        water=0.5,
    )
    stem = [(338, 1150), (420, 930), (520, 690), (612, 500), (640, 440)]
    low = [(322, 1150), (268, 930), (205, 740), (172, 660)]
    strokes = stalk(stem) + stalk(low)
    strokes += orchid_flower((646, 420), -1.2, 118) + orchid_flower((168, 640), -2.35, 96, petals=4)
    strokes += orchid_flower((520, 690), -0.35, 66, petals=3)
    strokes += [
        blade([(306, 1182), (296, 1000), (372, 806), (580, 612), (806, 566), (985, 688)], 36, 0.90),
        blade([(362, 1158), (390, 990), (352, 800), (276, 590), (250, 390), (312, 196)], 27, 0.94),
        blade([(374, 1190), (376, 980), (462, 800), (610, 756), (735, 838)], 22, 0.74),
        blade([(288, 1164), (226, 1010), (128, 962), (34, 1048)], 26, 0.86),
        blade([(396, 1172), (462, 1078), (580, 1062), (676, 1150)], 20, 0.90),
        blade([(272, 1186), (238, 1118), (176, 1096)], 17, 0.70),
        blade([(338, 1196), (352, 1090), (336, 1002)], 15, 0.80),
    ]
    page.soak(strokes, water=0.45)


def stalk(points: Sequence[Point]) -> Strokes:
    """A flower's stalk: a pale stroke from each joint to the next."""
    rng = hand_for("stalk", SEED, points)
    return [
        BrushStroke(
            points=np.array([a, 0.5 * (np.array(a) + b) + rng.normal(0, 4, 2), b]),
            tuft=Tuft(width_px=10, split=0.3),
            dip=Dip(ink=rng.uniform(0.26, 0.42), wet=0.8, carry=40),
            press=((0, 0.8), (0.5, 0.5), (1, 0.7)),
            seed=seed_from(rng),
        )
        for a, b in itertools.pairwise(points)
    ]


def orchid_flower(at: Point, way: float, reach: float, petals: int = 5) -> Strokes:
    """A flower of the orchid: a stroke a petal, drawn in from the tip, and two dots at its heart.

    No petal touches the next. The wet ink creeps into the gap and leaves a pale line there.
    """
    rng = hand_for("orchid_flower", SEED, [at])
    heart = np.asarray(at, float)
    strokes: Strokes = []
    fan = ((0.0, 1.0), (-1.38, 0.95), (1.45, 0.9), (0.70, 0.64), (-0.68, 0.6))
    for off, share in fan[:petals]:
        turn = way + off + rng.normal(0, 0.06)
        long = reach * share * rng.uniform(0.85, 1.15)
        ahead = np.array([math.cos(turn), math.sin(turn)])
        aside = np.array([-ahead[1], ahead[0]]) * long * rng.normal(0.02, 0.07)
        tip = heart + long * ahead
        tone = rng.uniform(0.20, 0.36)
        strokes.append(
            BrushStroke(
                points=np.array(
                    [tip, heart + 0.55 * long * ahead + aside, heart + 0.07 * reach * ahead]
                ),
                tuft=Tuft(width_px=0.25 * reach * rng.uniform(0.85, 1.1), length=1.0, split=0.3),
                dip=Dip(ink=tone * 1.4, belly=0.5 * tone, wet=0.95, carry=10),
                press=((0, 0.12), (0.35, 1.0), (0.75, 0.6), (1, 0.12)),
                lean=float(rng.uniform(-0.4, 0.4)),
                seed=seed_from(rng),
            )
        )
    for off, far in ((-0.8, 0.12), (0.75, 0.17)):
        turn = way + math.pi + off
        a = heart + 0.09 * reach * np.array([math.cos(turn), math.sin(turn)])
        b = a + far * reach * np.array([math.cos(turn + 0.5), math.sin(turn + 0.5)])
        strokes.append(
            BrushStroke(
                points=np.array([a, b]),
                tuft=Tuft(width_px=0.075 * reach * rng.uniform(0.8, 1.2), split=0.1),
                dip=Dip(ink=0.92, wet=0.95, carry=20),
                press=((0, 0.5), (0.5, 1.0), (1, 0.3)),
                seed=seed_from(rng),
            )
        )
    return strokes


#: The plum's bough, and its twigs, each with the places along it, in 0 to 1, where flowers are.
BOUGH: Sequence[Point] = (
    (1110, 60),
    (930, 215),
    (770, 262),
    (640, 385),
    (560, 560),
    (430, 700),
    (372, 860),
)
TWIGS: Sequence[tuple[Sequence[Point], Sequence[float]]] = (
    (((640, 385), (490, 318), (352, 214), (262, 40)), (0.26, 0.50, 0.70, 0.93)),
    (
        ((560, 560), (676, 690), (744, 880), (850, 1010), (896, 1130)),
        (0.30, 0.47, 0.66, 0.84, 0.97),
    ),
    (((676, 690), (806, 716), (948, 640)), (0.44, 0.72, 0.97)),
    (((372, 860), (290, 985), (262, 1110), (176, 1216)), (0.24, 0.50, 0.76, 0.97)),
    (((770, 262), (716, 150), (724, 30)), ()),
)


def plum(page: InkPage) -> None:
    """A bough of plum let down from the corner, dotted with moss, its flowers in line."""
    rng = np.random.default_rng([SEED, 2])
    way = evenly(BOUGH, 12.0)
    count = len(way)
    strokes: Strokes = []
    # The bough: wet lengths, each begun inside the last, and gone into again while they are wet.
    # The brush is loaded on one side, so the wood is pale above and dark below.
    for begins in np.arange(0, count - 8, 13):
        part = way[begins : begins + int(rng.integers(17, 24))]
        width = 92 - 62 * begins / count
        for side, tone in ((0.0, 0.38), (rng.choice((0.16, 0.30)), 0.24)):
            strokes.append(
                BrushStroke(
                    points=part
                    + side * width * rng.uniform(0.6, 1.2)
                    + rng.normal(0, 2, part.shape),
                    tuft=Tuft(
                        width_px=width * rng.uniform(0.8, 1.05), length=0.8, split=0.75, grain=0.55
                    ),
                    dip=Dip(
                        ink=tone * rng.uniform(0.8, 1.4),
                        belly=0.9 * tone,
                        edge=-1.0,
                        wet=0.7,
                        carry=5,
                    ),
                    press=((0, 0.75), (0.3, 1.0), (0.7, rng.uniform(0.65, 0.9)), (1, 0.6)),
                    lean=float(rng.uniform(-0.5, 0.5)),
                    seed=seed_from(rng),
                )
            )
    page.lay(strokes, run_px=5.0)
    strokes = moss(way, rng)
    for points, flowers in TWIGS:
        strokes.append(twig(points, rng))
        strokes += flowers_on(points, flowers, rng)
    page.lay(strokes)


def moss(way: np.ndarray, rng: np.random.Generator) -> Strokes:
    """Moss: black dabs along the bough's upper edge, crowded here and missing there."""
    strokes: Strokes = []
    for place in np.sort(rng.beta(1.1, 1.3, 78)):
        at = int(place * (len(way) - 2))
        if place < _CUT or math.sin(17 * place + 0.8) < rng.uniform(-0.1, 0.5):
            continue
        edge = 0.42 * (92 - 62 * at / len(way))
        ahead = way[at + 1] - way[at]
        up = np.array([ahead[1], -ahead[0]]) / np.hypot(*ahead)
        up = up if up[1] < 0 else -up
        foot = way[at] + (edge + rng.normal(0, 9)) * up
        long = 8 + rng.gamma(1.8, 13)
        strokes.append(
            BrushStroke(
                points=np.array([foot + long * (0.8 * up + rng.normal(0, 0.15, 2)), foot]),
                tuft=Tuft(width_px=9 + rng.gamma(2.0, 6.0), length=0.8, split=0.5, grain=0.4),
                dip=Dip(ink=rng.uniform(0.82, 0.97), wet=0.7, carry=6),
                press=((0, 0.5), (0.4, 1.0), (1, 0.6)),
                seed=seed_from(rng),
            )
        )
    return strokes


def wood(points: Sequence[Point], step_px: float) -> np.ndarray:
    """A twig's middle line: straight from joint to joint, since plum wood turns at an angle."""
    given = np.asarray(points, float)
    run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(given, axis=0).T))])
    at = np.linspace(0, run[-1], max(int(run[-1] / step_px), 4))
    return np.stack([np.interp(at, run, axis) for axis in given.T], axis=1)


def twig(points: Sequence[Point], rng: np.random.Generator) -> BrushStroke:
    """A twig: quick and dry, pressed at each joint, and whipped out to nothing at its end."""
    way = wood(points, 15.0)
    return BrushStroke(
        points=way + rng.normal(0, 1.0, way.shape),
        tuft=Tuft(width_px=rng.uniform(13, 18), split=0.4, grain=0.4),
        dip=Dip(ink=rng.uniform(0.46, 0.74), belly=0.42, wet=0.6, carry=170),
        press=(
            (0, 0.35),
            (0.08, 0.9),
            (0.14, 0.6),
            (0.30, 0.55),
            (0.36, 0.85),
            (0.62, 0.36),
            (0.68, 0.5),
            (1, 0.2),
        ),
        speed=0.55,
        hidden=(True, False),
        seed=seed_from(rng),
    )


def flowers_on(
    points: Sequence[Point], places: Sequence[float], rng: np.random.Generator
) -> Strokes:
    """Flowers along a twig: open ones low down and buds toward the tip, each on a short stalk."""
    way = wood(points, 6.0)
    strokes: Strokes = []
    for number, place in enumerate(places):
        at = min(int(place * len(way)), len(way) - 2)
        ahead = (way[at + 1] - way[at]) / np.hypot(*(way[at + 1] - way[at]))
        side = np.array([-ahead[1], ahead[0]]) * (-1.0) ** number
        out = side + 0.7 * ahead + rng.normal(0, 0.15, 2)
        out /= np.hypot(*out)
        bud = place > BUDS
        views: tuple[View, ...] = ("bud",) if bud else ("front", "side", "front", "back")
        view = views[int(rng.integers(len(views)))]
        size, tone = rng.uniform(72, 108), rng.uniform(0.6, 0.85)
        # A flower that is seen whole stands clear of the twig, which would be drawn through it.
        clear = 0.5 * size if view in ("front", "back") else 0.0
        stalk_px = rng.uniform(5, 11) if bud else rng.uniform(8, 20)
        root = way[at] + (clear + stalk_px) * out
        strokes.append(
            BrushStroke(
                points=np.array([way[at], way[at] + (0.32 * clear + stalk_px) * out]),
                tuft=Tuft(width_px=6.5, split=0.3),
                dip=Dip(ink=tone, wet=0.8, carry=40),
                press=((0, 1.0), (1, 0.6)),
                hidden=(True, False),
                seed=seed_from(rng),
            )
        )
        strokes += plum_flower(
            (float(root[0]), float(root[1])),
            (float(root[0] + 40 * out[0]), float(root[1] + 40 * out[1])),
            size_px=size,
            tone=tone,
            view=view,
        )
    return strokes


#: The chrysanthemum's flowers, and its leaves: each from its stalk to its tip, and its tone.
BLOOMS = (Bloom((620, 490), 262, 0.80, 0.28, 0.72), Bloom((985, 850), 204, 0.56, -0.42, 0.56))
LEAVES: Sequence[tuple[Point, Point, float]] = (
    ((765, 710), (1015, 590), 0.20),
    ((655, 820), (420, 790), 0.30),
    ((735, 800), (850, 700), 0.52),
    ((688, 965), (455, 1060), 0.62),
    ((725, 1030), (925, 1120), 0.46),
    ((665, 1190), (465, 1250), 0.26),
    ((665, 1210), (805, 1310), 0.62),
)


def chrysanthemum(page: InkPage) -> None:
    """Two chrysanthemums on one stem: outlined petals before leaves laid in wet ink."""
    rng = np.random.default_rng([SEED, 3])
    strokes: Strokes = []
    for base, tip, tone in LEAVES:
        strokes += leaf(base, tip, tone=tone, seed=SEED)
    for points in (
        ((575, 1540), (671, 1300), (685, 1070), (731, 890), (685, 710)),
        ((693, 1030), (815, 1000), (895, 890)),
    ):
        way = evenly(points, 30.0)
        strokes.append(
            BrushStroke(
                points=way + rng.normal(0, 1.5, way.shape),
                tuft=Tuft(width_px=22, split=0.5, grain=0.4),
                dip=Dip(ink=0.62, belly=0.34, wet=0.7, carry=45),
                press=((0, 0.8), (0.3, 1.0), (0.6, 0.6), (1, 0.7)),
                lean=0.3,
                seed=seed_from(rng),
            )
        )
    page.soak(strokes, water=0.4)
    for bloom in BLOOMS[::-1]:
        # What is behind a flower was never painted: the brush went round it, not quite closely.
        hides = bloom.shadow(page.ink.shape, page.sheet.scale)
        page.ink = page.ink * (1 - blurred(hides, 1.2 * page.sheet.scale))
        page.lay(bloom.strokes())


@dataclasses.dataclass(frozen=True)
class Leaf:
    """One leaf: what paints it, the colour of its paper, how it was pasted down, and its seal."""

    paints: Callable[[InkPage], None]
    tint: str
    askew: Point
    seal_at: Point
    sign: Figure


LEAVES_OF_ALBUM = (
    Leaf(orchid, "#e6dcc4", (0, 4), (905, 1290), "leaf"),
    Leaf(plum, "#e1d6bc", (6, -5), (84, 590), "mountain"),
    Leaf(chrysanthemum, "#e8dec8", (-4, 6), (96, 1240), "leaf"),
)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the three leaves side by side, `size` pixels wide; write it and return its path."""
    scale = size / FULL[0]
    mount = InkPage.blank(FULL, scale, seed=SEED, tint="#cfc6b2")
    image = mount.painted()
    for number, one in enumerate(LEAVES_OF_ALBUM):
        page = InkPage.blank(LEAF, scale, seed=SEED + 1 + number, tint=one.tint, kind="xuan")
        one.paints(page)
        h, w = page.sheet.h, page.sheet.w
        x, y = round((LEFT[number] + one.askew[0]) * scale), round((TOP + one.askew[1]) * scale)
        thrown = np.zeros(image.shape[:2], np.float32)
        drop = max(round(5 * scale), 1)
        thrown[y + drop : y + h + drop, x + drop : x + w + drop] = 0.30
        image *= 1 - blurred(thrown, 3.5 * scale)[..., None]
        image[y : y + h, x : x + w] = page.painted(seal(page, one.seal_at, 60, one.sign))
    return mount.save(image, out_dir / "flower-album.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
