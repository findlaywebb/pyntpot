"""What `other_suns.py` draws from: the families of planets, their places on one round scale, and where each planet stands.

Key types: `Planet`; `Family`, one star's planets; `Scheme`, the round scale and a sector of it for each family.

It is a helper, not a picture, and it draws nothing. Distances are in the Earth's from the Sun, and sizes in the
Earth's. Invariants: a planet is at its distance from the middle, on a scale of equal steps for equal ratios; only
which way it stands from its star is chosen, so that no planet covers another.
"""

import dataclasses
import math
from pathlib import Path

import numpy as np

from pyntpot.charts import Log

DATA = Path(__file__).parent / "data" / "astronomy" / "exoplanet-systems.npz"
#: The fewest planets a star has to be on the plate, and to be a family at all.
FEWEST, PAIR = 6, 2
#: How many light years a parsec is, and the days in a year.
LIGHT_YEARS, YEAR_DAYS = 3.2616, 365.25
#: Our own, from NASA's planetary fact sheet: distance and width, both in the Earth's. The outer two are off the plate.
OURS = (
    ("Mercury", 0.387, 0.383),
    ("Venus", 0.723, 0.949),
    ("Earth", 1.0, 1.0),
    ("Mars", 1.52, 0.532),
    ("Jupiter", 5.20, 11.21),
    ("Saturn", 9.57, 9.45),
)
MERCURY, EARTH = OURS[0][1], OURS[2][1]
SUN_HEAT = 5772.0
#: A star's common name, where the file has another.
KNOWN_AS = {"KOI-351": "Kepler-90"}
#: Found by their pull and since seen to cross their star, by the archive's `tran_flag`, which the file leaves out.
SEEN_SINCE = ("HD 219134 b", "HD 219134 c")
#: How much wider Saturn's ring is than Saturn, and how many ways of standing the planets are tried.
RING, TRIES = 2.27, 6000


@dataclasses.dataclass(frozen=True)
class Planet:
    """One planet: its distance, its width (NaN where none is given), and whether it was seen to cross its star."""

    name: str
    away: float
    wide: float
    crosses: bool


@dataclasses.dataclass(frozen=True)
class Family:
    """A star and its planets, the nearest first."""

    name: str
    heat: float
    light_years: float
    planets: tuple[Planet, ...]

    @property
    def reach(self) -> float:
        """How far out its last planet is."""
        return self.planets[-1].away


def _distances(data: dict[str, np.ndarray]) -> np.ndarray:
    """Every planet's distance: the file's, or by Kepler's third law from its period where the file has none."""
    years = data["pl_orbper"].astype(np.float64) / YEAR_DAYS
    reckoned = np.cbrt(data["st_mass"].astype(np.float64) * years**2)
    given = data["pl_orbsmax"].astype(np.float64)
    return np.where(np.isnan(given), reckoned, given)


def _read() -> dict[str, np.ndarray]:
    """The archive's table, a row a planet."""
    with np.load(DATA) as held:
        return {name: held[name] for name in held.files}


def families() -> tuple[Family, ...]:
    """Every star in the file with six planets or more, and the Sun, from the closest family to the widest."""
    data = _read()
    away = _distances(data)
    stars, count = np.unique(data["hostname"], return_counts=True)
    found = []
    for star in stars[count >= FEWEST]:
        rows = np.flatnonzero(data["hostname"] == star)
        rows = rows[np.argsort(away[rows])]
        planets = tuple(
            Planet(
                str(data["pl_name"][n]),
                float(away[n]),
                float(data["pl_rade"][n]),
                str(data["discoverymethod"][n]) == "Transit"
                or str(data["pl_name"][n]) in SEEN_SINCE,
            )
            for n in rows
        )
        far = float(data["sy_dist"][rows[0]]) * LIGHT_YEARS
        found.append(
            Family(
                KNOWN_AS.get(str(star), str(star)), float(data["st_teff"][rows[0]]), far, planets
            )
        )
    ours = tuple(Planet(name, away, wide, crosses=True) for name, away, wide in OURS)
    found.append(Family("The Sun", SUN_HEAT, 0.0, ours))
    return tuple(sorted(found, key=lambda family: family.reach))


def within_mercury() -> dict[str, tuple[int, int]]:
    """How many families of two or more lie wholly within Mercury's distance, of how many: all, those found crossing, the rest.

    A star with one planet in the table is there for its companion star's, and is no family. Nor is one counted that has a
    planet at no known distance.
    """
    data = _read()
    away = _distances(data)
    counts = {"all": [0, 0], "crossing": [0, 0], "rest": [0, 0]}
    for star in np.unique(data["hostname"]):
        rows = data["hostname"] == star
        if rows.sum() < PAIR or np.isnan(away[rows]).any():
            continue
        kind = "crossing" if (data["discoverymethod"][rows] == "Transit").all() else "rest"
        for which in ("all", kind):
            counts[which][0] += int(away[rows].max() < MERCURY)
            counts[which][1] += 1
    return {which: (inside, of) for which, (inside, of) in counts.items()}


@dataclasses.dataclass(frozen=True)
class Scheme:
    """A round scale of distance, and a sector of it for each family, clockwise from a gap at the head.

    Attributes:
        centre: The middle, in pixels.
        inner: How far out the scale begins.
        outer: How far out it ends.
        scale: The distances at the two.
        gap: How wide the gap at the head is, in degrees.
        sectors: How many there are.
        earth_px: How many pixels the Earth's half width is.
    """

    centre: tuple[float, float]
    inner: float
    outer: float
    scale: Log
    gap: float
    sectors: int
    earth_px: float

    @property
    def each(self) -> float:
        """How wide a sector is, in degrees."""
        return (360 - self.gap) / self.sectors

    def out(self, away: float) -> float:
        """How many pixels from the middle a distance is."""
        return self.inner + float(self.scale.share(away)) * (self.outer - self.inner)

    def ends(self, nth: int) -> tuple[float, float]:
        """Where a sector begins and ends, in degrees clockwise from the head."""
        first = self.gap / 2 + nth * self.each
        return first, first + self.each

    def at(self, out: float | np.ndarray, way: float | np.ndarray) -> np.ndarray:
        """The points so many pixels out, at so many degrees clockwise from the head."""
        turn = np.radians(np.atleast_1d(way))
        steps = np.stack([np.sin(turn), -np.cos(turn)], 1) * np.reshape(out, (-1, 1))
        return steps + self.centre

    def arc(self, out: float, first: float, last: float) -> np.ndarray:
        """An arc, a point every four pixels or so."""
        steps = max(int(abs(last - first) * math.radians(out) / 4), 2)
        return self.at(out, np.linspace(first, last, steps))

    def half_width(self, planet: Planet) -> float:
        """How many pixels a planet's half width is; a planet with none given has a cross of 8."""
        return 8.0 if math.isnan(planet.wide) else self.earth_px * planet.wide

    def stand(self, family: Family, nth: int, *, seed: int) -> list[float]:
        """Which way each planet stands, in degrees: of many ways tried, the one that keeps them furthest apart."""
        first, last = self.ends(nth)
        out = np.array([self.out(p.away) for p in family.planets])
        room = np.array(
            [self.half_width(p) * (RING if p.name == "Saturn" else 1) for p in family.planets]
        )
        edge = np.degrees(np.arcsin(np.minimum((room + 9) / out, 0.99)))
        free = np.maximum((last - first) / 2 - edge, 0)
        tried = np.random.default_rng((seed, nth)).uniform(-1, 1, (TRIES, len(out))) * free
        turn = np.radians(tried)
        x, y = out * np.sin(turn), out * np.cos(turn)
        apart = np.hypot(x[:, :, None] - x[:, None], y[:, :, None] - y[:, None])
        clear = apart - room[:, None] - room[None] + 1e6 * np.eye(len(out))
        near = np.sort(clear.min(2), 1)
        best = int(np.argmax(near[:, 0] + 0.1 * near.mean(1)))
        return [float(v) for v in (first + last) / 2 + tried[best]]
