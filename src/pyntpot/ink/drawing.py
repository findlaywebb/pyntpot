"""Painting a drawing: its fills laid as washes and its strokes inked with brushes.

Key function: `paint_drawing`, from the shapes `read_svg` returns to a painted picture.

It does not read the file, fit the drawing or choose brushes by itself: a shape's `class` names
a brush only through the table the caller gives. It paints one way, plainly: every wash the
same strength, no blooms, no relief. A picture that wants more is a script's, over `wash` and
`stamp`.

Invariants: a wash is painted round the shapes in front of it, so a far shape never shows
through a near one; every stroke lies over every wash; shapes, size, brushes and seed fix the
picture.
"""

from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink.brush import brush_from_id
from pyntpot.ink.compositing import PigmentLayer, composite
from pyntpot.ink.pad import ink_density
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.pigment_registry import PIGMENT_REGISTRY
from pyntpot.ink.shapes import Shape
from pyntpot.ink.sheet import Canvas, Sheet
from pyntpot.ink.stamping import stamp
from pyntpot.ink.style import PaperStyle
from pyntpot.ink.washing import wash
from pyntpot.ink.windowing import window_round

#: The size of the paper's grain, in pixels.
_GRAN_PX = 6.0
#: The strength of a fill's wash and of the pigment pooled at its edge.
_BODY, _POOL = 0.85, 0.35
#: How far round a mask its wash is worked. A wash reaches less than 20 pixels.
_REACH_PX = 40


def paint_drawing(
    shapes: Sequence[Shape],
    *,
    w: int,
    h: int,
    brushes: Mapping[str, str] | None = None,
    pen: str = "MAJ6-e",
    seed: int = 0,
) -> np.ndarray:
    """Paint a drawing's shapes on paper, its fills as washes and its strokes as ink.

    Each colour is laid in the pigment of `PIGMENT_REGISTRY` nearest to it, glazed at that
    pigment's transparency.

    Args:
        shapes: The shapes, back to front, read for this canvas by `read_svg`.
        w: The canvas's width in pixels.
        h: The canvas's height in pixels.
        brushes: The brush id each `class` in the drawing stands for. A stroke takes the brush
            of the first of its classes named here.
        pen: The brush id of every other stroke.
        seed: The seed of the paper and the bristles.

    Returns:
        The picture, `(h, w, 3)` floats in 0 to 1, for `save_image`.

    Raises:
        ValueError: When a brush id, used by the drawing or not, is not one of `brush_ids()`,
            or `w` or `h` is under 1.
    """
    if w < 1 or h < 1:
        raise ValueError(f"a canvas is at least 1 by 1, got w={w}, h={h}")
    named = {} if brushes is None else dict(brushes)
    for brush_id in (*named.values(), pen):
        brush_from_id(brush_id, 1.0)
    sheet = Sheet(w=w, h=h, gran_px=_GRAN_PX, seed=seed)
    style = PaperStyle(km_glazing=True)
    paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), style)
    layers = [*_washes(shapes, sheet), *_inks(shapes, sheet, named, pen, seed)]
    return composite(layers, paper, style)


def _layer(density: np.ndarray, colour: str) -> PigmentLayer:
    """A density in the pigment nearest to one of the drawing's colours."""
    pigment = PIGMENT_REGISTRY.nearest(colour)
    if pigment.transparency is None:
        return density, pigment.colour.rgb
    return density, pigment.colour.rgb, pigment.transparency


def _washes(shapes: Sequence[Shape], sheet: Sheet) -> list[PigmentLayer]:
    """A wash for each filled shape, back to front, painted round the shapes in front of it."""
    layers: list[PigmentLayer] = []
    in_front = np.zeros((sheet.h, sheet.w), np.float32)
    for shape in reversed(shapes):
        if shape.fill is None:
            continue
        mask = shape.mask(w=sheet.w, h=sheet.h)
        layers.append(_layer(_wash_round(mask, in_front, sheet), shape.fill))
        in_front = np.maximum(in_front, mask)
    return layers[::-1]


def _wash_round(mask: np.ndarray, in_front: np.ndarray, sheet: Sheet) -> np.ndarray:
    """A wash of what a mask leaves showing, worked only as far round it as it reaches."""
    density = np.zeros_like(mask)
    window = window_round(mask, _REACH_PX)
    if window is not None:
        cover = np.clip(mask[window] - in_front[window], 0, 1)
        density[window] = wash(cover, sheet._window(*window), body=_BODY, pool=_POOL)
    return density


def _inks(
    shapes: Sequence[Shape], sheet: Sheet, brushes: Mapping[str, str], pen: str, seed: int
) -> list[PigmentLayer]:
    """An ink layer for each stroked shape, in the brush its class names.

    A brush spreads past its nominal width, so it is given half the stroke's.
    """
    layers: list[PigmentLayer] = []
    rng = np.random.default_rng(seed)
    for shape in shapes:
        if shape.stroke is None:
            continue
        brush_id = next((brushes[name] for name in shape.classes if name in brushes), pen)
        brush, _ = brush_from_id(brush_id, shape.stroke_width / 2)
        acc = np.zeros((sheet.h, sheet.w), np.float32)
        for line in shape.lines:
            stamp(acc, np.array(line), brush, rng)
        layers.append(_layer(ink_density(acc, brush, sheet), shape.stroke))
    return layers
