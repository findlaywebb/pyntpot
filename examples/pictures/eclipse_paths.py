"""What `moon_shadow.py` draws from: the paths of totality over Britain and Ireland, 1700 to 2100, and the coast.

Key type: `Track`, one eclipse's path as two edges and a middle. Key functions: `tracks`; `shadow_at`, the outline of
the Moon's shadow on the ground at one moment; `coast`; `towns_at`; and `land_share`, which the shares of the land that
the plate gives were counted with.

It is a helper, not a picture, and it draws nothing. Places are longitude and latitude in degrees. Invariants: an
edge is where totality lasts no time at all, found from how the seconds fall away toward it and not from the steps of
the file's grid; the shares of the land are counted on that grid.
"""

import dataclasses
import functools
from pathlib import Path

import numpy as np

from pyntpot.ink import filled

DATA = Path(__file__).parent / "data"
#: The box the paths are known in: west, east, south and north.
WEST, EAST, SOUTH, NORTH = -11.0, 2.5, 49.0, 61.0
#: How long totality lasts where a cell counts as inside, in seconds.
INSIDE_S = 0.5
#: The fewest cells of a column an edge is worked out from, and how bent an edge may be, as a polynomial.
COLUMN, BENT = 4, 3
#: How many degrees of longitude an edge has to be seen over for each bend it is given.
BEND_DEG = 2.0
#: How far past its last column a path that leaves by the north or the south is followed, in degrees of longitude.
PAST_DEG = 0.8
#: How many times finer than the paths' grid the land is filled, to count its shares.
FINER = 8
#: The Channel Islands' corner: south of it and east of it is not Britain or Ireland.
CHANNEL = (-3.5, 49.8)


@dataclasses.dataclass(frozen=True, eq=False)
class Track:
    """A path of totality.

    Attributes:
        date: Its day by the Gregorian calendar, as `1715-05-03`.
        lon: Longitudes from the west to the east, no farther than the path is in the box.
        low: The latitude of its southern edge at each.
        high: The latitude of its northern edge at each.
        seconds: The longest totality in the box.
        land: What share of the land of Britain and Ireland it crosses.
    """

    date: str
    lon: np.ndarray
    low: np.ndarray
    high: np.ndarray
    seconds: float
    land: float

    @property
    def year(self) -> int:
        """Its year."""
        return int(self.date[:4])

    @property
    def outline(self) -> np.ndarray:
        """Round the path, there by the south and back by the north."""
        there, back = np.stack([self.lon, self.low], 1), np.stack([self.lon, self.high], 1)
        return np.concatenate([there, back[::-1]])


@functools.cache
def _held() -> dict[str, np.ndarray]:
    """The file of eclipses."""
    with np.load(DATA / "astronomy" / "eclipses.npz") as held:
        return {name: held[name] for name in held.files}


def coast() -> list[np.ndarray]:
    """The coast in the box and a little outside it, a line for each shore: a closed one is an island."""
    with np.load(DATA / "history" / "coast.npz") as held:
        lines = np.split(held["coast"].astype(np.float64), held["coast_start"][1:])
    near = np.array([WEST - 1, SOUTH - 1]), np.array([EAST + 1, NORTH + 1])
    return [ln for ln in lines if ((ln > near[0]) & (ln < near[1])).all(1).any()]


def towns_at() -> dict[str, tuple[float, float]]:
    """Where each town in the file of the coast is, by its English name: its longitude and latitude."""
    with np.load(DATA / "history" / "coast.npz") as held:
        found = zip(held["place"].tolist(), held["place_at"].tolist(), strict=True)
        return {name: (lon, lat) for name, (lon, lat) in found}


def islands() -> list[np.ndarray]:
    """The shores that close on themselves."""
    return [line for line in coast() if np.hypot(*(line[0] - line[-1])) < 0.02]  # noqa: PLR2004 - in degrees


@functools.cache
def _land() -> np.ndarray:
    """How much of each cell of the grid is Britain or Ireland, by area, so that the whole is 1."""
    lat = _held()["latitude"]
    h, w = len(lat) * FINER, len(_held()["longitude"]) * FINER
    ours = [
        line
        for line in islands()
        if not (line[:, 0].mean() > CHANNEL[0] and line[:, 1].mean() < CHANNEL[1])
    ]
    size = np.array([w / (EAST - WEST), -h / (NORTH - SOUTH)])
    mask = filled([(line - (WEST, NORTH)) * size for line in ours], w=w, h=h)
    cells = mask.reshape(len(lat), FINER, -1, FINER).mean((1, 3)) * np.cos(np.radians(lat))[:, None]
    return cells / cells.sum()


def land_share(years: tuple[int, ...] | None = None, *, times: int | None = None) -> float:
    """What share of the land every eclipse of some years crossed; or with `times`, what share so many of all crossed."""
    held = _held()
    inside = held["totality_s"] > INSIDE_S
    if times is not None:
        return float((_land() * (inside.sum(0) == times)).sum())
    chosen = [n for n, date in enumerate(held["date"]) if int(date[:4]) in (years or ())]
    return float((_land() * inside[chosen].all(0)).sum())


def _edges(seconds: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The longitudes a path has in the box, and its southern and its northern edge at each, as smooth curves.

    The square of the seconds falls to nothing at an edge as a parabola does, so its roots are the edges.
    """
    lat, lon = _held()["latitude"].astype(float), _held()["longitude"].astype(float)
    found = []
    for n, x in enumerate(lon):
        on = seconds[:, n] > INSIDE_S
        if on.sum() < COLUMN:
            continue
        bend = np.polyfit(lat[on] - lat[on].mean(), seconds[on, n].astype(float) ** 2, 2)
        roots = np.roots(bend)
        if bend[0] < 0 and not np.iscomplex(roots).any():
            found.append((x, *np.sort(roots.real + lat[on].mean())))
    x, *sides = np.array(found).T
    ways, curves = _to_edges(x, *sides), []
    for side in sides:
        inside = (side > SOUTH) & (side < NORTH)
        known = inside if inside.mean() > 0.5 else np.ones(len(x), bool)  # noqa: PLR2004 - seen for half its way
        bent = np.clip(np.ptp(x[known]) / BEND_DEG, 1, BENT)
        curves.append(np.polynomial.Polynomial.fit(x[known], side[known], int(bent))(ways))
    return ways, curves[0], curves[1]


def _to_edges(x: np.ndarray, low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """The longitudes of a path's columns, and past them to where it leaves the box, where that is how it ends."""
    out = (low < SOUTH) | (high > NORTH)
    step = x[1] - x[0]
    before = np.arange(x[0] - PAST_DEG, x[0], step) if out[0] else x[:0]
    after = np.arange(x[-1] + step, x[-1] + PAST_DEG, step) if out[-1] else x[:0]
    ways = np.unique(np.clip(np.concatenate([before, x, after]), WEST, EAST))
    ends = np.where(ways < WEST + step, WEST, np.where(ways > EAST - step, EAST, ways))
    return np.unique(ends)


@functools.cache
def tracks() -> tuple[Track, ...]:
    """Every path of totality that enters the box, in order of date."""
    held = _held()
    found: list[Track] = []
    for date, seconds in zip(held["date"], held["totality_s"], strict=True):
        lon, low, high = _edges(seconds)
        share = float((_land() * (seconds > INSIDE_S)).sum())
        found.append(Track(str(date), lon, low, high, float(seconds.max()), share))
    return tuple(found)


def _terms(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """The terms of a surface of the fourth degree over the box."""
    x, y = (lon - (WEST + EAST) / 2) / (EAST - WEST), (lat - (SOUTH + NORTH) / 2) / (NORTH - SOUTH)
    return np.stack([x**i * y**j for i in range(5) for j in range(5 - i)], -1)


@functools.cache
def _surfaces(year: int) -> tuple[np.ndarray, np.ndarray]:
    """One eclipse's squared seconds and its hour of middle, each as the terms of a smooth surface."""
    held = _held()
    n = next(n for n, date in enumerate(held["date"]) if int(date[:4]) == year)
    on = held["totality_s"][n] > INSIDE_S
    lon, lat = np.meshgrid(held["longitude"].astype(float), held["latitude"].astype(float))
    terms = _terms(lon[on], lat[on])
    lasts = np.linalg.lstsq(terms, held["totality_s"][n][on].astype(float) ** 2, rcond=None)[0]
    middle = np.linalg.lstsq(terms, held["middle_ut_h"][n][on].astype(float), rcond=None)[0]
    return lasts, middle


def hour_at(year: int, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """The hour, by Greenwich, of the middle of one year's eclipse at some places."""
    return _terms(lon, lat) @ _surfaces(year)[1]


def shadow_at(year: int, hour: float) -> tuple[np.ndarray, np.ndarray]:
    """The Moon's shadow on the ground at an hour by Greenwich: its middle, and its outline.

    A place is in shadow while the hour is within half its seconds of its own middle.
    """
    track = next(t for t in tracks() if t.year == year)
    line = np.stack([track.lon, (track.low + track.high) / 2], 1)
    middle = line[np.argmin(np.abs(hour_at(year, *line.T) - hour))]
    lasts, clock = _surfaces(year)
    turn, out = np.linspace(0, 2 * np.pi, 181), np.linspace(0, 4, 1601)
    rim = []
    for way in turn:
        at = middle + out[:, None] * [np.cos(way) * 1.7, np.sin(way)]
        terms = _terms(*at.T)
        within = terms @ lasts > (7200 * (terms @ clock - hour)) ** 2
        rim.append(at[max(int(np.argmin(within)) - 1, 0)])
    return middle, np.array(rim)
