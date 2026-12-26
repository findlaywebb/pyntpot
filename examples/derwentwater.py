"""Painting with Python: Derwentwater, five hill washes, a lake and a name written by hand.

The picture is built the way a painter builds a view, far to near. Each ridge is a line
drawn in numpy from a few seeded sines; the ground below it, down to the shore, is a
coverage mask, and `wash` turns the mask into pigment density. The far fells are one pale
blue-grey wash; each nearer ridge is another wash laid over the last, so Kubelka-Munk
glazing darkens the ground the more washes it sits under, and the colour warms from
`wetland` through `rock` and `relief` to `wood`. The density of each hill is faded toward
its foot, where mist lies, and the nearest hills granulate: their density follows the
paper's own `Sheet.gran` field.

The lake is the `water` pigment under a streaked, pale density. Its reflection is not a
second picture: it is the hills' own density turned over about the shore, shifted a few
pixels sideways row by row so it ripples, softened and laid at a fraction of the strength.
A wooded island and two tree-lined banks are washes of `wood`.

The hand then writes "Derwentwater" across the bottom with the nib, as the lettering rung
did, and `letter_over` lays the nib's marks over the painting. Every wash stops short of
the edge, so the sheet keeps a margin of bare paper.

`figure` chooses the picture. `view`, the default, is the finished view. `stages` is the
view four times, each cell with more of its layers: the fells under the sky, the banks, the
lake with their reflection, then the trees and the name.

Public names: nothing new. From `pyntpot.ink`, `Sheet`, `Canvas`, `PaperStyle`,
`paper_plate`, `wash`, `PIGMENTS`, `rgb`, `composite` and `save_image`;
from `pyntpot.letters`, `FaceStyle`, `HandStyle`, `Hand`, `Setting`, `Mark`, `label_grid`
and `letter_over`; `LABELS` and `grid_paper` from the sibling `labelled_grid.py`.

It writes one file into the directory it is given, `derwentwater.png` or
`derwentwater-stages.png`. Every seed is fixed, so one run writes the same file. `size` is the
view's width in pixels, and its height is two thirds of that; the stages are painted at `size`
and brought down to fit a picture `size` wide.

Run it with:

    uv run python examples/derwentwater.py out/
"""

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from labelled_grid import LABELS, grid_paper
from PIL import Image

from pyntpot.ink import (
    PIGMENTS,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    composite,
    paper_plate,
    rgb,
    save_image,
    wash,
)
from pyntpot.letters import (
    FaceStyle,
    Hand,
    HandStyle,
    Mark,
    Setting,
    label_grid,
    letter_over,
)

logger = logging.getLogger(__name__)

#: The seed of the paper, the ridges, the ripples and the nib.
SEED = 21
#: The name the hand writes.
NAME = "Derwentwater"
#: Each hill, far to near: the pigment, where its ridge runs (as a share of the height),
#: how far the ridge swings, the density of its wash's body and how granulating it is.
HILLS: tuple[tuple[str, float, float, float, float], ...] = (
    ("wetland", 0.30, 0.075, 0.80, 0.0),
    ("rock", 0.38, 0.065, 0.80, 0.3),
    ("relief", 0.45, 0.050, 0.85, 0.7),
)
#: The two banks that frame the lake: the pigment, which side, how far it reaches across the
#: picture and how high it stands above the shore (shares of the width and the height).
BANKS: tuple[tuple[str, bool, float, float], ...] = (
    ("scrub", True, 0.62, 0.26),
    ("heath", False, 0.40, 0.17),
)
#: Where the lake's shore runs and where its water ends, as shares of the height.
SHORE, LAKE_END = 0.60, 0.835
#: The margin of bare paper, as a share of the width.
MARGIN = 0.055
#: The figures `figure=` selects, and the names of the four cells of `stages`.
FIGURES = ("view", "stages")
STAGES = ("three fells", "two banks", "the lake", "trees and the name")
#: The room round each stage, and the room above each row of them for their names, in pixels.
GAP, NAME_H = 12, 40


def _ridge(rng: np.random.Generator, width: int, centre: float, swing: float) -> np.ndarray:
    """Return a ridge line, in shares of the height, per column: broad fells and fine crags."""
    x = np.linspace(0.0, 1.0, width)
    y = np.zeros(width)
    for k in range(1, 7):
        y += rng.uniform(0.5, 1.0) / k**0.8 * np.sin(2 * np.pi * (k * 0.6 * x + rng.random()))
    crags = np.zeros(width)
    for k in range(9, 24):
        crags += rng.uniform(0.3, 1.0) / k * np.sin(2 * np.pi * (k * x + rng.random()))
    return centre + swing * (y / 1.8 + 0.35 * crags)


def _bank(width: int, h: int, *, left: bool, reach: float, rise: float) -> np.ndarray:
    """Return a ridge, in pixels, that falls from `rise` of the height above the shore to the shore."""
    x = np.linspace(0.0, 1.0, width)
    t = np.clip(1.0 - (x if left else 1.0 - x) / reach, 0.0, 1.0)
    return (SHORE - rise * t**1.6) * h


def _soften(a: np.ndarray, width: int) -> np.ndarray:
    """Return `a` smoothed along its columns by a box of `width` pixels."""
    kernel = np.ones(width, np.float32) / width
    return np.apply_along_axis(lambda col: np.convolve(col, kernel, mode="same"), 0, a)


def _streaks(rng: np.random.Generator, h: int, w: int, across: int) -> np.ndarray:
    """Return noise in 0 to 1 stretched along x: `across` cells wide, a cell per few rows."""
    cells = rng.random((h // 3 + 2, across)).astype(np.float32)
    img = Image.fromarray(cells, "F").resize((w, h), Image.Resampling.BICUBIC)
    return np.clip(np.asarray(img), 0.0, 1.0)


def _blobs(
    rng: np.random.Generator, grid: tuple[np.ndarray, np.ndarray], spec: tuple[float, ...]
) -> np.ndarray:
    """Return a row of tree crowns as a mask: `spec` is x0, x1, base y, radius, count (pixels)."""
    yy, xx = grid
    x0, x1, base, radius, count = spec
    mask = np.zeros(yy.shape, bool)
    for cx in np.linspace(x0, x1, int(count)):
        r = radius * rng.uniform(0.7, 1.25)
        cy = base - r * rng.uniform(0.5, 1.3)
        mask |= (xx - cx) ** 2 / 0.8 + (yy - cy) ** 2 <= r**2
    return mask


def _reflected(dens: np.ndarray, shore: int, rows: slice, ripple: np.ndarray) -> np.ndarray:
    """Return `dens` turned over about the shore, rippled sideways, softened, over `rows` only."""
    h, w = dens.shape
    y = np.arange(rows.start, rows.stop)
    src = np.clip(2 * shore - y, 0, h - 1)
    out = np.zeros_like(dens)
    cols = np.arange(w)
    shift = np.round(ripple[y - rows.start]).astype(int)
    out[rows] = dens[src[:, None], np.clip(cols[None, :] + shift[:, None], 0, w - 1)]
    return _soften(out, 5)


@dataclass(frozen=True)
class _Scene:
    """What every part of the picture is painted on: the sheet, the pixel grid and the geometry."""

    sheet: Sheet
    yy: np.ndarray
    xx: np.ndarray
    inside: np.ndarray
    shore: int
    lake_end: int

    @property
    def h(self) -> int:
        """Return the picture's height in pixels."""
        return int(self.yy.shape[0])

    @property
    def w(self) -> int:
        """Return the picture's width in pixels."""
        return int(self.yy.shape[1])


Layer = tuple[np.ndarray, np.ndarray]


def _hills(scene: _Scene, rng: np.random.Generator) -> tuple[list[Layer], np.ndarray]:
    """Return the hills' washes, far to near, and the farthest ridge, in pixels."""
    h, w, yy, shore = scene.h, scene.w, scene.yy, scene.shore
    ridges = [_ridge(rng, w, c, sw) * h for _, c, sw, _, _ in HILLS]
    ridges += [_bank(w, h, left=left, reach=reach, rise=rise) for _, left, reach, rise in BANKS]
    ridges[-2] += _ridge(rng, w, 0.0, 0.03) * h
    ridges[-1] += _ridge(rng, w, 0.0, 0.025) * h
    looks = [(k, c, g) for k, _, _, c, g in HILLS] + [(k, 0.95, 1.0) for k, *_ in BANKS]
    layers: list[Layer] = []
    for ridge, (key, body, gran) in zip(ridges, looks, strict=True):
        cover = ((yy >= ridge[None, :]) & (yy < shore + 2) & scene.inside).astype(np.float32)
        dens = wash(cover, scene.sheet, body=body, pool=0.25)
        mist = 0.62 + 0.38 * np.exp(-np.clip(yy - ridge[None, :], 0, None) / (0.14 * h))
        grain = np.clip((scene.sheet.gran - 0.5) * 2.4, -0.7, 1.0)
        dens = np.clip(dens * mist * (1.0 + gran * 0.5 * grain), 0, 1).astype(np.float32)
        layers.append((dens, rgb(PIGMENTS[key])))
    return layers, ridges[0]


def _sky(scene: _Scene, far: np.ndarray) -> Layer:
    """Return a pale sky wash over the farthest ridge, graded to nothing at the top."""
    top, yy = 0.07 * scene.h, scene.yy
    cover = ((yy < far[None, :] + 4) & (yy > top) & scene.inside).astype(np.float32)
    grade = np.clip((yy - top) / (far[None, :] - top + 1), 0, 1) ** 1.4
    density = (wash(cover, scene.sheet, body=0.5, pool=0.1) * grade).astype(np.float32)
    return density, rgb(PIGMENTS["sand"])


def _trees(scene: _Scene, rng: np.random.Generator) -> Layer:
    """Return the wooded island and a bank of crowns at each side of the shore."""
    w, h, shore, margin = scene.w, scene.h, scene.shore, MARGIN * scene.w
    grid = (scene.yy, scene.xx)
    island = _blobs(rng, grid, (0.50 * w, 0.65 * w, shore + 0.075 * h, 0.032 * h, 10))
    left = _blobs(rng, grid, (margin, 0.30 * w, shore + 0.02 * h, 0.03 * h, 11))
    right = _blobs(rng, grid, (0.78 * w, w - margin, shore + 0.02 * h, 0.03 * h, 9))
    cover = ((island | left | right) & scene.inside).astype(np.float32)
    dens = wash(cover, scene.sheet, body=0.95, pool=0.35)
    dens = dens * (1.0 + 0.6 * np.clip((scene.sheet.gran - 0.5) * 2.4, -0.7, 1.0))
    return np.clip(dens, 0, 1).astype(np.float32), rgb(PIGMENTS["wood"])


def _lake(scene: _Scene, rng: np.random.Generator, sources: list[Layer]) -> list[Layer]:
    """Return the water's wash and, over it, the reflection of each of `sources`."""
    h, w, yy, shore, lake_end = scene.h, scene.w, scene.yy, scene.shore, scene.lake_end
    wobble = 0.006 * h * np.sin(np.linspace(0, 9, w))
    lake = ((yy >= shore) & (yy < lake_end + wobble[None, :]) & scene.inside).astype(np.float32)
    streak = _streaks(rng, h, w, max(w // 90, 3))
    depth = np.clip((yy - shore) / (lake_end - shore), 0, 1)
    water = (
        wash(lake, scene.sheet, body=0.66, pool=0.20)
        * (0.8 + 0.4 * streak)
        * (1.0 - 0.4 * depth**2)
    )
    layers: list[Layer] = [(np.clip(water, 0, 1).astype(np.float32), rgb(PIGMENTS["water"]))]

    ripple = 2.2 * (w / 720) * np.sin(np.arange(h) * 0.9) + rng.normal(0, 0.6, h)
    fade = (1.0 - depth) ** 0.7 * lake * (0.5 + 0.8 * (1.0 - streak))
    for dens, pigment in sources:
        mirror = _reflected(dens, shore, slice(shore, lake_end), ripple) * fade * 0.85
        layers.append((np.clip(mirror, 0, 1).astype(np.float32), pigment))
    return layers


def _name(w: int, h: int) -> list[Mark]:
    """Write the name across the bottom with the hand and return its marks."""
    hand = Hand(FaceStyle(), HandStyle())
    setting = Setting(NAME, 0.072 * w, anchor=(w / 2, 0.935 * h), align="middle", ink="#4a4a58")
    return hand.write(setting, hand.generator(SEED))


def _stages(views: list[np.ndarray], width: int, gran_px: float) -> np.ndarray:
    """Return the four views as a grid `width` pixels wide, two across, each named above."""
    h, w = views[0].shape[:2]
    cell_w = (width - 3 * GAP) // 2
    cell_h = round(cell_w * h / w)
    boxes = [
        (GAP + i % 2 * (cell_w + GAP), NAME_H + i // 2 * (cell_h + NAME_H), cell_w, cell_h)
        for i in range(len(views))
    ]
    height = boxes[-1][1] + cell_h + GAP
    grid = grid_paper(Sheet(w=width, h=height, gran_px=gran_px, seed=SEED))
    for (x, y, cw, ch), view in zip(boxes, views, strict=True):
        cell = Image.fromarray(np.uint8(np.clip(view, 0, 1) * 255 + 0.5))
        cell = cell.resize((cw, ch), Image.Resampling.LANCZOS)
        grid[y : y + ch, x : x + cw] = np.asarray(cell, np.float32) / 255
    names = [
        Setting(name, LABELS.px, anchor=(x + cw / 2, y - 12), align="middle", backing_wash=False)
        for name, (x, y, cw, _) in zip(STAGES, boxes, strict=True)
    ]
    return label_grid(grid, [boxes], ("",) * len(boxes), ("",), LABELS, extra=names)


def main(out_dir: Path, size: int = 720, figure: str = "view") -> Path:
    """Paint Derwentwater, or its four stages, and write the picture into `out_dir`.

    Args:
        out_dir: The directory the finished image is written into.
        size: The picture's width in pixels; the view's height is two thirds of that.
        figure: `view` for the finished view, `stages` for the view built up in four cells.

    Returns:
        The path of the image, `derwentwater.png` or `derwentwater-stages.png`.

    Raises:
        ValueError: When `figure` is not `view` or `stages`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = size, size * 2 // 3
    gran_px = max(size / 120, 2.0)
    rng = np.random.default_rng(SEED)
    sheet = Sheet(w=w, h=h, gran_px=gran_px, seed=SEED)
    canvas = Canvas.pixels(w=w, h=h)
    paper = paper_plate(sheet, canvas, PaperStyle())
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    inside = (xx > MARGIN * w) & (xx < w - MARGIN * w)
    scene = _Scene(sheet, yy, xx, inside, int(SHORE * h), int(LAKE_END * h))

    hills, far = _hills(scene, rng)
    trees = _trees(scene, rng)
    sky = _sky(scene, far)
    lake = _lake(scene, rng, [*hills, trees])

    def painted(*layers: PigmentLayer) -> np.ndarray:
        return composite(list(layers), paper, PaperStyle())

    view = painted(*hills, sky, trees, *lake)
    out = letter_over(view, _name(w, h), gran_px=gran_px)
    if figure == "stages":
        # The last of the lake's layers is the trees' reflection, which waits for the trees.
        fells, banks = painted(*hills[: len(HILLS)], sky), painted(*hills, sky)
        out = _stages([fells, banks, painted(*hills, sky, *lake[:-1]), out], size, gran_px)

    path = out_dir / ("derwentwater.png" if figure == "view" else "derwentwater-stages.png")
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a view of Derwentwater and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the images into")
    parser.add_argument("--size", type=int, default=720, help="the picture's width in pixels")
    parser.add_argument("--figure", choices=FIGURES, default="view", help="the view or its stages")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.size, args.figure)
