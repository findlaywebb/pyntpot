"""What the storm of 1859 was doing, and where each thing stands on the chart of it.

`Weather` is one hour's pressure and wind, and the way the storm's middle went. `CHART` is the chart it is drawn on, and
`TITLE` the box its title fills. `names` and `hours` are what is written on the map; `kept_clear` is where
they stand, so that `winds` sets no arrow on them and `figure_places` no isobar's figure.

It is a helper, not a picture.
"""

import dataclasses
from pathlib import Path

import numpy as np
from sea_chart_kit import Chart

from pyntpot.ink import resized
from pyntpot.letters import Align, Setting, measure_setting

DATA = Path(__file__).parent / "data" / "history"
#: Which of the nine hours is drawn: six in the morning of the 26th.
HOUR = 5
#: The hour the storm's middle is first marked at, six in the evening of the 25th, and what is written at each ring.
FIRST_RING = 3
RINGS = ("6 p.m.", "midnight", "6 a.m.", "noon", "6 p.m.", "midnight")
CHART = Chart(west=-16.5, east=7.5, south=47.6, north=61.0, left=210, right=2590, top=190)
#: A box, in chart pixels, that no arrow or isobar crosses: the title's.
TITLE = (262.0, 240.0, 1010.0, 640.0)


type Box = tuple[float, float, float, float]

#: The towns that are marked: what each is called here, and where its name stands from its spot.
TOWNS: dict[str, tuple[str, int, int, Align]] = {
    "London": ("London", 14, 8, "start"),
    "Dublin": ("Dublin", -14, 8, "end"),
    "Belfast": ("Belfast", -14, 2, "end"),
    "Brest": ("Brest", 14, 8, "start"),
    "Edinburgh": ("Edinburgh", 10, -14, "start"),
    "Liverpool": ("Liverpool", 14, 6, "start"),
    "Aberdeen": ("Aberdeen", -14, 6, "end"),
    "Cork": ("Cork", -12, -10, "end"),
    "Plymouth": ("Plymouth", 6, -14, "start"),
    "Portsmouth": ("Portsmouth", 0, -15, "middle"),
    "Galway": ("Galway", 14, 8, "start"),
    "Stornoway": ("Stornoway", 14, 0, "start"),
    "Dover": ("Dover", -12, -8, "end"),
    "Penzance": ("Penzance", -8, 26, "end"),
    "Great Yarmouth": ("Yarmouth", -14, 6, "end"),
    "Holyhead": ("Caergybi", -14, 28, "end"),
    "Whitby": ("Whitby", -14, 8, "end"),
    "Wick": ("Wick", -14, 6, "end"),
    "Tynemouth": ("Tynemouth", -14, 8, "end"),
}


@dataclasses.dataclass(frozen=True)
class Weather:
    """The pressure and the wind of one hour, and the way the storm's middle went."""

    lon: np.ndarray
    lat: np.ndarray
    pressure: np.ndarray
    u: np.ndarray
    v: np.ndarray
    track: np.ndarray
    hours: list[str]

    @classmethod
    def read(cls) -> "Weather":
        """The storm from its data file."""
        held = np.load(DATA / "royal-charter.npz")
        lon, lat = held["lon"], held["lat"]
        middles = [_lowest(lon, lat, field) for field in held["pressure"]]
        fields = (held[name][HOUR] for name in ("pressure", "u", "v"))
        return cls(lon, lat, *fields, np.array(middles), [str(t) for t in held["time"]])

    def smooth(self) -> tuple[np.ndarray, float]:
        """The pressure on a grid a twelfth of a degree across, south first, and that share."""
        rows, columns = self.pressure.shape
        fine = 12
        padded = np.pad(self.pressure, 1, mode="reflect", reflect_type="odd")
        wide = resized(padded, w=(columns + 2) * fine, h=(rows + 2) * fine)
        return wide, 1 / fine

    def places(self, points: np.ndarray, step: float) -> np.ndarray:
        """Longitudes and latitudes of points on the smooth grid."""
        return (points + 0.5) * step - 1.5 + (self.lon[0], self.lat[0])


def _lowest(lon: np.ndarray, lat: np.ndarray, field: np.ndarray) -> tuple[float, float]:
    """Where a pressure field is lowest south of 57 north, between its own points."""
    kept = np.where((lat < 57)[:, None] & (np.abs(lon) < 9)[None], field, np.inf)  # noqa: PLR2004 - the storm's own waters
    r, c = np.unravel_index(kept.argmin(), field.shape)

    def between(low: float, middle: float, high: float) -> float:
        bend = low - 2 * middle + high
        return 0.0 if bend <= 0 else float(np.clip((low - high) / (2 * bend), -0.5, 0.5))

    across = between(field[r, c - 1], field[r, c], field[r, c + 1])
    up = between(field[r - 1, c], field[r, c], field[r + 1, c])
    return float(lon[c] + across), float(lat[r] + up)


def names(towns: dict[str, np.ndarray]) -> list[Setting]:
    """The towns' names, each beside its spot."""
    out: list[Setting] = []
    for key, (name, dx, dy, align) in TOWNS.items():
        x, y = CHART.at(towns[key])
        out.append(Setting(name, 25, anchor=(x + dx, y + dy), align=align, face="engraver-italic"))
    return out


def hours(way: np.ndarray) -> list[Setting]:
    """What is written at each ring on the way of the storm."""
    return [
        Setting(text, 27, anchor=(x + 20, y + 24), face="notebook-cursive")
        for text, (x, y) in zip(RINGS, way, strict=True)
    ]


def kept_clear(weather: Weather, towns: dict[str, np.ndarray]) -> list[Box]:
    """The boxes of what is written on the map, which an arrow or an isobar's figure is not set on."""
    out: list[Box] = [(TITLE[0], TITLE[1], TITLE[2] + 40, TITLE[3])]
    x, y = CHART.at(towns["Royal Charter"])
    out.append((x - 30, y - 30, x + 30, y + 30))
    for word in [*names(towns), *hours(CHART.at(weather.track[FIRST_RING:]))]:
        wide, _ = measure_setting(word)
        x, y = word.anchor or (0.0, 0.0)
        left = x - {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align] * wide
        out.append((left - 12, y - 26, left + wide + 12, y + 12))
    return out


def _meets(points: np.ndarray, boxes: list[Box]) -> bool:
    """Whether any of some points is in any of the boxes."""
    x, y = points[:, 0], points[:, 1]
    return any(bool(((x > a) & (y > b) & (x < c) & (y < d)).any()) for a, b, c, d in boxes)


def figure_places(line: np.ndarray, middle: np.ndarray, level: int, kept: list[Box]) -> list[int]:
    """Where along an isobar its pressure is written: near a ray from the storm's middle that turns from one to the next."""
    from_middle = line - middle
    turn = np.degrees(np.arctan2(from_middle[:, 1], from_middle[:, 0]))
    out: list[int] = []
    for ray in (-126 + 2.4 * (level - 988), 150 - 1.5 * (level - 988), -176 + 0.8 * (level - 1004)):
        off = np.abs((turn - ray + 180) % 360 - 180)
        for i in np.argsort(off)[:60]:
            free = 14 < i < len(line) - 14 and off[i] < 16  # noqa: PLR2004 - near the ray, clear of the ends
            if free and not _meets(line[i - 9 : i + 10 : 3], kept):
                if all(np.hypot(*(line[i] - line[j])) > 260 for j in out):  # noqa: PLR2004 - once a hand's breadth
                    out.append(int(i))
                break
    return out


def winds(weather: Weather, kept: list[Box]) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """The tail, the head and the speed in m/s of an arrow at every other degree."""
    rng = np.random.default_rng(26)
    out = []
    for r, lat in enumerate(weather.lat):
        for c, lon in enumerate(weather.lon):
            if (int(lat) + int(lon)) % 2 or not CHART.holds((lon, lat), 40):
                continue
            at = CHART.at((lon, lat)) + rng.normal(0, 2.5, 2)
            u, v = float(weather.u[r, c]), float(weather.v[r, c])
            speed = float(np.hypot(u, v))
            way = np.array([u, -v]) / max(speed, 0.1)
            half = (13 + 2.9 * speed) * way
            if _meets(at + np.linspace(-1.1, 1.1, 9)[:, None] * half, kept):
                continue
            out.append((at - half, at + half, speed))
    return out


def feathers(tail: np.ndarray, head: np.ndarray, speed: float) -> list[np.ndarray]:
    """The flights of an arrow, a pair for each 4 m/s."""
    way = (head - tail) / np.hypot(*(head - tail))
    side = np.array([-way[1], way[0]])
    out = []
    for n in range(int(speed / 4)):
        root = tail + way * (3 + 6.5 * n)
        out += [np.array([root, root - way * 9 + side * s * 8]) for s in (1, -1)]
    return out
