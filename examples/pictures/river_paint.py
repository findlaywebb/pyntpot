"""How the rivers of the comparative plate hang from their sea, and the sea the mountains stand by.

A `River` is a name, a place across the page and a length. `paint_rivers` lays both seas and pulls one stroke of a
brush down each river, in the tint of its continent. `draw_rivers` is the graver's part: the two banks that close to one line towards
the source, the streams that come in, the coast and the lines of the water. A river's bends are made up; how far down it
reaches is its length.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence

import numpy as np
from data_by_hand_kit import Plate, noise
from history_kit import TINTED, brush_line, even, graver, inked, slow

from pyntpot.ink import filled, wash

BLACK, SEA = "#2a231d", "#6f9aa6"
#: The tint of each continent, and the rivers of all but Europe.
TINTS = {
    "Europe": "#8d86ad",
    "Asia": "#c9a03c",
    "Africa": "#bd6f5c",
    "America": "#7f9a58",
    "Australia": "#cf8a4a",
}
_ELSEWHERE = {
    "Asia": ("Ganges", "Amur", "Indus", "Yenisei", "Ob", "Lena", "Mekong", "Yellow", "Yangtze"),
    "Africa": ("Congo", "Nile"),
    "America": ("Mackenzie", "Orinoco", "Mississippi", "Amazon"),
    "Australia": ("Murray",),
}
#: How narrow a river is when its banks are drawn as one line, in pixels.
ONE_LINE = 2.6
#: How far from the frame's edge the seas begin, and how long a river is before its name goes beside it.
_INSET, LONG_KM = 21.0, 1000.0

#: Where a ship lies on either sea, and how long she is: no part of the scale.
SHIPS = ((708.0, 216.0, 46.0), (1741.0, 2508.0, 60.0), (2954.0, 2502.0, 46.0))

type Box = tuple[float, float, float, float]


@dataclasses.dataclass(frozen=True)
class River:
    """A river: its name, where it hangs, its length in kilometres and in pixels, and its own seed."""

    name: str
    x: float
    km: float
    long: float
    seed: int

    @property
    def great(self) -> bool:
        """Whether it is one of the world's and not of Britain's."""
        return self.km > LONG_KM

    @property
    def continent(self) -> str:
        """Which continent it runs in."""
        short = self.name.removesuffix(" River")
        return next((land for land, names in _ELSEWHERE.items() if short in names), "Europe")

    def course(self, shore: float) -> np.ndarray:
        """Its line from the mouth to the source, which is straight below by its length."""
        rng = np.random.default_rng(900 + self.seed)
        n = max(round(self.long / 3), 12)
        down = np.linspace(0, self.long, n)
        reach = 11.0 if self.great else 4.5
        bends = (
            reach * slow(rng, n, 30)
            + 0.55 * reach * slow(rng, n, 9)
            + 0.16 * reach * slow(rng, n, 3)
        )
        return np.stack([self.x + bends * np.minimum(1, down / 26), shore + down], 1)

    def banks(self, shore: float) -> tuple[np.ndarray, np.ndarray, int]:
        """Its two banks, and how many points down they are before they are one line."""
        line = self.course(shore)
        t = np.linspace(0, 1, len(line))
        wide = (3.2 + 6.5 * np.sqrt(self.km / 6650)) * (1 - t) ** 0.8
        wide += (0.9 * wide[0] * np.exp(-(line[:, 1] - shore) / 9)) * (1 - t)
        rng = np.random.default_rng(950 + self.seed)
        wide *= 1 + 0.3 * slow(rng, len(line), 6)
        way = np.gradient(line, axis=0)
        way /= np.hypot(*way.T)[:, None]
        across = np.stack([way[:, 1], -way[:, 0]], 1) * wide[:, None] / 2
        apart = int(np.argmax(np.concatenate([wide < ONE_LINE, [True]])))
        return line - across, line + across, apart


def paint_rivers(
    plate: Plate, rivers: Sequence[River], frame: Box, seas: tuple[float, float]
) -> Plate:
    """The plate with both seas and a ribbon of tint down each river."""
    k, (h, w) = plate.sheet.scale, plate.shape
    left, top, right, foot = (
        frame[0] + _INSET,
        frame[1] + _INSET,
        frame[2] - _INSET,
        frame[3] - _INSET,
    )
    upper, lower = _coast(frame, seas[0], 3), _coast(frame, seas[1] + 3, 4)
    rings = [
        np.concatenate([[(left, top)], upper, [(right, top)]]),
        np.concatenate([[(left, foot)], lower, [(right, foot)]]),
    ]
    water = filled([ring * k for ring in rings], w=w, h=h)
    y = (np.arange(h, dtype=np.float32) / k)[:, None]
    body = (
        0.15 + 0.17 * np.exp(-np.abs(y - seas[0]) / 24) + 0.12 * np.exp(-np.abs(y - seas[1]) / 30)
    )
    body = body * (0.6 + 0.8 * noise((h, w), (60 * k, 260 * k), 31))
    sea = wash(water, plate.sheet, body=body.astype(np.float32), pool=0.16, options=TINTED)
    layers = [(sea, SEA, 0.12)]
    for land, tint in TINTS.items():
        laid = np.zeros((h, w), np.float32)
        for river in (r for r in rivers if r.continent == land):
            line = river.course(seas[0])
            soft = even(line[:: 9 if river.great else 5], 6.0)
            width = 30.0 if river.great else 15.0
            stroke = brush_line(plate, soft, width, body=0.27, seed=700 + river.seed)
            laid = np.maximum(laid, stroke)
        layers.append((laid, tint, 0.12))
    return plate.paint(layers)


def _coast(frame: Box, level: float, seed: int) -> np.ndarray:
    """A shore along a level, seldom more than a pen's width off it."""
    rng = np.random.default_rng(seed)
    x = np.arange(frame[0] + _INSET, frame[2] - _INSET, 4.0)
    return np.stack([x, level + 2.4 * slow(rng, len(x), 14) + 1.3 * slow(rng, len(x), 4)], 1)


def draw_rivers(
    plate: Plate, rivers: Sequence[River], frame: Box, seas: tuple[float, float], room: np.ndarray
) -> Plate:
    """The plate with the rivers, their streams, the coast and the lines of the water engraved, but not where `room` says that a name stands."""
    banks, single, streams = [], [], []
    for river in rivers:
        one, other, apart = river.banks(seas[0])
        line = river.course(seas[0])
        if apart > 3:  # noqa: PLR2004 - enough for a bank
            banks += [one[: apart + 1], other[: apart + 1]]
        single.append(line[max(apart - 1, 0) :])
        streams += _streams(river, line)
    single = [line for line in single if len(line) > 2]  # noqa: PLR2004 - a line
    pen = dataclasses.replace(graver(1.5), lift_px=60, vary=0.36, ink=0.9)
    laid = inked(plate, [(banks, 1.0), (single, 1.6), (streams, 0.86)], pen, seed=61)
    plate = plate.cover(laid, BLACK)
    mouths = [(r.x, 7.0 if r.great else 4.5) for r in rivers]
    shore = _coast(frame, seas[0], 3)
    closed = np.zeros(len(shore), bool)
    for x, wide in mouths:
        closed |= np.abs(shore[:, 0] - x) < wide
    return _water(plate, frame, seas, room, _pieces(shore, ~closed))


def _streams(river: River, line: np.ndarray) -> list[np.ndarray]:
    """What runs into a river: short lines that leave it at a slant, up towards their own sources."""
    rng = np.random.default_rng(800 + river.seed)
    out, y, side = [], rng.uniform(14, 40), rng.choice([-1, 1])
    longest = 36.0 if river.great else 13.0
    while y < 0.93 * river.long:
        at = line[int(y / river.long * (len(line) - 1))]
        lettered = river.great and side < 0 and river.long - y < NAMED
        if not lettered:
            long = longest * (0.28 + 1.1 * rng.beta(1.3, 2.6))
            n = max(int(long / 3), 5)
            lean = side * (
                rng.uniform(0.25, 1.15) + 0.6 * slow(rng, n, 4) - 0.25 * np.linspace(0, 1, n)
            )
            steps = 3 * np.stack([np.sin(lean), np.cos(lean)], 1)
            out.append(at + np.concatenate([[(0, 0)], np.cumsum(steps, axis=0)]))
        y += rng.gamma(1.7, 22.0 if river.great else 7.0) + 4
        side = -side if rng.random() < 0.7 else side  # noqa: PLR2004 - mostly by turns
    return out


#: How much of a great river, up from its source, has its name beside it.
NAMED = 300.0


def _pieces(line: np.ndarray, kept: np.ndarray) -> list[np.ndarray]:
    """The stretches of a line whose points are kept."""
    runs = np.split(np.arange(len(line)), np.flatnonzero(np.diff(kept.astype(int))) + 1)
    return [line[r] for r in runs if kept[r[0]] and len(r) > 1]


def _water(
    plate: Plate, frame: Box, seas: tuple[float, float], room: np.ndarray, coast: list[np.ndarray]
) -> Plate:
    """Both shores, and the engraver's water: close under the shore and broken, wider apart and paler as it leaves it."""
    rng = np.random.default_rng(66)
    lower = _coast(frame, seas[1] + 3, 4)
    for level, way, seed, count, edge in (
        (seas[0], -1, 3, 9, (coast, 2.1)),
        (seas[1] + 3, 1, 4, 5, ([lower], 1.2)),
    ):
        shore = _coast(frame, level, seed)
        lines: list[np.ndarray] = []
        off = 0.0
        for n in range(count):
            off += 4.2 + 1.15 * n
            line = shore.copy()
            line[:, 1] = level + (line[:, 1] - level) * max(1 - 0.16 * n, 0.2) + way * off
            line[:, 1] += 0.5 * slow(rng, len(line), 12)
            broken = slow(rng, len(line), 16) + 0.6 * slow(rng, len(line), 5)
            rows, columns = (line[:, ::-1].T * plate.sheet.scale).astype(int)
            named = room[
                np.minimum(rows, room.shape[0] - 1), np.minimum(columns, room.shape[1] - 1)
            ]
            for x, y, large in SHIPS:
                broken[(np.abs(line[:, 0] - x) < large) & (abs(level + way * off - y) < large)] = 9
            lines += _pieces(line, (broken < 0.75 - 0.08 * n) & (named < 0.2))  # noqa: PLR2004 - the edge of its room
        pen = dataclasses.replace(graver(1.25), lift_px=40, ink=0.72)
        plate = plate.cover(inked(plate, [(lines, 0.9), edge], pen, seed=67 + seed), BLACK)
    for n, (x, y, large) in enumerate(SHIPS):
        plate = _ship(plate, np.array([x, y]), large, seed=90 + n)
    return plate


def _ship(plate: Plate, at: np.ndarray, large: float, *, seed: int) -> Plate:
    """A brig under sail, `large` pixels from stem to stern: white canvas, a dark hull, and her wake."""
    k, (h, w) = plate.sheet.scale, plate.shape
    rng = np.random.default_rng(seed)
    hull = np.array(
        [(-0.50, -0.10), (-0.44, 0.04), (0.36, 0.05), (0.52, -0.13), (0.30, -0.08), (-0.3, -0.07)]
    )
    sails, lines = [], []
    for mast, tall in ((-0.20, 0.74), (0.14, 0.82)):
        lines.append(np.array([(mast, -0.08), (mast + 0.02, -tall - 0.06)]))
        foot = -0.16
        for share in (0.40, 0.33, 0.20):
            top, wide = foot - share * (tall - 0.12), 0.17 * (0.55 + share)
            curve = np.linspace(0, np.pi, 7)
            belly = np.stack([mast + wide + 0.05 * np.sin(curve), np.linspace(top, foot, 7)], 1)
            back = np.stack([mast - wide + 0.05 * np.sin(curve), np.linspace(foot, top, 7)], 1)
            sails.append(np.concatenate([belly, back, belly[:1]]))
            foot = top - 0.02
    sails.append(np.array([(0.18, -0.70), (0.62, -0.20), (0.24, -0.20), (0.18, -0.70)]))
    lines += [np.array([(0.44, -0.12), (0.66, -0.22)]), np.array([(-0.9, 0.07), (-0.55, 0.05)])]
    lines.append(np.array([(0.55, 0.06), (0.8, 0.075)]))
    sails, lines = (
        [at + large * s * (1 + rng.normal(0, 0.03, 2)) for s in some] for some in (sails, lines)
    )
    canvas = filled([s * k for s in sails], w=w, h=h)
    plate = plate.cover(canvas * 0.8, "#f3ecdc")
    plate = plate.cover(filled([(at + large * hull) * k], w=w, h=h) * 0.9, BLACK)
    pen = dataclasses.replace(graver(1.2), lift_px=20)
    return plate.cover(inked(plate, [(sails, 0.8), (lines, 1.0)], pen, seed=seed), BLACK)
