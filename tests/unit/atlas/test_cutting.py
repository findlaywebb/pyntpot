"""Lines and shapes cut where the globe is: across 180 degrees, round a pole, and at the limb."""

import math

import numpy as np
import pytest

from pyntpot.atlas.cutting import cut_line, cut_shape
from pyntpot.atlas.edges import Cap, Seam
from pyntpot.atlas.sphere import along_degrees, along_great_circles, vectors

GREENWICH, PACIFIC = Seam(0), Seam(180)


def _ring(*corners: tuple[float, float], hole: bool = False) -> np.ndarray:
    """An outline through some corners as vectors, with points along its sides; or, run backwards, a hole."""
    places = along_degrees(np.array([*corners, corners[0]], np.float64), 1.0)[:-1]
    return vectors(places[::-1] if hole else places)


def _box(west: float, south: float, east: float, north: float, *, hole: bool = False) -> np.ndarray:
    """The outline of a box of degrees."""
    return _ring((west, south), (east, south), (east, north), (west, north), hole=hole)


#: A coast at 70 degrees south, all the way round, with the pole on its left.
ICE = vectors(np.stack([-np.arange(0.5, 360), np.full(360, -70.0)], axis=1))


def _area(ring: np.ndarray) -> float:
    """The area in a ring turned as an edge is, in square degrees of its own longitudes and latitudes."""
    x, y = np.degrees(ring).T
    return float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def _extent(ring: np.ndarray) -> list[float]:
    """A ring's west, south, east and north about its edge's middle, to a millionth of a degree."""
    return [round(float(v), 6) + 0.0 for v in np.degrees([*ring.min(axis=0), *ring.max(axis=0)])]


class TestAcrossTheSeam:
    """A country that lies on both sides of the cut, as Fiji and Chukotka do."""

    def test_a_shape_is_two_that_meet_the_cut_at_one_latitude(self) -> None:
        """Each half has its own part of the area, and goes exactly to the edge."""
        halves = cut_shape([_box(170, -20, 200, -10)], GREENWICH)
        assert sorted(map(_extent, halves)) == [[-180, -20, -160, -10], [170, -20, 180, -10]]
        assert sorted(map(_area, halves)) == pytest.approx([100, 200])

    def test_a_map_with_another_middle_has_it_whole(self) -> None:
        """Nothing is left of the cut when it is made somewhere else."""
        (whole,) = cut_shape([_box(170, -20, 200, -10)], PACIFIC)
        assert _extent(whole) == [-10, -20, 20, -10]

    def test_a_line_is_two_and_not_one_over_the_whole_map(self) -> None:
        """The first ends at the east edge where the second begins at the west."""
        first, second = cut_line(vectors([(178, 0), (179, 10), (-179, 20), (-178, 30)]), GREENWICH)
        assert math.degrees(first[-1, 0]) == pytest.approx(180)
        assert math.degrees(second[0, 0]) == pytest.approx(-180)
        assert first[-1, 1] == pytest.approx(second[0, 1])
        assert np.degrees(first[-1, 1]) == pytest.approx(15, abs=0.3)

    def test_a_hole_across_the_cut_is_open_on_both_sides(self) -> None:
        """A lake that the cut goes through is a bay of each half, and no hole is left."""
        halves = cut_shape([_box(170, 0, 190, 20), _box(175, 5, 185, 15, hole=True)], GREENWICH)
        assert sorted(map(_area, halves)) == pytest.approx([150, 150])

    def test_a_hole_on_one_side_stays_a_hole(self) -> None:
        """It runs the other way round, so that whoever fills it knows it for one."""
        found = cut_shape([_box(170, 0, 190, 20), _box(172, 5, 176, 15, hole=True)], GREENWICH)
        assert sorted(map(_area, found)) == pytest.approx([-40, 200, 200])

    def test_a_point_exactly_on_the_cut_is_cut_once(self) -> None:
        """A corner at 180 degrees leaves no scrap and no gap."""
        shape = _ring((170, 0), (180, -5), (190, 0), (180, 5))
        assert sorted(map(_area, cut_shape([shape], GREENWICH))) == pytest.approx([50, 50])


class TestRoundAPole:
    """A country that holds a pole, as Antarctica does."""

    def test_it_goes_down_to_the_edge_and_along_it(self) -> None:
        """The shape is a strip over the foot of the map, as deep as the coast is north of the pole."""
        (strip,) = cut_shape([ICE], GREENWICH)
        assert _extent(strip) == [-180, -90, 180, -70]
        assert _area(strip) == pytest.approx(360 * 20)

    def test_its_coast_is_the_coast_alone(self) -> None:
        """The line of the same ring has no point south of the coast, so the edge is never inked."""
        pieces = cut_line(np.concatenate([ICE, ICE[:1]]), GREENWICH)
        assert min(piece[:, 1].min() for piece in pieces) == pytest.approx(
            math.radians(-70), abs=2e-5
        )
        assert sum(np.ptp(piece[:, 0]) for piece in pieces) == pytest.approx(2 * math.pi)

    def test_on_a_map_about_the_pole_it_is_one_ring(self) -> None:
        """Nothing cuts it there."""
        (whole,) = cut_shape([ICE], Cap((0, -90), 60))
        assert len(whole) == 360

    def test_a_way_over_it_is_cut_there(self) -> None:
        """Each piece ends at the pole on its own meridian, so that nothing is inked along the pole's edge."""
        way = along_great_circles(vectors([(-30, 50), (150, 50)]), 1.0)
        up, down = cut_line(way, GREENWICH)
        assert np.degrees(up[[0, -1]]) == pytest.approx(np.array([[-30, 50], [-30, 90]]))
        assert np.degrees(down[[0, -1]]) == pytest.approx(np.array([[150, 90], [150, 50]]))
        assert np.abs(np.diff(np.concatenate([up, down])[:, 0])).max() == pytest.approx(math.pi)

    def test_a_way_past_it_is_whole(self) -> None:
        """Five degrees from the pole is near it and not over it."""
        way = along_great_circles(vectors([(-30, 80), (100, 85)]), 1.0)
        assert len(cut_line(way, GREENWICH)) == 1


class TestAtTheLimb:
    """What lies half round the far side of a globe."""

    def test_half_a_shape_is_closed_along_the_limb(self) -> None:
        """What is left ends where the sight of it does, and the edge is an arc and no chord."""
        (seen,) = cut_shape([_box(70, -10, 110, 10)], Cap((0, 0), 90))
        assert _extent(seen) == [70, -10, 90, 10]
        assert _area(seen) == pytest.approx(400)

    def test_what_is_behind_is_not_there(self) -> None:
        """Neither as a shape nor as a line."""
        behind = _box(170, -10, 190, 10)
        assert cut_shape([behind], Cap((0, 0), 90)) == []
        assert cut_line(behind, Cap((0, 0), 90)) == []

    def test_a_shape_that_reaches_in_twice_is_two(self) -> None:
        """The two ends of a horseshoe come round the limb and are not joined by a line over the map."""
        horseshoe = _ring(
            (80, -20), (100, -20), (100, 20), (80, 20), (80, 10), (95, 10), (95, -10), (80, -10)
        )
        ends = cut_shape([horseshoe], Cap((0, 0), 90))
        assert sorted(map(_extent, ends)) == [[80, -20, 90, -10], [80, 10, 90, 20]]

    def test_a_country_larger_than_the_map_covers_it(self) -> None:
        """A map all inside a country has no coast on it, and is all land."""
        (whole,) = cut_shape([_box(-60, -60, 60, 60)], Cap((0, 0), 5))
        assert np.degrees(np.hypot(*whole.T)) == pytest.approx(5, abs=0.02)

    def test_a_corner_on_the_limb_leaves_no_scrap(self) -> None:
        """A shape that has a corner on it, or a side along it, is whole when it is on this side and gone when not."""
        limb = Cap((0, 0), 90)
        near, far = (
            _ring((90, 0), (80, 10), (70, 0), (80, -10)),
            _ring((90, 0), (100, -10), (110, 0), (100, 10)),
        )
        assert [_area(ring) for ring in cut_shape([near], limb)] == pytest.approx([200])
        assert sum(_area(ring) for ring in cut_shape([far], limb)) == pytest.approx(0, abs=0.01)
        assert sum(map(_area, cut_shape([_box(70, -10, 90, 10)], limb))) == pytest.approx(400)

    def test_a_line_that_comes_back_is_two(self) -> None:
        """A way out over the limb and home again has a piece at each end."""
        assert len(cut_line(_ring((80, 0), (100, 0), (100, 30), (80, 30)), Cap((0, 0), 90))) == 2


@pytest.mark.parametrize(
    "edge", [GREENWICH, PACIFIC, Cap((10, 50), 90)], ids=["seam", "moved", "globe"]
)
def test_the_earth_less_its_land_is_a_sea(edge: Seam | Cap) -> None:
    """Holes with no outline are cut out of the whole map."""
    land = [_box(0, 40, 20, 60, hole=True), _box(-60, 0, -50, 10, hole=True)]
    found = sorted(map(_area, cut_shape(land, edge)))
    whole = _area(edge.border(0.0, edge.round))
    assert len(found) == 3
    assert found[-1] == pytest.approx(whole)
    assert found[0] < found[1] < 0


def test_two_that_touch_at_the_edge_are_each_closed() -> None:
    """One outline that meets the cut at a single point twice still comes back as whole shapes."""
    shape = _ring((170, 0), (180, 10), (190, 0), (190, 20), (180, 10), (170, 20))
    assert sorted(map(_area, cut_shape([shape], GREENWICH))) == pytest.approx([100, 100])
