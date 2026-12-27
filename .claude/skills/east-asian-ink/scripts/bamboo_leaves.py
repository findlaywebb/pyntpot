"""One stem of bamboo and nine leaves in one ink, 460 by 680 pixels, with a seal of our own: a leaf.

Every mark but the seal is one stroke of a soft brush: where the hand goes, and how hard it presses on the way.
"""

import argparse
from itertools import pairwise
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    INK_TONES,
    BrushStroke,
    Canvas,
    Colour,
    Dip,
    PaperStyle,
    Sheet,
    Tuft,
    WashOptions,
    composite,
    filled,
    lay_strokes,
    paper_plate,
    pigment,
    rgb,
    save_image,
    wash,
)

W, H, SEED = 460, 680, 5
#: A leaf: set down on the point, spread by four tenths of the way, and lifted to nothing.
LEAF = ((0, 0.16), (0.2, 0.75), (0.42, 1), (0.7, 0.8), (0.9, 0.35), (1, 0.05))
#: A joint of the stem: pressed where the brush lands and where it stops.
JOINT = ((0, 1.04), (0.12, 0.97), (0.5, 0.91), (0.88, 0.97), (1, 1.05))


def leaf(root: tuple[float, float], toward: float, length: float, bend: float) -> np.ndarray:
    """The path of one leaf: from the twig outward, falling a little as it goes."""
    t = np.linspace(0, 1, 8)
    turn = np.radians(toward) + bend * t
    step = length / 7 * np.column_stack([np.cos(turn), np.sin(turn)])
    return np.asarray(root) + np.cumsum(step, axis=0) - step[0]


def leaves(
    ways: list[tuple[tuple[float, float], float, float, float]], tone: str, width: float
) -> list[BrushStroke]:
    """Some leaves in one ink, no two pressed as wide or as wet."""
    rng = np.random.default_rng(len(ways))
    return [
        BrushStroke(
            points=leaf(*way),
            tuft=Tuft(width_px=width * rng.uniform(0.8, 1.15), split=0.4),
            dip=Dip(ink=INK_TONES[tone], wet=rng.uniform(0.75, 1), carry=14),
            press=LEAF,
            speed=((0, 0.25), (1, 0.9)),
            seed=n,
        )
        for n, way in enumerate(ways)
    ]


def stem(knots: np.ndarray) -> list[BrushStroke]:
    """A stroke a joint from the foot up, stopping short of each knot, and a bar across at each."""
    rng = np.random.default_rng(SEED)
    marks = []
    for low, high in pairwise(knots):
        way = (high - low) / np.hypot(*(high - low))
        marks.append(
            BrushStroke(
                points=np.array([low + 6 * way, (low + high) / 2, high - 8 * way]),
                tuft=Tuft(width_px=21, length=0.3, split=0.1),
                dip=Dip(ink=INK_TONES["pale"] * rng.uniform(1, 1.5), edge=0.3, wet=0.95, ends=-0.4),
                press=JOINT,
                speed=0.35,
                seed=len(marks),
            )
        )
    for knot in knots[1:-1]:
        reach, slope = rng.uniform(11, 14, 2), rng.uniform(-3, 1)
        marks.append(
            BrushStroke(
                points=knot
                + np.array([(-reach[0], -4), (-3, 1.5), (4, 1), (reach[1], -4 + slope)]),
                tuft=Tuft(width_px=5, split=0.2),
                dip=Dip(ink=INK_TONES["scorched"], wet=0.95),
                press=((0, 1), (0.45, 0.4), (1, rng.uniform(0.7, 1))),
                seed=len(marks),
            )
        )
    return marks


def main(out_dir: Path) -> Path:
    """Paint it."""
    sheet = Sheet(w=W, h=H, gran_px=3.0, seed=SEED, fibre=0.15, damp=0.0)
    style = PaperStyle(
        paper_hex=Colour("#ece4d2"), paper_edge="aged", paper_vignette=0.12, paper_pulp=0.12
    )
    knots = np.array(
        [[128, 700], [137, 596], [149, 468], [163, 316], [174, 150], [180, -40]], float
    )
    twigs = [
        BrushStroke(
            points=way,
            tuft=Tuft(width_px=3.6, split=0.2),
            dip=Dip(ink=INK_TONES["thick"], wet=0.8, carry=60),
            press=((0, 1), (0.3, 0.6), (1, 0.5)),
            seed=n,
        )
        for n, way in enumerate(([(165, 312), (214, 262), (268, 236)], [(214, 262), (246, 214)]))
    ]
    far = [
        ((292, 420), 40, 96, 0.25),
        ((290, 420), 74, 84, 0.1),
        ((288, 421), 112, 70, -0.2),
        ((296, 418), 8, 74, 0.4),
    ]
    near = [
        ((268, 236), 24, 132, 0.35),
        ((266, 236), 58, 118, 0.2),
        ((262, 238), 92, 96, -0.15),
        ((246, 214), -12, 104, 0.5),
        ((247, 215), 36, 78, 0.3),
    ]
    strokes = [*leaves(far, "pale", 16), *stem(knots), *twigs, *leaves(near, "scorched", 19)]
    ink = lay_strokes(np.zeros((H, W), np.float32), strokes, sheet)

    seal = np.zeros((H, W), np.float32)
    seal[588:632, 372:416] = 1
    figure = filled(
        [np.vstack([leaf((379, 625), -78, 44, 1.1), leaf((379, 625), -12, 44, -1.1)[::-1]])],
        w=W,
        h=H,
    )
    pressed = wash(
        np.clip(seal - figure, 0, 1),
        sheet,
        body=0.85,
        pool=0.0,
        options=WashOptions(uneven=0.5, tooth=0.6),
    )

    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    page = composite(
        [
            (ink, rgb(pigment("pine_soot").colour), pigment("pine_soot").transparency or 0.5),
            (pressed, rgb(pigment("cinnabar").colour), pigment("cinnabar").transparency or 0.7),
        ],
        page,
        style,
    )
    path = out_dir / "bamboo-leaves.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
