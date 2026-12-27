"""An egg as a solid thing: its outline, how the light falls on it, and marks that lie on its shell.

`Shell` is an egg of a length and a breadth, drawn by Preston's curve (F. W. Preston, "The shapes of
birds' eggs", The Auk 70, 1953): an ellipse whose breadth is multiplied by `1 + blunt x + oblong x^2` along
its axis. The two numbers are the painter's, by kind; the length and the breadth are given. `Marks` is one kind of
marking, and `marks_on` strews it over the half of the shell that shows, foreshortened towards the edge as a
mark on a round thing is, and thicker about a zone when it has one.

It is a helper, not a picture.
"""

import dataclasses
import math
from typing import Literal

import numpy as np
from nature_kit import Patch, Plate

from pyntpot.ink import ramp

type Kind = Literal["spot", "blotch", "scrawl", "streak"]
#: Where the light comes from: the left, above and in front, x to the right, y down and z to the eye.
_LIGHT = np.array([-0.48, -0.60, 0.64])
#: The way light comes back off the paper into the shadow side.
_BOUNCE = np.array([0.55, 0.72, 0.05])
#: A mark under this many pixels across is one touch of the point of the brush, and has a plainer outline.
SMALL = 5
#: How many points an outline has.
_OUTLINE = 220


@dataclasses.dataclass(frozen=True, kw_only=True)
class Shell:
    """An egg lying on a plate: its middle, its size in pixels, its curve, and the way its blunt end points."""

    x: float
    y: float
    length: float
    breadth: float
    blunt: float
    oblong: float
    turn_deg: float

    @property
    def middle(self) -> tuple[float, float]:
        """The place on the plate of the middle of its axis."""
        return self.x, self.y

    @property
    def axis(self) -> np.ndarray:
        """The way from the pointed end to the blunt one."""
        a = math.radians(self.turn_deg)
        return np.array([math.cos(a), math.sin(a)])

    def curve(self, t: np.ndarray) -> np.ndarray:
        """Half the egg's breadth at a share of the way along its axis, -1 at the point and 1 at the blunt end."""
        shape = self._shape(t)
        widest = float(self._shape(np.linspace(-1, 1, 801)).max())
        return self.breadth / 2 * shape / widest

    def _shape(self, t: np.ndarray) -> np.ndarray:
        """Preston's curve, before it is made as broad as the egg."""
        return np.sqrt(np.clip(1 - t**2, 0, 1)) * (1 + self.blunt * t + self.oblong * t**2)

    def outline(self) -> np.ndarray:
        """The outline, `(n, 2)`, once round."""
        a = np.linspace(0, 2 * np.pi, _OUTLINE, endpoint=False)
        t = np.cos(a)
        return self.at(t, np.sign(np.sin(a)) * self.curve(t))

    def at(self, t: np.ndarray, off: np.ndarray) -> np.ndarray:
        """The place on the plate of a point along the axis and so far to its side."""
        ax, side = self.axis, np.array([-self.axis[1], self.axis[0]])
        along = np.asarray(t) * self.length / 2
        return (
            np.array([self.x, self.y]) + along[..., None] * ax + np.asarray(off)[..., None] * side
        )

    def own(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's place in the egg: along its axis from -1 to 1, and off to its side in pixels."""
        ax, side = self.axis, np.array([-self.axis[1], self.axis[0]])
        dx, dy = x - self.x, y - self.y
        return (dx * ax[0] + dy * ax[1]) * 2 / self.length, dx * side[0] + dy * side[1]

    def round_it(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The way a stroke runs that goes round the egg, bowed as the far side of a hoop is, in radians."""
        t, off = self.own(x, y)
        across = np.clip(off / (self.breadth / 2), -1, 1)
        return (math.radians(self.turn_deg) + np.pi / 2 + 0.75 * across - 0.3 * t).astype(
            np.float32
        )

    def shade(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """How far from the light each pixel of the shell is turned, 0 to 1, and how bright a gleam it gives back."""
        t, off = self.own(x, y)
        t = np.clip(t, -0.999, 0.999)
        half = self.curve(t)
        off = np.clip(off, -half, half)
        step = 1e-3
        slope = (self.curve(t + step) ** 2 - self.curve(t - step) ** 2) / (2 * step) / self.length
        up = np.sqrt(np.clip(half**2 - off**2, 0, None))
        size = np.sqrt(slope**2 + off**2 + up**2) + 1e-6
        ax, side = self.axis, np.array([-self.axis[1], self.axis[0]])
        nx = (-slope * ax[0] + off * side[0]) / size
        ny = (-slope * ax[1] + off * side[1]) / size
        lit = np.clip(nx * _LIGHT[0] + ny * _LIGHT[1] + up / size * _LIGHT[2], 0, 1)
        bounce = np.clip(nx * _BOUNCE[0] + ny * _BOUNCE[1], 0, 1) ** 4
        dark = np.clip(1 - lit, 0, 1) ** 1.35 * (1 - 0.42 * bounce)
        return dark.astype(np.float32), ramp(lit, 0.955, 0.998)


@dataclasses.dataclass(frozen=True, kw_only=True)
class Marks:
    """One kind of marking on an egg.

    Sizes are in millimetres of the real egg. `zone` is where along the axis the marks crowd, 1 at the blunt
    end, `reach` how far from it they do, and `spread` how thickly they lie everywhere else, 0 to 1.
    """

    kind: Kind
    count: int
    size_mm: tuple[float, float]
    mix: dict[str, float]
    zone: float = 0.6
    reach: float = 0.35
    spread: float = 1.0


def _places(egg: Shell, marks: Marks, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Where marks lie: along the axis, and round it as an angle from the middle of what shows."""
    t = np.linspace(-0.985, 0.985, 600)
    crowd = marks.spread + np.exp(-(((t - marks.zone) / marks.reach) ** 2)) * 1.6
    weight = egg.curve(t) * crowd
    along = np.interp(rng.random(marks.count), np.cumsum(weight) / weight.sum(), t)
    return along, rng.uniform(-np.pi / 2, np.pi / 2, marks.count)


def _on_shell(
    egg: Shell, t: float, angle: float, along: np.ndarray, round_: np.ndarray
) -> np.ndarray:
    """Points a few pixels from a place on the shell, along the axis and round it, where they show on the plate."""
    half = max(float(egg.curve(np.array(t))), egg.breadth * 0.12)
    ahead = t + along * 2 / egg.length
    turned = np.clip(angle + round_ / half, -np.pi / 2, np.pi / 2)
    ahead = np.clip(ahead, -1, 1)
    return egg.at(ahead, egg.curve(ahead) * np.sin(turned))


def _blot(rng: np.random.Generator, size: float, ragged: float) -> tuple[np.ndarray, np.ndarray]:
    """The outline of one touch of the brush: never round, and longer one way than the other."""
    n = 11 if size < SMALL else 18
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = 1 + sum(
        ragged / wave * rng.normal() * np.sin(wave * a + rng.uniform(0, 7)) for wave in range(2, 7)
    )
    r = np.clip(r, 0.35, 1.9) * size
    turn, long = rng.uniform(0, np.pi), rng.uniform(1.0, 1.7)
    u, v = r * np.cos(a) * long, r * np.sin(a) / long
    return u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn)


def marks_on(egg: Shell, marks: Marks, px_per_mm: float, seed: int) -> list[np.ndarray]:
    """The marks as they show on the plate: closed outlines for spots and blotches, lines for the rest."""
    rng = np.random.default_rng(seed)
    low, high = (size * px_per_mm for size in marks.size_mm)
    out = []
    for t, angle in zip(*_places(egg, marks, rng), strict=True):
        size = low * (high / low) ** (rng.random() ** 1.7)
        if marks.kind in ("spot", "blotch"):
            along, round_ = _blot(rng, size, 0.28 if marks.kind == "spot" else 0.62)
        elif marks.kind == "streak":
            along, round_ = _stroke(rng, size, 0.35)
        else:
            along, round_ = _stroke(rng, size, 1.25)
        out.append(_on_shell(egg, t, angle, along, round_))
    return out


def _stroke(
    rng: np.random.Generator, length: float, wander: float
) -> tuple[np.ndarray, np.ndarray]:
    """A line the shell took as it turned: mostly round the egg, wandering, and doubling back on itself."""
    n = 26
    heading = rng.choice([0.0, np.pi]) + np.pi / 2 + rng.normal(0, 0.45)
    turns = np.cumsum(rng.normal(0, wander / 2.6, n)) + wander * np.sin(
        np.linspace(0, rng.uniform(3, 9), n) + rng.uniform(0, 7)
    )
    step = length / n
    return np.cumsum(np.cos(heading + turns)) * step, np.cumsum(np.sin(heading + turns)) * step


def egg_patch(plate: Plate, egg: Shell) -> Patch:
    """The window an egg and its shadow are painted in."""
    room = max(egg.length, egg.breadth) * 0.62
    return plate.patch(egg.x - room, egg.y - room, egg.x + room * 1.25, egg.y + room * 1.2)
