"""The wood of `oak_slice.py`: where each ring of a trunk lies, its pores and rays, its cracks and its bark.

`Trunk` holds the measured widths. Along one line from the pith its rings lie at exactly those widths; away from the line
the same rings are drawn in, by up to two fifths, and wander. Everything here is measured from the pith, in full-size pixels.

It is a helper, not a picture.
"""

import dataclasses
import math

import numpy as np

#: How far in the rings are drawn on the side of the trunk away from the measured line.
_DRAWN_IN = 0.36
#: How many pixels wide a ring is before its pores show, and what share of the bark is furrow.
_SHOWN, _FURROWS = 3.4, 0.22


@dataclasses.dataclass(frozen=True, eq=False)
class Trunk:
    """A trunk: the year of its first ring, their widths, the pixels to a millimetre, and the way the measured line runs."""

    first_year: int
    width_mm: np.ndarray
    per_mm: float
    line: float

    def edge(self, year: int) -> float:
        """How far from the pith a year's ring ends, in millimetres along the line."""
        return float(self.width_mm[: max(year - self.first_year + 1, 0)].sum())

    @property
    def edges(self) -> np.ndarray:
        """How far from the pith each ring ends, in millimetres along the line, from 0."""
        return np.concatenate([[0], np.cumsum(self.width_mm)]).astype(np.float32)

    def share(self, turn: np.ndarray, out: np.ndarray) -> np.ndarray:
        """How far a ring lies from the pith one way, as a share of how far along the line; `out` is 0 at the pith and 1 at the bark."""
        off = turn - self.line
        away = (1 - np.cos(off)) / 2
        lobes = 0.035 * np.sin(3 * off + 0.6) + 0.022 * np.sin(5 * off + 2.0 * out)
        lobes += 0.012 * np.sin(9 * off + 3.0 * out + 1) + 0.006 * np.sin(17 * off + 7 * out)
        small = 0.0022 * np.sin(41 * off + 19 * out) + 0.0016 * np.sin(67 * off - 31 * out)
        held = np.clip(np.abs(np.sin(off / 2)) * 5, 0, 1)
        return 1 - _DRAWN_IN * away ** (0.8) + held * (lobes * (0.35 + 0.65 * out) + small)

    def rings(self, away: np.ndarray, turn: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Which ring each point is in, with how far through it, and how many pixels wide that ring is there."""
        edges = self.edges
        guess = np.clip(away / (edges[-1] * self.per_mm), 0, 1.3)
        for _ in range(2):
            share = self.share(turn, np.clip(guess, 0, 1))
            guess = away / (edges[-1] * self.per_mm * share)
        far = guess * edges[-1]
        count = len(self.width_mm)
        ring = np.interp(far, edges, np.arange(count + 1)) + np.clip(far - edges[-1], 0, None)
        wide = self.width_mm[np.clip(ring, 0, count - 1).astype(int)]
        return ring.astype(np.float32), (wide * share * self.per_mm).astype(np.float32)

    def at(self, far: np.ndarray, turn: np.ndarray) -> np.ndarray:
        """Points by how far out they are, in millimetres along the line, and which way."""
        reach = far * self.per_mm * self.share(turn, far / self.edges[-1])
        return np.stack([reach * np.cos(turn), reach * np.sin(turn)], -1)


def pores(tree: Trunk, seed: int) -> np.ndarray:
    """The open pores of the spring wood, just past the edge of each ring that is wide enough to show them."""
    rng = np.random.default_rng(seed)
    turn = rng.uniform(-np.pi, np.pi, 150_000)
    ring = np.sqrt(rng.uniform(0, 1, turn.size)) * len(tree.width_mm)
    ring = np.clip(ring.astype(int), 1, len(tree.width_mm) - 1)
    crowded = np.sin(ring * 2.3) * 0.25 + 0.75 > rng.uniform(size=turn.size)
    wide = tree.width_mm[ring] * tree.share(turn, tree.edges[ring] / tree.edges[-1])
    kept = crowded & (wide * tree.per_mm > _SHOWN)
    far = tree.edges[ring] + tree.width_mm[ring] * np.abs(rng.normal(0.18, 0.12, turn.size))
    return tree.at(far[kept], turn[kept])


def rays(tree: Trunk, seed: int) -> list[np.ndarray]:
    """The pale rays that run out across the rings, few from the pith and more farther out."""
    rng = np.random.default_rng(seed)
    out = []
    for turn in np.sort(rng.uniform(-np.pi, np.pi, 1500)):
        most = tree.edges[-1]
        start = most * math.sqrt(rng.uniform(0.0, 0.92))
        end = min(start + rng.lognormal(3.1, 0.75), most * 0.995)
        far = np.linspace(start, end, 14)
        bent = turn + np.cumsum(rng.normal(0, 0.0007, 14)) + 0.02 * np.sin(far / most * 3)
        out.append(tree.at(far, bent))
    return out


def checks(tree: Trunk, seed: int) -> list[np.ndarray]:
    """The cracks a slice opens in drying: one from the bark almost to the heart, and a few short ones."""
    rng = np.random.default_rng(seed)
    most = tree.edges[-1]
    out = []
    plan = ((2.28, 0.10, 1.02, 21.0), (-2.05, 0.0, 0.30, 5.0), (0.95, 0.0, 0.24, 4.5), (-0.95, 0.66, 1.02, 7.0),
            (3.02, 0.72, 1.02, 6.0), (1.45, 0.80, 1.02, 5.0))  # fmt: skip
    for turn, start, end, wide in plan:
        s = np.linspace(0, 1, 60)
        far = most * (start + (end - start) * s)
        path = tree.at(np.minimum(far, most * 1.02), turn + np.cumsum(rng.normal(0, 0.0035, 60)))
        opens = s if start > 0 else np.sin(np.pi * np.clip(s, 0, 1)) ** 0.8
        half = wide / 2 * opens**1.3 * (1 + rng.normal(0, 0.10, 60)) + 0.6
        across = np.array([-math.sin(turn), math.cos(turn)])
        out.append(
            np.concatenate([path + across * half[:, None], (path - across * half[:, None])[::-1]])
        )
    return out


def bark(away: np.ndarray, turn: np.ndarray, tree: Trunk) -> np.ndarray:
    """Where there is bark: a band round the wood, thick on the plates and thin in the furrows between them."""
    wood = tree.edges[-1] * tree.per_mm * tree.share(turn, np.ones_like(turn))
    rng = np.random.default_rng(len(tree.width_mm))
    at = np.sort(rng.uniform(-np.pi, np.pi, 170))
    plates = 14 + 52 * rng.beta(2.2, 1.4, len(at))
    plates *= np.where(rng.uniform(size=len(at)) < _FURROWS, 0.45, 1)
    thick = np.interp(turn + 0.006 * np.sin(away * 0.11), at, plates, period=2 * np.pi)
    thick = thick + 3 * np.sin(turn * 133 + 1) + 7 * np.sin(turn * 3 + 1)
    return (np.clip(away - wood + 0.5, 0, 1) * np.clip(wood + thick - away + 0.5, 0, 1)).astype(
        np.float32
    )
