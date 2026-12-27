"""A wash worked while it is wet: six ways to handle one, or ink on paper that drinks.

The script of the guide "Work a wash while it is wet". Two figures, selected by `figure=`:

- `handled`: six washes on cold-pressed paper, each handled another way: left alone, colour let in
  while it is wet, clean water let in when it is nearly dry, the board tilted, a light lifted out, and
  a brush dragged nearly dry. What was done is lettered under each.
- `ink`: pine soot on `xuan`, which has no size: two wet strokes side by side, dark strokes let into a
  wet pale one, and strokes that carry less water one after another.

It draws no subject. Every edge, ring and grain in it comes of the water, and none is drawn.

Public names it uses: from `pyntpot.ink`, `BrushStroke`, `Canvas`, `Colour`, `Dip`, `PaperStyle`,
`Sheet`, `Tuft`, `WetWash`, `brush_mark`, `composite`, `filled`, `paper_plate`, `ramp` and `save_image`;
from `pyntpot.letters`, `Setting` and `write_over`; and `GridSpec` and `grid_paper` from
`labelled_grid.py`.

Run it with `uv run python examples/how_to_wet_wash.py out/`; it writes
`out/wet-wash-handled.png`.
"""

import argparse
import logging
from collections.abc import Callable
from pathlib import Path

import numpy as np
from labelled_grid import GridSpec, grid_paper

from pyntpot.ink import (
    BrushStroke,
    Canvas,
    Colour,
    Dip,
    PaperStyle,
    Sheet,
    Tuft,
    WetWash,
    brush_mark,
    composite,
    filled,
    paper_plate,
    ramp,
    save_image,
)
from pyntpot.letters import Setting, write_over

logger = logging.getLogger(__name__)

#: The figures, the guide's own first.
FIGURES: tuple[str, ...] = ("handled", "ink")
#: Each figure's width, and the height of the one in ink, in pixels.
W, INK_H = 720, 330
#: The seed of the papers.
SEED = 9
#: The papers, with no worn edge.
COLD = PaperStyle(paper_worn=0.0, paper_vignette=0.0, paper_foxing=0.0)
XUAN = PaperStyle(paper_hex=Colour("#f3efe4"), paper_worn=0.0, paper_vignette=0.0, paper_foxing=0.0)


def leaf(sheet: Sheet, x: float, y: float, across: float, down: float) -> np.ndarray:
    """Return a rounded shape with a hand's unevenness, about a point given in parts of the sheet."""
    turn = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    out = 1 + 0.05 * np.sin(2 * turn + 0.7) + 0.03 * np.sin(3 * turn + 2.0)
    points = np.c_[
        x * sheet.w + across * sheet.w * out * np.cos(turn),
        y * sheet.h + down * sheet.h * out * np.sin(turn),
    ]
    return filled([points], w=sheet.w, h=sheet.h)


def left_alone(sheet: Sheet) -> WetWash:
    """One wash, laid and left."""
    wash = WetWash(sheet)
    wash.fill(leaf(sheet, 0.5, 0.5, 0.40, 0.40), {"ultramarine": 0.35, "burnt_sienna": 0.12})
    return wash


def colour_let_in(sheet: Sheet) -> WetWash:
    """Two colours let into a wash as soon as it is laid."""
    wash = WetWash(sheet)
    wash.fill(leaf(sheet, 0.5, 0.5, 0.40, 0.40), {"sap_green": 0.35})
    wash.wait(0.03)
    wash.fill(leaf(sheet, 0.38, 0.42, 0.11, 0.09), {"indigo": 0.6}, water=0.5)
    wash.fill(leaf(sheet, 0.66, 0.62, 0.08, 0.08), {"quinacridone_rose": 0.6}, water=0.5)
    return wash


def water_let_in_late(sheet: Sheet) -> WetWash:
    """Clean water let into a wash that has nearly dried: a backrun."""
    wash = WetWash(sheet)
    wash.fill(leaf(sheet, 0.5, 0.5, 0.40, 0.40), {"perylene_maroon": 0.35})
    wash.wait(1.0)
    wash.fill(leaf(sheet, 0.48, 0.46, 0.09, 0.08), {}, water=5.0)
    return wash


def tilted(sheet: Sheet) -> WetWash:
    """A wash on a board that falls toward the painter."""
    wash = WetWash(sheet, tilt=(0.02, 0.25))
    wash.fill(leaf(sheet, 0.5, 0.5, 0.40, 0.40), {"indigo": 0.3})
    return wash


def lifted(sheet: Sheet) -> WetWash:
    """A light taken out of a half-dry wash with a thirsty brush."""
    wash = WetWash(sheet)
    wash.fill(leaf(sheet, 0.5, 0.5, 0.40, 0.40), {"ultramarine": 0.4})
    wash.wait(0.6)
    wash.lift(leaf(sheet, 0.42, 0.40, 0.06, 0.20))
    return wash


def dragged(sheet: Sheet) -> WetWash:
    """A band that starts loaded and ends nearly dry."""
    wash = WetWash(sheet)
    band = np.zeros((sheet.h, sheet.w), np.float32)
    band[round(0.3 * sheet.h) : round(0.7 * sheet.h), 14:-14] = 1
    along = np.broadcast_to(np.linspace(0, 1, sheet.w, dtype=np.float32), band.shape)
    wash.fill(band, {"burnt_sienna": 0.45}, dryness=0.95 * ramp(along, 0.25, 0.85))
    return wash


#: What was done to each wash, and what does it, in the order of the figure.
HANDLED: dict[str, Callable[[Sheet], WetWash]] = {
    "left alone": left_alone,
    "colour let in wet": colour_let_in,
    "water let in late": water_let_in_late,
    "the board tilted": tilted,
    "a light lifted": lifted,
    "a dry brush": dragged,
}


def handled() -> np.ndarray:
    """Paint the six washes in two rows, each with what was done to it lettered under it."""
    spec = GridSpec(width=W, cols=3, rows=2, cell_h=200, left=14, top=14, gap=34, pad_bottom=38)
    page = grid_paper(Sheet(w=W, h=spec.height, gran_px=4.0, seed=SEED)).copy()
    names = []
    boxes = [box for row in spec.boxes() for box in row]
    for i, (name, (x, y, w, h)) in enumerate(zip(HANDLED, boxes, strict=True)):
        sheet = Sheet(w=w, h=h, gran_px=4.0, seed=SEED + i, kind="cold")
        paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), COLD)
        page[y : y + h, x : x + w] = composite(HANDLED[name](sheet).dry(), paper, COLD)
        names.append(Setting(name, 17, anchor=(x + w / 2, y + h + 21), align="middle"))
    return write_over(page, names, gran_px=4.0, seed=SEED)


def ink() -> np.ndarray:
    """Paint strokes of pine soot on paper that drinks."""
    sheet = Sheet(w=W, h=INK_H, gran_px=4.0, seed=SEED, kind="xuan")
    wash = WetWash(sheet)

    def stroke(points: list[tuple[float, float]], width: float, ink: float, wet: float) -> None:
        """Lay one stroke of the brush, by its own box."""
        mark = brush_mark(
            BrushStroke(
                points=np.array(points), tuft=Tuft(width_px=width), dip=Dip(ink=ink, wet=wet)
            ),
            sheet,
        )
        soot = np.where(mark.water > 0, mark.ink, 0)
        wash.lay(water=mark.water, pigments={"pine_soot": soot}, box=mark.box)

    stroke([(40, 60), (190, 50), (330, 66)], 44, 0.60, 1.0)
    stroke([(40, 113), (190, 103), (330, 119)], 44, 0.45, 1.0)
    stroke([(400, 90), (530, 66), (680, 104)], 96, 0.20, 1.0)
    wash.wait(0.03)
    stroke([(480, 52), (512, 104), (500, 136)], 28, 0.85, 0.8)
    stroke([(596, 60), (612, 96), (640, 118)], 24, 0.60, 0.9)
    for i in range(7):
        x = 60 + 100 * i
        stroke([(x, 210), (x - 8, 300)], 32, 0.90 - 0.10 * i, 1.0 - 0.13 * i)
    return composite(wash.dry(), paper_plate(sheet, Canvas.pixels(w=W, h=INK_H), XUAN), XUAN)


def main(out_dir: Path, figure: str = "handled") -> Path:
    """Paint one figure, write it into `out_dir` as `wet-wash-<figure>.png` and return that path.

    Raises:
        ValueError: When `figure` is not one of `FIGURES`.
    """
    if figure not in FIGURES:
        raise ValueError(f"no such figure {figure!r}; the figures are {', '.join(FIGURES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"wet-wash-{figure}.png"
    save_image(handled() if figure == "handled" else ink(), path, seed=SEED)
    logger.info("wrote %s", path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Work washes while they are wet and write a PNG.")
    parser.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    parser.add_argument("--figure", choices=FIGURES, default="handled", help="the figure to paint")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    main(args.out_dir, args.figure)
