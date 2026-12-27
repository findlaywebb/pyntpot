"""The round Earth: places on it as vectors, the shortest way between two, and what lies inside a ring.

Key functions: `vectors` and `degrees`, from longitude and latitude to places on a sphere of radius 1 and back;
`turned_to`, the same places with a point of the Earth brought to the front; `along_great_circles` and
`along_degrees`, a line with enough points in it to be bent; `holds`, whether a place is inside some rings;
`square_radians`, the area inside them.

It knows no projection and no page. The Earth is a sphere here: its flattening moves nothing by as much as a line is
wide on a sheet that shows a country.

Invariants: longitude is first and in degrees. A ring does not repeat its first point, and its inside is on the left of
the way it runs, as seen from outside the Earth, so an outline runs anticlockwise and a hole clockwise.
"""

from collections.abc import Sequence

import numpy as np
import numpy.typing as npt

#: The mean radius of the Earth, in kilometres.
EARTH_KM = 6371.0088


def vectors(places: npt.ArrayLike) -> np.ndarray:
    """Places as `(n, 3)` vectors of length 1: x to where the equator meets the prime meridian, z to the North Pole."""
    lng, lat = np.radians(np.asarray(places, np.float64).reshape(-1, 2)).T
    return np.stack([np.cos(lat) * np.cos(lng), np.cos(lat) * np.sin(lng), np.sin(lat)], axis=1)


def degrees(points: np.ndarray) -> np.ndarray:
    """Vectors as `(n, 2)` longitudes and latitudes, the longitudes from -180 to 180. A length need not be 1."""
    x, y, z = points.T
    return np.degrees(np.stack([np.arctan2(y, x), np.arctan2(z, np.hypot(x, y))], axis=1))


def turned_to(points: np.ndarray, centre: tuple[float, float]) -> np.ndarray:
    """Vectors as seen from over a place: x toward it, y to its east and z to its north."""
    lng, lat = np.radians(centre)
    front = (np.cos(lat) * np.cos(lng), np.cos(lat) * np.sin(lng), np.sin(lat))
    east = (-np.sin(lng), np.cos(lng), 0.0)
    north = (-np.sin(lat) * np.cos(lng), -np.sin(lat) * np.sin(lng), np.cos(lat))
    return points @ np.array([front, east, north]).T


def turned_from(points: np.ndarray, centre: tuple[float, float]) -> np.ndarray:
    """What `turned_to` undoes: vectors seen from over a place, back in the Earth's own axes."""
    return points @ turned_to(np.eye(3), centre).T


def along_great_circles(points: np.ndarray, step_deg: float) -> np.ndarray:
    """A line of vectors with points put in along the shortest ways, none further apart than a step.

    Two places on opposite sides of the Earth have no shortest way; the line goes from the one to the other in one
    step.
    """
    starts, ends = points[:-1], points[1:]
    apart = np.arctan2(np.linalg.norm(np.cross(starts, ends), axis=1), (starts * ends).sum(axis=1))
    rows, share = _shares(np.degrees(apart), step_deg)
    wide = apart[rows]
    sine = np.sin(wide)
    level = sine < 1e-9  # noqa: PLR2004 - the same place, or the opposite one
    safe = np.where(level, 1.0, sine)
    before = np.where(level, 1 - share, np.sin((1 - share) * wide) / safe)
    after = np.where(level, share, np.sin(share * wide) / safe)
    between = before[:, None] * starts[rows] + after[:, None] * ends[rows]
    return np.concatenate([between, points[-1:]])


def along_degrees(places: np.ndarray, step_deg: float) -> np.ndarray:
    """A line of longitudes and latitudes with points put in along sides that are straight in degrees."""
    starts, ways = places[:-1], np.diff(places, axis=0)
    rows, share = _shares(np.abs(ways).max(axis=1), step_deg)
    return np.concatenate([starts[rows] + share[:, None] * ways[rows], places[-1:]])


def _shares(lengths: np.ndarray, step: float) -> tuple[np.ndarray, np.ndarray]:
    """For the points put into some sides: which side each is on, and how far along it, from 0 to under 1."""
    count = np.maximum(np.ceil(lengths / step), 1).astype(np.intp)
    rows = np.repeat(np.arange(len(count)), count)
    first = np.repeat(np.cumsum(count) - count, count)
    return rows, (np.arange(len(rows)) - first) / count[rows]


def holds(rings: Sequence[np.ndarray], place: np.ndarray) -> bool:
    """Whether a place, a vector, is in the area that some rings of vectors bound: outlines, and holes in them.

    Rings that are all holes bound everything that is in none of them, as a sea does that is the Earth less its land.
    """
    lng, lat = degrees(place[None])[0]
    outlines = [0 < square_radians(degrees(ring)) <= 2 * np.pi for ring in rings]
    deep = 0 if any(outlines) else 1
    for ring, outline in zip(rings, outlines, strict=True):
        left = _is_left(turned_to(ring, (float(lng), float(lat))))
        deep += int(left) if outline else int(left) - 1
    return deep > 0


def _is_left(ring: np.ndarray) -> bool:
    """Whether the point at the front is on the left of a ring."""
    # Seen from the point's opposite, which is then at infinity: a ring that runs anticlockwise has a bounded left.
    flat = ring[:, 1:] / np.maximum(1 + ring[:, 0], 1e-12)[:, None]
    after = np.roll(flat, -1, axis=0)
    cross = flat[:, 0] * after[:, 1] - flat[:, 1] * after[:, 0]
    turns = np.arctan2(cross, (flat * after).sum(axis=1)).sum() / (2 * np.pi)
    around = round(float(turns))
    return around == 1 if cross.sum() > 0 else around == 0


def square_radians(ring: np.ndarray) -> float:
    """The area on the left of one ring of longitudes and latitudes, over 0 for an outline and under 0 for a hole.

    A ring that goes round a pole is measured to that pole. Multiply by the square of the Earth's radius for
    square kilometres.
    """
    lng, lat = np.radians(ring).T
    step = (np.roll(lng, -1) - lng + np.pi) % (2 * np.pi) - np.pi
    after = np.roll(lat, -1)
    # The area between a side and the equator, exact for sides that are straight in degrees and short.
    under = -(step * (np.sin(lat) + np.sin(after)) / 2).sum()
    round_the_pole = round(float(step.sum() / (2 * np.pi)))
    return float(under + 2 * np.pi * abs(round_the_pole))


def paired(lngs: npt.ArrayLike, lats: npt.ArrayLike) -> np.ndarray:
    """Longitudes and latitudes as `(n, 2)`, one taken with each of the other's."""
    x, y = np.broadcast_arrays(
        np.atleast_1d(np.asarray(lngs, np.float64)), np.atleast_1d(np.asarray(lats, np.float64))
    )
    return np.stack([x, y], axis=-1)
