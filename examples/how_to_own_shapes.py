"""How-to: paint a picture from your own outline and your own path.

A hand-drawn outline of a fell, a list of (x, y) points you could have read from anywhere,
is rasterised into a coverage mask with Pillow's `ImageDraw`, and the mask is faded out over
its lowest part so the fell has no ruled foot. `wash` lays the mask as a wash on the paper
in the `water` pigment, a pen nib (`brush_from_id`, `stamp`, `ink_density`) strokes the
outline's edge as a line that swells and thins (`stamp`'s `wprof`), and the hand sets
"Skiddaw" along a path of your own (a `Setting` with a `path`, centred below the fell and
as long as the name is wide), which `letter_over` strokes with the nib and lays over the
painting.

Public names it uses, all met in the tutorial: from `pyntpot.ink`, `Sheet`, `Canvas`,
`PaperStyle`, `PIGMENTS`, `brush_from_id`, `composite`, `ink_density`,
`paper_plate`, `rgb`, `save_image`, `stamp` and `wash`; for the second figure `Along`, `Blooms`,
`WashOptions`, `PAINTERS_PIGMENTS`, `ink_aux`, `pigment_densities` and `stamp_along`; from `pyntpot.letters`, `FaceStyle`,
`Hand`, `HandStyle`, `Mark`, `Setting` and `letter_over`. What is new is where the shapes come from: the mask is rasterised from a
polygon and the line and the lettering path are your own points.

It writes one file into the directory it is given, the finished image `own-shapes.png`.
`figure="more"` writes `own-shapes-more.png` instead, the same fell without its name in four cells:
the line and the wash as above; the line stamped with `stamp_along`, which falls to half its ink and
turns from ultramarine to sap green; the wash with three `Blooms`; and both together.
Every seed is fixed.

Run it with:

    uv run python examples/how_to_own_shapes.py out/
"""

import argparse
import logging
from pathlib import Path

import numpy as np
from labelled_grid import LABELS, GridSpec, grid_paper
from PIL import Image, ImageDraw

from pyntpot.ink import (
    PAINTERS_PIGMENTS,
    PIGMENTS,
    Along,
    Blooms,
    Canvas,
    PaperStyle,
    PigmentLayer,
    Sheet,
    WashOptions,
    brush_from_id,
    composite,
    ink_aux,
    ink_density,
    paper_plate,
    pigment_densities,
    rgb,
    save_image,
    stamp,
    stamp_along,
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

#: The image's width and height, in pixels.
W, H = 480, 320
#: The size of the paper's granulation noise, in pixels.
GRAN_PX = 3.0
#: The seed of the paper's noise, the line and the dither the file is written with.
SEED = 5
#: The hand's seed, chosen so that the name has even spacing.
HAND_SEED = 2
#: The name the hand writes.
NAME = "Skiddaw"
#: The size the name is set at, in pixels.
NAME_PX = 38.0

#: The pictures `main` paints.
FIGURES: tuple[str, ...] = ("fell", "more")
#: The names over the second figure's cells, which are `CROP` of the canvas: left, top, right, bottom.
MORE: tuple[tuple[str, str], ...] = (
    ("the plain line and wash", "stamp_along"),
    ("three blooms", "both"),
)
CROP: tuple[int, int, int, int] = (24, 86, 456, 264)
#: The second figure's width, and the room over each row of its cells for the names.
GRID_W, NAME_H = 720, 40

#: Where the fell's filled foot is, and how many pixels above it the wash fades out over.
FOOT, FADE = 262, 60

#: A fell's skyline, left to right, as (x, y) points on the canvas. Yours can come from anywhere.
SKYLINE: tuple[tuple[float, float], ...] = (
    (40, 250),
    (95, 205),
    (140, 215),
    (205, 120),
    (245, 105),
    (285, 140),
    (330, 170),
    (375, 150),
    (440, 250),
)


def _smoothed(points: tuple[tuple[float, float], ...], rounds: int = 3) -> np.ndarray:
    """Return the points with each corner cut `rounds` times, ends kept, so the line curves."""
    line = np.array(points, np.float64)
    for _ in range(rounds):
        near, far = 0.75 * line[:-1] + 0.25 * line[1:], 0.25 * line[:-1] + 0.75 * line[1:]
        line = np.vstack([line[:1], np.column_stack([near, far]).reshape(-1, 2), line[-1:]])
    return line


def _outline_mask(skyline: np.ndarray) -> np.ndarray:
    """Return the skyline closed along the bottom and filled, as a 0 to 1 coverage mask that fades out over the lowest `FADE` pixels."""
    image = Image.new("L", (W, H), 0)
    corners = [(float(x), float(y)) for x, y in skyline]
    ImageDraw.Draw(image).polygon(
        [*corners, (corners[-1][0], FOOT), (corners[0][0], FOOT)], fill=255
    )
    ramp = np.clip((FOOT - np.arange(H)) / FADE, 0.0, 1.0)[:, None]
    return np.asarray(image, np.float32) / 255 * ramp


def _lettering_path() -> np.ndarray:
    """Return a gentle rise below the fell, in display pixels, as long as the name is wide and centred."""
    width, _ = Hand(FaceStyle(), HandStyle()).measure(NAME, NAME_PX)
    x = np.linspace(0.5 * (W - width), 0.5 * (W + width), 50)
    y = 298 - 8 * np.sin(np.pi * (x - x[0]) / width)
    return np.column_stack([x, y])


def _swell() -> np.ndarray:
    """Return the line's width along its length, as shares of the brush's own."""
    return 0.65 + 0.35 * np.sin(np.linspace(0.0, 4.5 * np.pi, 24) + 0.5)


def _along_layers(skyline: np.ndarray, sheet: Sheet) -> list[PigmentLayer]:
    """Return the skyline stamped so that it pales and turns from ultramarine to sap green."""
    brush, _ = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((H, W), np.float32)
    keys = ("ultramarine", "sap_green")
    aux = ink_aux((H, W), brush, pigments=2)
    turn = np.array([[1.0, 0.0], [0.0, 1.0]])
    along = Along(width=_swell(), density=np.array([1.0, 0.5]), mix=turn)
    stamp_along(acc, skyline, brush, np.random.default_rng(SEED), along, aux)
    line_density = ink_density(acc, brush, sheet, aux)
    return [
        (part, rgb(PAINTERS_PIGMENTS[key]))
        for part, key in zip(pigment_densities(line_density, aux, brush), keys, strict=True)
    ]


def _more(out_dir: Path) -> Path:
    """Paint the fell with a plain and a changing line, without blooms and with, and save the grid."""
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), PaperStyle())
    skyline = _smoothed(SKYLINE)
    mask = _outline_mask(skyline)
    brush, ink_hex = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((H, W), np.float32)
    stamp(acc, skyline, brush, np.random.default_rng(SEED), wprof=_swell())
    plain: list[PigmentLayer] = [(ink_density(acc, brush, sheet), rgb(ink_hex))]
    along = _along_layers(skyline, sheet)
    blooms = Blooms(seed=1, count=3, radius_frac=0.12, lift=0.5, warp=0.35, edge_clear=1.6)
    even = wash(mask, sheet, body=0.6, pool=0.3)
    bloomed = wash(mask, sheet, body=0.6, pool=0.3, options=WashOptions(blooms=blooms))

    left, top, right, bottom = CROP
    cell_h = (GRID_W - 36) // 2 * (bottom - top) // (right - left)
    spec = GridSpec(GRID_W, 2, 2, cell_h, 12, NAME_H, 12, 12, 12)
    # The rows need more room between them than the columns, for the lower names.
    boxes = [
        [(x, y + r * (NAME_H - 12), w, h) for x, y, w, h in row]
        for r, row in enumerate(spec.boxes())
    ]
    grid = grid_paper(Sheet(w=GRID_W, h=spec.height + NAME_H - 12, gran_px=6.0, seed=SEED))
    for row, density in zip(boxes, (even, bloomed), strict=True):
        for (x, y, w, h), line in zip(row, (plain, along), strict=True):
            cell = composite([(density, rgb(PIGMENTS["water"])), *line], paper, PaperStyle())
            whole = Image.fromarray((cell * 255).round().astype(np.uint8))
            shown = whole.crop(CROP).resize((w, h), Image.Resampling.LANCZOS)
            grid[y : y + h, x : x + w] = np.asarray(shown, np.float32) / 255
    names = [
        Setting(name, LABELS.px, anchor=(x + w / 2, y - LABELS.col_dy), align="middle")
        for row, row_names in zip(boxes, MORE, strict=True)
        for (x, y, w, _), name in zip(row, row_names, strict=True)
    ]
    path = out_dir / "own-shapes-more.png"
    lettered = label_grid(grid, boxes, ("", ""), ("", ""), LABELS, extra=names)
    save_image(lettered, path, seed=SEED)
    return path


def main(out_dir: Path, *, figure: str = "fell") -> Path:
    """Wash a hand-drawn fell, ink its skyline, letter its name, and return the image's path.

    Args:
        out_dir: The directory the finished image is written into.
        figure: `"fell"`, or `"more"` for the changing line and the blooms.

    Returns:
        The path of the finished image, `own-shapes.png` or `own-shapes-more.png`.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    if figure == "more":
        path = _more(out_dir)
        logger.info("wrote %s", path)
        return path
    sheet = Sheet(w=W, h=H, gran_px=GRAN_PX, seed=SEED)
    canvas = Canvas.pixels(w=W, h=H)
    paper = paper_plate(sheet, canvas, PaperStyle())

    skyline = _smoothed(SKYLINE)
    density = wash(_outline_mask(skyline), sheet, body=0.6, pool=0.3)

    brush, ink_hex = brush_from_id("MAJ6-e", 3.0)
    acc = np.zeros((H, W), np.float32)
    stamp(acc, skyline, brush, np.random.default_rng(SEED), wprof=_swell())
    line_density = ink_density(acc, brush, sheet)
    painted = composite(
        [(density, rgb(PIGMENTS["water"])), (line_density, rgb(ink_hex))], paper, PaperStyle()
    )

    hand = Hand(FaceStyle(), HandStyle())
    marks: list[Mark] = hand.write(
        Setting(NAME, NAME_PX, path=_lettering_path()), hand.generator(HAND_SEED)
    )
    out = letter_over(painted, marks, gran_px=GRAN_PX)

    path = out_dir / "own-shapes.png"
    save_image(out, path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Paint a picture from your own shapes and write a PNG."
    )
    parser.add_argument("out_dir", type=Path, help="the directory to write the images into")
    parser.add_argument("--figure", choices=FIGURES, default="fell", help="the picture")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, figure=args.figure)
