"""A shell as one curve turned about an axis: D. M. Raup's model, in three dimensions.

Raup ("Geometric analysis of shell coiling: general problems", Journal of Paleontology 40, 1966, pages 1178 to 1190) drew nearly every coiled shell with four
numbers. `Coil` holds them: how many times larger the mouth grows in a whole turn (`w`), how far it stands off the axis
(`d`), how fast it slides down it (`t`), and how the mouth itself is shaped (`s`). `Coil.at` gives points of
the surface, `seen` a view of it as fields of a window, and `drawn_on` the lines that lie on it and show.

It is a helper, not a picture, and knows no colour. Lengths are in mouths: the middle of the mouth is 1 from the axis.
"""

import dataclasses
import math
from collections.abc import Callable, Iterator, Sequence
from itertools import pairwise

import numpy as np

#: Where the light comes from: the left, above and in front; x to the right, y down and z to the eye.
_LIGHT = np.array([-0.50, -0.60, 0.62])
#: The way it comes back off the paper into the dark side.
_BOUNCE = np.array([0.58, 0.74, 0.05])
#: How many lengths a surface is laid out in, one after another.
_LENGTHS = 10
#: How many of a pixel's four neighbours are painted when it is a gap in a surface and not its edge.
_GAP = 3

#: How much farther off than both its neighbours a pixel is, in pixels, when the eye has slipped between two samples.
_PIT = 6.0

type Relief = Callable[[np.ndarray, np.ndarray], np.ndarray]


def smooth(turn: np.ndarray, around: np.ndarray) -> np.ndarray:
    """No relief at all."""
    return np.ones(np.broadcast_shapes(turn.shape, around.shape), np.float32)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Coil:
    """Raup's four numbers, how many turns of the shell there are, and the relief on it.

    `w` is the growth of the mouth in one turn. `d` is the distance of the mouth's inner edge from the axis over that
    of its outer edge; under 0 the axis runs through the mouth. `t` is how far the mouth slides down the axis for each
    step it takes out from it. `s` is the mouth's length along the axis over its breadth out from it. `relief`
    multiplies the mouth's size by turn and by the angle round the mouth, both in radians.
    """

    w: float
    d: float
    t: float
    s: float
    turns: float
    relief: Relief = smooth

    def at(self, turn: np.ndarray, around: np.ndarray) -> np.ndarray:
        """Points of the surface: `turn` runs back from 0 at the mouth, `around` once round the mouth from its outer edge."""
        grown = self.w ** (turn / (2 * np.pi))
        half = grown * (1 - self.d) / (1 + self.d) * self.relief(turn, around)
        out = grown + half * np.cos(around)
        down = -self.t * grown + half * self.s * np.sin(around)
        return np.stack(np.broadcast_arrays(out * np.cos(-turn), out * np.sin(-turn), down), -1)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Pose:
    """How a shell lies on the plate.

    `yaw` turns it about its axis, `tip` tips that towards the eye and `roll` turns it on the page, in degrees. `size` is
    the length in pixels of its longer side, and `x` and `y` the middle of what shows.
    """

    x: float
    y: float
    size: float
    yaw: float = 0.0
    tip: float = 0.0
    roll: float = 0.0

    def turned(self, points: np.ndarray) -> np.ndarray:
        """Points as the eye has them: x to the right, y down and z towards the eye."""
        yaw, tip, roll = (math.radians(a) for a in (self.yaw, self.tip, self.roll))
        about = np.array(
            [[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]
        )
        over = np.array(
            [[1, 0, 0], [0, -math.sin(tip), -math.cos(tip)], [0, -math.cos(tip), math.sin(tip)]]
        )
        page = np.array(
            [[math.cos(roll), -math.sin(roll), 0], [math.sin(roll), math.cos(roll), 0], [0, 0, 1]]
        )
        return points @ (page @ over @ about).T.astype(np.float32)


@dataclasses.dataclass(frozen=True, eq=False)
class View:
    """What shows of a shell, pixel by pixel of a window: `cover` is 1 where there is any.

    `turn` and `around` say which point of the surface it is, `near` how close to the eye, in pixels, and
    `dark` how far it is turned from the light, 0 to 1. `inside` is 1 where the eye looks into the mouth.
    """

    cover: np.ndarray
    turn: np.ndarray
    around: np.ndarray
    near: np.ndarray
    dark: np.ndarray
    inside: np.ndarray


class Shell:
    """A coil in a pose: where its points fall on the plate, in full-size pixels."""

    def __init__(self, coil: Coil, pose: Pose) -> None:
        """Turn the coil and find its size on the page."""
        self.coil, self.pose = coil, pose
        turn = np.linspace(-coil.turns * 2 * np.pi, 0, 900)[:, None]
        rough = pose.turned(coil.at(turn, np.linspace(0, 2 * np.pi, 60)[None]))[..., :2]
        low, high = rough.min(axis=(0, 1)), rough.max(axis=(0, 1))
        self.scale = pose.size / float((high - low).max())
        self.middle = np.array([*(low + high) / 2, 0.0])
        self.wide, self.high = ((high - low) * self.scale).tolist()

    def placed(self, points: np.ndarray) -> np.ndarray:
        """Points of the coil on the plate: x, y and how near the eye, in full-size pixels."""
        return (self.pose.turned(points) - self.middle) * self.scale + (self.pose.x, self.pose.y, 0)

    def samples(self, step: float) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """Turns and angles about a step apart on the plate, a length of the shell at a time from its tip."""
        coil, wide = self.coil, (1 - self.coil.d) / (1 + self.coil.d)
        rate = math.log(coil.w) / (2 * np.pi)
        # Points at even steps of the mouth's own size lie at even steps along the shell.
        ways = math.hypot(1, rate * math.hypot(1, coil.t)) / rate * (1 + wide) * self.scale
        ends = np.linspace(coil.w**-coil.turns, 1, _LENGTHS + 1)
        for low, high in pairwise(ends.tolist()):
            along = max(int((high - low) * ways / step), 40)
            across = max(int(2 * np.pi * high * wide * max(coil.s, 1) * self.scale / step), 90)
            turn = np.log(np.linspace(low, high, along)) / rate
            yield (
                turn.astype(np.float32)[:, None],
                np.linspace(0, 2 * np.pi, across, dtype=np.float32)[None],
            )

    def seen(self, shape: tuple[int, int], corner: tuple[float, float], scale: float) -> View:
        """The view of it in a window: `corner` is the plate's pixel at its top left, `scale` the proof's."""
        h, w = shape
        laid = np.full((5, h * w), np.nan, np.float32)
        for turn, around in self.samples(0.9 / scale):
            fields = self._length(turn, around)
            x = np.floor((fields[0] - corner[0]) * scale).astype(np.int64)
            y = np.floor((fields[1] - corner[1]) * scale).astype(np.int64)
            on = np.flatnonzero((x >= 0) & (x < w) & (y >= 0) & (y < h))
            spot = y[on] * w + x[on]
            ahead = ~(fields[2][on] <= laid[0][spot])
            on, spot = on[ahead], spot[ahead]
            order = np.argsort(fields[2][on], kind="stable")
            laid[:, spot[order]] = fields[2:, on[order]]
        depth, light, inner, turned, round_ = _mended([one.reshape(h, w) for one in laid])
        cover = np.isfinite(depth)
        dark = np.clip(1 - np.nan_to_num(light, nan=1.0), 0, 1) ** 1.25
        return View(
            cover.astype(np.float32),
            np.nan_to_num(turned),
            np.nan_to_num(round_),
            np.where(cover, depth, np.nanmin(depth) - 40),
            np.clip(dark, 0, 1).astype(np.float32),
            np.nan_to_num(inner),
        )

    def _length(self, turn: np.ndarray, around: np.ndarray) -> np.ndarray:
        """A length of the shell, flat: x, y, how near, the light on it, whether it is the inside, turn and angle."""
        points = self.placed(self.coil.at(turn, around)).astype(np.float32)
        normal = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
        facing = normal[..., 2:]
        lit = np.where(facing < 0, -normal, normal)
        # Light comes back off the paper into the side turned away from it.
        bounce = np.clip(lit @ _BOUNCE.astype(np.float32), 0, 1) ** 3
        lit = np.clip(lit @ _LIGHT.astype(np.float32), 0, 1) + 0.30 * bounce
        turn, around = np.broadcast_arrays(turn, around)
        kept = [*np.moveaxis(points, -1, 0), lit, facing[..., 0] > 0, turn, around]
        return np.stack([np.asarray(one, np.float32).ravel() for one in kept])

    def drawn_on(
        self,
        lines: Sequence[tuple[np.ndarray, np.ndarray]],
        view: View,
        corner: tuple[float, float],
        scale: float,
    ) -> list[tuple[np.ndarray, np.ndarray]]:
        """The parts that show of lines on the surface, each given by its turns and angles, with each point's darkness."""
        h, w = view.cover.shape
        out = []
        for turn, around in lines:
            points = self.placed(self.coil.at(turn, around))
            x = np.clip((points[:, 0] - corner[0]) * scale, 0, w - 1).astype(int)
            y = np.clip((points[:, 1] - corner[1]) * scale, 0, h - 1).astype(int)
            slack = 2.5 + self.pose.size * 0.006
            shown = (points[:, 2] > view.near[y, x] - slack) & (view.cover[y, x] > 0)
            for run in np.split(np.arange(len(x)), np.flatnonzero(np.diff(shown.astype(int))) + 1):
                if shown[run[0]] and len(run) > 1:
                    out.append((points[run, :2], view.dark[y[run], x[run]]))
        return out


def _mended(fields: list[np.ndarray]) -> list[np.ndarray]:
    """The fields, the nearness first, with the pinholes closed that the sampling left in the surface."""
    near = np.nan_to_num(fields[0], nan=-1e6)
    for shift, axis in ((1, 0), (1, 1)):
        before, after = np.roll(near, shift, axis), np.roll(near, -shift, axis)
        pit = np.minimum(before, after) - near > _PIT
        pit &= np.abs(before - after) < _PIT
        for field in fields:
            field[pit] = np.roll(field, shift, axis)[pit]
    for _ in range(2):
        empty = np.isnan(fields[0])
        sides = [np.roll(empty, shift, axis) for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1))]
        hole = empty & (sum((~side).astype(int) for side in sides) >= _GAP)
        for field in fields:
            beside = [
                np.roll(field, shift, axis) for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1))
            ]
            field[hole] = np.nanmax(np.stack(beside)[:, hole], axis=0)
    return fields
