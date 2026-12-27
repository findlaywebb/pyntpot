"""A feather built barb by barb: a shaft, two vanes of barbs that have parted here and there, and the down at its foot.

`Feather` says how one grows. `grown` works it out: every `Barb` of both vanes, with its tip drawn aside where the vane has
split, the loose barbs of the down, and the shaft. `Vane` is the same as fields of a window: how far up the shaft and how far
out along its barb each pixel is, which is what a pattern is painted from. `line_of` follows any curve of the pattern
across a vane, for a pencil.

It is a helper, not a picture, and knows no colour. Lengths are in full-size pixels.
"""

import dataclasses
import math
from collections.abc import Sequence

import numpy as np
from nature_kit import Patch

#: How far apart two barbs are drawn aside, in pixels, when they no longer hold together.
_PARTED = 1.1

type Knots = Sequence[tuple[float, float]]


def _along(knots: Knots, s: np.ndarray) -> np.ndarray:
    """A quantity said at a few places up the shaft, eased between them."""
    at, value = np.array(knots, float).T
    fine = np.linspace(0, 1, 401)
    eased = np.interp(fine, at, value)
    kernel = np.hanning(25)
    eased = np.convolve(np.pad(eased, 12, mode="edge"), kernel / kernel.sum(), "valid")
    return np.interp(s, fine, eased)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Feather:
    """How a feather grows.

    `shaft` is four points it bends by, from the quill's end to the tip. `wide` is how far each vane, left then right as the tip
    points up, reaches out at places from 0 to 1 up the shaft, and `lean` the angle its barbs leave the shaft at. `vane` is
    where the barbs begin to hold together; from `down` to there they are loose. `apart` is how far one barb is from the next. `splits` are
    where the vane has parted: the side, how far up, and how wide the gap is at the rim.
    """

    shaft: tuple[tuple[float, float], ...]
    wide: tuple[Knots, Knots]
    lean: Knots
    down: float
    vane: float
    thick: float
    apart: float = 3.4
    splits: tuple[tuple[int, float, float], ...] = ()
    seed: int = 0

    def at(self, s: np.ndarray) -> np.ndarray:
        """Points of the shaft."""
        a, b, c, d = (np.array(p, float) for p in self.shaft)
        s = np.asarray(s, float)[..., None]
        return a * (1 - s) ** 3 + 3 * b * s * (1 - s) ** 2 + 3 * c * s**2 * (1 - s) + d * s**3

    def ahead(self, s: np.ndarray) -> np.ndarray:
        """The way the shaft runs."""
        step = self.at(np.asarray(s) + 1e-3) - self.at(np.asarray(s) - 1e-3)
        return step / np.linalg.norm(step, axis=-1, keepdims=True)

    @property
    def length(self) -> float:
        """How long the shaft is."""
        return float(np.linalg.norm(np.diff(self.at(np.linspace(0, 1, 200)), axis=0), axis=1).sum())


@dataclasses.dataclass(frozen=True, eq=False)
class Side:
    """One vane: where on the shaft each barb starts, how far its tip is drawn aside, and how unlike the next it is."""

    feather: Feather
    side: int
    starts: np.ndarray
    aside: np.ndarray
    odd: np.ndarray

    def points(self, barb: np.ndarray, u: np.ndarray) -> np.ndarray:
        """Points by barb, counted from the lowest and in parts of one, and by how far out along it."""
        f, whole = self.feather, np.arange(len(self.starts))
        s = np.interp(barb, whole, self.starts)
        aside, odd = np.interp(barb, whole, self.aside), np.interp(barb, whole, self.odd)
        wide = _along(f.wide[self.side], s) * (1 + 0.025 * odd)
        lean = np.radians(_along(f.lean, s))
        ahead = f.ahead(s)
        out = np.stack([ahead[..., 1], -ahead[..., 0]], -1) * (1 if self.side == 0 else -1)
        across = wide * u**0.94
        forward = wide / np.tan(lean) * u**1.28 + aside * u**1.7
        return f.at(s) + out * across[..., None] + ahead * forward[..., None]


@dataclasses.dataclass(frozen=True, eq=False)
class Vane:
    """Both vanes as fields of a window: 1 in `cover`; how far up the shaft, how far out, which side, and which barb."""

    cover: np.ndarray
    up: np.ndarray
    out: np.ndarray
    side: np.ndarray
    barb: np.ndarray


def sides(feather: Feather) -> tuple[Side, Side]:
    """The two vanes, barb by barb."""
    rng = np.random.default_rng(feather.seed)
    count = int(feather.length * (0.998 - feather.vane) / feather.apart)
    made = []
    for side in (0, 1):
        starts = np.linspace(feather.vane, 0.998, count)
        starts = np.sort(starts + rng.normal(0, 0.12 * feather.apart / feather.length, count))
        aside = np.zeros(count)
        wide = [(s, gap) for where, s, gap in feather.splits if where == side]
        small = [(s, rng.uniform(1.5, 4.5)) for s in rng.uniform(feather.vane, 0.97, count // 26)]
        for s, gap in (*wide, *small):
            here = int(np.searchsorted(starts, s))
            n = np.arange(count) - here
            reach = 9 + 2.4 * gap
            aside += np.where(n >= 0, 1, -1) * gap / 2 * np.exp(-np.abs(n + 0.5) / reach)
        slow = np.convolve(rng.normal(0, 1, count + 60), np.hanning(61), "valid") / 5
        made.append(Side(feather, side, starts, aside + 1.8 * slow, rng.normal(0, 1, count)))
    return made[0], made[1]


def vane(feather: Feather, patch: Patch) -> Vane:
    """The vanes as fields of a window."""
    h, w = patch.sheet.h, patch.sheet.w
    fields = np.full((4, h * w), np.nan, np.float32)
    widest = max(value for knots in feather.wide for _, value in knots)
    step = 0.55 / patch.sheet.scale
    for side in sides(feather):
        count = len(side.starts)
        barb = np.linspace(0, count - 1, int(count * feather.apart / step))[:, None]
        u = np.linspace(0, 1, int(2.2 * widest / step))[None]
        barb, u = np.broadcast_arrays(barb, u)
        # Between two barbs that have parted there is nothing.
        parted = np.abs(np.diff(side.aside, append=side.aside[-1])) > _PARTED
        low = np.floor(barb).astype(int)
        gap = np.where(parted[low], u**1.7 * np.abs(np.diff(side.aside, append=0))[low], 0)
        middle = np.abs(barb - low - 0.5) < 0.5 - 0.35 / np.maximum(gap, 1)
        keep = ~((gap > _PARTED) & middle)
        at = patch.inside(side.points(barb, u)[keep]).astype(int)
        on = (at[:, 0] >= 0) & (at[:, 0] < w) & (at[:, 1] >= 0) & (at[:, 1] < h)
        spot = at[on, 1] * w + at[on, 0]
        up = np.interp(barb, np.arange(count), side.starts)
        for out, field in zip(fields, (up, u, np.full(u.shape, side.side), barb), strict=True):
            out[spot] = field[keep][on]
    up, out, which, barb = (_filled(field.reshape(h, w)) for field in fields)
    cover = np.isfinite(up).astype(np.float32)
    return Vane(cover, *(np.nan_to_num(field) for field in (up, out, which, barb)))


def _filled(field: np.ndarray) -> np.ndarray:
    """A field with its single missing pixels taken from beside them."""
    for shift, axis in ((1, 0), (1, 1)):
        before, after = np.roll(field, shift, axis), np.roll(field, -shift, axis)
        hole = np.isnan(field) & np.isfinite(before) & np.isfinite(after)
        field = np.where(hole, before, field)
    return field


def barbs(
    feather: Feather, *, short: float = 0.02
) -> list[tuple[Side, int, np.ndarray, np.ndarray]]:
    """Every barb: its side, its number, how far out its points are, and the points."""
    rng = np.random.default_rng(feather.seed + 1)
    out = []
    for side in sides(feather):
        for n in range(len(side.starts)):
            u = np.linspace(0.02, 1 - abs(rng.normal(0, short)), 22)
            out.append((side, n, u, side.points(np.full(22, float(n)), u)))
    return out


def tuft(feather: Feather, count: int, long: float) -> list[np.ndarray]:
    """The down at the foot of the vane: soft barbs that hold to nothing, and curl."""
    rng = np.random.default_rng(feather.seed + 2)
    out = []
    for n in range(count):
        s = feather.down + (feather.vane + 0.02 - feather.down) * (n + rng.uniform()) / count
        side = 1 if n % 2 else -1
        ahead = feather.ahead(np.array(s))
        grown = (s - feather.down) / (feather.vane - feather.down)
        turn = math.atan2(ahead[1], ahead[0]) + side * rng.normal(1.12 - 0.35 * grown, 0.26)
        steps = 34
        size = long * rng.uniform(0.45, 1.1) * (0.55 + 0.45 * grown) / steps
        bend = -side * rng.uniform(0.002, 0.030) + np.cumsum(rng.normal(0, 0.012, steps))
        turns = turn + np.cumsum(bend)
        path = np.cumsum(np.stack([np.cos(turns), np.sin(turns)], 1) * size, axis=0)
        out.append(feather.at(np.array(s)) + path)
    return out


def shaft(feather: Feather) -> np.ndarray:
    """The outline of the shaft, from the quill's blunt end to the tip."""
    s = np.concatenate([np.linspace(0, 0.03, 12), np.linspace(0.04, 1, 120)])
    half = (
        feather.thick
        / 2
        * np.interp(s, [0, 0.006, 0.03, 0.14, 0.4, 1], [0.35, 0.66, 0.86, 1, 0.66, 0.10])
    )
    ahead = feather.ahead(s)
    aside = np.stack([ahead[:, 1], -ahead[:, 0]], 1) * half[:, None]
    return np.concatenate([feather.at(s) + aside, (feather.at(s) - aside)[::-1]])


def line_of(side: Side, up: np.ndarray, u: np.ndarray) -> np.ndarray:
    """A line across a vane, by how far up the shaft the barbs it crosses start and how far out it crosses them."""
    barb = np.interp(up, side.starts, np.arange(len(side.starts)))
    return side.points(barb, u)
