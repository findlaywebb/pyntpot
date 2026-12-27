"""Where things stand on the map of electricity by cable: the cables' numbers, the bent coast and the ways of the bands.

Charles Joseph Minard let the land give way to the numbers, and so does this. `bent` puts a longitude and latitude on
the page with the Strait of Dover at twice the scale of the rest, easing back to the true shape within a few
hundred kilometres. `WAYS` says how each cable's band sweeps from one shore to the other.

Places on the page are full-size pixels, y down. It is a helper, not a picture.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from pyntpot.ink import edge_distance, filled, resized

DATA = Path(__file__).parent / "data"
#: The picture's width and height in pixels.
SIZE = (3300, 3110)
#: How many pixels a degree of latitude is away from the bend, and the latitude a degree of longitude is right at.
DEGREE_PX, MIDDLE_LAT = 190.0, 54.5
#: Where the middle of the strait falls on the page, how much larger the map is there, and how far the bend reaches.
STRAIT, LARGER, REACH_PX = (2047.0, 2187.0), 1.0, 437.0
#: The part of the page the map has.
MAP = (92.0, 304.0, 3208.0, 2986.0)
#: The longest line of the coast that is left out, in pixels round it: rocks too small for the pen.
_SPECK_PX = 26.0

#: How far apart the level lines along a shore are, and the shortest worth a stroke.
_LINES_PX, _SHORT_PX = 7.0, 5.0
#: Under this share of land a pixel is water.
_WET = 0.5


@dataclass(frozen=True)
class Cables:
    """The ten cables, as `data/modern/cables.npz` has them.

    Attributes:
        name: Each cable's name.
        country: The country at its far end.
        came: Gigawatt-hours that each brought in, in the year.
        went: Gigawatt-hours that each took out.
    """

    name: tuple[str, ...]
    country: tuple[str, ...]
    came: np.ndarray
    went: np.ndarray


def cables() -> Cables:
    """Read the ten cables."""
    held = np.load(DATA / "modern" / "cables.npz")
    names = tuple(str(name) for name in held["cable"])
    countries = tuple(str(name) for name in held["country"])
    came, went = (held[key].astype(np.float64) for key in ("imports", "exports"))
    return Cables(names, countries, came, went)


def bent(places: np.ndarray) -> np.ndarray:
    """Longitudes and latitudes as places on the page, the strait drawn larger than the rest."""
    held = np.load(DATA / "modern" / "cables.npz")
    first = list(held["cable"]).index("IFA")
    middle = (held["gb_at"][first] + held["far_at"][first]).astype(np.float64) / 2
    off = np.asarray(places, np.float64).reshape(-1, 2) - middle
    off = off * (DEGREE_PX * np.cos(np.radians(MIDDLE_LAT)), -DEGREE_PX)
    away = (off**2).sum(axis=1) / REACH_PX**2
    return np.asarray(STRAIT) + off * (1 + LARGER * np.exp(-away))[:, None]


def coast() -> list[np.ndarray]:
    """The coast on the page, without the smallest rocks."""
    held = np.load(DATA / "history" / "coast.npz")
    lines = [bent(line) for line in np.split(held["coast"], held["coast_start"][1:])]
    return [line for line in lines if np.ptp(line, axis=0).sum() > _SPECK_PX]


def land() -> list[np.ndarray]:
    """The land as closed shapes: every island, and the two pieces of the Continent run off the page."""
    shapes = []
    for line in coast():
        if np.hypot(*(line[0] - line[-1])) < 1:
            shapes.append(line)
        elif len(line) > 100:  # noqa: PLR2004 - a mainland, not a scrap of one
            far = SIZE[0] + 600.0
            shapes.append(np.concatenate([line, [(far, line[-1, 1]), (far, line[0, 1])]]))
    return shapes


def shallows(seed: int) -> list[np.ndarray]:
    """Level lines on the water, close along every shore: some long and some short, as far out as a hand had patience.

    They are worked out at half the page's size and are in its full-size pixels.
    """
    w, h = SIZE[0] // 2, SIZE[1] // 2
    dry = filled([ring / 2 for ring in land()], w=w, h=h)
    off = np.abs(edge_distance(dry)) * 2
    rng = np.random.default_rng(seed)
    rows = np.arange(MAP[1] + 4, MAP[3] - 4, _LINES_PX)
    rows = rows + rng.normal(0, 0.5, len(rows))
    slow = resized(rng.random((h // 24, w // 24)).astype(np.float32), w=w, h=h)
    reach = 9 + 30 * np.clip(slow, 0, 1)
    lines = []
    for y in rows:
        row = min(int(y / 2), h - 1)
        wide = reach[row] * rng.uniform(0.75, 1.25)
        near = (dry[row] < _WET) & (off[row] < wide)
        near[: int(MAP[0] / 2) + 1] = near[int(MAP[2] / 2) - 1 :] = False
        ends = np.flatnonzero(np.diff(near.astype(int))) * 2.0 + 1
        for left, right in ends.reshape(-1, 2) + rng.normal(0, 1.1, (len(ends) // 2, 2)):
            if right - left > _SHORT_PX:
                lines.append(np.array([(left, y), (right, y + rng.normal(0, 0.4))]))
    return lines


#: The way of each band's middle over the page, from where the electricity came from in France, Belgium, the Netherlands,
#: Denmark and Norway to Great Britain, and from Great Britain to Ireland the other way about.
WAYS: dict[str, Sequence[tuple[float, float]]] = {
    "IFA2": (
        (2210, 2979),
        (2208, 2930),
        (2176, 2835),
        (2084, 2748),
        (1918, 2688),
        (1768, 2590),
        (1663, 2440),
        (1593, 2290),
        (1548, 2150),
    ),
    "ElecLink": (
        (2302, 2979),
        (2300, 2930),
        (2278, 2826),
        (2253, 2693),
        (2224, 2538),
        (2180, 2420),
        (2098, 2350),
        (1990, 2300),
        (1838, 2248),
    ),
    "IFA": (
        (2430, 2979),
        (2428, 2930),
        (2404, 2790),
        (2372, 2610),
        (2333, 2410),
        (2236, 2262),
        (2096, 2172),
        (1935, 2116),
    ),
    "Nemo Link": ((2548, 2120), (2401, 2060), (2268, 2010), (2150, 1990), (2050, 1996)),
    "BritNed": ((2638, 1880), (2486, 1900), (2298, 1874), (2118, 1868), (1978, 1908), (1843, 1970)),
    "Viking Link": (
        (2948, 1236),
        (2788, 1284),
        (2578, 1400),
        (2318, 1530),
        (2078, 1596),
        (1879, 1606),
        (1778, 1600),
    ),
    "North Sea Link": (
        (2658, 530),
        (2548, 640),
        (2418, 790),
        (2258, 1020),
        (2058, 1230),
        (1878, 1340),
        (1710, 1386),
        (1608, 1396),
    ),
    "Moyle": ((1408, 1372), (1334, 1416), (1246, 1458), (1148, 1476)),
    "East West": (
        (1548, 1732),
        (1466, 1712),
        (1338, 1698),
        (1206, 1707),
        (1088, 1738),
        (988, 1764),
        (908, 1768),
    ),
    "Greenlink": (
        (1368, 2062),
        (1278, 2056),
        (1193, 2020),
        (1118, 1945),
        (1053, 1862),
        (983, 1812),
        (908, 1806),
    ),
}
