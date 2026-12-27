"""A sea chart: its projection, its border of degrees, its compass, and what the sea does to it.

`Chart` is a Mercator chart in a frame, and puts longitude and latitude on the page. `degree_border` is the frame an
engraver gives it, cut into degrees that are black and white by turns, with their figures. `compass` is a
rose of thirty-two points with the lines that run out of it. `salted` is a sheet that has been wet with sea water and dried.

It is a helper, not a picture.
"""

import dataclasses
import functools

import numpy as np
from data_by_hand_kit import Plate, noise
from history_kit import graver, runs_outside

from pyntpot.ink import Pen, blurred, box_lines, ramp, ruled
from pyntpot.letters import ENGRAVED, Setting

#: What dried salt water leaves on paper, as a share of the light it gives back, and what it does inside.
TIDE = np.array([0.66, 0.50, 0.32], np.float32)
BLEACHED = np.array([0.95, 0.965, 0.975], np.float32)


@dataclasses.dataclass(frozen=True)
class Chart:
    """A Mercator chart between two meridians and two parallels, in a frame on the page."""

    west: float
    east: float
    south: float
    north: float
    left: float
    right: float
    top: float

    @functools.cached_property
    def frame(self) -> tuple[float, float, float, float]:
        """The frame's left, top, right and foot."""
        foot = self.top + (_north_of(self.north) - _north_of(self.south)) * self._degree
        return self.left, self.top, self.right, float(foot)

    @property
    def _degree(self) -> float:
        """A degree of longitude in pixels."""
        return (self.right - self.left) / (self.east - self.west)

    def at(self, where: np.ndarray | tuple[float, float]) -> np.ndarray:
        """Where longitudes and latitudes fall on the page: `(2,)` or `(n, 2)`."""
        place = np.asarray(where, float)
        x = self.left + (place[..., 0] - self.west) * self._degree
        y = self.top + (_north_of(self.north) - _north_of(place[..., 1])) * self._degree
        return np.stack([x, y], -1)

    def places(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The longitude of each x and the latitude of each y."""
        up = np.radians(_north_of(self.north) - (y - self.top) / self._degree)
        return self.west + (x - self.left) / self._degree, np.degrees(
            2 * np.arctan(np.exp(up)) - np.pi / 2
        )

    def holds(self, where: tuple[float, float], room: float = 0.0) -> bool:
        """Whether a place is inside the frame with some pixels to spare."""
        x, y = self.at(where)
        left, top, right, foot = self.frame
        return bool(left + room < x < right - room and top + room < y < foot - room)

    def cut(self, line: np.ndarray) -> list[np.ndarray]:
        """The parts of a line of longitudes and latitudes that lie inside the frame, on the page."""
        return self.trimmed(self.at(line), step=0)

    def trimmed(self, line: np.ndarray, step: float = 3.0) -> list[np.ndarray]:
        """The parts of a line on the page that lie inside the frame."""
        left, top, right, foot = self.frame

        def outside(x: np.ndarray, y: np.ndarray) -> np.ndarray:
            return (x < left) | (x > right) | (y < top) | (y > foot)

        if step:
            return runs_outside(line, outside, step=step)
        free = ~outside(line[:, 0], line[:, 1])
        edges = np.flatnonzero(np.diff(free.astype(int))) + 1
        pieces = np.split(np.arange(len(line)), edges)
        return [line[p] for p in pieces if free[p[0]] and len(p) > 1]

    def graticule(self) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """The meridians and the parallels, one every two degrees."""
        left, top, right, foot = self.frame
        across = [self.at((lon, self.north))[0] for lon in _evens(self.west, self.east)]
        down = [self.at((self.west, lat))[1] for lat in _evens(self.south, self.north)]
        return (
            [np.array([(x, top), (x, foot)]) for x in across],
            [np.array([(left, y), (right, y)]) for y in down],
        )


def _north_of(lat: float | np.ndarray) -> np.ndarray:
    """How far north Mercator puts a latitude, in degrees of longitude."""
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


def _evens(low: float, high: float) -> list[int]:
    """The even degrees between two."""
    return [d for d in range(int(np.ceil(low)), int(high) + 1) if d % 2 == 0]


def degree_border(plate: Plate, chart: Chart, ink: str, *, seed: int) -> Plate:
    """The plate with the chart's border: three lines, the strip between two of them filled at every other degree."""
    left, top, right, foot = chart.frame
    strip, outer = 15.0, 33.0
    lines = [*box_lines(chart.frame), *box_lines(chart.frame, -strip)]
    plate = plate.ink(
        ruled(lines, seed=seed), dataclasses.replace(graver(1.7), lift_px=5), ink, seed=seed
    )
    heavy = Pen(width_px=6.5, vary=0.12, ragged_px=0.4, skip=0.04, ink=0.95)
    plate = plate.ink(
        ruled(box_lines(chart.frame, -outer), seed=seed + 1), heavy, ink, seed=seed + 1
    )
    fills, words = [], []
    word = Setting("", 27, face="engraver-roman", align="middle", anchor=(0, 0))
    halves = np.arange(np.ceil(2 * chart.west), 2 * chart.east + 1) / 2
    for n, lon in enumerate(halves[:-1]):
        a, b = (float(np.clip(chart.at((v, 50))[0], left, right)) for v in (lon, lon + 0.5))
        for y0 in (top - strip, foot):
            if n % 2 == 0:
                fills += _filled((a, y0), (b, y0 + strip), upright=False)
        if lon == int(lon) and lon % 2 == 0:
            name = f"{abs(int(lon))}°" + ("" if lon == 0 else " W" if lon < 0 else " E")
            words += [
                dataclasses.replace(word, text=name, anchor=(a, y))
                for y in (top - outer - 14, foot + outer + 32)
            ]
    halves = np.arange(np.ceil(2 * chart.south), 2 * chart.north + 1) / 2
    for n, lat in enumerate(halves[:-1]):
        a, b = (float(np.clip(chart.at((0, v))[1], top, foot)) for v in (lat, lat + 0.5))
        for x0 in (left - strip, right):
            if n % 2 == 0:
                fills += _filled((x0, b), (x0 + strip, a), upright=True)
        if lat == int(lat) and lat % 2 == 0:
            text = f"{int(lat)}°"
            words.append(
                dataclasses.replace(word, text=text, anchor=(left - outer - 12, a + 9), align="end")
            )
            words.append(
                dataclasses.replace(
                    word, text=text, anchor=(right + outer + 12, a + 9), align="start"
                )
            )
    plate = plate.ink(
        ruled(fills, over_px=0.8, slack_px=0.3, seed=seed + 2),
        Pen(width_px=3.0, vary=0.2, ragged_px=0.3, skip=0.03),
        ink,
        seed=seed + 2,
    )
    return plate.letter(words, dataclasses.replace(ENGRAVED, ink=ink), seed=seed)


def _filled(
    low: tuple[float, float], high: tuple[float, float], *, upright: bool
) -> list[np.ndarray]:
    """The strokes that fill a cell of the border, the long way of it."""
    (x0, y0), (x1, y1) = low, high
    if upright:
        return [np.array([(x, y0 + 1), (x, y1 - 1)]) for x in np.arange(x0 + 2.4, x1 - 1, 2.6)]
    return [np.array([(x0 + 1, y), (x1 - 1, y)]) for y in np.arange(y0 + 2.4, y1 - 1, 2.6)]


def compass(middle: np.ndarray, reach: float) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """A rose of thirty-two points: its fine lines, the long ones among them, and the strokes that shade it."""
    fine, heavy = [], []
    ring = np.linspace(0, 2 * np.pi, 120)
    for r in (0.30, 0.33, 0.66):
        fine.append(middle + r * reach * np.stack([np.cos(ring), np.sin(ring)], 1))
    for n in range(32):
        way = np.pi * n / 16 - np.pi / 2
        out = np.array([np.cos(way), np.sin(way)])
        if n % 2 == 0:
            fine.append(
                np.stack(
                    [middle + out * reach * (1.02 if n % 4 else 1.12), middle + out * reach * 14]
                )
            )
        long = 1.0 if n % 8 == 0 else 0.78 if n % 4 == 0 else 0.0
        if not long:
            fine.append(
                np.stack(
                    [
                        middle + out * reach * 0.33,
                        middle + out * reach * (0.60 if n % 2 == 0 else 0.45),
                    ]
                )
            )
            continue
        side = np.array([-out[1], out[0]])
        tip, waist = middle + out * reach * long, 0.12 * reach * (1.0 if n % 8 == 0 else 0.72)
        root = middle + out * waist * 1.25
        fine += [np.stack([root + side * waist * s * 0.8, tip]) for s in (1, -1)]
        heavy += [
            np.stack(
                [middle + (root + side * waist * 0.8 - middle) * t, tip - (tip - middle) * 0.02]
            )
            for t in np.linspace(0.12, 1, 9)
        ]
    north = middle - (0, reach * 1.16)
    fine += [
        np.stack([north + a, north + b])
        for a, b in (((-11, 0), (-11, -30)), ((-11, -30), (11, 0)), ((11, 0), (11, -30)))
    ]
    return fine, heavy


def salted(plate: Plate, *, seed: int) -> Plate:
    """The plate after sea water has been spilt on it and dried: ink run soft, a brown line where each wetting stopped."""
    k, shape = plate.sheet.scale, plate.shape
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32)
    x, y = x / shape[1], y / shape[0]
    lie = 0.85 * noise(shape, (420 * k, 420 * k), seed) + 0.15 * noise(
        shape, (90 * k, 90 * k), seed + 1
    )
    lie += 0.05 * noise(shape, (18 * k, 18 * k), seed + 2)
    corner = 1.25 * np.hypot(1.06 - x, (1.04 - y) * 1.12)
    side = 1.5 * np.hypot((x + 0.08) * 1.7, y - 0.60)
    image = plate.image
    for n, (away, reach) in enumerate(((corner, 0.50), (corner, 0.41), (side, 0.40))):
        level = reach - away + 0.42 * (lie - 0.5)
        slope = np.hypot(*np.gradient(level)) + 1e-6
        image = _wetted(image, level / slope / k, k, seed + 10 * n)
    rng = np.random.default_rng(seed)
    for n in range(34):
        near = rng.random() < 0.6  # noqa: PLR2004 - most fell together
        cx, cy = rng.normal((0.70, 0.34), (0.13, 0.09)) if near else rng.random(2)
        radius = (3 + 40 * rng.random() ** 3.4) * k
        image = _drop(image, (cx * shape[1], cy * shape[0]), radius, seed + 100 + n)
    return dataclasses.replace(plate, image=np.clip(image, 0, 1).astype(np.float32))


def _wetted(image: np.ndarray, inside: np.ndarray, k: float, seed: int) -> np.ndarray:
    """A picture wetted where `inside` is over 0, in full-size pixels from the edge: soft ink, pale paper, a tide line."""
    wet = ramp(inside, -1, 3)
    soft = np.stack([blurred(image[..., c], 1.3 * k) for c in range(3)], -1)
    mixed = image + (soft - image) * (0.55 * wet)[..., None]
    mixed = mixed * (1 - wet[..., None] * (1 - BLEACHED))
    uneven = noise(wet.shape, (70 * k, 70 * k), seed) ** 1.3 * 1.6
    line = np.exp(-np.maximum(inside - 1, 0) / 2.6) * ramp(inside, -1.2, 0.6)
    line += 0.35 * np.exp(-np.maximum(inside, 0) / 22) * ramp(inside, -1, 1)
    return mixed * (1 - (0.42 * line * uneven)[..., None] * (1 - TIDE))


def _drop(image: np.ndarray, middle: tuple[float, float], radius: float, seed: int) -> np.ndarray:
    """A picture with one drop dried on it: what ink it met is run outward and stands at its edge."""
    h, w, _ = image.shape
    far = int(radius * 1.8) + 3
    x0, y0 = int(middle[0]), int(middle[1])
    rows, columns = (
        slice(max(y0 - far, 0), min(y0 + far, h)),
        slice(max(x0 - far, 0), min(x0 + far, w)),
    )
    part = image[rows, columns]
    if min(part.shape[:2]) < 3:  # noqa: PLR2004 - off the sheet
        return image
    y, x = np.mgrid[rows, columns].astype(np.float32)
    turn = np.arctan2(y - middle[1], x - middle[0])
    rng = np.random.default_rng(seed)
    out_of_round = sum(
        rng.normal(0, 0.05) * np.cos(n * turn + rng.uniform(0, 6)) for n in (2, 3, 5, 8)
    )
    r = np.hypot(x - middle[0], y - middle[1]) / radius / (1 + out_of_round)
    inside = 1 - ramp(r, 0.94, 1.03)
    soft = np.stack([blurred(part[..., c], max(radius * 0.16, 1.0)) for c in range(3)], -1)
    mixed = part + (soft - part) * (0.8 * inside)[..., None]
    rim = np.exp(-(((r - 0.97) * radius / 1.6) ** 2)) * rng.uniform(0.05, 0.34)
    mixed = mixed * (1 + 0.025 * inside * (r < 0.9))[..., None] * (1 - rim[..., None] * (1 - TIDE))  # noqa: PLR2004 - the middle
    out = image.copy()
    out[rows, columns] = mixed
    return out
