"""Shapes and points moved about a plate: one thing varied from the next, or everything warped.

Key functions: `vary`, one thing turned, bent and stretched a little, so that no two copies of it are
alike; `warp`, everything moved by one smooth field, as paper stretches. `Variation` is how much `vary`
may change.

Both take shapes, or plain `(n, 2)` points such as the places of a drawing's labels, and move those
that stand where a shape does as they move the shape.

They paint nothing and redraw no line. `vary` is for things that stand apart: on cells that touch it
slides one over the next, where `warp` keeps them together.

Invariants: with nothing asked for, the points come back equal; `warp` never folds a drawing over
itself; how a thing varies depends on where it stands and on nothing else that is drawn.
"""

import dataclasses
import math
from collections.abc import Callable, Sequence
from typing import overload

import numpy as np

from pyntpot.ink.displacement import displacement
from pyntpot.ink.keyed import keyed_rng, steady, steady_key
from pyntpot.ink.line_geometry import checked_line, dense, even, run_along
from pyntpot.ink.shapes import Shape, carried, line_arrays

#: The most `warp` moves, as a share of its cell. The field can fold past 1 / 14.5.
_MOST_WARP = 1 / 15
#: The most a thing's form changes, as a share of its size, in a field of cells this share of it.
_MOST_FORM, _FORM_CELL = 0.05, 0.75
_MOST_BEND_DEG = 60.0
#: No draw of a `Variation` is further out than this many standard deviations.
_FURTHEST = 2.2
#: A straight side is given a point for each of these parts of the size it is bent over.
_BENT_PARTS = 60
_TINY = 1e-9


@dataclasses.dataclass(frozen=True, kw_only=True)
class Variation:
    """How much one thing may differ from the next: a standard deviation each, 0 until it is set.

    No draw is further out than 2.2 of them.

    Attributes:
        shift_px: How far it stands off its place, along and across.
        turn_deg: How far it is turned.
        scale: How much larger or smaller it is, as a share.
        stretch: How much longer and narrower, or shorter and broader, as a share, its area kept.
        bend_deg: How far it is bent along its length, from one end to the other. At most 60.
        form: How far its outline differs otherwise, as a share of its size. At most 0.05.
    """

    shift_px: float = 0.0
    turn_deg: float = 0.0
    scale: float = 0.0
    stretch: float = 0.0
    bend_deg: float = 0.0
    form: float = 0.0

    def __post_init__(self) -> None:
        """Refuse an amount that means nothing or would fold a thing over itself."""
        for name, value in dataclasses.asdict(self).items():
            if not (math.isfinite(value) and value >= 0):
                raise ValueError(f"{name} is a number of 0 or more, got {value}")
        for name, most in (("bend_deg", _MOST_BEND_DEG), ("form", _MOST_FORM)):
            if getattr(self, name) > most:
                raise ValueError(f"{name} is at most {most:g}, got {getattr(self, name)}")


@overload
def vary(things: Sequence[Shape], how: Variation, *, seed: int = 0) -> list[Shape]: ...
@overload
def vary(things: Sequence[np.ndarray], how: Variation, *, seed: int = 0) -> list[np.ndarray]: ...
@overload
def vary(
    things: Sequence[Shape | np.ndarray], how: Variation, *, seed: int = 0
) -> list[Shape | np.ndarray]: ...
def vary(
    things: Sequence[Shape | np.ndarray], how: Variation, *, seed: int = 0
) -> list[Shape] | list[np.ndarray] | list[Shape | np.ndarray]:
    """One thing changed a little, all of it together, as the next leaf on a twig differs.

    Everything given is one thing: a leaf with its veins. To vary many, call it for each, as
    `select` lists them; each is told from the others by where it stands.

    Args:
        things: The shapes, or the points, that make it up.
        how: How much it may differ.
        seed: Another seed is another leaf.

    Returns:
        The same shapes and points, moved. A shape's straight sides are given points to bend at;
        an array keeps the points it has.

    Raises:
        ValueError: When an array is not `(n, 2)`, or a point is not finite.
    """
    lines = [line for thing in things for line in _lines(thing) if len(line)]
    if how == Variation() or not lines:
        return [_moved(thing, np.copy) for thing in things]
    change = _Change.of(lines, how, seed)
    bends = how.bend_deg > 0 or how.form > 0
    return [_moved(thing, change, change.size / _BENT_PARTS if bends else None) for thing in things]


@overload
def warp(
    things: Sequence[Shape], *, by_px: float, cell_px: float, seed: int = 0
) -> list[Shape]: ...
@overload
def warp(
    things: Sequence[np.ndarray], *, by_px: float, cell_px: float, seed: int = 0
) -> list[np.ndarray]: ...
@overload
def warp(
    things: Sequence[Shape | np.ndarray], *, by_px: float, cell_px: float, seed: int = 0
) -> list[Shape | np.ndarray]: ...
def warp(
    things: Sequence[Shape | np.ndarray], *, by_px: float, cell_px: float, seed: int = 0
) -> list[Shape] | list[np.ndarray] | list[Shape | np.ndarray]:
    """Everything moved by one smooth field, as if the paper under it had stretched.

    What touches still touches, and a label's place moves with what it names.

    Args:
        things: Shapes, or `(n, 2)` arrays of points.
        by_px: How far, as a root mean square along and across, at most a fifteenth of `cell_px`:
            past that a drawing could fold over itself.
        cell_px: How wide a patch moves about as one.
        seed: Another seed is another field.

    Returns:
        The same shapes and points, moved. A shape's straight sides are given points to bend at;
        an array keeps the points it has.

    Raises:
        ValueError: When `cell_px` is not over 0, or `by_px` is negative or too far for it; or when
            an array is not `(n, 2)`, or a point is not finite.
    """
    refuse_warp(by_px, cell_px)
    if not by_px:
        return [_moved(thing, np.copy) for thing in things]
    field = int(keyed_rng(seed, "warp").integers(1 << 62))

    def push(points: np.ndarray) -> np.ndarray:
        return points + by_px * displacement(points, cell_px, field)

    return [_moved(thing, push, 2 * cell_px / _BENT_PARTS) for thing in things]


def refuse_warp(
    by_px: float, cell_px: float, names: tuple[str, str] = ("by_px", "cell_px")
) -> None:
    """Refuse a warp that would fold a drawing or has no size, by the names its caller gave the two.

    Raises:
        ValueError: As `warp` does.
    """
    by, cell = names
    if not (math.isfinite(cell_px) and cell_px > 0):
        raise ValueError(f"{cell} is a length over 0, got {cell_px}")
    if not 0 <= by_px <= cell_px * _MOST_WARP:
        raise ValueError(
            f"{by} is 0 to a fifteenth of {cell}, here {cell_px * _MOST_WARP:g}, got {by_px}"
        )


def _lines(thing: Shape | np.ndarray) -> list[np.ndarray]:
    """A shape's lines, or an array of points as the one line it is."""
    return line_arrays(thing) if isinstance(thing, Shape) else [checked_line(thing)]


def _moved(
    thing: Shape | np.ndarray,
    change: Callable[[np.ndarray], np.ndarray],
    step: float | None = None,
) -> Shape | np.ndarray:
    """A shape or an array with its points moved, a shape's lines first given points `step` apart."""
    if isinstance(thing, Shape):
        lines = [line if step is None else dense(line, step) for line in line_arrays(thing)]
        return carried(thing, lines, [change(line) for line in lines])
    return change(checked_line(thing))


@dataclasses.dataclass(frozen=True)
class _Change:
    """One thing's own change: a function of any point in or about it.

    Attributes:
        middle: The middle of its box.
        size: The box's diagonal.
        along: The way it is longest, in radians.
        how: How much it may differ.
        draws: The draws for shift (two), turn, scale, stretch and bend.
        field: The seed of the field its form changes by.
    """

    middle: np.ndarray
    size: float
    along: float
    how: Variation
    draws: np.ndarray
    field: int

    @classmethod
    def of(cls, lines: list[np.ndarray], how: Variation, seed: int) -> "_Change":
        """The change of the thing these lines make up."""
        points = np.concatenate(lines)
        low, high = points.min(axis=0), points.max(axis=0)
        # Two sides of a leaf may be as long as each other, but for what a change of scale leaves.
        longest = max(lines, key=lambda line: float(run_along(steady(line))[-1]))
        middle = steady_key([(low + high) / 2], 1.0)
        rng = keyed_rng(seed, "vary", *steady_key(longest, 1.0), *middle)
        draws = np.clip(rng.normal(size=6), -_FURTHEST, _FURTHEST)
        size = max(float(np.hypot(*(high - low))), _TINY)
        spread = even(longest, max(size / _BENT_PARTS, _TINY)) if len(longest) > 1 else longest
        out = spread - spread.mean(axis=0)
        xx, yy, xy = (out[:, 0] ** 2).sum(), (out[:, 1] ** 2).sum(), (out[:, 0] * out[:, 1]).sum()
        # As good as nothing is nothing: an upright thing lies one way up, and a round one level.
        across, ahead = (
            0.0 if abs(lean) <= _TINY * (xx + yy) else lean for lean in (2 * xy, xx - yy)
        )
        along = 0.5 * math.atan2(across, ahead)
        return cls((low + high) / 2, size, along, how, draws, int(rng.integers(1 << 62)))

    def __call__(self, points: np.ndarray) -> np.ndarray:
        """The points where the change puts them."""
        how, (right, down, turn, scale, stretch, bend) = self.how, self.draws.tolist()
        out = _turned(points - self.middle, -self.along)
        longer = math.exp(how.stretch * stretch)
        out = out * math.exp(how.scale * scale) * np.array([longer, 1 / longer])
        out = _bent(out, math.radians(how.bend_deg * bend) / self.size)
        if how.form:
            cell = _FORM_CELL * self.size
            out = out + how.form * self.size * displacement(out, cell, self.field)
        out = _turned(out, self.along + math.radians(how.turn_deg * turn))
        return out + self.middle + how.shift_px * np.array([right, down])


def _turned(points: np.ndarray, angle: float) -> np.ndarray:
    """Points turned about the origin, clockwise on a canvas whose y is down."""
    cos, sin = math.cos(angle), math.sin(angle)
    x, y = points.T
    return np.stack([x * cos - y * sin, x * sin + y * cos], axis=1)


def _bent(points: np.ndarray, turns_per_px: float) -> np.ndarray:
    """Points whose x axis is bent into an arc, its middle and its length kept."""
    if abs(turns_per_px) < _TINY:
        return points
    radius = 1 / turns_per_px
    angle = points[:, 0] * turns_per_px
    away = radius - points[:, 1]
    return np.stack([away * np.sin(angle), radius - away * np.cos(angle)], axis=1)
