"""One stem of bamboo and its leaves in one ink, 460 by 680 pixels, with a seal of our own: a leaf.

The strokes are those of the gallery's ink kits, so `examples/pictures` has to be on the path:
`PYTHONPATH=examples/pictures uv run python .claude/skills/east-asian-ink/scripts/bamboo_leaves.py out/`
"""

import argparse
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from ink_plants_kit import bamboo_branch, bamboo_leaf, bamboo_node, bamboo_stem
from ink_strokes_kit import to_scale
from painting_kit import layer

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
    lay_strokes,
    paper_plate,
    save_image,
    wash,
)

W, H, SEED = 460, 680, 5
PALE, HEAVY, THICK, BLACK = (INK_TONES[name] for name in ("pale", "heavy", "thick", "scorched"))
JOINTS = [(128, 700), (137, 596), (149, 452), (161, 292), (170, 118), (174, -60)]
#: Where the near leaves hang from, and for each its tip, how broad it is pressed and its tone: one is a thread.
NEAR = (268, 236)
NEAR_LEAVES = [
    ((398, 268), 21, BLACK),
    ((346, 352), 25, BLACK),
    ((278, 366), 13, THICK),
    ((222, 330), 4, BLACK),
    ((380, 196), 8, THICK),
]
FAR = (262, 416)
FAR_LEAVES = [((362, 446), 16, PALE), ((318, 508), 20, PALE), ((256, 506), 6, PALE)]


def cluster(
    root: tuple[float, float],
    leaves: Sequence[tuple[tuple[float, float], float, float]],
    seed: int,
) -> list[BrushStroke]:
    """Leaves from one twig, each from a place a little way off the last."""
    rng = np.random.default_rng(seed)
    strokes: list[BrushStroke] = []
    for tip, width, tone in leaves:
        x, y = np.add(root, rng.normal(0, 3.5, 2))
        strokes += bamboo_leaf(
            (x, y), tip, width_px=width, tone=tone, bend=rng.uniform(-0.09, 0.09), seed=seed
        )
    return strokes


def half_joint(x: float, y: float) -> BrushStroke:
    """A joint marked on one side only: one short stroke, pressed where it lands."""
    return BrushStroke(
        points=[(x - 13, y - 5), (x - 7, y + 1), (x + 2, y + 1)],
        tuft=Tuft(width_px=6),
        dip=Dip(ink=BLACK),
        press=[0.9, 0.6, 0.1],
    )


def main(out_dir: Path) -> Path:
    """Paint it."""
    sheet = Sheet(w=W, h=H, gran_px=3.0, seed=SEED, damp=0.0, kind="xuan")
    style = PaperStyle(
        paper_hex=Colour("#ece4d2"), paper_edge="aged", paper_vignette=0.12, paper_pulp=0.12
    )
    bare = np.zeros((H, W), np.float32)

    # From the foot up. Of four joints one is a cup, two a stroke on one side and one is left as a gap.
    stem = bamboo_stem(JOINTS, width_px=22, tone=HEAVY, seed=1)
    joints = [half_joint(137, 596), half_joint(161, 292)]
    joints += bamboo_node((149, 452), (161, 292), width_px=22, tone=BLACK, seed=2)
    twigs = bamboo_branch([(164, 288), (214, 256), NEAR], width_px=5, tone=THICK, seed=3)
    twigs += bamboo_branch([(152, 448), (208, 424), FAR], width_px=4, tone=PALE, seed=4)

    # The pale leaves run into one another; everything near is laid on them when they are dry.
    ink = lay_strokes(bare, to_scale(cluster(FAR, FAR_LEAVES, 5), sheet), sheet, run_px=2)
    ink = lay_strokes(ink, to_scale([*stem, *joints, *twigs], sheet), sheet)
    ink = lay_strokes(ink, to_scale(cluster(NEAR, NEAR_LEAVES, 6), sheet), sheet)

    # The seal: a red ground, with a leaf left bare in it by the same brush.
    ground = bare.copy()
    ground[588:632, 372:416] = 1
    leaf = bamboo_leaf((378, 626), (411, 593), width_px=19, tone=1.0, bend=0.05, seed=7)
    figure = np.clip(2 * lay_strokes(bare, to_scale(leaf, sheet), sheet), 0, 1)
    pressed = wash(
        ground * (1 - figure),
        sheet,
        body=0.85,
        pool=0.0,
        options=WashOptions(uneven=0.5, tooth=0.6),
    )

    page = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
    page = composite([layer(ink, "pine_soot"), layer(pressed, "cinnabar")], page, style)
    path = out_dir / "bamboo-leaves.png"
    save_image(np.clip(page, 0, 1), path)
    return path


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
