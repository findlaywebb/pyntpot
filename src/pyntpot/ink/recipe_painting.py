"""A drawing painted part by part, as a recipe says.

Key functions: `drawing_layers`, the layers of pigment a recipe lays, for a picture that has more in it;
`paint_by_recipe`, the whole picture on paper of its own.

Hatching over a wash is two recipes and the layers of the one after those of the other. At one seed the
same looseness and variation redraw a part the same in both. In the second, give a `body` of 0 to
what is not hatched, so that it still hides what is behind it, and a `stroke` of `"none"` to everything.

It reads no file and makes no shape. What a recipe does not say is done the plain way.

Invariants: nothing shows through an opaque fill in front of it: a fill is laid round the fills in
front, and a stroke stops at the outline, as redrawn, of what is in front, or at its fill where it has no
outline; where a stroke and a fill meet, the stroke lies over the fill; taking one part out moves no
other, save where `share_edges` is set, though a pen that is dipped is then fuller for the strokes
after it; at another `Sheet.scale` the drawing is the same drawing.
"""

import dataclasses
from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink.colour_thinning import as_thin_wash
from pyntpot.ink.compositing import PigmentLayer, composite
from pyntpot.ink.crisp_washing import Drift
from pyntpot.ink.handling import Grade, Recipe, Settled
from pyntpot.ink.noise import F32
from pyntpot.ink.overlapping import taken
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.part_laying import Ground, lay_fill, part_seed, strengths_of
from pyntpot.ink.pigment_registry import pigment
from pyntpot.ink.recipe_geometry import (
    PaintedPart,
    handled,
    moved_by_recipe,
    parts_to_paint,
    things_by_entry,
)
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
from pyntpot.ink.stroke_laying import ink_order, inked_strokes
from pyntpot.ink.style import PaperStyle
from pyntpot.ink.wet_filling import thing_of, wet_things
from pyntpot.ink.windowing import Window, window_round

#: How far round a fill it is worked, in full-size pixels. A wash needs 20; a caller's fill may run.
_ROOM_PX = 40
#: The paper's grain, in full-size pixels, and how much of a cold-pressed fibre it has.
_GRAN_PX, _FIBRE = 4.0, 0.25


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

    Raises:
        ValueError: When a part is laid `"wet"` and the sheet has no `kind`.
    """
    k = sheet.scale
    whole = [_sized(shape, 1 / k) for shape in shapes]
    things = things_by_entry(whole, recipe)
    hows = handled(len(whole), recipe, things)
    moved = moved_by_recipe(whole, recipe, things, seed=seed)
    parts = parts_to_paint(moved, hows, seed=seed, share_edges=recipe.share_edges)
    parts = [
        dataclasses.replace(
            part, shape=_sized(part.shape, k), front=part.front and _sized(part.front, k)
        )
        for part in parts
    ]
    guides: dict[str | None, list[np.ndarray]] = {None: []}
    for follow in {how.follow for how in hows if how.follow is not None}:
        guides[follow] = _lines_of([_sized(shape, k) for shape in moved], follow)
    fills = _fills([part for part in parts if part.fill], guides, sheet, seed)
    strokes = _Densities(sheet, ink_order(parts))
    for name, density in inked_strokes(parts, sheet, seed=seed):
        strokes.add(name, density)
    return [*fills.layers(), *strokes.layers()]


def paint_by_recipe(
    shapes: Sequence[Shape], recipe: Recipe, *, w: int, h: int, seed: int = 0, scale: float = 1.0
) -> np.ndarray:
    """A drawing painted by a recipe, on cold-pressed paper of its own.

    Once a recipe lays anything `"wet"` the paper is a sheet of the kind `"cold"`, whose tooth the water
    can find, and so it does not have the bumps it has without.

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
    kind = "cold" if any(how.fill == "wet" for how in recipe.parts.values()) else None
    sheet = Sheet(w=w, h=h, gran_px=_GRAN_PX, seed=seed, fibre=_FIBRE, scale=scale, kind=kind)
    style = PaperStyle(km_glazing=True)
    paper = paper_plate(sheet, canvas, style)
    return composite(drawing_layers(shapes, recipe, sheet, seed=seed), paper, style)


class _Densities:
    """What has been laid so far, one density a pigment, the stronger standing where two meet."""

    def __init__(self, sheet: Sheet, order: Sequence[str] = ()) -> None:
        """A bare plate, and the order of its layers for the pigments that have one."""
        self._plate = (sheet.h, sheet.w)
        self._held = {name: np.zeros(self._plate, F32) for name in order}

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


def _fills(
    parts: Sequence[PaintedPart],
    guides: Mapping[str | None, Sequence[np.ndarray]],
    sheet: Sheet,
    seed: int,
) -> _Densities:
    """Every fill, the nearest first, each laid round those before it; what is laid wet dries last."""
    in_front = np.zeros((sheet.h, sheet.w), F32)
    out = _Densities(sheet)
    drift = Drift.of(sheet)
    things = wet_things(parts, sheet, room_px=_ROOM_PX)
    for part in reversed(parts):
        whole = part.shape.mask(w=sheet.w, h=sheet.h)
        window = window_round(whole, _ROOM_PX * sheet.scale)
        if window is None:
            continue
        own, how, gap = part_seed(part.shape, sheet, seed), _thinned(part), part.how.gap_px
        thing = things[thing_of(part)] if how.fill == "wet" else None
        if thing is None:
            shape = whole[window]
            cover = np.clip(shape - taken(in_front[window], gap * sheet.scale), 0.0, 1.0)
            under = sheet._window(*window)
            under.damp = how.damp
            ground = Ground(cover, shape, under, window, drift.window(window), guides[how.follow])
            for name, density in lay_fill(how, _mix_of(part, window), ground, seed=own).items():
                out.add(name, density, window)
        else:
            strengths = strengths_of(
                how, _mix_of(part, thing.window), whole[thing.window], seed=own
            )
            thing.add(whole, strengths, gap=gap * sheet.scale, wait=how.wait)
        if hides(part.shape):
            np.maximum(in_front, whole, out=in_front)
            for other in things.values():
                if other is not thing:
                    other.hide(whole)
    for thing in things.values():
        for name, density in thing.dried(sheet, seed=seed).items():
            out.add(name, density, thing.window)
    return out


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
    """The pigments of a fill: those its recipe names, or its own colours as thin washes."""
    named = part.how.pigment
    if isinstance(named, str):
        return {named: 1.0}
    if named is not None:
        return dict(named)
    whole = dataclasses.replace(part.shape, fill_opacity=1.0)
    washes: dict[str, list[float | np.ndarray]] = {}
    for colour, strength in fill_strengths(whole, *window):
        name, thin = as_thin_wash(colour)
        washes.setdefault(name, []).append(strength * thin)
    # Two colours of a gradient may be washes of one pigment.
    return {name: sum(shares) for name, shares in washes.items()}
