"""Mountains to stand in a row: each a solid with spurs and gullies, seen level from the front.

`Peak` says where one stands, how high and how broad it is and what kind of summit it has. `stand` builds them all, the
farthest first, and gives a `Range`: at each place on the page which mountain is seen, how far its face is turned
from the light and which way water would run down it. They are seen from the side with no perspective, so a place on
a mountain is drawn at its own height, and a summit stands where a ruler says it should. The height is the
data's; the shape under it is made up.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np

from pyntpot.ink import blurred, ramp

#: Where the light comes from: the left, above, and behind the painter.
_LIGHT = np.array([-0.66, 0.52, -0.54])
#: How far behind a summit its solid goes on, as a share of its depth in front.
_BEHIND = 0.35
#: The cells a lattice of noise has each way before it comes round again.
_CELLS = 64
#: No mountain.
NOWHERE = -1


@dataclasses.dataclass(frozen=True)
class Peak:
    """One mountain: its name, where its summit stands, and its shape.

    Attributes:
        name: What it is called on the page.
        x: Where the summit stands, across the page.
        high: Its height in pixels.
        broad: Half its width at the foot, as a share of its height.
        kind: `horn`, `ridge`, `twin` or `dome`, which are crests and faces, or `cone` or `table`, which are volcanoes.
        rank: How near it stands: 0 is the farthest row.
        snow: How high up it the snow begins, as a share of its height; over 1 is no snow.
        cut: How deep its gullies are, 0 to 1.
        turned: Whether it is the other way about, left for right.
        seed: Its own seed.
    """

    name: str
    x: float
    high: float
    broad: float = 0.75
    kind: str = "horn"
    rank: int = 0
    snow: float = 2.0
    cut: float = 0.45
    turned: bool = False
    seed: int = 0


@dataclasses.dataclass(frozen=True)
class Range:
    """What is seen at each place of a page, on a grid `step` pixels apart."""

    step: float
    owner: np.ndarray
    dark: np.ndarray
    falls: np.ndarray
    skylines: list[np.ndarray]


def _lattice(rng: np.random.Generator, across: np.ndarray, along: np.ndarray) -> np.ndarray:
    """Soft noise from 0 to 1 read anywhere; it comes round again after `_CELLS` cells each way."""
    table = rng.random((_CELLS, _CELLS)).astype(np.float32)
    u, v = np.floor(across).astype(int), np.floor(along).astype(int)
    fu, fv = across - u, along - v
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    u1, v1 = (u + 1) % _CELLS, (v + 1) % _CELLS
    u, v = u % _CELLS, v % _CELLS
    near = table[u, v] * (1 - fu) + table[u1, v] * fu
    return near * (1 - fv) + (table[u, v1] * (1 - fu) + table[u1, v1] * fu) * fv


def _crests(noise: np.ndarray) -> np.ndarray:
    """Noise folded so that its middle is a sharp crest."""
    return 1 - np.abs(2 * noise - 1)


def _cone(peak: Peak, x: np.ndarray, z: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A volcano: smooth, steeper towards the top, with shallow gullies that run straight down it, and its top cut off."""
    r = np.hypot(x, z) / (peak.broad * peak.high)
    out = np.clip(1 - r, 0, None)
    body = 0.55 * out**1.75 + 0.45 * out**1.05
    if peak.kind == "table":
        body = np.minimum(body * 1.24, 1 - 0.16 * r)
    turn = np.arctan2(z, x) / (2 * np.pi) * _CELLS
    worn = 0.6 * _crests(_lattice(rng, turn * 0.33, r * 1.3))
    worn += 0.4 * _crests(_lattice(rng, turn * 0.80, r * 2.6))
    return peak.high * body * (1 - peak.cut * ramp(r, 0.02, 0.35) * (1 - worn))


type _Ridge = tuple[np.ndarray, np.ndarray]


def _ridge(
    start: np.ndarray, way: float, reach: float, rng: np.random.Generator, rough: float
) -> _Ridge:
    """A crest that runs down from a place, `(x, z, height)`, to nothing: its corners in plan and their heights."""
    count = max(int(rng.integers(5, 8)), 3)
    t = np.linspace(0, 1, count + 1)
    turns = way + np.cumsum(np.concatenate([[0], rng.normal(0, 0.20, count - 1)]))
    steps = np.stack([np.cos(turns), np.sin(turns)], 1) * reach / count
    plan = start[:2] + np.concatenate([[(0, 0)], np.cumsum(steps, axis=0)])
    fall = 0.62 * (1 - t) + 0.38 * (1 - t) ** 2.4
    knees = rough * rng.uniform(-1, 1, count + 1) * np.sin(np.pi * np.clip(t * 1.1, 0, 1))
    return plan, start[2] * np.clip(fall + knees, 0, 1)


def _skeleton(peak: Peak, rng: np.random.Generator) -> list[_Ridge]:
    """The crests of a mountain: a few from the summit, more off those, and small ones off them."""
    reach = peak.broad * peak.high
    rough = 0.03 if peak.kind == "dome" else 0.075
    top = np.array([0.0, 0.0, peak.high * (1.12 if peak.kind == "dome" else 1.0)])
    ways = [rng.normal(0.0, 0.14), np.pi + rng.normal(0.0, 0.14)]
    ways += [-np.pi / 2 + rng.uniform(-0.55, 0.30), np.pi / 2 + rng.normal(0, 0.4)]
    ways += [w + rng.normal(0, 0.12) for w in (-0.80, -2.30)]
    first = [_ridge(top, way, reach * rng.uniform(0.9, 1.05), rng, rough) for way in ways]
    if peak.kind == "twin":
        first.append(
            _ridge(
                np.array([0.21 * reach, 0.03 * reach, 0.93 * peak.high]),
                0.2,
                0.62 * reach,
                rng,
                rough,
            )
        )
        first.append(
            _ridge(
                np.array([0.21 * reach, 0.03 * reach, 0.93 * peak.high]),
                -1.7,
                0.62 * reach,
                rng,
                rough,
            )
        )
    if peak.kind == "ridge":
        plan, tall = first[0]
        first[0] = (
            plan,
            np.maximum(
                tall,
                peak.high * np.array([1, *(rng.uniform(0.70, 0.90, 3)), *np.zeros(len(tall) - 4)]),
            ),
        )
    out = list(first)
    for depth, (gap, share) in enumerate(((1, 0.62), (2, 0.5))):
        parents, grown = (first if depth == 0 else out[len(first) :]), []
        for plan, tall in parents:
            side = rng.choice([-1, 1])
            for i in range(1, len(plan) - 1, gap):
                way = np.arctan2(*(plan[i + 1] - plan[i])[::-1])
                side = -side
                turned = way + side * rng.uniform(0.65, 1.15)
                start = np.array([*plan[i], tall[i]])
                grown.append(
                    _ridge(
                        start,
                        turned,
                        reach * share * tall[i] / peak.high * rng.uniform(0.7, 1.2),
                        rng,
                        rough,
                    )
                )
        out += grown
    return out


def _faces(peak: Peak, x: np.ndarray, z: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A mountain of crests with flat faces falling away on either side of each."""
    fall = (1.35 if peak.kind == "dome" else 1.75) / peak.broad
    out = np.zeros((len(z), len(x)), np.float32)
    for plan, tall in _skeleton(peak, rng):
        for a, b, high, low in zip(plan[:-1], plan[1:], tall[:-1], tall[1:], strict=True):
            room = max(high, low) / fall
            c0, c1 = np.searchsorted(x, (min(a[0], b[0]) - room, max(a[0], b[0]) + room))
            r0, r1 = np.searchsorted(z, (min(a[1], b[1]) - room, max(a[1], b[1]) + room))
            if c1 <= c0 or r1 <= r0:
                continue
            gx, gz = x[None, c0:c1] - a[0], z[r0:r1, None] - a[1]
            way = b - a
            t = np.clip((gx * way[0] + gz * way[1]) / max(way @ way, 1e-6), 0, 1)
            off = np.hypot(gx - t * way[0], gz - t * way[1])
            part = out[r0:r1, c0:c1]
            np.maximum(part, high + (low - high) * t - fall * off, out=part, casting="unsafe")
    return out


def _solid(peak: Peak, step: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A mountain as heights over a floor whose rows run away from the painter, and its x and its z."""
    rng = np.random.default_rng(peak.seed)
    half = peak.broad * peak.high
    x, z = np.arange(-1.05 * half, 1.05 * half, step), np.arange(-half, _BEHIND * half, step)
    x, z = x - x[np.abs(x).argmin()], z - z[np.abs(z).argmin()]
    gx, gz = np.meshgrid(x, z)
    if peak.kind in {"cone", "table"}:
        return _cone(peak, gx, gz, rng).astype(np.float32), x, z
    cell = 0.13 * peak.high
    bends = [0.42 * cell * (_lattice(rng, gx / cell + 9, gz / cell + 9) - 0.5) for _ in range(2)]
    near = ramp(np.hypot(gx, gz) / peak.high, 0.0, 0.10)
    heights = _faces(peak, x, z, rng)
    heights = _moved(
        heights, (gz + bends[1] * near - z[0]) / step, (gx + bends[0] * near - x[0]) / step
    )
    chips = _crests(_lattice(rng, gx / cell * 1.9, gz / cell * 1.9))
    chips += 0.5 * _crests(_lattice(rng, gx / cell * 4.3, gz / cell * 4.3))
    heights -= peak.cut * 0.055 * peak.high * (1.5 - chips) * near
    if peak.kind == "dome":
        r = np.hypot(gx, gz) / half
        heights = np.minimum(heights, peak.high * np.clip(1 - 0.92 * r**1.45, 0, None))
        heights += (blurred(heights, 0.02 * peak.high / step) - heights) * near
    return np.maximum(heights, 0).astype(np.float32), x, z


def _moved(field: np.ndarray, rows: np.ndarray, columns: np.ndarray) -> np.ndarray:
    """A field read between its points."""
    r, c = np.clip(rows, 0, field.shape[0] - 1.001), np.clip(columns, 0, field.shape[1] - 1.001)
    r0, c0 = r.astype(int), c.astype(int)
    fr, fc = r - r0, c - c0
    top = field[r0, c0] * (1 - fc) + field[r0, c0 + 1] * fc
    return top * (1 - fr) + (field[r0 + 1, c0] * (1 - fc) + field[r0 + 1, c0 + 1] * fc) * fr


def _seen(peak: Peak, step: float) -> tuple[np.ndarray, ...]:
    """One mountain from the front, a row for each `step` up it: seen or not, how dark, its fall; its skyline and its x."""
    heights, x, z = _solid(peak, step)
    if peak.turned:
        heights, x = heights[:, ::-1], -x[::-1]
    dz, dx = np.gradient(heights, z[1] - z[0], x[1] - x[0])
    long = np.sqrt(dx**2 + dz**2 + 1) * np.sqrt((_LIGHT**2).sum())
    light = (-dx * _LIGHT[0] + _LIGHT[1] - dz * _LIGHT[2]) / long
    falls = np.arctan2(dx**2 + dz**2, -dx)
    rows = np.arange(0, peak.high, step) + 0.5 * step
    met = np.maximum.accumulate(heights, axis=0)
    first = np.stack([np.searchsorted(met[:, i], rows) for i in range(len(x))], 1)
    at = np.minimum(first, len(z) - 1), np.arange(len(x))[None]
    return first < len(z), 0.5 - 0.5 * light[at], falls[at], met[-1], x


def stand(peaks: Sequence[Peak], page: tuple[float, float, float, float], step: float) -> Range:
    """Every mountain in its place, the nearer in front of the farther.

    Args:
        peaks: The mountains, in any order.
        page: The left, the top, the right and the foot of what is looked at; mountains stand on the foot.
        step: How far apart the places are, in pixels.

    Returns:
        What is seen, the first row at the top of the page.
    """
    left, top, right, foot = page
    h, w = round((foot - top) / step), round((right - left) / step)
    owner = np.full((h, w), NOWHERE, np.int16)
    dark, falls = (np.zeros((h, w), np.float32) for _ in range(2))
    skylines = [np.zeros((0, 2))] * len(peaks)
    for n in sorted(range(len(peaks)), key=lambda i: peaks[i].rank):
        seen, darkness, fall, crest, x = _seen(peaks[n], step)
        middle = round((peaks[n].x - left) / step)
        columns = middle + np.round(x / step).astype(int)
        inside = (columns >= 0) & (columns < w)
        rows = h - 1 - np.arange(len(seen))
        place = np.ix_(rows, columns[inside])
        shown = seen[:, inside]
        dark[place] = np.where(shown, darkness[:, inside], dark[place])
        falls[place] = np.where(shown, fall[:, inside], falls[place])
        owner[place] = np.where(shown, n, owner[place])
        skylines[n] = np.stack([peaks[n].x + x[inside], foot - crest[inside]], 1)
    return Range(step, owner, dark, falls, skylines)


def smoothed(field: np.ndarray, by: float, owner: np.ndarray) -> np.ndarray:
    """A field softened without one mountain running into the next: the edges between them are kept."""
    edge = np.zeros(owner.shape, np.float32)
    edge[:, 1:] += owner[:, 1:] != owner[:, :-1]
    edge[1:] += owner[1:] != owner[:-1]
    near = ramp(blurred(np.minimum(edge, 1), by), 0.02, 0.12)
    return blurred(field, by) * (1 - near) + field * near
