"""Painting with Python: a Barnsley fern, and a family of nine, iterated from four affine maps.

A point starts at the origin. Again and again one of four affine maps, each `x, y -> (a x +
b y + e, c x + d y + f)`, is chosen at random and applied, and the point is kept. The maps
and the odds of choosing each are Barnsley's: 1 per cent flatten the point onto the stem,
85 per cent carry it up the frond, and 7 per cent each throw it onto the left and the
right leaflet. Which map was last chosen is kept with every point.

The points are placed on the canvas and counted into a grid of its size. The count becomes
a coverage mask (`1 - exp(-k n)`, so a pixel stops getting darker once it is well covered),
and the mask becomes a `wash`. The frond, the points that last took the stem or the 85 per
cent map, is laid in `wood`; the leaflets, the points of the two 7 per cent maps, are laid
in `scrub`, and both are glazed by Kubelka-Munk, so where leaflet meets frond the greens
stay green. A second, sharper count of all the points is laid over the washes in `wood` to
draw the veins and the stem. Sampled points of the frond then get a brush dab: `stamp` lays
a short stroke of a wet brush, and `ink_density` turns it into a darker green.

`figure` chooses the picture. `fern`, the default, is one fern from Barnsley's own maps
with at most 400 dabs, each drawing from a generator of its own, so a last-digit difference
on another platform can change one dab and no other. `family` is nine ferns of one species
in a grid: move the numbers of the maps a little and the fern moves a little. `perturbed`
returns the four maps for one seed: the stem map is kept (it only draws the stem), the
frond map is turned by `-1` to `6` degrees and scaled by a few per cent, and the two leaflet
maps have every entry of their matrices moved by up to 6 per cent. Because the maps change,
so does the fern's extent, so `_fit` measures each fern's points and fits them into its
cell. Each fern is painted in its own cell at the cell's size, with its points and dabs in
proportion to the cell's area, never at the grid's size and downsized, and the paper is
laid once under all nine.

`maps` is the single fern again with each point coloured by the map that made it, and the
four maps named beside their parts: it shows what each map draws, and has no veins and no dabs.

It does not choose between ferns or draw anything but ferns.

Public names it uses, from `pyntpot.ink`: `Sheet`, `Canvas`, `PaperStyle`, `paper_plate`,
`wash`, `PAINTERS_PIGMENTS`, `PIGMENTS`, `TRANSPARENCY`, `rgb`, `PigmentLayer`, `composite`, `brush_from_id`,
`stamp`, `ink_density` and `save_image`; from `pyntpot.letters`: `FaceStyle`, `Hand`,
`HandStyle`, `Setting` and `letter_over`.

Run it with `uv run python examples/fern.py out/`; it writes `out/fern.png`, with
`--figure family` it writes `out/fern-family.png`, and with `--figure maps` it writes
`out/fern-maps.png`. It takes `size`, the image's width in
pixels (its height is four thirds of that), and `seed`.
"""

import argparse
import itertools
import logging
from collections.abc import Callable, Iterable
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    PIGMENTS,
    TRANSPARENCY,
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
from pyntpot.letters import FaceStyle, Hand, HandStyle, Setting, letter_over

logger = logging.getLogger(__name__)

#: Barnsley's four maps, one row each: `a, b, c, d, e, f` in `x' = a x + b y + e`,
#: `y' = c x + d y + f`. In order: the stem, the frond, the left leaflet, the right leaflet.
MAPS = np.array(
    [
        [0.00, 0.00, 0.00, 0.16, 0.0, 0.00],
        [0.85, 0.04, -0.04, 0.85, 0.0, 1.60],
        [0.20, -0.26, 0.23, 0.22, 0.0, 1.60],
        [-0.15, 0.28, 0.26, 0.24, 0.0, 0.44],
    ]
)
#: The index of the first leaflet map; the maps before it are the stem and the frond.
LEFT_LEAFLET = 2
#: The odds of choosing each map.
PROBABILITIES = (0.01, 0.85, 0.07, 0.07)
#: The points iterated for the single fern, and the most of them that get a brush dab.
MAX_POINTS = 200_000
MAX_DABS = 400
#: The single fern's canvas, width then height in pixels: the size its points, its dabs and
#: its paper's granulation are given at. A cell of the family scales them by its area.
REFERENCE_W, REFERENCE_H = 600, 800
#: The single fern's canvas in fern units, with a margin: the fern runs from -2.18 to 2.66
#: across and from 0 to 10 up.
X_MIN, X_MAX, Y_MAX = -2.7, 3.2, 10.4
#: A family is this many ferns across and this many down.
ACROSS, DOWN = 3, 3
#: The share of a cell that a fern of the family may fill, across and up.
FIT_WIDTH, FIT_HEIGHT = 0.8, 0.8
#: The margin of paper round the family's grid, as a share of its width.
MARGIN = 0.05
#: The size of the paper's granulation noise, in pixels, at the single fern's width.
GRAN_PX = 8.0
#: The pigment of each density a fern is painted in, in painting order: the leaflets' wash,
#: the frond's wash, the veins and the dabs.
LAYER_PIGMENTS = ("scrub", "wood", "wood", "wood")
#: The figures `figure=` selects.
FIGURES = ("fern", "family", "maps")
#: The default seed, and each figure's default width in pixels.
SEED = 7
SIZES = {"fern": 600, "family": 900, "maps": 600}
#: The `maps` figure's four parts, in the order of `MAPS`: each map's name, its painter's
#: pigment, and where the name is written, as shares of the canvas's width and height.
PARTS: tuple[tuple[str, str, tuple[float, float]], ...] = (
    ("stem", "burnt_sienna", (0.36, 0.955)),
    ("frond", "sap_green", (0.19, 0.36)),
    ("left leaflet", "ultramarine", (0.17, 0.87)),
    ("right leaflet", "quinacridone_rose", (0.8, 0.95)),
)
#: The size of those names, in pixels, at the single fern's width.
PART_PX = 30.0


def perturbed(maps: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Return the four maps moved a few per cent: the frond turned and scaled, the leaflets' matrices nudged."""
    out = maps.copy()
    theta = np.radians(rng.uniform(-1.0, 6.0))
    scale = rng.uniform(0.835, 0.865)
    out[1, :4] = scale * np.array([np.cos(theta), np.sin(theta), -np.sin(theta), np.cos(theta)])
    out[1, 5] = maps[1, 5] * rng.uniform(0.94, 1.06)
    for k in (2, 3):
        out[k, :4] = maps[k, :4] * rng.uniform(0.94, 1.06, 4)
    return out


def fern_points(maps: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """Iterate `maps` `n` times; return an `(n, 3)` array of x, y and the map last chosen."""
    choices = rng.choice(4, size=n, p=PROBABILITIES)
    out = np.empty((n, 3))
    x = y = 0.0
    for i, k in enumerate(choices.tolist()):
        a, b, c, d, e, f = maps[k]
        x, y = a * x + b * y + e, c * x + d * y + f
        out[i] = x, y, k
    return out


def _place(points: np.ndarray, w: int, h: int) -> np.ndarray:
    """Return the points of Barnsley's own fern as pixels on a `(h, w)` canvas, y up the page."""
    col = (points[:, 0] - X_MIN) / (X_MAX - X_MIN) * w
    row = (1.0 - points[:, 1] / Y_MAX) * h
    return np.column_stack([col, row, points[:, 2]])


def _fit(points: np.ndarray, w: int, h: int) -> np.ndarray:
    """Return `points` as pixels in a `(h, w)` cell: the fern centred, its foot low, y up the page."""
    lo, hi = points[:, :2].min(axis=0), points[:, :2].max(axis=0)
    k = min(FIT_WIDTH * w / (hi[0] - lo[0]), FIT_HEIGHT * h / (hi[1] - lo[1]))
    col = w / 2 + k * (points[:, 0] - (lo[0] + hi[0]) / 2)
    row = h * (0.5 + FIT_HEIGHT / 2) - k * (points[:, 1] - lo[1])
    return np.column_stack([col, row, points[:, 2]])


def _count(pixels: np.ndarray, w: int, h: int) -> np.ndarray:
    """Count the points, already in pixels, into a `(h, w)` grid."""
    grid, _, _ = np.histogram2d(pixels[:, 1], pixels[:, 0], bins=(h, w), range=((0, h), (0, w)))
    return grid.astype(np.float32)


def _saturated(grid: np.ndarray, k: float) -> np.ndarray:
    """A coverage mask in 0 to 1: a pixel saturates once it is well covered."""
    return (1.0 - np.exp(-k * grid)).astype(np.float32)


def _thicken(cover: np.ndarray, px: int) -> np.ndarray:
    """Grow a mask by `px` pixels each way, so a wash, which rounds off fine detail, still reads it."""
    image = Image.fromarray(cover, mode="F").filter(ImageFilter.MaxFilter(2 * px + 1))
    return np.asarray(image, dtype=np.float32)


def _dabs(picked: np.ndarray, sheet: Sheet, dab_rngs: Iterable[np.random.Generator]) -> np.ndarray:
    """Dab a wet brush at each of the `picked` pixels, a short stroke leaning up the frond.

    Each dab takes the next generator of `dab_rngs` for its lean and its bristles.
    """
    scale = sheet.w / REFERENCE_W
    brush, _ = brush_from_id("RIV1-a", 2.0 * scale)
    acc = np.zeros((sheet.h, sheet.w), np.float32)
    for (x, y, _), rng in zip(picked, dab_rngs, strict=False):
        lean = rng.normal(-0.5, 0.35)
        tip = (x + 8 * scale * np.sin(lean), y - 8 * scale * np.cos(lean))
        stamp(acc, np.array([(x, y), tip]), brush, rng)
    return ink_density(acc, brush, sheet)


def _densities(pixels: np.ndarray, sheet: Sheet, dabs: np.ndarray) -> list[np.ndarray]:
    """Return a fern's leaflet, frond, vein and dab densities, in the order of `LAYER_PIGMENTS`."""
    w, h = sheet.w, sheet.h
    frond = pixels[pixels[:, 2] < LEFT_LEAFLET]
    leaflets = pixels[pixels[:, 2] >= LEFT_LEAFLET]
    detail = _saturated(_count(pixels, w, h), 0.25)
    return [
        wash(_thicken(_saturated(_count(leaflets, w, h), 1.0), 1), sheet, body=0.55, pool=0.25),
        wash(_thicken(_saturated(_count(frond, w, h), 1.0), 1), sheet, body=0.75, pool=0.3),
        0.55 * detail * (0.7 + 0.6 * sheet.gran),
        0.5 * dabs,
    ]


def barnsley_fern(sheet: Sheet, seed: int) -> list[np.ndarray]:
    """Paint Barnsley's own fern over the whole of `sheet`; return its four densities."""
    points = fern_points(MAPS, MAX_POINTS, np.random.default_rng(seed))
    pixels = _place(points, sheet.w, sheet.h)
    frond = pixels[pixels[:, 2] < LEFT_LEAFLET]
    rng = np.random.default_rng(seed)
    picked = frond[rng.choice(len(frond), size=min(MAX_DABS, len(frond)), replace=False)]
    dab_rngs = (np.random.default_rng([seed, i]) for i in itertools.count())
    return _densities(pixels, sheet, _dabs(picked, sheet, dab_rngs))


def perturbed_fern(sheet: Sheet, seed: int) -> list[np.ndarray]:
    """Paint one perturbed fern fitted into `sheet`, a cell of the family; return its four densities."""
    w, h = sheet.w, sheet.h
    rng = np.random.default_rng(seed)
    maps = perturbed(MAPS, rng)
    n = max(round(MAX_POINTS * w * h / (REFERENCE_W * REFERENCE_H)), 2_000)
    pixels = _fit(fern_points(maps, n, rng), w, h)
    frond = pixels[pixels[:, 2] < LEFT_LEAFLET]
    count = min(round(MAX_DABS * w * h / (REFERENCE_W * REFERENCE_H)), len(frond))
    picked = frond[rng.choice(len(frond), size=count, replace=False)]
    return _densities(pixels, sheet, _dabs(picked, sheet, itertools.repeat(rng)))


#: Each figure's painter of one fern: Barnsley's own, or one of a family.
PAINTERS: dict[str, Callable[[Sheet, int], list[np.ndarray]]] = {
    "fern": barnsley_fern,
    "family": perturbed_fern,
}


def _parts(sheet: Sheet, paper: np.ndarray, style: PaperStyle, seed: int) -> np.ndarray:
    """Paint the single fern with each map's points in a pigment of their own, and name each part."""
    w, h = sheet.w, sheet.h
    fine_w, fine_h = 2 * w, 2 * h
    pixels = _place(fern_points(MAPS, MAX_POINTS, np.random.default_rng(seed)), fine_w, fine_h)
    layers: list[PigmentLayer] = []
    for k, (_, key, _) in enumerate(PARTS):
        cover = _saturated(_count(pixels[pixels[:, 2] == k], fine_w, fine_h), 1.0)
        # Counted at twice the size and brought down, so a dot has a soft edge. The stem is a
        # line one dot wide, so it is grown further than the rest.
        grown = Image.fromarray(_thicken(cover, 5 if k == 0 else 2), mode="F")
        soft = np.asarray(grown.resize((w, h), Image.Resampling.BOX), dtype=np.float32)
        layers.append((soft * (0.65 + 0.5 * sheet.gran), rgb(PAINTERS_PIGMENTS[key])))
    hand, scale = Hand(FaceStyle(), HandStyle()), w / REFERENCE_W
    generator = hand.generator(seed)
    marks = [
        mark
        for name, key, (x, y) in PARTS
        for mark in hand.write(
            Setting(
                name,
                PART_PX * scale,
                anchor=(x * w, y * h),
                align="middle",
                ink=PAINTERS_PIGMENTS[key],
            ),
            generator,
        )
    ]
    return letter_over(composite(layers, paper, style), marks, gran_px=sheet.gran_px)


def main(out_dir: Path, figure: str = "fern", size: int | None = None, seed: int = SEED) -> Path:
    """Paint a fern, a family of nine or the fern's four parts, and write the image into `out_dir`.

    Args:
        out_dir: The directory the image is written into; created when missing.
        figure: `fern` for one fern, `family` for nine in a grid, `maps` for one coloured by map.
        size: The image's width in pixels; its height is four thirds of that. A default for each figure.
        seed: The seed of the paper, the points and the dabs.

    Returns:
        The path of the image: `fern.png`, `fern-family.png` or `fern-maps.png`.

    Raises:
        ValueError: When `figure` is not in `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    width = size or SIZES[figure]
    w, h = width, width * 4 // 3
    style = PaperStyle(km_glazing=True, paper_foxing=0.03)
    page = Sheet(w=w, h=h, gran_px=GRAN_PX * w / REFERENCE_W, seed=seed)
    paper = paper_plate(page, Canvas.pixels(w=w, h=h), style)
    if figure == "maps":
        path = out_dir / "fern-maps.png"
        save_image(_parts(page, paper, style, seed), path, seed=seed)
        logger.info("wrote %s", path)
        return path
    across, down = (1, 1) if figure == "fern" else (ACROSS, DOWN)
    pad = 0 if figure == "fern" else round(MARGIN * w)
    cw, ch = (w - 2 * pad) // across, (h - 2 * pad) // down
    paint_fern = PAINTERS[figure]
    densities = [np.zeros((h, w), np.float32) for _ in LAYER_PIGMENTS]
    for i in range(across * down):
        row, col = divmod(i, across)
        window = (
            slice(pad + row * ch, pad + (row + 1) * ch),
            slice(pad + col * cw, pad + (col + 1) * cw),
        )
        sheet = Sheet(w=cw, h=ch, gran_px=GRAN_PX * cw / REFERENCE_W, seed=seed + i)
        for target, density in zip(densities, paint_fern(sheet, seed + i), strict=True):
            target[window] = density
    layers: list[PigmentLayer] = [
        (density, rgb(PIGMENTS[key]), TRANSPARENCY[key])
        for density, key in zip(densities, LAYER_PIGMENTS, strict=True)
    ]
    path = out_dir / ("fern.png" if figure == "fern" else "fern-family.png")
    save_image(composite(layers, paper, style), path, seed=seed)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a Barnsley fern or a family of nine.")
    parser.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    parser.add_argument(
        "--figure", choices=FIGURES, default="fern", help="one fern, nine or its parts"
    )
    parser.add_argument("--size", type=int, default=None, help="the image's width in pixels")
    parser.add_argument(
        "--seed", type=int, default=SEED, help="the seed of the paper, the points and the dabs"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.figure, args.size, args.seed)
