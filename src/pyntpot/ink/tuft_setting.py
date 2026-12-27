"""The hairs of some strokes set down on the ground under them, at every step they touch.

Key function: `set_down`. A hair marks where its end is at each step. When the brush is set down or
lifted, and while it turns quickly, a length of every hair lies on the paper, and that length is
filled in.

It deals no ink and joins no marks: `pyntpot.ink.tuft_hairs` and `pyntpot.ink.tuft_ground` do.

Invariants: hairs are laid stroke by stroke, a stroke's in the order it was made.
"""

from collections.abc import Sequence

import numpy as np

from pyntpot.ink.noise import F32
from pyntpot.ink.tuft import BrushStroke
from pyntpot.ink.tuft_ground import Ground
from pyntpot.ink.tuft_hairs import HairFeet, HairRows, Hairs
from pyntpot.ink.tuft_path import HandPath

#: How many hairs are set down in one go, at most.
_BATCH = 1_000_000
#: How far a tip swings in a step, in cells of the grid, before the way between is filled in, and
#: how many steps apart. A step is a number of cells too, so a proof fills in what the print does.
_SWING_CELLS, _SWING_STEPS = 1.0, 3
#: The brush in front of the hand, as a share of its half width: the round side of a footprint.
_NOSE = 0.75
#: How round the shoulders of an open end are, as a share of a round end's.
_SHOULDER = 0.5
#: What the tone of a filled length counts for, beside that of a hair dragged over the same place.
_FILL_WEIGHT = 0.25


def set_down(ground: Ground, hairs: Hairs, path: HandPath, strokes: Sequence[BrushStroke]) -> None:
    """Every hair at every step it touches, and the whole brush where it is set down and lifted.

    Args:
        ground: The grid under the strokes.
        hairs: Their hairs.
        path: Their hands.
        strokes: The strokes, for which of their ends are hidden.
    """
    lands, leaves = hairs.touching()
    count, end = len(strokes), path.run.shape[1]
    each = np.arange(count)
    batch = max(_BATCH // (count * len(hairs.place)), 1)
    landed, left = _ends(count, hairs), _ends(count, hairs)
    for low in range(0, end, batch):
        steps = slice(low, min(low + batch, end))
        at = np.arange(steps.start, steps.stop)[:, None]
        rows = hairs.rows(steps)
        touching = (at >= lands[:, None]) & (at <= leaves[:, None])
        places = _placed(path, each[:, None, None], at, rows.across, hairs.back)
        ground.touch(each[:, None, None], places, (rows.reach, rows.tone), touching)
        _swing(ground, path, hairs, rows, (low, touching))
        for kept, step in ((landed, lands), (left, leaves)):
            here = (step >= steps.start) & (step < steps.stop) & (leaves >= lands)
            feet = hairs.feet(each, np.clip(step, steps.start, steps.stop - 1), rows, low)
            for name, held in kept.items():
                held[here] = getattr(feet, name)[here]
    on = leaves >= lands
    for kept, step, nth in ((landed, lands, 0), (left, leaves, 1)):
        tucked = np.array([stroke.hidden[nth] for stroke in strokes])[:, None]
        back = np.where(tucked, hairs.bow, np.maximum(hairs.back, _SHOULDER * hairs.bow))
        front = np.where(tucked, hairs.bow, _NOSE * hairs.bow)
        _fill(ground, path, HairFeet(each, step, **kept), back, front, on)


def _ends(count: int, hairs: Hairs) -> dict[str, np.ndarray]:
    """Room for what each hair does where it lands, or where it leaves."""
    return {name: np.zeros((count, len(hairs.place)), F32) for name in ("across", "reach", "tone")}


def _swing(
    ground: Ground,
    path: HandPath,
    hairs: Hairs,
    rows: HairRows,
    where: tuple[int, np.ndarray],
) -> None:
    """The way between two steps filled in, wherever the whole brush is down and its tip swings.

    `where` is the first of the steps the rows are at, and which hairs touch at each of them.
    """
    low, touching = where
    swings = path.swing[:, low : low + touching.shape[1]] * ground.grid > _SWING_CELLS
    if not swings.any():
        return
    # Every third of the steps at which a stroke swings.
    swings &= np.cumsum(swings, axis=1) % _SWING_STEPS == 1
    who, step = np.nonzero(swings & touching.all(axis=2))
    longest = max(float(path.trail.max()) * ground.grid, 2.0)
    many = max(int(_BATCH / (longest * len(hairs.place))), 1)
    for n in range(0, len(who), many):
        some, at = who[n : n + many], low + step[n : n + many]
        feet = np.broadcast_to(at[:, None], (len(some), len(hairs.place)))
        _fill(ground, path, hairs.feet(some, feet, rows, low), hairs.back)


def _placed(
    path: HandPath, who: np.ndarray, step: np.ndarray, across: np.ndarray, back: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Where hairs mark, in full-size pixels: across the brush, and back toward its tip."""
    side, behind = path.half[who, step] * across, path.trail[who, step] * back
    return _beside(path, who, step, side, behind)


def _beside(
    path: HandPath, who: np.ndarray, step: np.ndarray, side: np.ndarray, behind: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The places so far to the side of a hand and so far behind it."""
    ax, ay = path.axis[who, step, 0], path.axis[who, step, 1]
    x, y = path.at[who, step, 0], path.at[who, step, 1]
    return x + side * ay + behind * ax, y - side * ax + behind * ay


def _fill(
    ground: Ground,
    path: HandPath,
    feet: HairFeet,
    back: np.ndarray,
    front: np.ndarray | None = None,
    on: np.ndarray | None = None,
) -> None:
    """The length of each hair laid on the paper at one step, and not the end of it alone.

    A brush on its side has swept its whole length already, so the more it leans the less is filled.

    Args:
        ground: The grid it is laid on.
        path: The hands.
        feet: The step each hair is at, and what it does there.
        back: How far each hair's tip lies behind the hand, as a share of the trail.
        front: How far its root lies in front, as a share of `HandPath.front`, for a brush set
            down or lifted; None for one that is only turning.
        on: Which of the hairs touch the paper at all; None is every one.
    """
    who, step = feet.who[:, None], feet.step
    upright = 1 - np.abs(path.lean[who, step])
    behind = path.trail[who, step] * back
    laid = upright * (behind + (0 if front is None else front * path.front[who, step]))
    count = np.maximum((laid.max(axis=1) * ground.grid).astype(np.int64), 2)[:, None, None]
    nth = np.arange(count.max())[:, None]
    along = behind[:, None] - nth / (count - 1) * laid[:, None]
    side = (path.half[who, step] * feet.across)[:, None]
    places = _beside(path, who[:, None], step[:, None], side, along)
    touching = np.broadcast_to(nth < count, along.shape)
    if on is not None:
        touching = touching & on[:, None]
    laid_down = feet.reach[:, None], feet.tone[:, None]
    ground.touch(who[:, None], places, laid_down, touching, _FILL_WEIGHT)
