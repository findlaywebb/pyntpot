"""Which part of the Earth a map of a place shows, and which projection suits it.

Key functions: `gathered`, a place's own pieces without those far from it; `suited`, a projection for a stretch of the
Earth; `middle_of`, the middle of some places; `placed`, how large a stretch of a plane is in a box.

It draws nothing.

Invariants: a projection that is chosen here keeps areas, so what is shaded on it by an amount is shaded fairly.
"""

from collections.abc import Sequence

import numpy as np

from pyntpot.atlas.projections import Azimuthal, Conic, EqualEarth, GlobeProjection
from pyntpot.atlas.sphere import EARTH_KM, degrees, holds, square_radians, vectors
from pyntpot.ink import Box

#: How near a piece is to one that belongs, to belong as well, in kilometres.
NEAR_KM = 200.0
#: How far from its middle a place reaches before it is drawn as the whole Earth is, and before a cone is too narrow for
#: it, in degrees of the Earth.
_HALF_THE_EARTH, _CONTINENT = 90.0, 28.0
#: How near a pole the middle of a place is before it is drawn about the pole, and how far a cone's middle is from the
#: equator at least, in degrees.
_POLAR, _TROPICAL = 78.0, 18.0
#: How far in from the south and the north of a place a cone's two parallels are, as a share of it.
_IN = 1 / 6
#: How far from its middle a map of a continent may go to fill a wide sheet, in degrees of the Earth.
_REACH = 150.0
#: The most points of a piece that are measured from.
_ENOUGH = 400


def gathered(
    rings: Sequence[np.ndarray], asked: Sequence[Sequence[np.ndarray]] = ()
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """A place's outlines that lie together, from the largest on, and those that lie apart, as rings of vectors.

    An outline belongs when it is within 200 kilometres of one that does: the islands of Indonesia, one after another, and
    not Alaska.

    Args:
        rings: The outlines and holes of the place taken as one.
        asked: Those of each of the regions it is made of, when none is to be missing: the largest outline of each then belongs
            as well, and what is near it.
    """
    outlines = [ring for ring in rings if square_radians(degrees(ring)) > 0]
    outlines.sort(key=lambda ring: -square_radians(degrees(ring)))
    thin = [ring[:: max(len(ring) // _ENOUGH, 1)] for ring in outlines]
    middles = np.array([_unit(ring.mean(axis=0)) for ring in thin]).reshape(-1, 3)
    reach = np.array([_angle(ring, m).max() for ring, m in zip(thin, middles, strict=True)])
    near = NEAR_KM / EARTH_KM
    left = set(range(len(outlines)))
    for first in (0, *_pieces_of(asked, outlines)):
        waiting = [first] if first in left else []
        left.discard(first)
        while waiting:
            at = waiting.pop()
            apart = _angle(middles, middles[at]) - reach - reach[at]
            for n in [n for n in left if apart[n] < near]:
                if np.arccos(np.clip((thin[at] @ thin[n].T).max(), -1, 1)) < near:
                    left.discard(n)
                    waiting.append(n)
    ours = [ring for n, ring in enumerate(outlines) if n not in left]
    return ours, [outlines[n] for n in sorted(left)]


def _pieces_of(
    regions: Sequence[Sequence[np.ndarray]], outlines: Sequence[np.ndarray]
) -> list[int]:
    """The number of the outline that the largest piece of each region is in."""
    whose = {corner.tobytes(): n for n, ring in enumerate(outlines) for corner in ring}
    found = []
    for region in regions:
        largest = max(region, key=lambda ring: square_radians(degrees(ring)))
        shared = [whose[key] for key in (corner.tobytes() for corner in largest) if key in whose]
        # A piece with no shore has no corner in common with an outline, and is inside one.
        around = (n for n, ring in enumerate(outlines) if holds([ring], largest[0]))
        found.append(shared[0] if shared else next(around, 0))
    return found


def middle_of(places: np.ndarray) -> tuple[float, float]:
    """The longitude and latitude half way between the west and east and the south and north of some vectors.

    Places all round a pole have the pole for their middle.
    """
    about = degrees(_unit(places.mean(axis=0))[None])[0]
    lng, lat = degrees(places).T
    off = (lng - about[0] + 180) % 360 - 180
    if np.ptp(off) > 270:  # noqa: PLR2004 - most of the way round
        return (0.0, 90.0 if lat.mean() > 0 else -90.0)
    middle = about[0] + (off.min() + off.max()) / 2
    return (float((middle + 180) % 360 - 180), float((lat.min() + lat.max()) / 2))


def suited(places: np.ndarray, middle_lng: float = 0.0) -> GlobeProjection:
    """A projection that suits a stretch of the Earth, given vectors all round it; every one of them keeps areas.

    A country in the middle latitudes gets a cone, a continent or a country at the equator the plane that touches its
    middle, what lies round a pole the plane at the pole, and more than half the Earth an oval.

    Args:
        places: The vectors.
        middle_lng: The longitude down the middle of the oval, when the places go so far round that they have none of their own.
    """
    lng, lat = middle_of(places)
    all_round = abs(lat) == 90  # noqa: PLR2004 - a pole
    reach = float(np.degrees(_angle(places, vectors([(lng, lat)])[0]).max()))
    if abs(lat) > _POLAR:
        lng, lat = 0.0 if abs(lat) == 90 else lng, float(np.copysign(90, lat))  # noqa: PLR2004 - a pole
        reach = float(np.degrees(_angle(places, vectors([(lng, lat)])[0]).max()))
    if reach > _HALF_THE_EARTH:
        return EqualEarth(middle_lng if all_round else lng)
    south, north = degrees(places)[:, 1].min(), degrees(places)[:, 1].max()
    if abs(lat) > _TROPICAL and reach < _CONTINENT and abs(lat) < _POLAR and south * north > 0:
        deep = (north - south) * _IN
        return Conic(lng, (float(south + deep), float(north - deep)))
    return Azimuthal((lng, lat), reach_deg=_REACH)


def placed(box: Box, flat: np.ndarray, *, room: float) -> tuple[tuple[float, float], float]:
    """What of a plane is at the middle of a box that some of it fills, and how many pixels one of it is there.

    Args:
        box: The room there is, in full-size pixels.
        flat: The points that are to be in it.
        room: What is left round them, as a share of them.

    Raises:
        ValueError: When the box has no room in it.
    """
    left, top, right, bottom = box
    if not (left < right and top < bottom):
        raise ValueError(f"a panel's box is left, top, right, bottom, got {box}")
    low, high = flat.min(axis=0), flat.max(axis=0)
    wide, tall = np.maximum(high - low, 1e-9) * (1 + 2 * room)
    x, y = (low + high) / 2
    return (float(x), float(y)), float(min((right - left) / wide, (bottom - top) / tall))


def share_of(some: Sequence[np.ndarray], rings: Sequence[np.ndarray]) -> float:
    """How large some rings are beside all of them, 0 to 1."""
    part, whole = (sum(square_radians(degrees(ring)) for ring in given) for given in (some, rings))
    return part / whole


def _unit(vector: np.ndarray) -> np.ndarray:
    """A vector made 1 long; one that is nothing points to the north."""
    long = float(np.linalg.norm(vector))
    return vector / long if long > 1e-9 else np.array([0.0, 0.0, 1.0])  # noqa: PLR2004 - no direction


def _angle(points: np.ndarray, place: np.ndarray) -> np.ndarray:
    """How far some vectors are from one, in radians."""
    return np.arccos(np.clip(points @ place, -1, 1))
