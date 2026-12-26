"""`Track` and `BoundingBox`: the GPX read, the validators and the margin box."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from pyntpot.maps.track import BoundingBox, Track

from support.paths import FIXTURE_DIR

GPX = FIXTURE_DIR / "track.gpx"

TIMED_GPX = """<?xml version="1.0" encoding="UTF-8"?>
<gpx version="{version}" creator="test" xmlns="http://www.topografix.com/GPX/{path}">
  <trk><name>Loughrigg Terrace</name><trkseg>
    <trkpt lat="54.4450" lon="-3.0000"><ele>10.0</ele><time>2024-05-01T08:00:00+00:00</time></trkpt>
    <trkpt lat="54.4460" lon="-3.0010"><ele>12.5</ele><time>2024-05-01T08:00:05Z</time></trkpt>
    <trkpt lat="54.4470" lon="-3.0020"><ele>15.0</ele><time>2024-05-01T08:00:12+00:00</time></trkpt>
  </trkseg></trk>
</gpx>
"""


def _write(tmp_path: Path, version: str, path: str) -> Path:
    """Write the three-point timed GPX in one namespace version."""
    target = tmp_path / "loughrigg.gpx"
    target.write_text(TIMED_GPX.format(version=version, path=path))
    return target


class TestFixtureTrack:
    """The Ambleside fixture read through `from_gpx`."""

    def test_reads_every_point_without_time(self) -> None:
        """The fixture has 460 points and no time or elevation."""
        track = Track.from_gpx(GPX)
        assert len(track.lat) == len(track.lng) == 460
        assert track.time is None
        assert track.ele is None

    def test_first_point_is_pinned(self) -> None:
        """The first point is the pinned coordinate pair."""
        track = Track.from_gpx(GPX)
        assert (track.lat[0], track.lng[0]) == (54.431118, -2.964864)

    @pytest.mark.parametrize(
        ("margin", "expected"),
        [
            (0.0, (54.431018, -3.01554, 54.445784, -2.963174)),
            (100.0, (54.430113, -3.017085, 54.446689, -2.961629)),
        ],
        ids=["none", "100m"],
    )
    def test_bounding_box_is_pinned(
        self, margin: float, expected: tuple[float, float, float, float]
    ) -> None:
        """The box equals the pinned tuple to a millionth of a degree."""
        box = Track.from_gpx(GPX).bounding_box(margin)
        assert isinstance(box, BoundingBox)
        assert tuple(box) == pytest.approx(expected, abs=1e-6)

    def test_box_fields_are_named(self) -> None:
        """The box unpacks as south, west, north, east."""
        box = Track.from_gpx(GPX).bounding_box(1500.0)
        assert (box.south, box.west, box.north, box.east) == tuple(box)
        assert box.south < box.north
        assert box.west < box.east


class TestTimedTrack:
    """A synthetic GPX with elevation and time."""

    @pytest.mark.parametrize(
        ("version", "path"), [("1.1", "1/1"), ("1.0", "1/0")], ids=["gpx-1.1", "gpx-1.0"]
    )
    def test_time_is_seconds_from_first_point(
        self, tmp_path: Path, version: str, path: str
    ) -> None:
        """Both namespaces give times in seconds from the first point."""
        track = Track.from_gpx(_write(tmp_path, version, path))
        assert track.time == (0.0, 5.0, 12.0)
        assert track.ele == (10.0, 12.5, 15.0)

    def test_partial_time_is_dropped(self, tmp_path: Path) -> None:
        """A point without time makes the whole time series absent."""
        target = _write(tmp_path, "1.1", "1/1")
        text = target.read_text().replace("<time>2024-05-01T08:00:05Z</time>", "")
        target.write_text(text)
        track = Track.from_gpx(target)
        assert track.time is None
        assert track.ele == (10.0, 12.5, 15.0)


class TestValidation:
    """The model's validators."""

    def test_mismatched_lengths_raise(self) -> None:
        """Latitudes and longitudes of different lengths are rejected."""
        with pytest.raises(ValidationError):
            Track(lat=(54.43, 54.44, 54.45), lng=(-3.00, -3.01))

    @pytest.mark.parametrize("field", ["ele", "time"])
    def test_mismatched_optional_series_raise(self, field: str) -> None:
        """An elevation or time series of the wrong length is rejected."""
        with pytest.raises(ValidationError):
            Track(lat=(54.44, 54.45), lng=(-3.00, -3.01), **{field: (1.0,)})

    def test_single_point_raises(self) -> None:
        """A track needs at least two points."""
        with pytest.raises(ValidationError):
            Track(lat=(54.445,), lng=(-3.00,))

    @pytest.mark.parametrize("bad", [90.5, -91.0], ids=["above", "below"])
    def test_latitude_out_of_range_raises(self, bad: float) -> None:
        """A latitude outside [-90, 90] is rejected."""
        with pytest.raises(ValidationError):
            Track(lat=(54.445, bad), lng=(-3.00, -3.01))

    def test_is_frozen(self) -> None:
        """A track is immutable, so it hashes."""
        track = Track(lat=(54.44, 54.45), lng=(-3.00, -3.01))
        assert hash(track) == hash(Track(lat=(54.44, 54.45), lng=(-3.00, -3.01)))
