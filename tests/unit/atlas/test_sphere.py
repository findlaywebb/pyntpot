"""The round Earth: the shortest ways, what a ring holds, and the area in it."""

import numpy as np
import pytest

from pyntpot.atlas.sphere import (
    EARTH_KM,
    along_degrees,
    along_great_circles,
    degrees,
    holds,
    square_radians,
    turned_from,
    turned_to,
    vectors,
)


def _box(west: float, south: float, east: float, north: float) -> np.ndarray:
    """The outline of a box of degrees, anticlockwise, with a point at every degree."""
    corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    return along_degrees(np.array(corners, np.float64), 1.0)[:-1]


def test_a_place_is_its_vector_and_back() -> None:
    """Longitude first; the prime meridian is x, 90 east is y and the North Pole is z."""
    assert vectors([(0, 0), (90, 0), (0, 90)]) == pytest.approx(np.eye(3))
    assert degrees(vectors([(-70, 40)])) == pytest.approx(np.array([[-70, 40]]))


def test_a_place_brought_to_the_front_has_its_north_up() -> None:
    """The place itself is straight ahead, a place north of it above, and it turns back."""
    points = vectors([(30, 50), (30, 60), (40, 50)])
    here, north, east = turned_to(points, (30, 50))
    assert here == pytest.approx([1, 0, 0])
    assert (north[1], north[2] > 0) == (pytest.approx(0), True)
    assert east[1] > 0
    assert turned_from(turned_to(points, (30, 50)), (30, 50)) == pytest.approx(points)


def test_the_shortest_way_between_two_far_places_goes_over_the_north() -> None:
    """London to Tokyo passes 71 degrees north, and no two points of it are more than a step apart."""
    way = along_great_circles(vectors([(0, 51), (140, 36)]), 2.0)
    assert degrees(way)[:, 1].max() == pytest.approx(70.85, abs=0.02)
    steps = np.degrees(np.arccos((way[:-1] * way[1:]).sum(axis=1)))
    assert steps.max() <= 2.0 + 1e-9
    assert steps.min() == pytest.approx(steps.max())


def test_two_places_that_are_one_or_opposite_make_no_number_that_is_not_one() -> None:
    """Neither has a single shortest way, and both come back with their own two ends."""
    for ends in ([(0, 0), (0, 0)], [(0, 0), (180, 0)]):
        way = along_great_circles(vectors(ends), 5.0)
        assert np.isfinite(way).all()
        assert way[[0, -1]] == pytest.approx(vectors(ends))


def test_a_ring_holds_what_is_on_its_left() -> None:
    """The same ring run the other way holds the rest of the Earth."""
    ring = vectors(_box(0, 40, 20, 60))
    inside, outside, behind = vectors([(10, 50), (30, 50), (-170, -50)])
    assert [holds([ring], place) for place in (inside, outside, behind)] == [True, False, False]
    assert [holds([ring[::-1]], place) for place in (inside, outside, behind)] == [
        False,
        True,
        True,
    ]


@pytest.mark.parametrize("off_deg", [0.0, 1e-9, 0.001, 0.1], ids=str)
@pytest.mark.parametrize("step_deg", [1.0, 30.0], ids=["many-points", "corners-only"])
@pytest.mark.parametrize("lat", [0.0, 5.0], ids=["by-a-side", "by-a-corner"])
def test_a_ring_that_passes_the_place_opposite_does_not_hold_the_place(
    off_deg: float, step_deg: float, lat: float
) -> None:
    """However near its edge comes to the other end of the Earth's axis through a place, the place is outside it."""
    corners = np.array([(5, -5), (15, -5), (15, 5), (5, 5), (5, -5)], np.float64)
    ring = vectors(along_degrees(corners, step_deg)[:-1])
    opposite = vectors([(5 - off_deg, lat)])[0]
    assert not holds([ring], -opposite)
    assert holds([ring[::-1]], -opposite)


def test_a_place_a_hair_inside_a_ring_s_corner_is_in_it() -> None:
    """A tenth of a millimetre on the Earth from a corner is still on one side of it or the other."""
    ring = vectors(_box(5, 0, 15, 10))
    hair = 1e-9
    assert holds([ring], vectors([(5 + hair, hair)])[0])
    assert not holds([ring], vectors([(5 - hair, hair)])[0])


def test_a_shape_with_a_hole_does_not_hold_what_is_in_the_hole() -> None:
    """Every ring has the place on its left, or it is outside."""
    rings = [vectors(_box(0, 40, 20, 60)), vectors(_box(8, 48, 12, 52)[::-1])]
    assert holds(rings, vectors([(4, 44)])[0])
    assert not holds(rings, vectors([(10, 50)])[0])


def test_an_island_in_a_lake_in_a_country_is_in_it() -> None:
    """Outlines and holes may lie in one another, and two outlines beside each other each hold their own."""
    land, lake, island, beside = (
        _box(0, 40, 20, 60),
        _box(4, 44, 16, 56)[::-1],
        _box(8, 48, 12, 52),
        _box(30, 40, 40, 50),
    )
    rings = [vectors(ring) for ring in (land, lake, island, beside)]
    held = [
        holds(rings, place) for place in vectors([(2, 42), (6, 46), (10, 50), (35, 45), (25, 45)])
    ]
    assert held == [True, False, True, True, False]


def test_an_area_is_the_sphere_s_own() -> None:
    """A box of degrees is its longitudes by the difference of the sines; a hole is under nothing."""
    exact = np.radians(20) * (np.sin(np.radians(60)) - np.sin(np.radians(40)))
    assert square_radians(_box(0, 40, 20, 60)) == pytest.approx(exact, rel=1e-4)
    assert square_radians(_box(0, 40, 20, 60)[::-1]) == pytest.approx(-exact, rel=1e-4)


@pytest.mark.parametrize("lat", [-70, 70], ids=["south", "north"])
def test_a_ring_round_a_pole_is_measured_to_the_pole(lat: float) -> None:
    """Its area is that of the cap: 15.4 million square kilometres past 70 degrees."""
    lng = np.arange(0.0, 360.0) * (1 if lat > 0 else -1)
    area = square_radians(np.stack([lng, np.full(360, float(lat))], axis=1)) * EARTH_KM**2
    assert area == pytest.approx(2 * np.pi * (1 - np.sin(np.radians(70))) * EARTH_KM**2, rel=1e-6)
