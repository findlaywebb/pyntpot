"""Printing from a block of wood by hand: a cut line, flat colour, and the paper's fibres in it.

Key types: `Impression`, how one block prints. Key functions: `cut_block`, a drawn mark as a knife
leaves it in the wood; `print_block`, one block's colour as a density for `composite`; and
`emboss`, paper pressed by a block with no colour on it.

A woodblock print is made of flat shapes, one block a colour, and the line is a block too. So there
is no wash and no pooled rim in it. What shows the hand is that the colour is squeezed a little to
the edges of what is cut, that fibres of the paper stand proud and stay bare, that the plank's
grain and the arcs of the baren show in a wide flat, and that no two blocks land quite in register.

It draws nothing and picks no order: print the colours pale to dark, and the line first or last.
`wood_grain` and `bokashi` are in `wood_fields`. For a shift alone, or an edge that a colourist
missed, see `misfit`.

Invariants: a density is 0 wherever the block, once it is shifted, is bare; the arrays given are not
changed; the fibres that stand proud are the paper's, the same for every block on one sheet.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.field_shaping import slopes
from pyntpot.ink.grain import smoothed, tooth
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.line_geometry import thinned
from pyntpot.ink.mask_tracing import traced
from pyntpot.ink.noise import F32, ranked, smoothstep
from pyntpot.ink.raster import fill_cov
from pyntpot.ink.sheet import Canvas, Sheet
from pyntpot.ink.wood_fields import streaks

#: Samples a pixel each way when a cut shape is filled.
_FINE = 4
#: The blur that takes off what is too thin to leave standing, as a share of the thinnest line: a
#: line that wide, blurred so far, is half as high at its middle.
_TRIM = 0.74
#: A mark this strong is a line to cut, and one half as strong is at its edge.
_SOLID = 0.8
#: The points of a closed triangle, and the sine of a turn so slight that two cuts are one.
_TRIANGLE, _HARDLY = 4, 0.02
#: How far in from an edge the colour is squeezed, and how much more of it lies there, as a share.
_SQUEEZE_PX, _SQUEEZE = 1.7, 0.45
#: The paper's fibres, laid three ways about the page's horizontal: how wide in full-size pixels,
#: how much longer than wide, and the way they lie, in radians.
_FIBRES = ((1.7, 9.0, 0.0), (1.5, 6.0, 0.42), (1.5, 6.0, -0.36))
#: How much each counts, and the paper's tooth.
_WEIGHTS, _TOOTH = (0.62, 0.42, 0.42), 0.4
#: The least spread fibres have, for a sheet too small to show any.
_FLAT = 1e-6
#: The slow change of tone along the block, as a share of it, with its cell and stretch.
_SLOW, _SLOW_CELL = 0.12, (38.0, 11.0)
#: The most of a flat that stands proud, at a `fleck` of 1, how gradually, and what is left there.
_PROUD, _PROUD_STEP, _LEFT = 0.10, 0.24, 0.55
#: How much the tone follows the fibres everywhere, at a `fleck` of 1.
_FOLLOWS = 0.75
#: How far the paper takes to come down over the edge of a block that presses it.
_PRESSED_PX = 1.4
#: The baren's turn: its radius, the pitch of its cords, and how far apart the turns are.
_TURN_PX, _CORD_PX, _APART_PX = 62.0, 5.5, 52.0


@dataclass(frozen=True, kw_only=True, eq=False)
class Impression:
    """How a block prints: what shows in its colour, and where it lands.

    Attributes:
        grain: The plank's lines, from `wood_grain`, or None for a block that shows none. A key
            line shows none.
        grain_share: How much paler the hardest of the wood prints, as a share.
        baren: How much the arcs of the baren show, as a share of the tone.
        fleck: How much bare fibre shows, 0 to 1: 0.35 for a good impression, 1 for a dry one.
        shift_px: How far the block lands from its mark, across and down, in full-size pixels. One
            to three is a careful printer; give each block its own.

    Raises:
        ValueError: When a share is not in 0 to 1, or a shift is not finite.
    """

    grain: np.ndarray | None = None
    grain_share: float = 0.3
    baren: float = 0.12
    fleck: float = 0.35
    shift_px: tuple[float, float] = (0.0, 0.0)

    def __post_init__(self) -> None:
        """Refuse what no printer could do."""
        for name in ("grain_share", "baren", "fleck"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} is 0 to 1, got {getattr(self, name)}")
        if not all(math.isfinite(shift) for shift in self.shift_px):
            raise ValueError(f"shift_px is finite, got {self.shift_px}")


def cut_block(
    drawn: np.ndarray, sheet: Sheet, *, facet_px: float = 0.7, finest_px: float = 1.5
) -> np.ndarray:
    """A drawn mark as a knife leaves it standing in the wood.

    The knife goes in straight cuts, so a curve comes out in facets, crisp on both sides. What is
    too thin to stand breaks away, so a line that tapered to a hair ends short and blunt.
    A brush line for a key block wants a high `Dip.carry`: where it runs dry it breaks up here.

    Args:
        drawn: The mark, `(h, w)` in 0 to 1: a stroke of `lay_strokes`, a pen's line, or a mask.
        sheet: The paper.
        facet_px: The furthest a cut strays from what was drawn. More is a coarser block.
        finest_px: The thinnest line that is left standing.

    Returns:
        The block, `(h, w)` in 0 to 1: 1 where it stands and prints.

    Raises:
        ValueError: When the mark is not the sheet's shape, or either length is under 0.
    """
    checked("drawn", drawn, (sheet.h, sheet.w))
    checked("facet_px", facet_px)
    checked("finest_px", finest_px)
    solid = np.minimum(drawn.astype(F32) / F32(_SOLID), 1)
    kept = _softened(solid, _TRIM * finest_px * sheet.scale)
    stray = facet_px * sheet.scale
    beyond = math.ceil(4 * stray) + 2
    outlines = traced(np.pad(kept, beyond, mode="edge"), 0.0)
    rings = [_faceted(outline, stray) - beyond for outline in outlines]
    canvas = Canvas.pixels(w=sheet.w, h=sheet.h)
    return fill_cov([[(x, sheet.h - y) for x, y in ring.tolist()] for ring in rings], canvas, _FINE)


def print_block(
    block: np.ndarray,
    sheet: Sheet,
    *,
    tone: float | np.ndarray = 1.0,
    impression: Impression | None = None,
    seed: int = 0,
) -> np.ndarray:
    """One block's colour, printed on damp paper with a baren.

    Args:
        block: What stands, `(h, w)` in 0 to 1, from `cut_block` or any mask; more counts as 1.
        sheet: The paper.
        tone: How strong the colour is on the block, 0 to 1: a number, or a field from `bokashi`.
        impression: How it prints. None is `Impression()`.
        seed: Give each block its own: the baren went differently over each.

    Returns:
        A density, `(h, w)` in 0 to 1, for a layer of `composite`.

    Raises:
        ValueError: When an array is not the sheet's shape, or a value is under 0, or the tone is
            over 1.
    """
    shape, k = (sheet.h, sheet.w), sheet.scale
    how = impression or Impression()
    stands = np.minimum(checked("block", block, shape), 1).astype(F32)
    strength = checked("tone", tone, shape)
    if np.max(strength) > 1:
        raise ValueError(f"tone is 0 to 1, got {np.max(strength)}")
    stands = _shifted(stands, how.shift_px[0] * k, how.shift_px[1] * k)
    if not stands.any():
        return stands
    rng = keyed_rng(seed, "print")
    uneven = _unevenness(sheet)
    laid = strength * (1 + F32(_SQUEEZE) * (stands - _softened(stands, _SQUEEZE_PX * k)))
    laid *= 1 + F32(_SLOW) * (2 * streaks(sheet, (*_SLOW_CELL, 0.0), 2, rng) - 1)
    laid *= 1 + F32(_FOLLOWS * how.fleck) * (F32(0.5) - uneven)
    if how.grain is not None:
        laid *= 1 - F32(how.grain_share) * checked("grain", how.grain, shape)
    if how.baren:
        laid *= 1 + F32(how.baren) * _baren(sheet, rng)
    proud = smoothstep(uneven - F32(1 - _PROUD * how.fleck), _PROUD_STEP)
    return np.clip(laid * (1 - F32(1 - _LEFT) * proud), 0, 1) * stands


def emboss(base: np.ndarray, block: np.ndarray, sheet: Sheet, *, depth: float = 0.05) -> np.ndarray:
    """Paper pressed by a block with no colour on it, lit from the upper left.

    Args:
        base: The paper, `(h, w, 3)` in 0 to 1, or a picture on it.
        block: What stands, `(h, w)` in 0 to 1.
        sheet: The paper it is.
        depth: How much lighter or darker its edges are, as a share.

    Returns:
        A new plate. Where the block is flat, or bare, the paper is as it was.

    Raises:
        ValueError: When an array is not the sheet's shape, or the depth is under 0.
    """
    checked("depth", depth)
    if base.shape != (sheet.h, sheet.w, 3):
        raise ValueError(f"base has shape {base.shape}, and the sheet is {(sheet.h, sheet.w, 3)}")
    pressed = _softened(checked("block", block, (sheet.h, sheet.w)), _PRESSED_PX * sheet.scale)
    down, across = slopes(pressed)
    lit = (down + across) * F32(2 * sheet.scale)
    return np.clip(base * (1 - F32(depth) * np.clip(lit, -1, 1))[..., None], 0, 1).astype(
        base.dtype
    )


def _faceted(outline: np.ndarray, stray: float) -> np.ndarray:
    """A closed outline in straight cuts, each along the middle of what it replaces.

    The cuts meet where they cross. Two that hardly turn from one another cross far away, and
    there the outline's own corner is kept.
    """
    corners = thinned(outline, stray)
    if len(corners) <= _TRIANGLE:
        return corners
    order = {place: at for at, place in enumerate(map(tuple, outline[:-1].tolist()))}
    starts = np.array([order[place] for place in map(tuple, corners[:-1].tolist())])
    points = outline[:-1]
    x, y = (points - points.mean(axis=0)).T
    count = np.diff(np.append(starts, len(points)))
    middle_x, middle_y, xx, yy, xy = (
        np.add.reduceat(v, starts) / count for v in (x, y, x * x, y * y, x * y)
    )
    way = 0.5 * np.arctan2(2 * (xy - middle_x * middle_y), xx - middle_x**2 - yy + middle_y**2)
    a, b = -np.sin(way), np.cos(way)
    c = a * middle_x + b * middle_y
    a0, b0, c0 = (np.roll(v, 1) for v in (a, b, c))
    turn = a0 * b - a * b0
    crosses = np.abs(turn) > _HARDLY
    safe = np.where(crosses, turn, 1.0)
    meet = np.stack([(c0 * b - c * b0) / safe, (a0 * c - a * c0) / safe], axis=1)
    meet += points.mean(axis=0)
    kept = points[starts]
    near = crosses & (np.hypot(*(meet - kept).T) <= 2 * stray + 1)
    cut = np.where(near[:, None], meet, kept)
    return np.concatenate([cut, cut[:1]])


def _softened(field: np.ndarray, sigma: float) -> np.ndarray:
    """A field through a true Gaussian of a pixel or two, what is at its edge going on past it.

    Three box passes cannot be as narrow as the width of a cut line asks.
    """
    if sigma <= 0:
        return field
    reach = math.ceil(3 * sigma)
    held = np.pad(field.astype(F32), reach, mode="edge")
    return smoothed(held, sigma)[reach:-reach, reach:-reach]


def _shifted(field: np.ndarray, x: float, y: float) -> np.ndarray:
    """A field moved across and down, between pixels where it has to be, and 0 where it came from."""
    left, up = math.floor(x), math.floor(y)
    moved = _rolled(field, left, up)
    for part, step in ((x - left, (1, 0)), (y - up, (0, 1))):
        if part:
            moved = F32(1 - part) * moved + F32(part) * _rolled(moved, *step)
    return moved


def _rolled(field: np.ndarray, x: int, y: int) -> np.ndarray:
    """A field moved by whole pixels, 0 where it came from."""
    h, w = field.shape
    moved = np.zeros_like(field)
    if abs(x) < w and abs(y) < h:
        moved[max(y, 0) : h + min(y, 0), max(x, 0) : w + min(x, 0)] = field[
            max(-y, 0) : h - max(y, 0), max(-x, 0) : w - max(x, 0)
        ]
    return moved


def _unevenness(sheet: Sheet) -> np.ndarray:
    """The share of the sheet lying lower than each pixel, by its long fibres and its tooth.

    A print is many blocks on one sheet, so it is worked out once and kept on it, as `tooth` is.
    """
    paper, seed, held = sheet._proud
    if held is not None and paper is sheet.paper and seed == sheet.seed:
        return held
    rng = keyed_rng(sheet.seed, "long fibres")
    height = F32(_TOOTH) * tooth(sheet)
    for weight, fibre in zip(_WEIGHTS, _FIBRES, strict=True):
        lying = streaks(sheet, fibre, 2, rng)
        height += F32(weight) * (lying - lying.mean()) / max(lying.std(), _FLAT)
    # A single pixel lies neither high nor low.
    held = ranked(height).astype(F32) if height.size > 1 else np.full_like(height, 0.5)
    held.flags.writeable = False
    sheet._proud = sheet.paper, sheet.seed, held
    return held


def _baren(sheet: Sheet, rng: np.random.Generator) -> np.ndarray:
    """The arcs a baren leaves as it is turned over the back of the paper, about nought."""
    k = sheet.scale
    field = np.zeros((sheet.h, sheet.w), F32)
    apart = _APART_PX * k
    for y0 in np.arange(-apart, sheet.h + apart, apart):
        for x0 in np.arange(-apart, sheet.w + apart, apart):
            x = x0 + rng.normal(0.0, 0.35 * apart)
            y = y0 + rng.normal(0.0, 0.35 * apart)
            turn, start = _TURN_PX * k * rng.uniform(0.7, 1.25), rng.uniform(0.0, math.tau)
            weight, reach = rng.uniform(0.2, 1.0), turn + 3 * _CORD_PX * k
            rows = slice(max(int(y - reach), 0), max(int(y + reach) + 1, 0))
            columns = slice(max(int(x - reach), 0), max(int(x + reach) + 1, 0))
            part = field[rows, columns]
            if not part.size:
                continue
            down = np.arange(rows.start, rows.start + part.shape[0], dtype=F32)[:, None] - F32(y)
            across = np.arange(columns.start, columns.start + part.shape[1], dtype=F32) - F32(x)
            out = (np.hypot(down, across) - F32(turn)) / F32(_CORD_PX * k)
            facing = np.cos(np.arctan2(down, across) - F32(start))
            cords = np.cos(F32(math.tau) * out) * np.exp(-((out / F32(1.6)) ** 2))
            part += F32(weight) * cords * np.clip(facing - F32(0.35), 0, None)
    return np.clip(field, -1, 1)
