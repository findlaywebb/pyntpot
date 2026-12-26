"""Two fixtures as the candidates read them: Ambleside, and a stretch of Skye that passes villages."""

from pathlib import Path
from typing import NamedTuple

import pytest

from pyntpot.maps.basemap import Line
from pyntpot.maps.projection import Projection, track_projection
from pyntpot.maps.providers.payload import FeaturePayload
from pyntpot.maps.track import Track

from support.paths import FIXTURE_DIR, FIXTURES, KEY, SKYE_KEY

#: The stretch of the Skye track read, from beside Lusa: about 40 km past eighteen settlements.
SKYE_STRETCH = slice(46, 446)


class Route(NamedTuple):
    """A fixture's track, its projection and line, and its cached features payload."""

    track: Track
    projection: Projection
    line: Line
    payload: FeaturePayload


@pytest.fixture(scope="module")
def ambleside() -> Route:
    """The parsed Ambleside fixture, built once per module: it is never mutated."""
    return _route(Track.from_gpx(FIXTURE_DIR / "track.gpx"), FIXTURE_DIR / f"overpass-{KEY}.json")


@pytest.fixture(scope="module")
def skye() -> Route:
    """`SKYE_STRETCH` of the Skye fixture, built once per module: it is never mutated."""
    whole = Track.from_gpx(FIXTURES / "skye" / "track.gpx")
    track = Track(lat=whole.lat[SKYE_STRETCH], lng=whole.lng[SKYE_STRETCH])
    return _route(track, FIXTURES / "skye" / f"overpass-{SKYE_KEY}.json")


def _route(track: Track, payload: Path) -> Route:
    """A track with its projection and line, beside the features payload read from a file."""
    projection, pts = track_projection(list(track.lat), list(track.lng))
    return Route(track, projection, tuple(pts), FeaturePayload.from_json(payload.read_text()))
