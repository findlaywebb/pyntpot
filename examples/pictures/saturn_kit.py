"""Saturn as he stood on one night of each of thirty years, as shapes to be painted: his globe, his rings, his belts.

`studies` reads the nights from the file and sets them out on the sheet; `Study` turns a place on the planet into
one on the page, with the tilt, the size and the lean he had that night; `Places` says for every pixel where on the
nearest of them it is.

It is a helper, not a picture, and it lays no paint.
"""

import dataclasses
import datetime as dt
from pathlib import Path

import numpy as np

from pyntpot.ink import Sheet

DATA = Path(__file__).resolve().parent / "data" / "astronomy" / "saturn.npz"
#: Columns and rows, where the first study's middle is, the step to the next, and pixels to a second of arc.
GRID, FIRST, STEP, PITCH = (5, 6), np.array([385.0, 250.0]), np.array([557.0, 428.0]), 7.6
YEARS = range(1996, 2026)
#: The globe is flattened: its polar radius over its equator's.
FLAT = 0.902


@dataclasses.dataclass(frozen=True)
class Study:
    """One night's Saturn: the day, the rings' tilt in degrees, the globe's breadth in seconds, and the pole's lean."""

    day: dt.date
    tilt: float
    breadth: float
    lean: float
    middle: np.ndarray

    def place(self, x: np.ndarray, up: np.ndarray) -> np.ndarray:
        """Points told in the globe's radii, along the rings and up the pole, on the sheet in full-size pixels."""
        turn = np.radians(self.lean)
        size = self.breadth / 2 * PITCH
        across = x * np.cos(turn) - up * np.sin(turn)
        return self.middle + size * np.stack([across, -(x * np.sin(turn) + up * np.cos(turn))], -1)

    def ellipse(self, radius: float, start: float = 0, stop: float = 360) -> np.ndarray:
        """A circle round the planet in the plane of the rings, as it is seen."""
        turn = np.radians(np.linspace(start, stop, 120))
        return self.place(
            radius * np.cos(turn), radius * np.sin(turn) * np.sin(np.radians(self.tilt))
        )

    def globe(self) -> np.ndarray:
        """The outline of the globe."""
        turn = np.linspace(0, 2 * np.pi, 160)
        polar = np.hypot(FLAT * np.cos(np.radians(self.tilt)), np.sin(np.radians(self.tilt)))
        return self.place(np.cos(turn), polar * np.sin(turn))

    def parallel(self, latitude: float) -> np.ndarray:
        """The near half of a circle of latitude."""
        lat, tilt = np.radians(latitude), np.radians(self.tilt)
        lon = np.radians(np.linspace(-90, 90, 60))
        # The far end of a parallel near the pole that leans to us goes over the top; the outline cuts it.
        x = np.cos(lat) * np.sin(lon)
        return self.place(
            x, FLAT * np.sin(lat) * np.cos(tilt) - np.cos(lat) * np.cos(lon) * np.sin(tilt)
        )


def studies() -> list[Study]:
    """The thirty nights: of those in the file, ten days apart, the one in each year when the globe looked broadest."""
    data = np.load(DATA)
    days = [
        dt.date(1995, 1, 1) + dt.timedelta(days=float(jd) - 2449718.5) for jd in data["jd_1995"]
    ]
    years = np.array([day.year for day in days])
    out = []
    for n, year in enumerate(YEARS):
        nights = np.flatnonzero(years == year)
        best = nights[np.argmax(data["diameter_arcsec_1995"][nights])]
        middle = FIRST + STEP * [n % GRID[0], n // GRID[0]]
        lean = (float(data["pole_angle_deg_1995"][best]) + 180) % 360 - 180
        out.append(Study(days[best], float(data["opening_deg_1995"][best]),
                         float(data["diameter_arcsec_1995"][best]), lean, middle))  # fmt: skip
    return out


def ribbon(study: Study, inner: float, outer: float, half: str) -> np.ndarray:
    """One half of a ring as a closed outline: the near one crosses the globe and the far one goes behind it."""
    near = (180, 360) if half == "near" else (0, 180)
    return np.concatenate([study.ellipse(outer, *near), study.ellipse(inner, *near)[::-1]])


def band(study: Study, south: float, north: float) -> np.ndarray:
    """The outline of a belt."""
    return np.concatenate([study.parallel(max(south, -89)), study.parallel(min(north, 89))[::-1]])


@dataclasses.dataclass(frozen=True)
class Places:
    """Each pixel's place on the study nearest it, in the globe's radii: across, up, and out from the globe's middle."""

    across: np.ndarray
    up: np.ndarray
    rho: np.ndarray

    @classmethod
    def of(cls, sheet: Sheet, nights: list[Study]) -> "Places":
        """The fields of a sheet."""
        y, x = np.mgrid[0 : sheet.h, 0 : sheet.w].astype(np.float32) / sheet.scale
        column = np.clip(((x - FIRST[0]) / STEP[0]).round(), 0, GRID[0] - 1).astype(int)
        row = np.clip(((y - FIRST[1]) / STEP[1]).round(), 0, GRID[1] - 1).astype(int)
        nth = row * GRID[0] + column

        def each(values: list[float]) -> np.ndarray:
            return np.array(values, np.float32)[nth]

        turn = np.radians([study.lean for study in nights])
        size = each([study.breadth / 2 * PITCH for study in nights])
        dx = (x - each([study.middle[0] for study in nights])) / size
        dy = (y - each([study.middle[1] for study in nights])) / size
        cos, sin = each(np.cos(turn).tolist()), each(np.sin(turn).tolist())
        across, up = dx * cos - dy * sin, -dx * sin - dy * cos
        tilt = np.radians([study.tilt for study in nights])
        polar = each(np.hypot(FLAT * np.cos(tilt), np.sin(tilt)).tolist())
        return cls(across, up, np.hypot(across, up / polar))
