"""Painting with Python: a recursive tree, the trunk brushed and the twigs penned, and a family of nine.

A tree is one rule applied to itself. A limb grows a length along a heading, bending a
little as it goes, and at its tip it splits into two limbs (now and then three), each
shorter than the one before by `ratio`, each turned away from its parent by `spread`
degrees, a little more to one side than the other. `grow`, in the sibling `tree_limbs.py`, follows that rule to `DEPTH`
splits and returns every limb as a path of points with the width it starts at and the
width it ends at. The straightest child carries on its parent's stroke and starts exactly as
wide as its parent ends, so the widths taper by depth with no step at a joint.

The painting goes the way the layers are listed in `LAYERS`. First a dry stroke of ground
under the foot, then the limbs in `burnt_sienna`. The trunk and the first limbs are brushed
(the brush sheet's row 2) and `stamp`'s `wprof` makes each stroke taper from its start width
to its end width; the trunk carries a narrower stroke of `perylene_maroon` on its shaded
side. Where a limb is thinner than a brush can draw, the hand changes to a pen (row 6) and
the twigs are penned in `perylene_maroon`. Over the limbs goes the canopy: a `wash` of
`sap_green` over the tips of the last limbs, a second, smaller wash in the same green on
some of them for depth, and a wash of `yellow_ochre` on a few, all glazed by Kubelka-Munk
so a warm leaf is still a leaf. Last, a few hundred short dabs of a wet brush (row 1) in
`sap_green` and `indigo` are laid over the canopy's edge, the leaves.

`figure="tree"` paints one tree, `figure="family"` paints nine in a grid three trees across.
A family is the same rule run with nine seeds: each seed moves `spread`, `ratio`, `droop`
and `lean` by a few per cent (`perturbed`) and draws the limbs' own wander from a generator
of its own, so the nine are one species and no two are alike. Every tree is painted in its
own cell at the cell's size, never at the grid's size and downsized, and the paper is laid once, under all nine.

It does not draw leaves one by one, model light or grow roots: the canopy is washes and dabs
laid over the limbs' tips.

Public names it uses, all from `pyntpot.ink`: `Sheet`, `Canvas`, `PaperStyle`, `paper_plate`,
`wash`, `PAINTERS_PIGMENTS`, `PAINTERS_TRANSPARENCY`, `rgb`, `PigmentLayer`, `composite`,
`brush_from_id`, `BrushStyle`, `stamp`, `ink_density` and `save_image`.

Run it with `uv run python examples/trees.py out/ --figure family`; it writes
`out/trees-family.png`. It takes `figure` (`tree` or `family`), `size`, the image's width in
pixels (a tree is four thirds as high as it is wide; a family is three cells across and three
down, each cell four thirds as high as it is wide, so the grid has the same ratio), and `seed`.
"""

import argparse
import logging
from pathlib import Path
from typing import NamedTuple

import numpy as np
from tree_limbs import DEPTH, FOOT, Shape, fitted, grow, perturbed, strokes

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    PAINTERS_TRANSPARENCY,
    BrushStyle,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    brush_from_id,
    composite,
    ink_density,
    paper_plate,
    rgb,
    save_image,
    stamp,
    wash,
)

logger = logging.getLogger(__name__)

#: The figures `figure=` selects.
FIGURES = ("tree", "family")
#: The default width of each figure's image in pixels, and the default seed.
SIZES = {"tree": 600, "family": 720}
SEED = 4
#: The width the paper's grain is sized against, in pixels, and the grain's size there.
REFERENCE = 600
GRAN_PX = 8.0
#: The trunk's length as a share of the cell's height, and its width at the foot as a share of
#: the cell's width.
TRUNK_LENGTH, TRUNK_WIDTH = 0.22, 0.07


class CrownWash(NamedTuple):
    """One wash over the limbs' tips: its discs' radius as a share of the cell's width, and its densities."""

    radius: float
    body: float
    pool: float


#: The canopy's wash, the deeper wash over some of the same tips and the warm wash on a few.
CANOPY = CrownWash(radius=0.075, body=0.3, pool=0.15)
CANOPY_DEEP = CrownWash(radius=0.05, body=0.3, pool=0.15)
CANOPY_WARM = CrownWash(radius=0.07, body=0.4, pool=0.3)
#: The share of the tips the deeper wash covers, and the least and most the warm one may.
DEEP_SHARE, WARM_SHARES = 0.45, (0.1, 0.4)
#: The stroke of ground under the foot: its brush's width as a share of the cell's width, where
#: it runs from and to (shares of the width, and of the height below the foot) and how much of its
#: ink shows.
GROUND_WIDTH, GROUND_ENDS, GROUND_INK = 0.025, ((0.34, 0.007), (0.66, 0.004)), 0.4
#: The least width a brushed limb and a penned twig are drawn at, in pixels, and how much of the
#: twigs' ink shows.
BRUSH_FLOOR, PEN_FLOOR, TWIG_INK = 1.0, 0.55, 0.7
#: The trunk's shaded side: the points of the trunk's path it runs along (from a sixth to five
#: sixths of the way up), how far to the side it sits and how wide it is, as shares of the trunk's
#: width there, and how much of its ink shows.
SHADE_POINTS, SHADE_ASIDE, SHADE_WIDTH, SHADE_INK = slice(2, 12), 0.22, 0.3, 0.45
#: The leaves: the dabs at each tip, the odds that a dab is the dark one, and how much ink shows.
DABS, DARK_ODDS, LEAF_INK = 2, 0.08, 0.45
#: A dab's width, how far it strays from its tip and the least and most it runs, as shares of the
#: cell's width.
DAB_WIDTH, DAB_STRAY, DAB_LENGTHS = 0.012, 0.025, (0.02, 0.04)
#: A family is this many trees across and this many down.
ACROSS, DOWN = 3, 3
#: Brushes follow the stroke smoothly and drift as a hand does.
STYLE = BrushStyle(brush_organic=True, stroke_smooth=True)
#: Each layer, bottom first, with its painter's pigment.
LAYERS = (
    ("ground", "raw_sienna"),
    ("limbs", "burnt_sienna"),
    ("shade", "perylene_maroon"),
    ("twigs", "perylene_maroon"),
    ("canopy", "sap_green"),
    ("canopy2", "sap_green"),
    ("warm", "yellow_ochre"),
    ("leaves", "sap_green"),
    ("leaves2", "indigo"),
)


def _lay(
    acc: np.ndarray, strokes: list[tuple[np.ndarray, np.ndarray]], row: str, floor: float, seed: int
) -> None:
    """Stamp each `(path, widths)` into `acc` with a brush of `row` as wide as its stroke starts, tapering by `wprof`."""
    for i, (path, widths) in enumerate(strokes):
        width = max(float(widths.max()), floor)
        brush, _ = brush_from_id(row, width, style=STYLE)
        along = np.r_[0.0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
        at = np.linspace(0.0, along[-1], 48)
        wprof = np.maximum(np.interp(at, along, widths), floor) / width
        stamp(acc, path, brush, np.random.default_rng([seed, i]), wprof=wprof)


def _swell(count: int, power: float) -> np.ndarray:
    """Return a width profile of `count` samples that swells from almost nothing to 1 and back."""
    return np.sin(np.linspace(0.05, np.pi - 0.05, count)) ** power


def _crown(tips: np.ndarray, look: CrownWash, sheet: Sheet, rng: np.random.Generator) -> np.ndarray:
    """Wash lumpy discs centred on `tips`: each disc's edge swells and dips twice and thrice round it."""
    h, w = sheet.h, sheet.w
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mask = np.zeros((h, w), bool)
    for x, y in tips:
        r = look.radius * w * rng.uniform(0.7, 1.3)
        a, b, p, q = rng.uniform(0.12, 0.3), rng.uniform(0.12, 0.3), *rng.uniform(0.0, 6.3, 2)
        theta = np.arctan2(yy - y, xx - x)
        mask |= np.hypot(xx - x, yy - y) <= r * (
            1 + a * np.sin(2 * theta + p) + b * np.sin(3 * theta + q)
        )
    return wash(mask.astype(np.float32), sheet, body=look.body, pool=look.pool)


def _leaves(tips: np.ndarray, cell: tuple[int, int], sheet: Sheet, seed: int) -> list[np.ndarray]:
    """Dab a wet brush round the tips, short strokes leaning every way: the leaves, light and dark."""
    h, w = cell
    rng = np.random.default_rng(seed)
    brush, _ = brush_from_id("RIV1-a", max(w * DAB_WIDTH, 1.0), style=STYLE)
    acc = [np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)]
    for i, (x, y) in enumerate(tips):
        dab_rng = np.random.default_rng([seed, i])
        for _ in range(DABS):
            ox, oy = rng.normal(0.0, w * DAB_STRAY, 2)
            lean = dab_rng.uniform(-np.pi, np.pi)
            a = np.array([x + ox, y + oy])
            tip = a + w * dab_rng.uniform(*DAB_LENGTHS) * np.array([np.sin(lean), -np.cos(lean)])
            stamp(acc[int(rng.random() < DARK_ODDS)], np.array([a, tip]), brush, dab_rng)
    return [LEAF_INK * ink_density(a, brush, sheet) for a in acc]


def paint_tree(
    cell: tuple[int, int], sheet: Sheet, shape: Shape, seed: int
) -> dict[str, np.ndarray]:
    """Paint one tree in a `(height, width)` cell and return its densities by layer name, `LAYERS`."""
    h, w = cell
    rng = np.random.default_rng(seed)
    limbs = fitted(
        grow(np.array([w * 0.5, h * FOOT]), h * TRUNK_LENGTH, w * TRUNK_WIDTH, shape, rng), cell
    )
    tips = np.array([(*limb.path[-1], limb.depth) for limb in limbs if limb.depth >= DEPTH - 2])
    warm = tips[rng.random(len(tips)) < rng.uniform(*WARM_SHARES), :2]
    layers = {
        "canopy": _crown(tips[:, :2], CANOPY, sheet, rng),
        "canopy2": _crown(tips[rng.random(len(tips)) < DEEP_SHARE, :2], CANOPY_DEEP, sheet, rng),
        "warm": _crown(warm, CANOPY_WARM, sheet, rng),
    }
    ground = np.zeros((h, w), np.float32)
    dry, _ = brush_from_id("TRK4-d", w * GROUND_WIDTH, style=STYLE)
    stamp(
        ground,
        np.array([(w * x, h * (FOOT + below)) for x, below in GROUND_ENDS]),
        dry,
        rng,
        wprof=_swell(12, 0.6),
    )
    layers["ground"] = GROUND_INK * ink_density(ground, dry, sheet)

    wet, _ = brush_from_id("RIV2-a", limbs[0].w_start, style=STYLE)
    nib, _ = brush_from_id("MAJ6-e", 1.0, style=STYLE)
    brushed, penned = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    _lay(brushed, strokes(limbs, penned=False), "RIV2-a", BRUSH_FLOOR, seed)
    _lay(penned, strokes(limbs, penned=True), "MAJ6-e", PEN_FLOOR, seed + 1)
    layers["limbs"] = ink_density(brushed, wet, sheet)
    layers["twigs"] = TWIG_INK * ink_density(penned, nib, sheet)
    shade = np.zeros((h, w), np.float32)
    ((path, widths),) = strokes(limbs[:1], penned=False)
    path, widths = path[SHADE_POINTS], widths[SHADE_POINTS]
    aside = path + np.column_stack([SHADE_ASIDE * widths, np.zeros(len(widths))])
    narrow = SHADE_WIDTH * widths * _swell(len(widths), 0.5)
    _lay(shade, [(aside, narrow)], "RIV2-a", BRUSH_FLOOR, seed + 2)
    layers["shade"] = SHADE_INK * ink_density(shade, wet, sheet)
    layers["leaves"], layers["leaves2"] = _leaves(
        tips[tips[:, 2] >= DEPTH - 1][:, :2], cell, sheet, seed + 3
    )
    return layers


def _stack(layers: dict[str, np.ndarray]) -> list[PigmentLayer]:
    """Return the layers in painting order, each with its painter's pigment and transparency."""
    return [
        (layers[name], rgb(PAINTERS_PIGMENTS[key]), PAINTERS_TRANSPARENCY[key])
        for name, key in LAYERS
    ]


def main(out_dir: Path, figure: str = "tree", size: int | None = None, seed: int = SEED) -> Path:
    """Paint a tree or a family of nine and write `trees-<figure>.png` into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        figure: `tree` for one tree, `family` for nine in a grid.
        size: The image's width in pixels; its height is four thirds of that. A default for each figure.
        seed: The seed of the paper and of the trees.

    Returns:
        The path of the image.

    Raises:
        ValueError: When `figure` is not `tree` or `family`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    width = size or SIZES[figure]
    w, h = width, width * 4 // 3
    style = PaperStyle(km_glazing=True, paper_foxing=0.03)
    paper = paper_plate(
        Sheet(w=w, h=h, gran_px=GRAN_PX * w / REFERENCE, seed=seed),
        Canvas.pixels(w=w, h=h),
        style,
        w,
    )

    across, down = (1, 1) if figure == "tree" else (ACROSS, DOWN)
    cw, ch = w // across, h // down
    grid = {name: np.zeros((h, w), np.float32) for name, _ in LAYERS}
    for i in range(across * down):
        rng = np.random.default_rng([seed, i])
        shape = Shape() if figure == "tree" else perturbed(Shape(), rng)
        cell_sheet = Sheet(w=cw, h=ch, gran_px=GRAN_PX * cw / REFERENCE, seed=seed + i)
        row, col = divmod(i, across)
        window = (slice(row * ch, (row + 1) * ch), slice(col * cw, (col + 1) * cw))
        for name, density in paint_tree((ch, cw), cell_sheet, shape, seed + i).items():
            grid[name][window] = density
    out = composite(_stack(grid), paper, style)
    path = out_dir / f"trees-{figure}.png"
    save_image(out, path, seed=seed)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a recursive tree or a family of nine.")
    parser.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    parser.add_argument("--figure", choices=FIGURES, default="tree", help="one tree or nine")
    parser.add_argument("--size", type=int, default=None, help="the image's width in pixels")
    parser.add_argument(
        "--seed", type=int, default=SEED, help="the seed of the paper and the trees"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.figure, args.size, args.seed)
