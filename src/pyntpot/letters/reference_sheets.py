"""The reference sheets: every pigment and every brush painted and named, to choose from.

Key functions: `paint_pigment_sheet`, each pigment as washes, light to deep, with its transparency and
Colour Index code; `paint_brush_sheet`, every brush id stroked once. `wash_rows` is the
pigment sheet before it is lettered, with the washes' boxes, and `WashRows` what it returns.

Both are here and not in `ink` because a sheet is read by the names lettered on it. Neither
sheet shows a theme's own pigments or palettes, writes a file, or shows the nib: a nib is a
few numbers of `NibStyle` and not a catalogue.

Invariants: every seed is fixed, so a sheet is the same picture on every run; the pigments and
brush ids come from the registry and the brush tables, so a new one is on its sheet, but for a
pigment that covers, which is painted when it is named.
"""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from pyntpot.ink.brush import brush_from_id, brush_ids
from pyntpot.ink.compositing import PigmentLayer, composite
from pyntpot.ink.pad import ink_density
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.pigment_registry import PIGMENT_REGISTRY
from pyntpot.ink.pigment_table import Pigment
from pyntpot.ink.sheet import Canvas, Sheet, rgb
from pyntpot.ink.stamping import stamp
from pyntpot.ink.style import PaperStyle
from pyntpot.ink.washing import wash
from pyntpot.letters.grid_labels import LabelStyle, label_grid
from pyntpot.letters.setting import Setting

#: A cell of a sheet: its left, top, width and height, in pixels.
Cell = tuple[int, int, int, int]

#: The strengths of a pigment's washes, across, when none are given.
STRENGTHS: tuple[float, ...] = (0.3, 0.6, 0.9)
#: The width the pigment sheet's sizes are given at, in pixels.
PIGMENT_SHEET_W = 720
#: The pooled-edge share of a pigment's wash.
_POOL = 0.25
#: What pale paint that covers is laid on, at full strength: on cream paper it shows nothing.
_GROUND = PIGMENT_REGISTRY.get("indigo")
#: The mean of its red, green and blue, 0 to 255, over which a pigment is pale.
_PALE = 128
#: The seed of the pigment sheet's paper, and its grain at the design width, in pixels.
_PIGMENT_SEED, _PIGMENT_GRAN_PX = 7, 40.0
#: How a sheet's names are lettered, and the size of the pigment sheet's headings and values.
_LABELS = LabelStyle(col_dy=12)
_SMALL_PX, _VALUE_PX = 14.0, 21.0

#: The treatments across the brush sheet.
_TREATMENTS = 8
#: The brush sheet's cell, the room left of and above the cells, and its margin, in pixels.
_BRUSH_CELL_W, _BRUSH_CELL_H, _BRUSH_LEFT, _BRUSH_TOP, _MARGIN = 96, 46, 92, 44, 16
#: The width every brush is stroked at, in pixels: wide enough to show what a treatment does.
_STROKE_PX = 7.0
#: The brush sheet's grain, in pixels, and the seed of its paper and its bristles.
_BRUSH_GRAN_PX, _BRUSH_SEED = 8.0, 11


class WashRows(NamedTuple):
    """The pigment sheet before it is lettered.

    Attributes:
        image: The painted sheet, `(h, w, 3)` floats in 0 to 1.
        boxes: Each pigment's washes, a row for each pigment.
        names: The pigments, one for each row.
    """

    image: np.ndarray
    boxes: list[list[Cell]]
    names: tuple[str, ...]


def wash_rows(
    names: Sequence[str] | None = None,
    *,
    strengths: Sequence[float] = STRENGTHS,
    width: int = PIGMENT_SHEET_W,
) -> WashRows:
    """Paint the pigment sheet's washes on paper, before any lettering.

    Takes and refuses what `paint_pigment_sheet` does.
    """
    if width < 1:
        raise ValueError(f"a sheet is at least 1 pixel wide, got {width}")
    if not strengths:
        raise ValueError("a pigment is painted at one strength or more, got none")
    found = [PIGMENT_REGISTRY.get(name) for name in names or ()] or [
        pigment for pigment in PIGMENT_REGISTRY.pigments if not pigment.covers
    ]
    unit = width / PIGMENT_SHEET_W
    left, top, gap, cell_h = (round(design * unit) for design in (215, 40, 8, 26))
    across = len(strengths)
    cell_w = (width - left - round(160 * unit) - gap * (across - 1)) // across
    boxes = [
        [
            (left + column * (cell_w + gap), top + row * (cell_h + gap), cell_w, cell_h)
            for column in range(across)
        ]
        for row in range(len(found))
    ]
    height = top + len(found) * (cell_h + gap) - gap + round(14 * unit)
    sheet = Sheet(w=width, h=height, gran_px=_PIGMENT_GRAN_PX * unit, seed=_PIGMENT_SEED)
    image = _bare_paper(sheet)
    for column, strength in enumerate(strengths):
        mask = np.zeros((height, width), np.float32)
        for row in boxes:
            x, y, w, h = row[column]
            mask[y : y + h, x : x + w] = 1.0
        density = wash(mask, sheet, body=strength, pool=_POOL)
        for pigment, row in zip(found, boxes, strict=True):
            x, y, w, h = row[column]
            crop = (slice(y, y + h), slice(x, x + w))
            layers = [_layer(density[crop], pigment)]
            if pigment.covers and np.mean(pigment.colour.rgb8) > _PALE:
                layers.insert(0, _layer(np.ones((h, w), np.float32), _GROUND))
            image[crop] = composite(layers, image[crop], PaperStyle(km_glazing=True))
    return WashRows(image, boxes, tuple(pigment.name for pigment in found))


def paint_pigment_sheet(
    names: Sequence[str] | None = None,
    *,
    strengths: Sequence[float] = STRENGTHS,
    width: int = PIGMENT_SHEET_W,
) -> np.ndarray:
    """Paint each pigment as a row of washes, with its name and numbers lettered.

    A row holds the pigment's name, its washes glazed at its own transparency,
    with their strengths above them, and that transparency. A pale pigment that covers is laid on
    a ground of full-strength indigo. When any of the pigments has a Colour Index code, a
    last column letters the codes.

    Args:
        names: The pigments, each a name in `PIGMENT_REGISTRY`, down the sheet in this order;
            None, or none, is every pigment in the registry that does not cover.
        strengths: The strength of each wash in a row, across: `wash`'s `body`.
        width: The sheet's width in pixels. Everything on it is scaled to match.

    Returns:
        The painted sheet, `(h, width, 3)` floats in 0 to 1, for `save_image`.

    Raises:
        ValueError: When a name is not in the registry, `width` is under 1, or there are no
            strengths.
    """
    painted = wash_rows(names, strengths=strengths, width=width)
    unit = width / PIGMENT_SHEET_W
    small = _LABELS.scaled(unit, px=_SMALL_PX)
    x, top, w, _ = painted.boxes[0][-1]
    margin = x + w + round(18 * unit)
    code_x = margin + 66 * unit
    pigments = [PIGMENT_REGISTRY.get(name) for name in painted.names]
    notes = [_note("transp.", small.px, (margin, top - small.col_dy))]
    if any(pigment.colour_index is not None for pigment in pigments):
        notes.append(_note("CI", small.px, (code_x, top - small.col_dy)))
    for pigment, row in zip(pigments, painted.boxes, strict=True):
        baseline = row[0][1] + row[0][3] / 2 + 7 * unit
        if pigment.transparency is not None:
            notes.append(_note(f"{pigment.transparency:.2f}", _VALUE_PX * unit, (margin, baseline)))
        if pigment.colour_index is not None:
            notes.append(_note(pigment.colour_index, _VALUE_PX * unit, (code_x, baseline)))
    return label_grid(
        painted.image, painted.boxes, strengths, painted.names, _LABELS.scaled(unit), extra=notes
    )


def paint_brush_sheet() -> np.ndarray:
    """Stroke every brush id once, 7 pixels wide, with the ids lettered round the sheet.

    One row for each prefix and ink column, named by its first id, such as `MAJ1-a`; one
    column for each treatment, `1` to `8`. The brush in the row `MAJ1-a` and the column `5`
    is `MAJ5-a`.

    Returns:
        The painted sheet, `(h, w, 3)` floats in 0 to 1, for `save_image`.
    """
    rows: dict[tuple[str, str], list[str]] = {}
    for brush_id in brush_ids():
        rows.setdefault((brush_id[:3], brush_id[-1]), []).append(brush_id)
    boxes = [
        [
            (
                _BRUSH_LEFT + column * _BRUSH_CELL_W,
                _BRUSH_TOP + row * _BRUSH_CELL_H,
                _BRUSH_CELL_W,
                _BRUSH_CELL_H,
            )
            for column in range(_TREATMENTS)
        ]
        for row in range(len(rows))
    ]
    w = _BRUSH_LEFT + _TREATMENTS * _BRUSH_CELL_W + _MARGIN
    h = _BRUSH_TOP + len(rows) * _BRUSH_CELL_H + _MARGIN
    sheet = Sheet(w=w, h=h, gran_px=_BRUSH_GRAN_PX, seed=_BRUSH_SEED)
    by_ink: dict[str, np.ndarray] = {}
    cells = [cell for row in boxes for cell in row]
    ids = [brush_id for row in rows.values() for brush_id in row]
    for index, (brush_id, cell) in enumerate(zip(ids, cells, strict=True)):
        brush, ink_hex = brush_from_id(brush_id, _STROKE_PX)
        acc = np.zeros((h, w), np.float32)
        stamp(acc, _cell_line(cell), brush, np.random.default_rng(_BRUSH_SEED + index))
        by_ink[ink_hex] = np.maximum(by_ink.get(ink_hex, 0.0), ink_density(acc, brush, sheet))
    layers: list[PigmentLayer] = [(density, rgb(ink)) for ink, density in by_ink.items()]
    image = composite(layers, _bare_paper(sheet), PaperStyle())
    columns = range(1, _TREATMENTS + 1)
    return label_grid(image, boxes, columns, [row[0] for row in rows.values()], _LABELS)


def _layer(density: np.ndarray, pigment: Pigment) -> PigmentLayer:
    """A density in a pigment, at the pigment's own transparency where it has one."""
    if pigment.transparency is None:
        return (density, rgb(pigment.colour))
    return (density, rgb(pigment.colour), pigment.transparency)


def _bare_paper(sheet: Sheet) -> np.ndarray:
    """The paper of the whole sheet, with no foxing to be taken for paint."""
    return paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), PaperStyle(paper_foxing=0.0))


def _note(text: str, px: float, at: tuple[float, float]) -> Setting:
    """A heading or a value in the pigment sheet's right margin."""
    return Setting(text, px, anchor=at, backing_wash=False)


def _cell_line(cell: Cell) -> np.ndarray:
    """A gentle S-shaped line across one cell of the brush sheet."""
    left, top, w, h = cell
    t = np.linspace(0.0, 1.0, 60)
    return np.column_stack([left + 8 + t * (w - 20), top + h / 2 + 7 * np.sin(2 * np.pi * t)])
