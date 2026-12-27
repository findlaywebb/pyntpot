"""One part of a drawing as densities: a fill washed, hatched, tinted or laid by a caller's function.

Key names: `Ground`, what a fill is laid on: its cover, its whole shape and the paper under it;
`lay_fill`, the density of each pigment a fill takes; `strengths_of`, how strong each is to be;
`graded`, a strength at each pixel of a part;
`point_of`, the brush or the pen a part is drawn with.

It composites nothing, lays no wet fill, which is not laid alone, and decides neither what lies in front nor where a part is.

Invariants: every density is the size of the ground it is laid on; hatching starts and runs only
where the part shows.
"""

import dataclasses
import math
from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink.brush import Brush, brush_from_id
from pyntpot.ink.crisp_washing import Drift, lay_crisp, narrow
from pyntpot.ink.handling import PENS, TINTS, Grade, Settled
from pyntpot.ink.hatching import hatch
from pyntpot.ink.keyed import keyed_rng, steady_key
from pyntpot.ink.line_directions import directions_along
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.line_redrawing import Looseness, redraw_line
from pyntpot.ink.noise import F32
from pyntpot.ink.pen import Pen
from pyntpot.ink.shapes import Shape
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tinting import tint
from pyntpot.ink.windowing import Window

#: The width of the line hatching is drawn with, in full-size pixels.
_HATCH_PX = 1.0
#: How far apart it stands where the tone is 1 and where it is palest, in the same.
_HATCH_SPACING_PX = (3.0, 9.0)
#: A brush spreads past its nominal width, so it is given this much of the line's.
_NOMINAL = 0.5
#: How a brushed hatching stroke's width goes from its start to its end, and how any of them wavers.
_HATCH_SWELL = np.array([0.6, 1.1, 0.95, 0.45])
_HATCH_WAVER = Looseness(sway_px=0.35, sway_cell_px=14.0)
#: The tints made of grain, which `spacing_px` says nothing of.
_GRAINED = ("crayon", "mezzotint")
#: No part is stronger or weaker than the rest by more than this many times what they vary by.
_FURTHEST = 2.2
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
        drift: What the paper does to a wash there.
        guides: The lines its hatching follows, in the plate's render pixels.
    """

    cover: np.ndarray
    whole: np.ndarray
    sheet: Sheet
    window: Window
    drift: Drift
    guides: Sequence[np.ndarray] = ()


def lay_fill(
    how: Settled, mix: Mapping[str, Grade | np.ndarray], ground: Ground, *, seed: int
) -> dict[str, np.ndarray]:
    """A fill's density in each pigment it takes.

    Args:
        how: How it is laid.
        mix: The pigments, each with its strength or with an array of them as large as the ground.
        ground: Where it is laid.
        seed: The part's own seed.

    Returns:
        A density for each pigment, leaving out one of no strength at all.
    """
    strengths = strengths_of(how, mix, ground.whole, seed=seed)
    cover, sheet = ground.cover, ground.sheet
    if not isinstance(how.fill, str):
        return dict(how.fill(cover, strengths, sheet, seed))
    if how.fill == "wash":
        thin = narrow(ground.whole)
        more = how.pool, how.grain
        return lay_crisp(cover, strengths, sheet, ground.drift, more=more, thin=thin)
    # Marks of its own for each pigment, so that two lie side by side.
    lay = _hatched if how.fill == "hatch" else _tinted
    return {
        name: lay(how, strength, ground, seed=seed + number)
        for number, (name, strength) in enumerate(strengths.items())
    }


def strengths_of(
    how: Settled, mix: Mapping[str, Grade | np.ndarray], whole: np.ndarray, *, seed: int
) -> dict[str, np.ndarray]:
    """How strong each pigment of a fill is to be at each pixel.

    Args:
        how: How it is laid.
        mix: The pigments, each with its strength or with an array of them.
        whole: The part's whole shape, `(h, w)`.
        seed: The part's own seed.

    Returns:
        A strength for each pigment, leaving out one of no strength at all, which is bare paper.
    """
    toward = math.radians(how.toward_deg)
    body = graded(whole, how.body, toward)
    strengths = {
        name: _varied(body * graded(whole, strength, toward), how.body_varies, name, seed)
        for name, strength in mix.items()
    }
    return {name: strength for name, strength in strengths.items() if strength.any()}


def graded(whole: np.ndarray, strength: Grade | np.ndarray, toward: float) -> np.ndarray:
    """A strength at every pixel: the same all over, or running from one end of a part to the other.

    Args:
        whole: The part's shape, `(h, w)`.
        strength: One strength, or the one it starts at and the one it comes to; an array of them
            is what it is.
        toward: The way it runs, in radians with y down.

    Returns:
        A `float32` array the shape of `whole`.
    """
    if isinstance(strength, np.ndarray):
        return strength
    if not isinstance(strength, tuple):
        return np.full(whole.shape, strength, F32)
    h, w = whole.shape
    down = (np.arange(h, dtype=F32) * F32(math.sin(toward)))[:, None]
    along = down + np.arange(w, dtype=F32) * F32(math.cos(toward))
    # A part thinner than a pixel runs across what it touches.
    inside = along[whole > (_COVERED if whole.max(initial=0.0) > _COVERED else 0)]
    if not inside.size:
        return np.full(whole.shape, strength[0], F32)
    first, last = float(inside.min()), float(inside.max())
    share = np.clip((along - F32(first)) / F32(max(last - first, 1.0)), 0.0, 1.0)
    return F32(strength[0]) + F32(strength[1] - strength[0]) * share


def _varied(strength: np.ndarray, by: float, name: str, seed: int) -> np.ndarray:
    """One part's strength in one pigment, some way off what every such part is told, 1 at most."""
    if by == 0:
        return strength
    off = float(keyed_rng(seed, "body", name).normal())
    more = math.exp(by * min(max(off, -_FURTHEST), _FURTHEST))
    return np.minimum(strength * F32(more), F32(1))


def part_seed(shape: Shape, sheet: Sheet, seed: int) -> int:
    """A seed of the part's own, from its first line at full size."""
    first = np.array(shape.lines[0]) / sheet.scale
    return int(keyed_rng(seed, "part", *steady_key(first, 1.0)).integers(1 << 31))


def point_of(how: Settled, width: float) -> Brush | Pen:
    """What a part is drawn with: a name made for a line this wide, or a brush or a pen as it is.

    Args:
        how: How the part is painted.
        width: The line's width in full-size pixels, for a name.

    Returns:
        The brush or the pen, `Handling.width` times as wide.
    """
    match how.brush:
        case Brush():
            return dataclasses.replace(how.brush, width=how.brush.width * how.width)
        case Pen():
            return dataclasses.replace(how.brush, width_px=how.brush.width_px * how.width)
        case name if name in PENS:
            return PENS[name](width * how.width)
        case name:
            return brush_from_id(name, width * _NOMINAL * how.width)[0]


def _hatched(how: Settled, local: np.ndarray, ground: Ground, *, seed: int) -> np.ndarray:
    """A fill as pen strokes, each wavering a little and thinner at its ends."""
    k = ground.sheet.scale
    near, far = how.spacing_px or _HATCH_SPACING_PX
    lines = hatch(
        _tone(ground, local),
        angle=_hatching_angle(how, ground),
        spacing_px=(near * k, far * k),
        length_px=how.length_px * k,
        seed=seed,
    )
    strokes = [redraw_line(line / k, _HATCH_WAVER, seed=seed)[0] * k for line in lines]
    point = point_of(how, _HATCH_PX)
    # A pen swells and lifts by itself.
    widths = None if isinstance(point, Pen) else [_HATCH_SWELL] * len(strokes)
    return ink_lines(strokes, point, ground.sheet, seed=seed, widths=widths)


def _tinted(how: Settled, local: np.ndarray, ground: Ground, *, seed: int) -> np.ndarray:
    """A fill as a printer's tint: grain, dots or rules."""
    kind = TINTS[str(how.fill)]
    apart = None if how.spacing_px is None or kind in _GRAINED else how.spacing_px[0]
    way = _hatching_angle(how, ground)
    if isinstance(way, np.ndarray):
        # One way for the whole part: twice the angle, since a direction has no sense.
        turned = ground.cover * np.exp(2j * way)
        way = float(np.angle(turned.sum()) / 2)
    tone = _tone(ground, local)
    return tint(tone, ground.sheet, kind=kind, grain_px=apart, angle=way, seed=seed)


def _tone(ground: Ground, local: np.ndarray) -> np.ndarray:
    """How dark each pixel of a part is to be, and nothing at all outside its edge.

    One too thin to have an inside is all edge, and is as dark at each pixel as it covers of it.
    """
    own = (ground.cover > _COVERED) | narrow(ground.whole)
    return np.where(own, ground.cover * local, F32(0))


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
