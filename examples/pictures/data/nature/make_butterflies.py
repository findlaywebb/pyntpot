"""Draw nine British butterflies, set as in a cabinet, and write them as `butterflies.svg`.

Each species is its right wings alone, in its own `<g>`: `fore` and `hind`, each an outline and what is on it, back to
front. Lengths are hundredths of a forewing, the middle of the thorax is at (0, 0) and y runs down. A marking is
placed as an entomologist describes one, by the vein or the space it stands in and how far it is from the margin:
`Wing.at(u, f)` is a place at `u` along the outer margin, 0 at the tip and 1 at the inner corner, and `f` of the way in
to the cell. The proportions and the markings are drawn from knowledge of the species, not traced.

Run it with `uv run python examples/pictures/data/nature/make_butterflies.py`.
"""

import dataclasses
import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np

type Points = Sequence[tuple[float, float]]
#: Where each vein meets the margin, from the tip down, and so where the spaces between them are.
FORE_VEINS = (0.0, 0.17, 0.33, 0.50, 0.67, 0.84, 0.985)
HIND_VEINS = (0.03, 0.19, 0.35, 0.50, 0.66, 0.82, 0.96)
#: The middles of the six spaces.
SPACE = (0.085, 0.25, 0.415, 0.585, 0.755, 0.91)
#: The inner ends of the veins, along the end of the cell and back down its lower side.
FORE_CELL = ((49, -42), (47, -36), (45, -30), (41, -25), (34, -18), (25, -11), (8, -3))
HIND_CELL = ((26, 5), (31, 10), (33, 17), (30, 23), (24, 25), (17, 23), (8, 15))


def curve(points: Points, n: int = 16) -> np.ndarray:
    """A smooth line through points."""
    p = np.asarray(points, float)
    p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    parts = [
        0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
        for a, b, c, d in zip(p[:-3], p[1:-2], p[2:-1], p[3:], strict=True)
    ]
    return np.concatenate([*parts, p[-2:-1]])


def along(line: np.ndarray, share: np.ndarray | float) -> np.ndarray:
    """The points at a share of the length of a line."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.asarray(share) * run[-1]
    return np.stack([np.interp(at, run, line[:, axis]) for axis in (0, 1)], -1)


@dataclasses.dataclass
class Wing:
    """One wing: its three edges, the ends of its cell, and what has been drawn on it."""

    side: str
    costa: Points
    termen: Points
    inner: Points
    out: list[str] = dataclasses.field(default_factory=list)

    @property
    def edge(self) -> np.ndarray:
        """The outer margin from the tip to the inner corner."""
        return curve(self.termen)

    @property
    def ring(self) -> np.ndarray:
        """The whole outline."""
        return np.concatenate([curve(self.costa)[:-1], self.edge[:-1], curve(self.inner)[:-1]])

    def at(self, u: np.ndarray | float, f: np.ndarray | float) -> np.ndarray:
        """The place `u` along the margin and `f` of the way in to the cell."""
        cell = curve(FORE_CELL if self.side == "fore" else HIND_CELL)
        outer = along(self.edge, np.clip(u, 0, 1))
        roots = np.linspace(0, 1, len(cell))
        inner = np.stack([np.interp(u, roots, cell[:, axis]) for axis in (0, 1)], -1)
        f = np.asarray(f)[..., None]
        return outer * (1 - f) + inner * f

    def put(self, classes: str, ring: np.ndarray, fill: str) -> None:
        """Draw a filled shape."""
        self.out.append(f'<path class="{classes}" fill="{fill}" d="{_path(ring)}Z"/>')

    def line(self, classes: str, line: np.ndarray, ink: str, width: float) -> None:
        """Draw a line."""
        self.out.append(
            f'<path class="{classes}" fill="none" stroke="{ink}" stroke-width="{width}" d="{_path(line)}"/>'
        )

    def band(self, classes: str, fill: str, u: tuple[float, float], out: Points, into: Points) -> None:
        """A band along the margin, from one distance in to another, each given as `(u, f)` pairs."""
        at = np.linspace(*u, 60)
        far, near = (np.interp(at, *np.transpose(edge)) for edge in (out, into))
        self.put(classes, np.concatenate([self.at(at, far), self.at(at[::-1], near[::-1])]), fill)

    def scalloped(self, classes: str, fill: str, depth: float, bow: float, u: tuple[float, float] = (0, 1)) -> None:
        """A border whose inner edge bows in each space between the veins."""
        at = np.linspace(*u, 160)
        veins = FORE_VEINS if self.side == "fore" else HIND_VEINS
        space = np.interp(at, veins, range(len(veins)))
        near = depth + bow * np.abs(np.sin(np.pi * space))
        self.put(classes, np.concatenate([self.at(at, 0.0 * at), self.at(at[::-1], near[::-1])]), fill)

    def spot(
        self, classes: str, fill: str, where: tuple[float, float], size: tuple[float, float], turn: float | None = None
    ) -> None:
        """An oval on the wing, `size` across the space and along it, lying along the space it is in."""
        middle, inward = self.at(where[0], where[1]), self.at(where[0], where[1] + 0.05)
        way = math.atan2(*(inward - middle)[::-1]) if turn is None else math.radians(turn)
        a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        u, v = size[1] / 2 * np.cos(a), size[0] / 2 * np.sin(a)
        ring = np.stack([u * math.cos(way) - v * math.sin(way), u * math.sin(way) + v * math.cos(way)], -1)
        self.put(classes, middle + ring, fill)

    def lunule(self, classes: str, fill: str, where: tuple[float, float], size: tuple[float, float], bow: float = 0.55) -> None:
        """A crescent across a space, its horns towards the margin."""
        middle, inward = self.at(where[0], where[1]), self.at(where[0], where[1] + 0.05)
        way = (inward - middle) / np.hypot(*(inward - middle))
        aside = np.array([-way[1], way[0]])
        s = np.linspace(-1, 1, 15)
        arch, belly = (1 - s**2) * size[1], (1 - s**2) * size[1] * bow - 0.0
        top = middle + s[:, None] * size[0] / 2 * aside + arch[:, None] * way
        low = middle + s[::-1, None] * size[0] / 2 * aside + (belly * 0.35)[::-1, None] * way
        self.put(classes, np.concatenate([top, low]), fill)

    def veins(self, ink: str, width: float = 0.5) -> None:
        """The veins, each from the cell to the margin, and the cell itself."""
        veins = FORE_VEINS if self.side == "fore" else HIND_VEINS
        cell = curve(FORE_CELL if self.side == "fore" else HIND_CELL)
        for n, u in enumerate(veins):
            f = np.linspace(1, 0.01, 14)
            bow = 0.022 * np.sin(np.pi * f) * (1 if n > 2 else -1)
            self.line("vein", self.at(u + bow, f), ink, width)
        root = np.array([4.0, -4.0 if self.side == "fore" else 5.0])
        for end in (cell[0], cell[int(len(cell) * 0.62)]):
            mid = (root + end) / 2 + np.array([-1.0, -2.0])
            self.line("vein", curve([root, mid, end], 8), ink, width * 1.3)
        self.line("vein cross", cell[: int(len(cell) * 0.62)], ink, width * 0.8)
        if self.side == "fore":
            for u in (0.62, 0.8):
                end = along(curve(self.costa), u)
                self.line("vein", curve([root + (6, -9), (root + end) / 2 + (3, -1), end], 8), ink, width * 0.9)

    def fringe(self, classes: str, ink: str, width: float) -> None:
        """The scales that fringe the outer margin."""
        self.line(classes, self.at(np.linspace(0, 1, 60), np.zeros(60)), ink, width)


def _path(points: np.ndarray) -> str:
    """Points as path data."""
    head, *rest = (f"{x:.1f} {y:.1f}" for x, y in np.asarray(points))
    return f"M{head}L{' '.join(rest)}"


def poly(points: Points) -> np.ndarray:
    """A smooth closed outline through points."""
    return curve([*points, points[0]], 6)[:-1]
