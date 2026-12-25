"""The limbs of a tree, grown from one rule: the geometry `trees.py` paints.

`grow` follows the rule from the trunk's foot to `DEPTH` splits and returns every `Limb`, a
path of points with a width at each end; `Shape` holds the rule's numbers and `perturbed` moves
them a little, for another tree of the same species. `fitted` scales and moves the limbs to
stand in a cell, and `strokes` joins the limbs that carry on from one another into the paths a
brush or a pen is drawn along.

It is numpy only: it lays no paint, imports nothing from pyntpot and is not run on its own.
Every random number comes from the generator it is handed.
"""

from dataclasses import dataclass

import numpy as np

#: How many splits deep a tree grows, how many points make one limb's path, and the last
#: depth drawn with a brush; the limbs beyond are penned.
DEPTH = 6
POINTS = 14
LAST_BRUSHED = 3
#: The odds that a limb splits in three.
THREE_ODDS = 0.18
#: How hard young limbs are drawn toward the light, in radians over their length.
TROPISM = 0.45
#: The widest a tree's limbs stand, as a share of its cell's width, and the tallest, of its height,
#: and how far down the cell the trunk's foot is. The rest is margin for the crown, which reaches past the limbs.
FIT_WIDTH, FIT_HEIGHT, FOOT = 0.66, 0.74, 0.91


@dataclass(frozen=True)
class Shape:
    """The few numbers that make one species of tree, before a seed's own wander."""

    #: How far a child turns from its parent, in degrees.
    spread: float = 31.0
    #: A child's length as a share of its parent's.
    ratio: float = 0.8
    #: How much an old limb sags toward the ground, in radians over its length.
    droop: float = 0.3
    #: How far the whole tree leans, in degrees: the wind.
    lean: float = 0.0


@dataclass(frozen=True)
class Limb:
    """One limb: its path, its splits from the trunk, its widths and the stroke it belongs to."""

    path: np.ndarray
    depth: int
    w_start: float
    w_end: float
    stroke: int


def perturbed(shape: Shape, rng: np.random.Generator) -> Shape:
    """Return `shape` with each number moved by a few per cent, so a seed grows a new tree of one species."""
    return Shape(
        spread=shape.spread * rng.uniform(0.85, 1.2),
        ratio=shape.ratio * rng.uniform(0.95, 1.04),
        droop=shape.droop * rng.uniform(0.5, 1.6),
        lean=shape.lean + rng.normal(0.0, 4.0),
    )


def _path(
    start: np.ndarray,
    heading: float,
    length: float,
    depth: int,
    shape: Shape,
    rng: np.random.Generator,
) -> np.ndarray:
    """Return a limb's path from `start`: `POINTS` points along `heading`, drawn up when young and sagging when old."""
    pts = [start]
    step = length / (POINTS - 1)
    h = heading
    young = 1.0 - depth / DEPTH
    for _ in range(POINTS - 1):
        pull = (shape.droop * (1.0 - young) - TROPISM * young) * np.sin(h)
        h += pull / (POINTS - 1) + rng.normal(0.0, 0.055)
        pts.append(pts[-1] + step * np.array([np.sin(h), -np.cos(h)]))
    return np.array(pts)


def grow(
    start: np.ndarray, length: float, width: float, shape: Shape, rng: np.random.Generator
) -> list[Limb]:
    """Grow a tree from `start`: the trunk, then every limb to `DEPTH` splits.

    Args:
        start: Where the trunk's foot is, in pixels.
        length: The trunk's length in pixels.
        width: The trunk's width at its foot in pixels.
        shape: The species' numbers.
        rng: The generator the wander, the splits and the lengths are drawn from.

    Returns:
        Every limb, the trunk first.
    """
    limbs: list[Limb] = []
    strokes = 1
    todo = [(start, np.radians(shape.lean), length, width, 0, 0)]
    while todo:
        foot, heading, ln, w, depth, stroke = todo.pop()
        path = _path(foot, heading, ln, depth, shape, rng)
        w_end = w * (0.62 if depth == 0 else 0.78 if depth < LAST_BRUSHED else 0.62)
        limbs.append(Limb(path, depth, w, w_end, stroke))
        if depth == DEPTH:
            continue
        turn = np.radians(shape.spread) * (0.45 if depth == 0 else 0.8 if depth == 1 else 1.0)
        three = rng.random() < THREE_ODDS and depth < DEPTH - 2
        offsets = [-1.3 * turn, 0.1 * turn, 1.2 * turn] if three else [-turn, turn]
        lead = int(np.argmin(np.abs(offsets)))
        dx, dy = path[-1] - path[-2]
        base = float(np.arctan2(dx, -dy))
        for i, off in enumerate(offsets):
            kid_len = ln * shape.ratio * rng.uniform(0.75, 1.15)
            heading_i = base + off * rng.uniform(0.7, 1.3)
            if i == lead:
                todo.append((path[-1], heading_i, kid_len, w_end, depth + 1, stroke))
            else:
                todo.append((path[-1], heading_i, kid_len, w_end * 0.88, depth + 1, strokes))
                strokes += 1
    return limbs


def fitted(limbs: list[Limb], cell: tuple[int, int]) -> list[Limb]:
    """Return `limbs` scaled and moved to stand centred in the `(height, width)` cell, foot low, in a margin of paper."""
    h, w = cell
    pts = np.vstack([limb.path for limb in limbs])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    k = min(FIT_WIDTH * w / (hi[0] - lo[0]), FIT_HEIGHT * h / (hi[1] - lo[1]))
    foot = np.array([w * 0.5, h * FOOT])
    origin = np.array([(lo[0] + hi[0]) / 2, hi[1]])
    return [
        Limb(
            foot + k * (limb.path - origin),
            limb.depth,
            limb.w_start * k,
            limb.w_end * k,
            limb.stroke,
        )
        for limb in limbs
    ]


def strokes(limbs: list[Limb], *, penned: bool) -> list[tuple[np.ndarray, np.ndarray]]:
    """Join each stroke's limbs into one path and its widths: the brushed part of each, or the penned part."""
    out: list[tuple[np.ndarray, np.ndarray]] = []
    for stroke in sorted({limb.stroke for limb in limbs}):
        mine = sorted((limb for limb in limbs if limb.stroke == stroke), key=lambda x: x.depth)
        chosen = [limb for limb in mine if (limb.depth > LAST_BRUSHED) == penned]
        if not chosen:
            continue
        before = [limb for limb in mine if limb.depth < chosen[0].depth]
        pts = [before[-1].path[-1:]] if before else []
        wid = [np.array([before[-1].w_end])] if before else []
        for limb in chosen:
            skip = 1 if pts else 0
            pts.append(limb.path[skip:])
            wid.append(np.linspace(limb.w_start, limb.w_end, len(limb.path))[skip:])
        out.append((np.vstack(pts), np.concatenate(wid)))
    return out
