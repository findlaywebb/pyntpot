"""Dots spread over an area as a hand spreads them: evenly, or thicker where a number is larger, and off one another.

Key functions: `scattered`; `heaped`, for a few that stand about a place too small for them.

It draws nothing, and does not say how many dots there are.

Invariants: a dot is inside the area, and wholly inside where the area has the room; the same dots always fall in the same places; the dots of one
area do not move when another's change.
"""

from collections.abc import Callable, Sequence

import numpy as np

from pyntpot.ink import filled

#: How many cells an area is measured in along its longer side.
_CELLS = 260
#: How many places are tried for each dot, of which the one farthest from the dots so far is taken.
_TRIED = 14
#: How many dots can stand about one place and still be counted: one with six round it.
HEAP = 7
#: What a cell is covered by to count as inside.
_INSIDE = 0.99


def scattered(
    outlines: Sequence[np.ndarray],
    holes: Sequence[np.ndarray],
    count: int,
    size_px: float,
    rng: np.random.Generator,
    thick: Callable[[np.ndarray], np.ndarray] | None = None,
) -> np.ndarray:
    """Places for some dots in an area, `(count, 2)`.

    Args:
        outlines: The outlines of the area, in pixels.
        holes: What is left out of it.
        count: How many dots.
        size_px: How large a dot is.
        rng: What they fall by.
        thick: How thick they are at some points, `(n, 2)`, in any measure; None is as thick everywhere. Where it is 0 or NaN there are none, but
            where it is so all over the area it is not asked.
    """
    if not count:
        return np.zeros((0, 2))
    cells, step = _cells(outlines, holes, size_px)
    weight = np.ones(len(cells))
    if thick is not None:
        given = np.nan_to_num(np.maximum(thick(cells), 0.0))
        weight = given if given.sum() > 0 else weight
    chance = np.cumsum(weight) / weight.sum()
    # A dot wants room about it by how few there are to be about it: where they are to be thick they may be near.
    room = np.sqrt(weight / weight.mean())
    placed = np.zeros((count, 2))
    for n in range(count):
        picks = np.minimum(np.searchsorted(chance, rng.random(_TRIED)), len(cells) - 1)
        tried = cells[picks] + (rng.random((_TRIED, 2)) - 0.5) * step
        if n:
            away = np.sqrt(((tried[:, None] - placed[None, :n]) ** 2).sum(axis=2)).min(axis=1)
            placed[n] = tried[int((away * room[picks]).argmax())]
        else:
            placed[n] = tried[0]
    return placed


def heaped(about: np.ndarray, count: int, size_px: float) -> np.ndarray:
    """Places for up to `HEAP` dots that stand together about one, touching and evenly round it."""
    if count == HEAP:
        return np.concatenate([[about], about + size_px * _round(HEAP - 1)])
    if count == 1:
        return np.array([about])
    return about + size_px / (2 * np.sin(np.pi / max(count, 2))) * _round(count)


def _round(count: int) -> np.ndarray:
    """So many points evenly round a circle of radius 1, the first to the right."""
    turns = 2 * np.pi * np.arange(count) / max(count, 1)
    return np.stack([np.cos(turns), np.sin(turns)], axis=1)


def _cells(
    outlines: Sequence[np.ndarray], holes: Sequence[np.ndarray], size_px: float
) -> tuple[np.ndarray, float]:
    """The middles of the cells inside an area, half a dot from its edges where there are any, and how large a cell is."""
    points = np.concatenate(list(outlines))
    low, high = points.min(axis=0), points.max(axis=0)
    step = max(float((high - low).max()), 1e-6) / _CELLS
    columns, rows = (np.ceil((high - low) / step).astype(int) + 3).tolist()
    corner = low - 1.5 * step
    inner, bare = (
        [(np.asarray(ring) - corner) / step for ring in rings] for rings in (outlines, holes)
    )
    cover = filled(inner, w=columns, h=rows, holes=bare)
    inside = cover >= _INSIDE
    clear = _shrunk(inside, round(size_px / 2 / step))
    kept = clear if clear.any() else inside if inside.any() else cover >= cover.max()
    row, column = np.nonzero(kept)
    return corner + (np.stack([column, row], axis=1) + 0.5) * step, step


def _shrunk(inside: np.ndarray, by: int) -> np.ndarray:
    """A mask without what is within some cells of its edge."""
    out = inside
    for turn in range(8 if by else 0):
        angle = turn * np.pi / 4
        across, down = round(by * float(np.cos(angle))), round(by * float(np.sin(angle)))
        moved = np.zeros_like(inside)
        h, w = inside.shape
        if abs(down) < h and abs(across) < w:
            to = slice(max(down, 0), h + min(down, 0)), slice(max(across, 0), w + min(across, 0))
            of = (
                slice(max(-down, 0), h + min(-down, 0)),
                slice(max(-across, 0), w + min(-across, 0)),
            )
            moved[to] = inside[of]
        out = out & moved
    return out
