"""A stroke of a soft brush marked on paper: the ink and the water it leaves.

Key functions: `brush_mark`, one stroke; `lay_strokes`, many strokes laid into one density.

The hand goes along the stroke (`pyntpot.ink.tuft_path`), its hairs are dealt their ink
(`pyntpot.ink.tuft_hairs`), and they are set down on the paper (`pyntpot.ink.tuft_ground`). Only
the part of the sheet a stroke touches is worked.

The water it reports is what the brush put down, and nothing here moves it: a wet solver may be
handed the mark, and a mark that is not handed on is dry as it was laid.

Invariants: a stroke's mark depends on its seed and its own points and not on the strokes laid with
it, save that one repeating another exactly is told apart by its count; the density handed in is not
changed.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import replace

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.noise import F32, blur, smoothstep
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tuft import BrushMark, BrushStroke
from pyntpot.ink.tuft_ground import Ground, MarkedPart
from pyntpot.ink.tuft_hairs import HairFeet, Hairs
from pyntpot.ink.tuft_path import HandPath, hand_path

#: A stroke is named for its generator by its points rounded to this many full-size pixels: an
#: odd size, so that a point given to a tenth or a hundredth lies on no rounding edge.
_KEY_GRID_PX = 0.37
#: How many cells of the fine grid a render pixel has, by the least scale each is for. A proof has
#: more, so that a line thinner than its pixels is not made as thick as one.
_FINE = ((0.8, 2), (0.4, 3), (0.0, 4))
#: The steps along a stroke and the gap between hairs, in cells of the fine grid.
_STEP, _HAIR_GAP, _FEWEST_HAIRS = 1.2, 1.18, 9
#: How many more hairs a brush on its side is drawn with: they lie along the trail, which is longer.
_LEANING_HAIRS = 1.8
#: The least a line is thinned to on a proof, as a share of its half width.
_LEAST_HALF = 0.3
#: How many hairs are set down in one go, at most.
_BATCH = 1_000_000
#: How far a tip swings in a step, in pixels, before the way between is filled in, and how many
#: steps apart.
_SWING_PX, _SWING_STEPS = 0.5, 3
#: The brush in front of the hand, as a share of its half width: the round side of a footprint.
_NOSE = 0.75
#: How round the shoulders of an open end are, as a share of a round end's.
_SHOULDER = 0.5
#: What the tone of a filled length counts for, beside that of a hair dragged over the same place.
_FILL_WEIGHT = 0.25
#: The least weight a tone is read from.
_LEAST = 1e-4


def brush_mark(stroke: BrushStroke, sheet: Sheet, *, height: np.ndarray | None = None) -> BrushMark:
    """What one stroke of a soft brush leaves on a sheet.

    Source: `bristle-brush` in docs/explanation/references.md.

    Args:
        stroke: The stroke, its points in render pixels.
        sheet: The paper, whose tooth a dry stroke breaks on and whose scale the brush is drawn at.
        height: Another paper's height, `(h, w)`, spread evenly over 0 to 1, for a stroke on a
            paper that is not the sheet's own.

    Returns:
        The ink and the water, over the part of the sheet the stroke touches.

    Raises:
        ValueError: When `height` is not the sheet's shape or not in 0 to 1.
    """
    mark = _marked(stroke, sheet, _tooth(sheet, height), 0)
    water = mark.cover * F32(0.2 + 0.8 * stroke.dip.wet)
    return BrushMark(box=mark.box, ink=mark.ink, water=water)


def lay_strokes(
    dens: np.ndarray,
    strokes: Sequence[BrushStroke],
    sheet: Sheet,
    *,
    height: np.ndarray | None = None,
    run_px: float = 0.0,
) -> np.ndarray:
    """Strokes of a soft brush laid over what is already painted in the same ink.

    Args:
        dens: The density they are laid on, `(h, w)`: zeros for bare paper.
        strokes: The strokes, their points in render pixels, in the order they are laid.
        sheet: The paper.
        height: Another paper's height, as `brush_mark` takes it.
        run_px: 0 leaves each stroke dry before the next, so that they darken where they cross.
            Over 0 they are laid wet into one another: they join over gaps narrower than this, in
            full-size pixels, and their tones run together about as far.

    Returns:
        A new density, in 0 to 1.

    Raises:
        ValueError: When `dens` or `height` is not the sheet's shape, `height` is not in 0 to
            1, or `run_px` is under 0 or not finite.
    """
    checked("dens", dens, (sheet.h, sheet.w))
    checked("run_px", run_px)
    tooth = _tooth(sheet, height)
    seen: Counter[tuple[int, ...]] = Counter()
    out = np.array(dens, F32)
    wet = _Wet(out.shape) if run_px else None
    for stroke in strokes:
        key = (stroke.seed, *_key(stroke, sheet))
        mark = _marked(stroke, sheet, tooth, seen[key])
        seen[key] += 1
        x0, y0, x1, y1 = mark.box
        if wet:
            wet.add(mark)
        else:
            out[y0:y1, x0:x1] = 1 - (1 - out[y0:y1, x0:x1]) * (1 - mark.ink)
    return 1 - (1 - out) * (1 - wet.dried(run_px * sheet.scale)) if wet else out


class _Wet:
    """Strokes that are wet together: how much of the paper they cover, and their ink."""

    def __init__(self, shape: tuple[int, int]) -> None:
        """A sheet with nothing on it."""
        self._bare = np.ones(shape, F32)
        self._ink, self._cover = np.zeros(shape, F32), np.zeros(shape, F32)

    def add(self, mark: MarkedPart) -> None:
        """One more stroke."""
        x0, y0, x1, y1 = mark.box
        part = slice(y0, y1), slice(x0, x1)
        self._bare[part] *= 1 - mark.cover
        self._ink[part] += mark.ink
        self._cover[part] += mark.cover

    def dried(self, run: float) -> np.ndarray:
        """One density: the union of the strokes, their gaps closed, in the mean of their tones."""
        cover = 1 - self._bare
        closed = smoothstep(blur(cover, run / 2) - 0.5, 0.4)
        tone = blur(self._ink, run) / np.maximum(blur(self._cover, run), _LEAST)
        return np.minimum(tone, 1) * np.maximum(cover, closed)


def _key(stroke: BrushStroke, sheet: Sheet) -> tuple[int, int]:
    """The words that name a stroke, the same on a proof as on the print."""
    return line_key(np.asarray(stroke.points, np.float64) / sheet.scale, _KEY_GRID_PX)


def _tooth(sheet: Sheet, height: np.ndarray | None) -> np.ndarray:
    """The paper's height that the hairs are held against."""
    if height is None:
        return sheet._ranked_tooth()
    if (checked("height", height, (sheet.h, sheet.w)) > 1).any():
        raise ValueError("height has a value over 1")
    return height.astype(F32, copy=False)


def _marked(stroke: BrushStroke, sheet: Sheet, tooth: np.ndarray, repeat: int) -> MarkedPart:
    """One stroke marked on the part of the sheet it touches."""
    rng = keyed_rng(stroke.seed, *_key(stroke, sheet), repeat)
    fine = next(cells for least, cells in _FINE if sheet.scale >= least)
    grid = sheet.scale * fine
    points = np.asarray(stroke.points, np.float64) / sheet.scale
    path = hand_path(stroke, points, _STEP / grid, rng)
    # A hair is a cell of the grid thick each side of its line, which on a proof is more of it.
    thicker = 1 / grid - 1 / _FINE[0][1]
    path = replace(path, half=np.maximum(path.half - thicker, _LEAST_HALF * path.half))
    spread = 1 + _LEANING_HAIRS * float(np.abs(path.lean).max())
    count = max(int(spread * stroke.tuft.width_px * grid / _HAIR_GAP), _FEWEST_HAIRS)
    hairs = Hairs(stroke, path, count, rng)
    ground = Ground.under(path, sheet, fine)
    if ground is None:
        x, y = (min(max(int(v), 0), n) for v, n in zip(points[0], (sheet.w, sheet.h), strict=True))
        nothing = np.zeros((0, 0), F32)
        return MarkedPart((x, y, x, y), nothing, nothing)
    _set_down(ground, hairs, path, stroke.hidden)
    return ground.dried(stroke, sheet, tooth)


def _set_down(ground: Ground, hairs: Hairs, path: HandPath, hidden: tuple[bool, bool]) -> None:
    """Every hair at every step it touches, and the whole brush where it is set down and lifted."""
    lands, leaves = hairs.touching()
    if not len(lands):
        return
    end = int(leaves.max()) + 1
    batch = max(_BATCH // len(hairs.place), 1)
    for low in range(int(lands.min()), end, batch):
        steps = slice(low, min(low + batch, end))
        at = np.arange(steps.start, steps.stop)[:, None]
        done = hairs.rows(steps)
        touching = (at >= lands) & (at <= leaves)
        x, y = _placed(path, at, done.across, hairs.back)
        ground.touch(x[touching], y[touching], done.reach[touching], done.tone[touching])
        swung = np.flatnonzero(path.swing[steps] > _SWING_PX)[::_SWING_STEPS]
        for i in swung[touching[swung].all(axis=1)]:
            _fill(ground, path, hairs.feet(np.full(len(hairs.place), low + i)), hairs.back)
    for step, tucked in zip((lands, leaves), hidden, strict=True):
        back = hairs.bow if tucked else np.maximum(hairs.back, _SHOULDER * hairs.bow)
        front = hairs.bow if tucked else _NOSE * hairs.bow
        _fill(ground, path, hairs.feet(step), back, front)


def _placed(
    path: HandPath, step: np.ndarray, across: np.ndarray, back: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Where hairs mark, in full-size pixels: across the brush, and back toward its tip."""
    ax, ay = path.axis[step, 0], path.axis[step, 1]
    side, behind = path.half[step] * across, path.trail[step] * back
    return path.at[step, 0] + side * ay + behind * ax, path.at[step, 1] - side * ax + behind * ay


def _fill(
    ground: Ground,
    path: HandPath,
    feet: HairFeet,
    back: np.ndarray,
    front: np.ndarray | None = None,
) -> None:
    """The length of each hair laid on the paper at one step, and not the end of it alone.

    A brush on its side has swept its whole length already, so the more it leans the less is filled.

    Args:
        ground: The grid it is laid on.
        path: The hand.
        feet: The step each hair is at, and what it does there.
        back: How far each hair's tip lies behind the hand, as a share of the trail.
        front: How far its root lies in front, as a share of `HandPath.front`, for a brush set
            down or lifted; None for one that is only turning.
    """
    step = feet.step
    upright = 1 - np.abs(path.lean[step])
    behind = path.trail[step] * back
    laid = upright * (behind + (0 if front is None else front * path.front[step]))
    count = max(int(laid.max() * ground.grid), 2)
    along = behind - np.linspace(0, 1, count)[:, None] * laid
    ax, ay = path.axis[step, 0], path.axis[step, 1]
    side = path.half[step] * feet.across
    x = path.at[step, 0] + side * ay + along * ax
    y = path.at[step, 1] - side * ax + along * ay
    reach, tone = (np.broadcast_to(v, x.shape).ravel() for v in (feet.reach, feet.tone))
    ground.touch(x.ravel(), y.ravel(), reach, tone, _FILL_WEIGHT)
