"""One part of a drawing as densities: a fill washed, hatched or laid by the caller's own function.

Key names: `Ground`, what a fill is laid on: its cover, its whole shape and the paper under it;
`lay_fill`, the density of each pigment a fill takes; `graded`, a strength at each pixel of a part;
`brush_of` and `drawn`, the brush a part is drawn with and lines inked with it.

It composites nothing, and decides neither what lies in front nor where a part is.

Invariants: every density is the size of the ground it is laid on; hatching starts and runs only
where the part shows.
"""

import dataclasses
import math
from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink.brush import Brush, brush_from_id
from pyntpot.ink.handling import Grade, Settled
from pyntpot.ink.hatching import hatch
from pyntpot.ink.line_directions import directions_along
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.line_redrawing import Looseness, redraw_line
from pyntpot.ink.noise import F32
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import WashOptions, wash
from pyntpot.ink.windowing import Window

#: The width of a hatching stroke's brush, in full-size pixels.
_HATCH_PX = 0.5
#: How a hatching stroke's width goes from its start to its end, and how the stroke wavers.
_HATCH_SWELL = np.array([0.6, 1.1, 0.95, 0.45])
_HATCH_WAVER = Looseness(sway_px=0.35, sway_cell_px=14.0)
#: A pixel is a part's own where the part covers more than this of it.
_COVERED = 0.5


@dataclasses.dataclass(frozen=True)
class Ground:
    """Where a fill is laid.

    Attributes:
        cover: Where it goes, once what lies in front is taken out, `(h, w)` in 0 to 1.
        whole: The part's whole shape, which its strength is graded across.
        sheet: The paper under it, as large as the cover.
        window: Where on the plate that is.
        guides: The lines its hatching follows, in the plate's render pixels.
    """

    cover: np.ndarray
    whole: np.ndarray
    sheet: Sheet
    window: Window
    guides: Sequence[np.ndarray] = ()


def lay_fill(
    how: Settled, mix: Mapping[str, Grade], ground: Ground, *, seed: int
) -> dict[str, np.ndarray]:
    """A fill's density in each pigment it takes.

    Args:
        how: How it is laid.
        mix: The pigments, each with its strength.
        ground: Where it is laid.
        seed: The part's own seed.

    Returns:
        A density for each pigment, leaving out one of no strength at all.
    """
    toward = math.radians(how.toward_deg)
    body = graded(ground.whole, how.body, toward)
    out = {}
    for number, (name, strength) in enumerate(mix.items()):
        local = body * graded(ground.whole, strength, toward)
        if not local.any():
            continue  # bare paper
        if not isinstance(how.fill, str):
            out[name] = how.fill(ground.cover, local, ground.sheet, seed)
        elif how.fill == "hatch":
            # A set of strokes of its own for each pigment, so that two lie side by side.
            out[name] = _hatched(how, local, ground, seed=seed + number)
        else:
            options = WashOptions(gran=how.grain)
            pool = local * F32(how.pool)
            out[name] = wash(ground.cover, ground.sheet, body=local, pool=pool, options=options)
    return out


def graded(whole: np.ndarray, strength: Grade, toward: float) -> np.ndarray:
    """A strength at every pixel: the same all over, or running from one end of a part to the other.

    Args:
        whole: The part's shape, `(h, w)`.
        strength: One strength, or the one it starts at and the one it comes to.
        toward: The way it runs, in radians with y down.

    Returns:
        A `float32` array the shape of `whole`.
    """
    if not isinstance(strength, tuple):
        return np.full(whole.shape, strength, F32)
    h, w = whole.shape
    down = (np.arange(h, dtype=F32) * F32(math.sin(toward)))[:, None]
    along = down + np.arange(w, dtype=F32) * F32(math.cos(toward))
    inside = along[whole > _COVERED]
    if not inside.size:
        return np.full(whole.shape, strength[0], F32)
    first, last = float(inside.min()), float(inside.max())
    share = np.clip((along - F32(first)) / F32(max(last - first, 1.0)), 0.0, 1.0)
    return F32(strength[0]) + F32(strength[1] - strength[0]) * share


def brush_of(how: Settled, width: float) -> Brush:
    """The brush a part is drawn with: an id made this many full-size pixels wide, or a brush as it is.

    Args:
        how: How the part is painted.
        width: The width for an id.

    Returns:
        The brush, `Handling.width` times as wide.
    """
    if isinstance(how.brush, Brush):
        return dataclasses.replace(how.brush, width=how.brush.width * how.width)
    return brush_from_id(how.brush, width * how.width)[0]


def drawn(
    lines: Sequence[np.ndarray],
    brush: Brush,
    sheet: Sheet,
    *,
    seed: int,
    widths: Sequence[np.ndarray | None] | None = None,
) -> np.ndarray:
    """Lines in render pixels, inked with a brush whose width is in full-size pixels."""
    if sheet.scale != 1:
        brush = dataclasses.replace(brush, width=brush.width * sheet.scale)
    return ink_lines(lines, brush, sheet, seed=seed, widths=widths)


def _hatched(how: Settled, local: np.ndarray, ground: Ground, *, seed: int) -> np.ndarray:
    """A fill as pen strokes, each wavering a little and thinner at its ends."""
    k = ground.sheet.scale
    near, far = how.spacing_px
    lines = hatch(
        np.where(ground.cover > _COVERED, ground.cover * local, F32(0)),
        angle=_hatching_angle(how, ground),
        spacing_px=(near * k, far * k),
        length_px=how.length_px * k,
        seed=seed,
    )
    strokes = [redraw_line(line / k, _HATCH_WAVER, seed=seed)[0] * k for line in lines]
    swell = [_HATCH_SWELL] * len(strokes)
    return drawn(strokes, brush_of(how, _HATCH_PX), ground.sheet, seed=seed, widths=swell)


def _hatching_angle(how: Settled, ground: Ground) -> float | np.ndarray:
    """The way hatching runs on one part, in radians: by its guides, by its field or by its angle."""
    rows, columns = ground.window
    if ground.guides:
        guides = [line - (columns.start, rows.start) for line in ground.guides]
        way = directions_along(guides, ground.whole)
        if way is not None:
            return way
    angle = how.toward_deg if how.angle_deg is None else how.angle_deg
    if isinstance(angle, np.ndarray):
        return np.radians(angle[rows, columns])
    return math.radians(angle)
