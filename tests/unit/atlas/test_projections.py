"""Globe projections: published values, what each undoes, and what each keeps."""

import math

import numpy as np
import pytest

from pyntpot.atlas.projections import Azimuthal, Conic, EqualEarth, Globe, GlobeProjection, Mercator
from pyntpot.atlas.sphere import vectors

EVERY = {
    "equal-earth": EqualEarth(20),
    "azimuthal": Azimuthal((20, 5)),
    "polar": Azimuthal((0, -90), reach_deg=40),
    "conic": Conic(-96, (29.5, 45.5)),
    "southern-conic": Conic(134, (-18, -36)),
    "mercator": Mercator(-160),
    "globe": Globe((-19, 65)),
}
EQUAL_AREA = ["equal-earth", "azimuthal", "polar", "conic", "southern-conic"]


def _at(projection: GlobeProjection, *places: tuple[float, float]) -> np.ndarray:
    """Where longitudes and latitudes fall on a projection's plane."""
    return projection.plane(projection.edge.turned(vectors(places)))


def _around(name: str, count: int = 60) -> np.ndarray:
    """Places spread over what a projection shows, turned as its edge is, and clear of the edge."""
    edge = EVERY[name].edge
    rng = np.random.default_rng(7)
    sphere = rng.normal(size=(4000, 3))
    sphere /= np.linalg.norm(sphere, axis=1)[:, None]
    turned = edge.turned(sphere[edge.has(sphere)])
    return turned[(np.abs(turned) < (3.0, 1.45)).all(axis=1)][:count]


def test_the_conic_agrees_with_its_published_example() -> None:
    """Snyder's worked example of 1987 for Albers: 35 N 75 W, measured from 23 N 96 W."""
    place, origin = _at(Conic(-96, (29.5, 45.5)), (-75, 35), (-96, 23))
    assert place - origin == pytest.approx([0.2952720, 0.2416774], abs=5e-7)


def test_the_azimuthal_agrees_with_its_published_example() -> None:
    """Snyder's for Lambert's, on a globe of radius 3: 20 S 100 E from 40 N 100 W."""
    place = 3 * _at(Azimuthal((-100, 40), reach_deg=179), (100, -20))[0]
    assert place == pytest.approx([-4.2339303, 4.0257775], abs=5e-7)


def test_the_globe_agrees_with_its_published_example() -> None:
    """Snyder's for the orthographic: 30 N 110 W from 40 N 100 W."""
    assert _at(Globe((-100, 40)), (-110, 30))[0] == pytest.approx(
        [-0.1503837, -0.1651911], abs=5e-7
    )


def test_mercator_agrees_with_its_published_example() -> None:
    """Snyder's: 35 N 75 W with 180 degrees down the middle."""
    assert _at(Mercator(180), (-75, 35))[0] == pytest.approx([1.8325957, 0.6528366], abs=5e-7)


def test_the_equal_earth_is_as_wide_and_as_tall_as_published() -> None:
    """The equator is 2.7066 and the middle meridian 1.3174 each way, and a pole is a line 0.59247 as long."""
    east, north, corner = _at(EqualEarth(), (180, 0), (0, 90), (180, 90))
    assert east == pytest.approx([2.7066300, 0], abs=5e-7)
    assert north == pytest.approx([0, 1.3173628], abs=5e-7)
    assert corner[0] / east[0] == pytest.approx(0.59247, abs=5e-6)


@pytest.mark.parametrize("name", EVERY, ids=list(EVERY))
def test_a_place_is_read_back_off_the_plane(name: str) -> None:
    """`globe` undoes `plane`."""
    turned = _around(name)
    back = EVERY[name].globe(EVERY[name].plane(turned))
    assert back == pytest.approx(turned, abs=1e-8)


@pytest.mark.parametrize("name", EVERY, ids=list(EVERY))
def test_a_place_off_the_map_is_nowhere(name: str) -> None:
    """A point of the plane outside the projection is no longitude and latitude."""
    assert np.isnan(EVERY[name].globe(np.array([[9.0, 0.1]]))).all()


def _jacobian(name: str) -> tuple[np.ndarray, np.ndarray]:
    """How far a step east and a step north of one length take places on a projection's plane."""
    turned, step = _around(name), 1e-6
    aside, above = np.array([step, 0]), np.array([0, step])
    plane = EVERY[name].plane
    wide = np.cos(turned[:, 1])[:, None]
    east = (plane(turned + aside) - plane(turned - aside)) / (2 * step) / wide
    north = (plane(turned + above) - plane(turned - above)) / (2 * step)
    return east, north


@pytest.mark.parametrize("name", EQUAL_AREA)
def test_an_area_is_kept(name: str) -> None:
    """A small square of the Earth is as large on the plane, wherever it is."""
    east, north = _jacobian(name)
    assert east[:, 0] * north[:, 1] - east[:, 1] * north[:, 0] == pytest.approx(1, abs=1e-6)


def test_mercator_keeps_an_angle() -> None:
    """East and north are square to each other and stretched alike, by the secant of the latitude."""
    east, north = _jacobian("mercator")
    stretch = 1 / np.cos(_around("mercator")[:, 1])
    assert (east * north).sum(axis=1) == pytest.approx(0, abs=1e-6)
    assert np.hypot(*east.T) == pytest.approx(stretch, rel=1e-6)
    assert np.hypot(*north.T) == pytest.approx(stretch, rel=1e-6)


def test_a_pole_on_mercator_is_far_and_not_nowhere() -> None:
    """A shape that reaches a pole runs far up the page and has no number that is not one."""
    (_, high), (_, low) = _at(Mercator(), (0, 90), (0, -90))
    assert high == -low == pytest.approx(math.log(math.tan(math.radians(89.95))))


def test_a_cone_that_balances_is_refused() -> None:
    """Two parallels as far north as south make a cylinder, and the message says what to use."""
    with pytest.raises(ValueError, match="use Azimuthal"):
        Conic(20, (-15, 15))


@pytest.mark.parametrize("reach", [0, 180, math.nan])
def test_a_reach_that_is_no_part_of_the_earth_is_refused(reach: float) -> None:
    """Nothing, the whole Earth and no number are none."""
    with pytest.raises(ValueError, match="reach_deg"):
        Azimuthal((0, 0), reach_deg=reach)
