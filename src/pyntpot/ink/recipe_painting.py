"""A drawing painted part by part, as a recipe says.

Key functions: `drawing_layers`, the layers of pigment a recipe lays, for a picture that has more in it;
`paint_by_recipe`, the whole picture on paper of its own.

Hatching over a wash is two recipes. Move and redraw the shapes first (`warp`, `vary`, `redraw`), lay
the layers of the one, then those of the other, which has `"*"` at a `body` of 0, so that every part
still hides what is behind it, and names only what it hatches.

It reads no file and makes no shape. What a recipe does not say is done the plain way.

Invariants: a fill is laid round the fills in front of it, so a far part never shows through a near
one that is opaque; every stroke lies over every fill; taking one part out moves no other, save where `share_edges`
is set, though a pen that is dipped is then fuller for the strokes after it; at another `Sheet.scale`
the drawing is the same drawing.
"""

import dataclasses
from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.compositing import PigmentLayer, composite
from pyntpot.ink.handling import Grade, Recipe, Settled, settled
from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.noise import F32, chamfer_distance
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.part_laying import Ground, lay_fill, point_of
from pyntpot.ink.pigment_registry import PIGMENT_REGISTRY, pigment
from pyntpot.ink.recipe_geometry import PaintedPart, moved_by_recipe, parts_to_paint
from pyntpot.ink.selecting import matches
from pyntpot.ink.shapes import (
    Shape,
    carried,
    fill_strengths,
    hides,
    line_arrays,
    with_lengths,
)
from pyntpot.ink.sheet import Canvas, Sheet
from pyntpot.ink.stroke_dashing import inked_lines
from pyntpot.ink.style import PaperStyle
from pyntpot.ink.windowing import Window, window_round

#: How far round a fill it is worked, in full-size pixels. A wash needs 20; a caller's fill may run.
_ROOM_PX = 40
#: The paper's grain, in full-size pixels, and how much of a cold-pressed fibre it has.
_GRAN_PX, _FIBRE = 4.0, 0.25
#: Strokes whose widths round to one of these, in full-size pixels, are drawn together.
_WIDTH_STEP = 0.1
_COVERED = 0.5


def drawing_layers(
    shapes: Sequence[Shape], recipe: Recipe, sheet: Sheet, *, seed: int = 0
) -> list[PigmentLayer]:
    """The layers a drawing is painted in, for `composite`.

    Args:
        shapes: The drawing, back to front, in the sheet's render pixels.
        recipe: How it is painted. Its lengths are in full-size pixels.
        sheet: The paper it is painted on.
        seed: What every stray, variation and stroke is drawn from.

    Returns:
        A layer for each pigment the fills take and, after those, one for each pigment the strokes
        take. All that is filled, or all that is stroked, in one pigment is in one layer.
    """
    k = sheet.scale
    hows = [settled(shape, recipe) for shape in shapes]
    moved = moved_by_recipe([_sized(shape, 1 / k) for shape in shapes], recipe, seed=seed)
    parts = parts_to_paint(moved, hows, seed=seed, share_edges=recipe.share_edges)
    parts = [dataclasses.replace(part, shape=_sized(part.shape, k)) for part in parts]
    guides: dict[str | None, list[np.ndarray]] = {None: []}
    for follow in {how.follow for how in hows if how.follow is not None}:
        guides[follow] = _lines_of([_sized(shape, k) for shape in moved], follow)
    fills = _fills([part for part in parts if part.fill], guides, sheet, seed)
    strokes = _strokes([part for part in parts if not part.fill], sheet, seed)
    return [*fills.layers(), *strokes.layers()]


def paint_by_recipe(
    shapes: Sequence[Shape], recipe: Recipe, *, w: int, h: int, seed: int = 0, scale: float = 1.0
) -> np.ndarray:
    """A drawing painted by a recipe, on cold-pressed paper of its own.

    Args:
        shapes: The drawing, back to front, in the picture's own pixels.
        recipe: How it is painted.
        w: The picture's width in pixels.
        h: The picture's height in pixels.
        seed: The seed of the paper, the straying and the strokes.
        scale: Pixels to one full-size pixel, as `Sheet` has it: under 1 for a proof. Give shapes
            of the size it is painted; the recipe's lengths stay as they are.

    Returns:
        The picture, `(h, w, 3)` floats in 0 to 1, for `save_image`.

    Raises:
        ValueError: When `w` or `h` is under 1.
    """
    canvas = Canvas.pixels(w=w, h=h)
    sheet = Sheet(w=w, h=h, gran_px=_GRAN_PX, seed=seed, fibre=_FIBRE, scale=scale)
    style = PaperStyle(km_glazing=True)
    paper = paper_plate(sheet, canvas, style)
    return composite(drawing_layers(shapes, recipe, sheet, seed=seed), paper, style)


class _Densities:
    """What has been laid so far, one density a pigment, the stronger standing where two meet."""

    def __init__(self, sheet: Sheet) -> None:
        """A bare plate."""
        self._plate = (sheet.h, sheet.w)
        self._held: dict[str, np.ndarray] = {}

    def add(self, name: str, density: np.ndarray, window: Window | None = None) -> None:
        """Put a density with the others of its pigment, over all the plate or in a window of it."""
        held = self._held.setdefault(name, np.zeros(self._plate, F32))
        part = held if window is None else held[window]
        np.maximum(part, density, out=part)

    def layers(self) -> list[PigmentLayer]:
        """Each density with the colour and transparency of its pigment."""
        out: list[PigmentLayer] = []
        for name, density in self._held.items():
            found = pigment(name)
            if found.transparency is None:
                out.append((density, found.colour.rgb))
            else:
                out.append((density, found.colour.rgb, found.transparency))
        return out


def _sized(shape: Shape, k: float) -> Shape:
    """A shape at another size."""
    if k == 1:
        return shape
    lines = line_arrays(shape)
    return carried(with_lengths(shape, k), lines, [line * k for line in lines])


def _part_seed(shape: Shape, sheet: Sheet, seed: int) -> int:
    """A seed of the part's own, from its first line at full size."""
    first = np.array(shape.lines[0]) / sheet.scale
    return int(keyed_rng(seed, "part", *line_key(first, 1.0)).integers(1 << 31))


def _fills(
    parts: Sequence[PaintedPart],
    guides: Mapping[str | None, Sequence[np.ndarray]],
    sheet: Sheet,
    seed: int,
) -> _Densities:
    """Every fill, the nearest first, each laid round those before it."""
    in_front = np.zeros((sheet.h, sheet.w), F32)
    out = _Densities(sheet)
    for part in reversed(parts):
        whole = part.shape.mask(w=sheet.w, h=sheet.h)
        window = window_round(whole, _ROOM_PX * sheet.scale)
        if window is None:
            continue
        whole, front = whole[window], in_front[window]
        cover = _showing(whole, front, part.how.gap_px * sheet.scale)
        ground = Ground(cover, whole, sheet._window(*window), window, guides[part.how.follow])
        own = _part_seed(part.shape, sheet, seed)
        for name, density in lay_fill(
            _thinned(part), _mix_of(part, window), ground, seed=own
        ).items():
            out.add(name, density, window)
        if hides(part.shape):
            np.maximum(front, whole, out=front)
    return out


def _showing(whole: np.ndarray, in_front: np.ndarray, gap: float) -> np.ndarray:
    """What of a part is not behind another, less a gap of dry paper round what is in front."""
    cover = np.clip(whole - in_front, 0.0, 1.0)
    if gap and in_front.any():
        away = chamfer_distance(in_front > _COVERED)
        cover = cover * np.clip(away - F32(gap - 0.5), 0.0, 1.0)
    return cover


def _lines_of(shapes: Sequence[Shape], selector: str) -> list[np.ndarray]:
    """The lines of every shape a selector picks, painted or not."""
    return [line for shape in shapes if matches(shape, selector) for line in line_arrays(shape)]


def _thinned(part: PaintedPart) -> Settled:
    """How a part is painted, its fill as much weaker as the drawing has it translucent."""
    body, k = part.how.body, part.shape.fill_opacity
    if k == 1:
        return part.how
    weaker = (body[0] * k, body[1] * k) if isinstance(body, tuple) else body * k
    return dataclasses.replace(part.how, body=weaker)


def _mix_of(part: PaintedPart, window: Window) -> dict[str, Grade | np.ndarray]:
    """The pigments of a fill: those its recipe names, or the nearest to its colour or its colours."""
    named = part.how.pigment
    if isinstance(named, str):
        return {named: 1.0}
    if named is not None:
        return dict(named)
    whole = dataclasses.replace(part.shape, fill_opacity=1.0)
    out: dict[str, Grade | np.ndarray] = {}
    for colour, strength in fill_strengths(whole, *window):
        name = PIGMENT_REGISTRY.nearest(colour).name
        held = out.get(name)
        # Two colours of a gradient may be nearest to one pigment.
        out[name] = held + strength if isinstance(held, np.ndarray) else strength
    return out


def _strokes(parts: Sequence[PaintedPart], sheet: Sheet, seed: int) -> _Densities:
    """Every stroke, those of one pigment, brush or pen and width inked together."""
    out = _Densities(sheet)
    points: dict[object, list[PaintedPart]] = {}
    for part in parts:
        how, width = part.how, part.shape.stroke_width / sheet.scale * part.how.width
        if isinstance(how.stroke, str):
            # A name is made as wide as the stroke; a brush or a pen has a width of its own.
            size = round(width / _WIDTH_STEP) if isinstance(how.brush, str) else how.width
            point = id(how.brush) if isinstance(how.brush, Brush) else how.brush
            key = (_ink_of(part), point, size, part.shape.stroke_opacity)
            points.setdefault(key, []).append(part)
        else:
            own = _part_seed(part.shape, sheet, seed)
            density = how.stroke(inked_lines(part.shape, None), width, sheet, own)
            out.add(_ink_of(part), density * F32(part.shape.stroke_opacity))
    for alike in points.values():
        first = alike[0]
        point = point_of(first.how, first.shape.stroke_width / sheet.scale)
        lines = [
            line for part in alike for line in inked_lines(part.shape, point, scale=sheet.scale)
        ]
        density = ink_lines(lines, point, sheet, seed=seed)
        out.add(_ink_of(first), density * F32(first.shape.stroke_opacity))
    return out


def _ink_of(part: PaintedPart) -> str:
    """The pigment of a stroke: the one its recipe names, or the nearest to its colour."""
    return part.how.ink or PIGMENT_REGISTRY.nearest(part.shape.stroke or "").name
