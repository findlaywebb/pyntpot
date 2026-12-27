"""One stem of bamboo and nine leaves in one ink, 460 by 680 pixels, with a seal of our own: a leaf.

It is painted with what the package has: a pen of the leaf's own width, whose `widths` say how the hand pressed.
"""

import argparse
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

import numpy as np

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pen,
    Sheet,
    WashOptions,
    composite,
    filled,
    ink_lines,
    paper_plate,
    pigment,
    rgb,
    save_image,
    wash,
)

W, H, SEED = 460, 680, 5
#: Ink in the bowl, from water with a drop in it to black.
PALE, MIDDLE, DARK, BLACK = 0.19, 0.32, 0.52, 0.93
#: A press and a lift, as shares of the widest: set down, spread by four tenths of the way, drawn out to nothing.
LEAF = np.array([0.08, 0.55, 0.88, 1.0, 0.95, 0.8, 0.62, 0.42, 0.22, 0.07])


def leaf(root: tuple[float, float], toward: float, length: float, bend: float) -> np.ndarray:
    """The path of one leaf: from the twig outward, falling a little as it goes."""
    t = np.linspace(0, 1, 24)
    turn = np.radians(toward) + bend * t
    step = length / 23 * np.column_stack([np.cos(turn), np.sin(turn)])
    return np.asarray(root) + np.cumsum(step, axis=0)


def strokes(
    paths: Sequence[np.ndarray], width: float, press: np.ndarray, sheet: Sheet, seed: int
) -> np.ndarray:
    """Some strokes of one loading, each pressed a little differently, with no rim."""
    rng = np.random.default_rng(seed)
    each = [press * rng.uniform(0.75, 1.2) for _ in paths]
    brush = Pen(width_px=width, ragged_px=0.5, vary=0.05)
    return ink_lines(paths, brush, sheet, seed=seed, widths=each)


def main(out_dir: Path) -> Path:
    """Paint it."""
    sheet = Sheet(w=W, h=H, gran_px=3.0, seed=SEED, fibre=0.15, damp=0.0)
    style = PaperStyle(
        paper_hex=Colour("#ece4d2"), paper_edge="aged", paper_vignette=0.12, paper_pulp=0.12
    )

    # The stem, from the foot up, a stroke a joint; joints lengthen as they rise, and the gaps are never ruled off.
    knots = np.array(
        [[128, 700], [137, 596], [149, 468], [163, 316], [174, 150], [180, -40]], np.float64
    )
    joints = []
    for low, high in pairwise(knots.tolist()):
        way = np.subtract(high, low) / np.hypot(high[0] - low[0], high[1] - low[1])
        joints.append(np.linspace(np.add(low, 6 * way), np.subtract(high, 5 * way), 12))
    ends = np.array([1.04, 0.97, 0.92, 0.91, 0.91, 0.93, 1.04])
    stem = strokes(joints, 17, ends, sheet, 1) * 0.24
    hairs = [np.add(line, (off, 0)) for line in joints for off in (-6.2, 1.5, 4.4, 6.6)]
    streak = strokes(hairs, 2.6, np.array([1.2, 0.8, 0.3, 0.7, 1.1]), sheet, 2) * 0.2
    ticks = [
        np.add(knot, [(-9, -3), (-3, 1.5), (5, 1), (10, -4 + n)])
        for n, knot in enumerate(knots[1:5])
    ]
    joint = strokes(ticks, 3.4, np.array([1.0, 0.5, 0.6, 1.1]), sheet, 3) * BLACK
    twig = strokes(
        [np.array([[165, 312], [214, 262], [268, 236]]), np.array([[214, 262], [246, 214]])],
        2.6,
        np.array([1, 0.7, 0.5]),
        sheet,
        4,
    )

    near = [
        ((268, 236), 24, 132, 0.35),
        ((266, 236), 58, 118, 0.2),
        ((262, 238), 92, 96, -0.15),
        ((246, 214), -12, 104, 0.5),
        ((247, 215), 36, 78, 0.3),
    ]
    far = [
        ((292, 420), 40, 96, 0.25),
        ((290, 420), 74, 84, 0.1),
        ((288, 421), 112, 70, -0.2),
        ((296, 418), 8, 74, 0.4),
    ]
    leaves = strokes([leaf(*one) for one in near], 18, LEAF, sheet, 5) * BLACK
    behind = strokes([leaf(*one) for one in far], 15, LEAF, sheet, 6) * PALE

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

    ink = np.clip(
        np.maximum.reduce([stem + streak, joint, twig * DARK, leaves, behind]), 0, 1
    ).astype(np.float32)
    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    page = composite(
        [
            (ink, rgb("#1d1c1f")),
            (pressed, rgb("#b23a26"), pigment("naples_yellow").transparency or 0.9),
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
