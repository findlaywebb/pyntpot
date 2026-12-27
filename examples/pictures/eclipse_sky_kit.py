"""Where things stood in the sky of 29 July 1878, from Creston in Wyoming, while the Sun was hidden.

`Moment` is the Sun, the Moon and three planets at one minute of the ephemeris, with the way the zenith lay; `stars` adds the
bright stars from the catalogue, brought back to that year; `seen_whole` lays an azimuth and a height on a flat sketch.

It is a helper, not a picture, and it paints nothing.
"""

import dataclasses
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data"
#: Where Creston is.
LATITUDE = 41.71
#: Seconds of arc in a degree.
DEGREE = 3600.0
#: An array of bodies, times and numbers has this many axes.
CUBE = 3


@dataclasses.dataclass(frozen=True)
class Moment:
    """The sky at one moment: every length in seconds of arc, every angle in degrees."""

    place: dict[str, np.ndarray]
    sun_radius: float
    moon_radius: float
    moon_off: np.ndarray
    zenith: float
    pole: float

    @classmethod
    def read(cls, minute: float) -> "Moment":
        """The ephemeris, read between its minutes."""
        data = np.load(DATA / "astronomy" / "eclipse-1878.npz")
        first = int(minute)
        part = minute - first

        def at(name: str) -> np.ndarray:
            column = np.moveaxis(data[name], -1 if data[name].ndim < CUBE else 1, 0)
            return column[first] * (1 - part) + column[first + 1] * part

        place = dict(zip(data["body"].tolist(), at("place_deg"), strict=True))
        (ra, dec), (moon_ra, moon_dec) = place["Sun"][:2], place["Moon"][:2]
        east = (moon_ra - ra) * np.cos(np.radians(dec)) * DEGREE
        azimuth, height = np.radians(place["Sun"][2:])
        zenith = np.arctan2(
            -np.sin(azimuth) * np.cos(np.radians(LATITUDE)) * np.cos(height),
            np.sin(np.radians(LATITUDE)) - np.sin(np.radians(dec)) * np.sin(height),
        )
        sun, moon = at("diameter_arcsec") / 2
        return cls(place, sun, moon, np.array([east, (moon_dec - dec) * DEGREE]), np.degrees(zenith),
                   float(at("pole_angle_deg")))  # fmt: skip

    def on_page(self, east: float, north: float) -> np.ndarray:
        """A step to the east and north, in seconds, to the right and down with the zenith at the top."""
        turn = np.radians(self.zenith)
        up = north * np.cos(turn) + east * np.sin(turn)
        left = east * np.cos(turn) - north * np.sin(turn)
        return np.array([-left, -up])


def stars(sky: Moment, faintest: float) -> list[tuple[str, float, np.ndarray]]:
    """The planets, and the stars to a magnitude: the name, magnitude, and azimuth and height of each."""
    shown = [("Mercury", -0.1), ("Venus", -3.9), ("Mars", 1.8)]
    found = [(name, light, sky.place[name][2:]) for name, light in shown]
    file = np.load(DATA / "sky.npz")
    bright = file["star"][:, 2] <= faintest
    ra, dec = np.radians(file["star"][bright, :2].astype(float)).T
    # The axis of the Earth has turned since: brought from 2000 back to 1878, in the simple form.
    years = 1878.6 - 2000
    ra, dec = (
        ra + np.radians(years * (3.075 + 1.336 * np.sin(ra) * np.tan(dec)) * 15 / DEGREE),
        dec + np.radians(years * 20.04 * np.cos(ra) / DEGREE),
    )
    sun = np.radians(sky.place["Sun"])
    lat = np.radians(LATITUDE)
    hour = np.arctan2(-np.sin(sun[2]) * np.cos(sun[3]),
                      (np.sin(sun[3]) - np.sin(sun[1]) * np.sin(lat)) / np.cos(lat))  # fmt: skip
    hour = hour + sun[0] - ra
    height = np.arcsin(np.sin(lat) * np.sin(dec) + np.cos(lat) * np.cos(dec) * np.cos(hour))
    azimuth = np.arctan2(
        -np.cos(dec) * np.sin(hour),
        np.sin(dec) * np.cos(lat) - np.cos(dec) * np.cos(hour) * np.sin(lat),
    )
    for name, light, az, alt in zip(
        file["name"][bright], file["star"][bright, 2], azimuth, height, strict=True
    ):
        found.append((str(name), float(light), np.degrees([az % (2 * np.pi), alt])))
    return found


def seen_whole(at: np.ndarray, facing: float) -> np.ndarray:
    """An azimuth and a height on a flat sketch, in degrees right and down from the horizon it faces: stereographic."""
    across, up = np.radians(at[..., 0] - facing), np.radians(at[..., 1])
    shrink = 2 / (1 + np.cos(up) * np.cos(across))
    return np.degrees(np.stack([shrink * np.cos(up) * np.sin(across), -shrink * np.sin(up)], -1))
