"""Colours floating on a bath: drops, combs, curls and breath, and what a sheet laid on it takes up.

A drop pushes everything already afloat outward and keeps its area, so the first colours down end
as thin veins between the last. A comb or a stylus drags the film along with it. Each of these has an
exact way back, so a picture is not simulated: `Bath.taken` asks of every pixel where it came
from, undoing the strokes from last to first and then the drops from last to first, until it lands in one.
The formulas are those of mathematical marbling (Lu and others, 2012).

Places are shares of the picture's width, in x and in y. It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Callable, Sequence

import numpy as np
from abstract_kit import sampled

#: How many pixels are traced back together: about what a processor's cache holds.
_AT_ONCE = 1 << 15
#: The label of a place no drop reached.
BARE = -1

#: Where each place was before a stroke: x and y in, x and y out.
type Stroke = Callable[[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]


@dataclasses.dataclass(frozen=True)
class Drops:
    """The colours let fall on the bath, first to last: where, and how far each spread."""

    x: np.ndarray
    y: np.ndarray
    radius: np.ndarray


def comb(
    rng: np.random.Generator,
    *,
    angle: float,
    gap: float,
    pull: float,
    grip: float,
    held: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None,
) -> Stroke:
    """A comb drawn across the bath by hand, its teeth neither evenly set nor evenly deep.

    `angle` is the way it is drawn, `gap` the space between teeth, `pull` how far a tooth carries the film
    and `grip` the distance from a tooth at which it carries it half as far. `held` says how deep the
    comb stands at a place, 0 to 1: nothing for all the way across.
    """
    teeth = 4 * round(1 / gap)
    set_at = rng.normal(0, 0.09, teeth)
    deep = np.clip(rng.normal(1, 0.10, teeth), 0.5, 1.4)
    waver, slow = rng.uniform(0, 2 * np.pi, 3), rng.uniform(3, 9, 3)
    ux, uy = np.cos(angle), np.sin(angle)

    def undone(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        along, across = x * ux + y * uy, y * ux - x * uy
        swayed = across + 0.10 * gap * sum(
            np.sin(s * along + w) for s, w in zip(slow, waver, strict=True)
        )
        place = swayed / gap
        tooth = np.rint(place).astype(np.int32) % teeth
        away = np.abs(place - np.rint(place) - set_at[tooth]) * gap
        moved = pull * deep[tooth] * np.exp2(-away / grip)
        if held is not None:
            moved = moved * held(x, y)
        return x - moved * ux, y - moved * uy

    return undone


def curl(x: float, y: float, *, reach: float, turns: float) -> Stroke:
    """A stylus wound round a place: `turns` times at its middle, a third of that at `reach`, none at twice it."""

    def undone(px: np.ndarray, py: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        dx, dy = px - x, py - y
        turned = 2 * np.pi * turns * np.exp(-(((dx * dx + dy * dy) / reach**2) ** 0.8))
        c, s = np.cos(turned), np.sin(turned)
        return x + dx * c - dy * s, y + dx * s + dy * c

    return undone


def carried(right: np.ndarray, down: np.ndarray) -> Stroke:
    """The whole film shifted by two fields: how far right and how far down it went at each place.

    The fields cover the picture's width and are read smoothly between their own pixels, so they may be small.
    """
    across = right.shape[1] - 1

    def undone(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return x - sampled(right, x * across, y * across), y - sampled(down, x * across, y * across)

    return undone


def taken(
    drops: Drops, strokes: Sequence[Stroke], x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """What a sheet laid on the bath takes up at each place: which drop, and how far out in it.

    The first array holds the drop's number, or `BARE`; the second is 0 at the middle of the drop and
    1 at its edge.
    """
    shape = x.shape
    flat_x, flat_y = np.asarray(x, np.float32).ravel(), np.asarray(y, np.float32).ravel()
    drop = np.full(flat_x.size, BARE, np.int16)
    out = np.zeros(flat_x.size, np.float32)
    for start in range(0, flat_x.size, _AT_ONCE):
        part = slice(start, start + _AT_ONCE)
        px, py = flat_x[part], flat_y[part]
        for stroke in reversed(strokes):
            px, py = stroke(px, py)
        drop[part], out[part] = _traced(drops, px.astype(np.float32), py.astype(np.float32))
    return drop.reshape(shape), out.reshape(shape)


def _traced(drops: Drops, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Undo the drops from last to first, letting go of each place once it lands in one."""
    drop = np.full(x.size, BARE, np.int16)
    out = np.zeros(x.size, np.float32)
    left = np.arange(x.size)
    for nth in range(len(drops.x) - 1, -1, -1):
        cx, cy, area = (np.float32(v) for v in (drops.x[nth], drops.y[nth], drops.radius[nth] ** 2))
        dx, dy = x - cx, y - cy
        far = dx * dx + dy * dy
        inside = far < area
        if inside.any():
            drop[left[inside]] = nth
            out[left[inside]] = np.sqrt(far[inside] / area)
            on = ~inside
            left, dx, dy, far = left[on], dx[on], dy[on], far[on]
            if not left.size:
                break
        pulled = np.sqrt(1 - area / far)
        x, y = cx + dx * pulled, cy + dy * pulled
    return drop, out
