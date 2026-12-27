"""The waters that run to Windermere, and what a map of its sewage overflows needs beyond `pyntpot.charts`.

`Waters` reads the data file: becks, shores, islands, places, the six overflows and the days each ran; its `parted` finds
which becks an overflow's water goes down to the lake by. `map_panel` is a panel over kilometres. `chained` joins a beck's
reaches end to end. `water_lines` are an engraver's lines round the inside of a shore, wider apart as they go out.
`spaced_along` spreads a lake's name over its length. `ribbon` is a stripe of colour from a small brush, and `filled_in` a
bar blacked in with a pen.

It is a helper, not a picture.
"""

import collections
import dataclasses
from collections.abc import Sequence
from pathlib import Path
from typing import Self

import numpy as np
from contour_kit import level_lines
from history_kit import even, slow

from pyntpot.charts import Panel
from pyntpot.ink import Box, blurred, edge_distance, filled
from pyntpot.letters import Setting, measure_setting

DATA = Path(__file__).parent / "data" / "modern" / "windermere.npz"

#: How far from the shore each water line lies, in full-size pixels.
_LINED = (7, 15, 24.5, 35.5, 48, 62, 78, 96)
#: The shores are measured on a grid this many full-size pixels apart.
_GRID = 2


@dataclasses.dataclass(frozen=True)
class Waters:
    """What the data file holds of the lake and all that runs to it; places are kilometres east and north."""

    site: tuple[str, ...]
    site_at: np.ndarray
    site_water: tuple[str, ...]
    ran: np.ndarray
    river: tuple[np.ndarray, ...]
    river_name: tuple[str, ...]
    through: tuple[bool, ...]
    shore: tuple[np.ndarray, ...]
    shore_lake: tuple[str, ...]
    island: tuple[np.ndarray, ...]
    place: dict[str, tuple[str, np.ndarray]]

    @classmethod
    def read(cls) -> Self:
        """The file as it is."""
        held = np.load(DATA)
        reaches = np.split(held["river"].astype(float), held["river_start"][1:])
        rings = np.split(held["shore"].astype(float), held["shore_start"][1:])
        lakes = held["lake"][held["shore_lake"]].tolist()
        lands = held["shore_island"].tolist()
        shores = [
            (ring, lake) for ring, lake, land in zip(rings, lakes, lands, strict=True) if not land
        ]
        kinds = zip(held["place"].tolist(), held["place_kind"].tolist(), strict=True)
        return cls(
            site=tuple(held["site"].tolist()),
            site_at=held["site_at"].astype(float),
            site_water=tuple(held["site_water"].tolist()),
            ran=held["day_hours_2025"] > 0,
            river=tuple(reaches),
            river_name=tuple(held["river_name"].tolist()),
            through=tuple(held["river_lake"].tolist()),
            shore=tuple(ring for ring, _ in shores),
            shore_lake=tuple(lake for _, lake in shores),
            island=tuple(ring for ring, land in zip(rings, lands, strict=True) if land),
            place={
                name: (kind, at.astype(float))
                for (name, kind), at in zip(kinds, held["place_at"], strict=True)
            },
        )

    def named(self, name: str) -> list[np.ndarray]:
        """The reaches of a river or a beck, outside the lakes."""
        rows = zip(self.river, self.river_name, self.through, strict=True)
        return [reach for reach, its, through in rows if its == name and not through]

    def lake(self, name: str) -> np.ndarray:
        """The longest shore of a lake: one whose name in the data has this in it."""
        rows = zip(self.shore, self.shore_lake, strict=True)
        return max((ring for ring, its in rows if name in its), key=len)

    def parted(self) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """The becks an overflow's water goes down to the lake by, the way it goes, and all the rest of them."""
        foot = min(ring[:, 1].min() for ring in self.shore)
        begins = {_key(reach[0]): n for n, reach in enumerate(self.river)}
        first: dict[int, int] = {}
        for at, water in zip(self.site_at, self.site_water, strict=True):
            if water == "Lake Windermere":
                continue
            near = [np.hypot(*(even(reach, 0.02) - at).T).min() for reach in self.river]
            n: int | None = int(np.argmin(near))
            skip = int(np.argmin(np.hypot(*(self.river[n] - at).T)))
            while n is not None:
                first[n] = min(skip, first.get(n, skip))
                skip, n = 0, begins.get(_key(self.river[n][-1]))
        carried, rest = [], []
        for n, reach in enumerate(self.river):
            if self.through[n]:
                continue
            skip = first.get(n, len(reach)) if reach[-1, 1] > foot else len(reach)
            carried.append(reach[skip:])
            rest.append(reach[: skip + 1])
        return [r for r in carried if len(r) > 1], [r for r in rest if len(r) > 1]


def map_panel(waters: Waters, box: Box, *, wide_km: float) -> Panel:
    """A panel over the lake and its overflows, so many kilometres wide, as large as fits a box."""
    south = min(ring[:, 1].min() for ring in waters.shore) - 0.5
    north = max(at[1] for _, at in waters.place.values()) + 1.4
    west = waters.site_at[:, 0].min() - 2.5
    return Panel.to_scale(box, across=(west, west + wide_km), up=(south, north))


def chained(reaches: Sequence[np.ndarray]) -> list[np.ndarray]:
    """Reaches joined where one ends as another begins: at a meeting the first to come keeps the line."""
    begins: dict[tuple[float, float], list[int]] = collections.defaultdict(list)
    for n, reach in enumerate(reaches):
        begins[_key(reach[0])].append(n)
    ended = {_key(reach[-1]) for reach in reaches}
    heads = [n for n, reach in enumerate(reaches) if _key(reach[0]) not in ended]
    used: set[int] = set()
    out = []
    for head in [*heads, *range(len(reaches))]:
        line, at = [], head
        while at not in used:
            used.add(at)
            line.append(reaches[at])
            onward = [n for n in begins[_key(reaches[at][-1])] if n not in used]
            if not onward:
                break
            at = onward[0]
        if line:
            out.append(np.concatenate([line[0][:1], *(reach[1:] for reach in line)]))
    return out


def _key(point: np.ndarray) -> tuple[float, float]:
    """A place to the metre."""
    return round(float(point[0]), 3), round(float(point[1]), 3)


def water_lines(on: Panel, waters: Waters, size: tuple[int, int]) -> list[tuple[int, np.ndarray]]:
    """The lines that shade the lakes, each with which it is, counting out from the shore."""
    inside = _water(on, waters.shore, waters.island, size)
    away = blurred(np.asarray(edge_distance(inside), np.float32) * _GRID, 1.5)
    away = np.where(inside > 0, away, -1.0)
    out = []
    for n, level in enumerate(_LINED):
        for line in level_lines(away, float(level)):
            points = (line + 0.5) * _GRID
            if np.hypot(*np.diff(points, axis=0).T).sum() > 26 + 9 * n:
                out.append((n, points))
    return out


def _water(
    on: Panel, shores: Sequence[np.ndarray], islands: Sequence[np.ndarray], size: tuple[int, int]
) -> np.ndarray:
    """Where the water is, on the measuring grid."""
    w, h = size
    rings, holes = ([on.at(*ring.T) / _GRID for ring in some] for some in (shores, islands))
    return filled(rings, w=w // _GRID, h=h // _GRID, holes=holes)


def middle_of_lake(
    on: Panel, waters: Waters, size: tuple[int, int], shares: tuple[float, float]
) -> np.ndarray:
    """A line up the middle of Windermere, between two shares of its length from its foot, in full-size pixels."""
    lake = waters.lake("Windermere")
    ring = on.at(*lake.T)
    inside = _water(on, (lake,), (), size) > 0.5  # noqa: PLR2004 - half a pixel
    foot, head = ring[:, 1].max(), ring[:, 1].min()
    rows = np.arange(foot + shares[0] * (head - foot), foot + shares[1] * (head - foot), -8.0)
    middle = np.array([np.median(np.flatnonzero(inside[int(y) // _GRID])) * _GRID for y in rows])
    bend = np.polynomial.Polynomial.fit(rows, middle, 4)
    return np.stack([bend(rows), rows], axis=1)


def spaced_along(line: np.ndarray, word: Setting, *, off_px: float) -> list[Setting]:
    """A word in capitals spread evenly over the whole of a line, each letter by itself, so that lines run between them."""
    points = even(line, 4.0)
    wide = [measure_setting(dataclasses.replace(word, text=letter))[0] for letter in word.text]
    gap = (4.0 * (len(points) - 1) - sum(wide)) / (len(wide) - 1)
    out: list[Setting] = []
    run = 0.0
    for letter, broad in zip(word.text, wide, strict=True):
        middle = round((run + broad / 2) / 4.0)
        a, b = points[max(middle - 12, 0)], points[min(middle + 12, len(points) - 1)]
        way = (b - a) / np.hypot(*(b - a))
        foot = points[middle] + off_px * np.array([-way[1], way[0]])
        path = np.array([foot - way * broad, foot + way * broad])
        out.append(dataclasses.replace(word, text=letter, anchor=None, path=path, align="middle"))
        run += broad + gap
    return out


def filled_in(
    bar: np.ndarray, thick_px: float, pulls: int, rng: np.random.Generator
) -> list[np.ndarray]:
    """A bar as a draughtsman blacks it in: a few pulls of the pen side by side, no two of a length."""
    way = (bar[1] - bar[0]) / np.hypot(*(bar[1] - bar[0]))
    aside = np.array([-way[1], way[0]])
    out = []
    for across in np.linspace(-0.5, 0.5, pulls) * thick_px * (1 - 1 / pulls):
        ends = bar + aside * (across + rng.normal(0, 0.25, (2, 1)))
        pull = ends + way * rng.normal(0, 0.8, (2, 1))
        out.append(pull if rng.random() < 0.5 else pull[::-1])  # noqa: PLR2004 - up as often as down
    return out


def ribbon(line: np.ndarray, wide_px: float, *, seed: int) -> np.ndarray:
    """The outline of one pull of a small brush along a line: it fattens, starves, strays, and is never quite on it."""
    rng = np.random.default_rng(seed)
    path = even(line, 4.0)
    way = np.gradient(path, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-6)
    aside = np.stack([-way[:, 1], way[:, 0]], axis=1)
    half = wide_px * np.maximum(0.5 + 0.12 * slow(rng, len(path), 25), 0.25)
    off = wide_px * 0.18 * slow(rng, len(path), 40)
    near, far = (path + aside * (off + side * half)[:, None] for side in (1, -1))
    return np.concatenate([near, far[::-1]])
