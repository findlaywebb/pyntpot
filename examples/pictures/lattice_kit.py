"""Skeletons of glass in three dimensions: shells pierced with pores, spines, rings, and the look of them.

A `Skin` is a closed or open surface pierced with a pore round each of its `pores`, so that what is left is a lattice of
rounded bars, thick where three meet. A `Tube` is a spine, a foot or a ring. `seen` turns a list of them and gives a
`Look`: what shows in each pixel of a window, through the pores to the far wall and to whatever stands inside.
`ball`, `bell` and `spine` make the usual ones, and `spread` lays pores evenly over a globe and then a little unevenly.

It is a helper, not a picture. Lengths are in full-size pixels: x to the right, y down and z to the eye.
"""

import dataclasses
import math
from collections.abc import Callable, Iterator, Sequence

import numpy as np

#: Where the light comes from, and the way a little of it comes back.
_LIGHT = np.array([-0.50, -0.58, 0.64], np.float32)
_BOUNCE = np.array([0.60, 0.70, 0.10], np.float32)
#: The most samples of a surface worked at once, how many on a side share their nearest pores, and how many those are.
_MOST, _TILE, _NEAREST = 400_000, 10, 6

type Shape = Callable[[np.ndarray], np.ndarray]
type Grid = tuple[np.ndarray, np.ndarray]


def _unit(vectors: np.ndarray) -> np.ndarray:
    """Vectors made one long."""
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def _across(points: np.ndarray) -> np.ndarray:
    """The way a grid of points faces."""
    return _unit(np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0)))


@dataclasses.dataclass(frozen=True, eq=False)
class Skin:
    """A surface with pores in it.

    `at` gives its points from two numbers that run 0 to 1, `long` how far it is along each at the most. `pores` are the
    middles of the pores, `(n, 3)`; `bar` is half the breadth of a bar and `wide` the most of its room a pore
    takes, so that a small `wide` leaves round holes in a plate and a large one a net. A pore in `broken` is
    broken away with its bars. `tag` is carried into the `Look`.
    """

    at: Callable[[np.ndarray, np.ndarray], np.ndarray]
    long: tuple[float, float]
    pores: np.ndarray
    bar: float
    wide: float = 0.9
    broken: np.ndarray = dataclasses.field(default_factory=lambda: np.zeros(0, int))
    tag: int = 0

    def grids(self, step: float) -> Iterator[Grid]:
        """The surface, a strip at a time: its points, and where there is any of it."""
        along, across = (max(int(length / step), 40) for length in self.long)
        strip = max(_MOST // across, 12)
        v = np.linspace(0, 1, across, dtype=np.float32)[None]
        alive = np.ones(len(self.pores), bool)
        alive[self.broken] = False
        room = _room(self.pores)
        for start in range(0, along, strip):
            u = np.arange(max(start - 1, 0), min(start + strip + 1, along), dtype=np.float32)
            base = self.at((u / (along - 1))[:, None], v).astype(np.float32)
            thick, near, next_ = self._solid(base, room)
            keep = (thick > 0) & (alive[near] | alive[next_])
            raised = np.sqrt(np.clip(1 - (1 - np.clip(thick / self.bar, 0, 1)) ** 2, 0, 1))
            yield base + _across(base) * (raised * self.bar * 0.9)[..., None], keep

    def _solid(self, base: np.ndarray, room: np.ndarray) -> tuple[np.ndarray, ...]:
        """How deep in a bar each point is, under 0 in a pore, and the two pores nearest to it."""
        rows, columns = base.shape[:2]
        middle = base[_TILE // 2 :: _TILE, _TILE // 2 :: _TILE]
        if middle.shape[0] == 0:
            middle = base[:1, _TILE // 2 :: _TILE]
        far = ((middle[:, :, None] - self.pores[None, None].astype(np.float32)) ** 2).sum(-1)
        few = np.argpartition(far, _NEAREST, axis=-1)[..., :_NEAREST]
        i = np.minimum(np.arange(rows) // _TILE, few.shape[0] - 1)
        j = np.minimum(np.arange(columns) // _TILE, few.shape[1] - 1)
        few = few[i[:, None], j[None]]
        off = np.sqrt(((base[:, :, None] - self.pores.astype(np.float32)[few]) ** 2).sum(-1))
        order = np.argsort(off, axis=-1)[..., :2]
        first, second = np.moveaxis(np.take_along_axis(off, order, -1), -1, 0)
        near, next_ = np.moveaxis(np.take_along_axis(few, order, -1), -1, 0)
        thick = np.maximum(self.bar - (second - first), first - self.wide * room[near])
        return thick, near, next_


@dataclasses.dataclass(frozen=True, eq=False)
class Tube:
    """A rod along a line, `radii` thick at each of its points, with so many blades along it."""

    line: np.ndarray
    radii: np.ndarray
    blades: int = 0
    tag: int = 3

    def grids(self, step: float) -> Iterator[Grid]:
        """Its points, and that all of them are there."""
        length = np.concatenate(
            [[0], np.cumsum(np.linalg.norm(np.diff(self.line, axis=0), axis=1))]
        )
        at = np.linspace(0, length[-1], max(int(length[-1] / step), 24))
        line = np.stack([np.interp(at, length, self.line[:, k]) for k in range(3)], 1)
        radius = np.interp(at, length, self.radii)
        ahead = _unit(np.gradient(line, axis=0))
        aside = _unit(np.cross(ahead, np.array([0.31, 0.22, 0.93])))
        over = np.cross(ahead, aside)
        a = np.linspace(0, 2 * np.pi, max(int(2 * np.pi * radius.max() / step), 16))
        swell = 1 + (0.42 * np.cos(self.blades * a) if self.blades else 0 * a)
        ring = np.cos(a)[None, :, None] * aside[:, None] + np.sin(a)[None, :, None] * over[:, None]
        points = line[:, None] + ring * (radius[:, None] * swell[None])[..., None]
        yield points.astype(np.float32), np.ones(points.shape[:2], bool)


@dataclasses.dataclass(frozen=True, eq=False)
class Look:
    """What shows in a window: 1 in `cover` where anything does, how `near` it is, how `dark`, its `tag`, and `far`.

    `far` is 1 on the inner side of a far wall, seen through the pores of the near one.
    """

    cover: np.ndarray
    near: np.ndarray
    dark: np.ndarray
    tag: np.ndarray
    far: np.ndarray


@dataclasses.dataclass(frozen=True, kw_only=True)
class Stand:
    """Where a form stands, how it is turned in degrees, about its own axis, towards the eye and on the page, and its size."""

    x: float
    y: float
    size: float = 1.0
    yaw: float = 0.0
    tip: float = 0.0
    roll: float = 0.0

    @property
    def turn(self) -> np.ndarray:
        """The matrix that turns it."""
        (cy, sy), (ct, st), (cr, sr) = (
            (math.cos(math.radians(a)), math.sin(math.radians(a)))
            for a in (self.yaw, self.tip, self.roll)
        )
        about = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        over = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
        return np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ over @ about


def seen(
    parts: Sequence[Skin | Tube],
    stand: Stand,
    shape: tuple[int, int],
    corner: tuple[float, float],
    scale: float,
) -> Look:
    """The look of the parts in a window whose top left is a plate's `corner`, at a proof's `scale`."""
    h, w = shape
    laid = np.full((4, h * w), np.nan, np.float32)
    turn = stand.turn.astype(np.float32)
    for part in parts:
        for grid, keep in part.grids(0.85 / scale / stand.size):
            points = grid @ turn.T * stand.size
            normal = _across(points)
            outward = normal[..., 2]
            lit = np.where(outward[..., None] < 0, -normal, normal)
            light = np.clip(lit @ _LIGHT, 0, 1) + 0.25 * np.clip(lit @ _BOUNCE, 0, 1) ** 3
            x = np.floor((points[..., 0] + stand.x - corner[0]) * scale).astype(np.int64)
            y = np.floor((points[..., 1] + stand.y - corner[1]) * scale).astype(np.int64)
            on = np.flatnonzero(keep & (x >= 0) & (x < w) & (y >= 0) & (y < h))
            spot = y.ravel()[on] * w + x.ravel()[on]
            near = points[..., 2].ravel()[on]
            ahead = ~(near <= laid[0][spot])
            on, spot, near = on[ahead], spot[ahead], near[ahead]
            order = np.argsort(near, kind="stable")
            away = (outward < 0) if isinstance(part, Skin) else np.zeros_like(keep)
            for row, field in enumerate((light, away), start=1):
                laid[row, spot[order]] = field.ravel()[on[order]]
            laid[0, spot[order]], laid[3, spot[order]] = near[order], part.tag
    near, light, far, tag = laid.reshape(4, h, w)
    cover = np.isfinite(near)
    return Look(
        cover.astype(np.float32),
        np.where(cover, near, np.nanmin(near) - 30),
        np.clip(1 - np.nan_to_num(light, nan=1.0), 0, 1),
        np.nan_to_num(tag),
        np.nan_to_num(far),
    )


def _room(pores: np.ndarray) -> np.ndarray:
    """Half the way from each pore to the pores beside it."""
    off = np.sqrt(((pores[:, None] - pores[None]) ** 2).sum(-1))
    return np.sort(off, axis=1)[:, 1:6].mean(axis=1) / 2


def spread(count: int, uneven: float, seed: int) -> np.ndarray:
    """So many points over a globe, pushed apart until they lie as cells do, then moved a little: `(count, 3)`."""
    rng = np.random.default_rng(seed)
    n = np.arange(count) + 0.5
    lift, turn = np.arccos(1 - 2 * n / count), np.pi * (1 + 5**0.5) * n
    points = np.stack([np.cos(turn) * np.sin(lift), np.sin(turn) * np.sin(lift), np.cos(lift)], 1)
    gap = math.sqrt(4 * np.pi / count)
    points = _unit(points + rng.normal(0, 0.35 * gap, points.shape))
    for _ in range(24):
        off = points[:, None] - points[None]
        away = np.linalg.norm(off, axis=-1)
        push = np.exp(-((away / (0.75 * gap)) ** 2))[..., None] * off
        points = _unit(points + 0.55 * push.sum(axis=1))
    return _unit(points + rng.normal(0, uneven * gap, points.shape))


def ball(radius: float, pores: np.ndarray, *, bar: float, shape: Shape | None = None) -> Skin:
    """A globe with pores at points of it, or what `shape` makes of a globe."""

    def moulded(unit: np.ndarray) -> np.ndarray:
        return radius * (unit if shape is None else shape(unit))

    def at(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        lift, turn = np.pi * u, -2 * np.pi * v
        flat = np.sin(lift)
        points = np.broadcast_arrays(flat * np.cos(turn), flat * np.sin(turn), np.cos(lift))
        return moulded(np.stack(points, -1))

    return Skin(at, (np.pi * radius, 2 * np.pi * radius), moulded(pores), bar)


@dataclasses.dataclass(frozen=True, eq=False)
class Bell:
    """A shell turned about an upright axis: `knots` are how far down and how wide it is, `round_` its pores in a row."""

    knots: Sequence[tuple[float, float]]
    round_: Sequence[tuple[float, float]]

    def wide(self, down: np.ndarray) -> np.ndarray:
        """How wide it is so far down, with the corners of its knots worn off."""
        y, r = np.array(self.knots, float).T
        reach = (y[-1] - y[0]) * 0.022
        steps = np.linspace(-1.6, 1.6, 9)
        weight = np.exp(-(steps**2))
        near = [w * np.interp(down + s * reach, y, r) for s, w in zip(steps, weight, strict=True)]
        return np.sum(near, axis=0) / weight.sum()

    def skin(self, *, bar: float, uneven: float, seed: int, wide: float = 0.9) -> Skin:
        """Its wall, with the pores in rows, each row between the pores of the last."""
        rng = np.random.default_rng(seed)
        top, foot = self.knots[0][0], self.knots[-1][0]
        rows, y, n = [], top, 0
        at, counts = np.array(self.round_, float).T
        while y < foot + 5:
            count = int(np.interp(y, at, counts))
            r = float(self.wide(np.array(y)))
            gap = 2 * np.pi * r / count
            turn = (np.arange(count) + n % 2 / 2 + rng.normal(0, uneven, count)) * 2 * np.pi / count
            down = y + rng.normal(0, uneven * gap, count)
            rows.append(np.stack([r * np.cos(turn), down, r * np.sin(turn)], 1))
            y, n = y + max(gap * 0.87, 5), n + 1

        def points(u: np.ndarray, v: np.ndarray) -> np.ndarray:
            down = top + u * (foot - top)
            r, turn = self.wide(down), -2 * np.pi * v
            return np.stack(np.broadcast_arrays(r * np.cos(turn), down, r * np.sin(turn)), -1)

        widest = max(r for _, r in self.knots)
        return Skin(
            points, (1.3 * (foot - top), 2 * np.pi * widest), np.concatenate(rows), bar, wide
        )


def spine(
    start: np.ndarray,
    end: np.ndarray,
    width: float,
    *,
    bow: np.ndarray | None = None,
    blades: int = 3,
) -> Tube:
    """A spine that thins to a point; `bow` is how far its middle is drawn aside."""
    s = np.linspace(0, 1, 30)[:, None]
    line = start + (end - start) * s
    if bow is not None:
        line = line + bow * 4 * s * (1 - s)
    radii = width * ((1 - s[:, 0]) ** 0.75 * 0.94 + 0.06)
    return Tube(line, radii, blades)
