"""Where the Sun and Moon stand at a time and place, for the pictures of the sky.

The formulas are the low-precision ones the Astronomical Almanac prints, good to about a
hundredth of a degree for the Sun and a third of a degree for the Moon this century. Times are
days since noon on 1 January 2000, in universal time; angles are in degrees; every argument may
be an array.
"""

from datetime import UTC, datetime

import numpy as np

_EPOCH = datetime(2000, 1, 1, 12, tzinfo=UTC)
_CENTURY = 36525.0
#: The Moon's longitude: size, phase at the epoch and turn a century of each term.
_MOON_LONGITUDE = (
    (6.29, 135.0, 477198.87),
    (-1.27, 259.3, -413335.36),
    (0.66, 235.7, 890534.22),
    (0.21, 269.9, 954397.74),
    (-0.19, 357.5, 35999.05),
    (-0.11, 186.5, 966404.03),
)
#: The Moon's latitude, term by term, in the same form.
_MOON_LATITUDE = (
    (5.13, 93.3, 483202.02),
    (0.28, 228.2, 960400.89),
    (-0.28, 318.3, 6003.15),
    (-0.17, 217.6, -407332.21),
)
#: How far the Moon is lowered for someone on the ground rather than at the Earth's centre.
_MOON_PARALLAX = 0.95


def days(when: datetime) -> float:
    """A time that knows its zone, as days since the epoch."""
    return (when - _EPOCH).total_seconds() / 86400


def _terms(table: tuple[tuple[float, float, float], ...], century: np.ndarray) -> np.ndarray:
    """The sum of a table of sines at a time."""
    size, start, turn = np.array(table).T
    return (size * np.sin(np.radians(start + turn * century[..., None]))).sum(axis=-1)


def sun(day: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The Sun's ecliptic longitude and latitude."""
    day = np.asarray(day, np.float64)
    turn = np.radians(357.528 + 0.9856003 * day)
    along = 280.460 + 0.9856474 * day + 1.915 * np.sin(turn) + 0.020 * np.sin(2 * turn)
    return along, np.zeros_like(along)


def moon(day: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The Moon's ecliptic longitude and latitude."""
    century = np.asarray(day, np.float64) / _CENTURY
    along = 218.32 + 481267.881 * century + _terms(_MOON_LONGITUDE, century)
    return along, _terms(_MOON_LATITUDE, century)


def equatorial(
    day: np.ndarray, body: tuple[np.ndarray, np.ndarray]
) -> tuple[np.ndarray, np.ndarray]:
    """A body's right ascension and declination, from its ecliptic longitude and latitude."""
    tilt = np.radians(23.439 - 4e-7 * day)
    along, off = np.radians(body[0]), np.radians(body[1])
    ra = np.arctan2(
        np.sin(along) * np.cos(tilt) - np.tan(off) * np.sin(tilt),
        np.cos(along),
    )
    dec = np.arcsin(np.sin(off) * np.cos(tilt) + np.cos(off) * np.sin(tilt) * np.sin(along))
    return np.degrees(ra), np.degrees(dec)


def _altitude(
    day: np.ndarray, body: tuple[np.ndarray, np.ndarray], place: tuple[float, float]
) -> np.ndarray:
    """How high a body stands at a latitude and longitude, seen from the Earth's centre."""
    ra, dec = np.radians(equatorial(day, body))
    lat, lon = place
    turn = np.radians(280.46061837 + 360.98564736629 * day + lon) - ra
    up = np.sin(np.radians(lat)) * np.sin(dec) + np.cos(np.radians(lat)) * np.cos(dec) * np.cos(
        turn
    )
    return np.degrees(np.arcsin(up))


def sun_altitude(day: np.ndarray, place: tuple[float, float]) -> np.ndarray:
    """How high the Sun's centre stands above the horizon of a latitude and longitude.

    It is 0.833 below when the Sun is seen to rise or set, which refraction and the Sun's own
    size make so.
    """
    day = np.asarray(day, np.float64)
    return _altitude(day, sun(day), place)


def moon_altitude(day: np.ndarray, place: tuple[float, float]) -> np.ndarray:
    """How high the Moon stands above the horizon of a latitude and longitude."""
    day = np.asarray(day, np.float64)
    up = _altitude(day, moon(day), place)
    return up - _MOON_PARALLAX * np.cos(np.radians(up))


def moon_ahead(day: np.ndarray) -> np.ndarray:
    """How far the Moon is east of the Sun, 0 to 360: 0 is new, 180 is full."""
    return (moon(day)[0] - sun(day)[0]) % 360


def moon_lit(day: np.ndarray) -> np.ndarray:
    """The share of the Moon's face that is lit."""
    off = np.radians(moon(day)[1])
    return (1 - np.cos(off) * np.cos(np.radians(moon_ahead(day)))) / 2
