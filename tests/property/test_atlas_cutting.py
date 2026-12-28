"""Cutting the Earth loses nothing: areas and lengths are what they were, wherever the cut is."""

from itertools import pairwise

import numpy as np
import pytest
from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

from pyntpot.atlas.cutting import cut_line, cut_shape
from pyntpot.atlas.edges import Seam
from pyntpot.atlas.projections import Azimuthal, EqualEarth
from pyntpot.atlas.sphere import along_great_circles, turned_from, vectors

from support.properties import UNTIMED

_LNG, _LAT = st.floats(-180, 180), st.floats(-85, 85)


def _star(lng: float, lat: float, reaches: list[float]) -> np.ndarray:
    """A ring round a place, as far from it each way as the numbers say, in degrees of the Earth."""
    away, way = np.radians(reaches), np.linspace(0, 2 * np.pi, len(reaches), endpoint=False)
    turned = np.stack(
        [np.cos(away), np.sin(away) * np.cos(way), np.sin(away) * np.sin(way)], axis=1
    )
    ring = turned_from(turned, (lng, lat))
    return along_great_circles(np.concatenate([ring, ring[:1]]), 1.0)[:-1]


def _flat_area(shapes: list[np.ndarray], projection: EqualEarth | Azimuthal) -> float:
    """The area of some shapes on a projection's plane, the holes taken off."""
    total = 0.0
    for shape in shapes:
        x, y = projection.plane(shape).T
        total += float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
    return total


@given(_LNG, _LAT, st.lists(st.floats(5, 40), min_size=5, max_size=12), _LNG)
@settings(UNTIMED, max_examples=60)
@example(0.0, 0.0, [5.0] * 5, 5.0)
def test_a_shape_cut_by_a_seam_keeps_its_area(
    lng: float, lat: float, reaches: list[float], middle: float
) -> None:
    """On an equal-area map the parts have the area that the ring has on the sphere, a pole inside it or not."""
    ring = _star(lng, lat, reaches)
    projection = EqualEarth(middle)
    flat = _flat_area(cut_shape([ring], projection.edge), projection)
    assert flat == pytest.approx(_area(ring), rel=2e-3)


def _area(ring: np.ndarray) -> float:
    """The area in a ring of vectors, as the fan of triangles about its own middle."""
    middle = ring.mean(axis=0) / np.linalg.norm(ring.mean(axis=0))
    after = np.roll(ring, -1, axis=0)
    top = np.cross(ring, after) @ middle
    bottom = 1 + (ring * after).sum(axis=1) + ring @ middle + after @ middle
    return float(2 * np.arctan2(top, bottom).sum())


@given(_LNG, _LAT, st.lists(st.floats(5, 40), min_size=5, max_size=12), _LNG, _LAT)
@settings(UNTIMED, max_examples=60)
def test_a_shape_and_the_rest_of_the_earth_fill_a_cap(
    lng: float, lat: float, reaches: list[float], over_lng: float, over_lat: float
) -> None:
    """What a map has of a shape and what it has of everything else are together the whole map, and neither is under 0."""
    ring = _star(lng, lat, reaches)
    projection = Azimuthal((over_lng, over_lat), reach_deg=80)
    inside = _flat_area(cut_shape([ring], projection.edge), projection)
    outside = _flat_area(cut_shape([ring[::-1]], projection.edge), projection)
    whole = _flat_area([projection.edge.border(0.0, projection.edge.round)[:-1]], projection)
    assert inside + outside == pytest.approx(whole, rel=2e-3)
    assert min(inside, outside) >= -2e-3 * whole


@given(st.lists(st.tuples(_LNG, _LAT), min_size=2, max_size=8), _LNG)
@example([(0.0, 0.0), (179.0, 68.5)], 0.0)
@settings(UNTIMED, max_examples=60)
def test_a_line_cut_by_a_seam_keeps_its_length(
    places: list[tuple[float, float]], middle: float
) -> None:
    """The pieces are together as long as the line and its detours over a pole, and none of them runs across the whole map.

    A line that passes within half a degree of a pole, as the example does at 0.39, is taken over it.
    """
    edge, points = EqualEarth(middle).edge, vectors(places)
    # Two places opposite one another have no shortest way between them.
    assume((np.linalg.norm(points[:-1] + points[1:], axis=1) > 1e-6).all())
    line = along_great_circles(points, 1.0)
    pieces = cut_line(line, edge)
    assert sum(_length(edge.unturned(piece)) for piece in pieces) == pytest.approx(
        _length(line) + sum(_detours(pieces, edge)), abs=1e-6
    )
    for piece in pieces:
        far_from_a_pole = np.abs(piece[:, 1]) < np.radians(80)
        steps = np.abs(np.diff(piece[:, 0]))[far_from_a_pole[:-1] & far_from_a_pole[1:]]
        assert (steps < np.radians(7)).all()


def test_a_line_near_a_pole_is_drawn_over_it_and_is_little_longer() -> None:
    """From (0, 0) to (179, 68.5) the one detour is of 0.28 degrees, and all else of the line is there to its last place."""
    edge = EqualEarth(0).edge
    line = along_great_circles(vectors([(0, 0), (179, 68.5)]), 1.0)
    before, after = cut_line(line, edge)
    (detour,) = _detours([before, after], edge)
    assert np.degrees(detour) == pytest.approx(0.2793, abs=1e-4)
    kept = edge.unturned(np.concatenate([before[:-1], after[1:]]))
    assert kept == pytest.approx(line, abs=1e-12)


def _detours(pieces: list[np.ndarray], edge: Seam) -> list[float]:
    """How much longer the way is, between two pieces that meet at a pole, by the pole than past it."""
    out = []
    for before, after in pairwise(pieces):
        ends = np.abs([before[-1, 1], after[0, 1]])
        if ends.min() == np.pi / 2:
            past = edge.unturned(np.stack([before[-2], after[1]]))
            by_it = edge.unturned(np.stack([before[-2], before[-1], after[1]]))
            out.append(_length(by_it) - _length(past))
    # Two sides of a triangle about the pole whose third is a step of one degree, seen from the pole as over 100.
    assert all(-1e-9 < each < np.radians(0.31) for each in out)
    return out


def _length(line: np.ndarray) -> float:
    """How long a line of vectors is, in radians."""
    return float(
        np.arctan2(
            np.linalg.norm(np.cross(line[:-1], line[1:]), axis=1),
            (line[:-1] * line[1:]).sum(axis=1),
        ).sum()
    )
