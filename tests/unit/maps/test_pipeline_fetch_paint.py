"""`fetch` builds the fixture's basemap from the cache; `paint` paints it once and reuses it."""

import shutil
from pathlib import Path
from typing import NamedTuple

import pytest

from pyntpot.maps import pipeline
from pyntpot.maps.basemap import Basemap
from pyntpot.maps.cache import Cache
from pyntpot.maps.credit import Credit
from pyntpot.maps.pipeline import FetchError
from pyntpot.maps.plates import Plates
from pyntpot.maps.providers.base import (
    ElevationGrid,
    ProviderBudgetExceededError,
    ProviderError,
)
from pyntpot.maps.providers.payload import (
    FeatureMember,
    FeatureNode,
    FeaturePayload,
    FeatureRelation,
    FeatureWay,
)
from pyntpot.maps.style import Style
from pyntpot.maps.track import BoundingBox, Track

from support.basemaps import tiny_basemap, tiny_style
from support.paths import FIXTURE_DIR, KEY
from support.providers import OSM_CREDIT, SRTM_CREDIT, FixtureElevation, FixtureFeatures

#: The base hash of the regenerated golden `plates.json`; its first half moved with ADR 0062,
#: when the card's rivers were cut at the card's edge, and with ADR 0058, when streams were
#: kept whole and short loose strokes dropped.
GOLDEN_HASH = "90193bbb26f681bf-ebe16b5246aeb21f"

#: The first three points of the drawn route, taken once from the compose step.
FIRST_STRANDS = (
    (468.83826232262174, 230.07720613491287),
    (465.7273034215539, 230.82761680276627),
    (462.6976136283987, 231.82571027280628),
)


class Fetched(NamedTuple):
    """One fetch over a copy of the fixture, and the calls each provider saw."""

    cache: Cache
    basemap: Basemap
    feature_calls: tuple[str, ...]
    elevation_calls: tuple[str, ...]


class _VanishingElevation:
    """The fixture elevation grid, deleting the cached features before it answers."""

    def __init__(self, cache_dir: Path) -> None:
        """Wrap a fresh fixture provider over the cache directory it empties."""
        self._inner = FixtureElevation()
        self._cache_dir = cache_dir

    @property
    def id(self) -> str:
        """The wrapped provider's id."""
        return self._inner.id

    @property
    def credit(self) -> Credit:
        """The wrapped provider's credit."""
        return self._inner.credit

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Unlink every cached features payload, then answer from the fixture."""
        for path in self._cache_dir.glob("overpass-*.json"):
            path.unlink()
        return self._inner.grid(box, n)


class _CreditedElevation(FixtureElevation):
    """The fixture elevation grid under the fixture's id, owed another dataset's credit."""

    credit = Credit(
        text="Elevation: EU-DEM via a server of our own",
        url="https://www.opentopodata.org/datasets/eudem/",
        short="elevation: EU-DEM",
    )


class _FailingElevation:
    """An elevation provider under the fixture's id that cannot answer."""

    def __init__(self, error: ProviderError) -> None:
        """Keep the error every grid request raises."""
        self._error = error

    @property
    def id(self) -> str:
        """The fixture elevation provider's id."""
        return "opentopodata-srtm30m"

    @property
    def credit(self) -> Credit:
        """The fixture elevation provider's credit."""
        return SRTM_CREDIT

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Raise the kept error instead of answering."""
        raise self._error


@pytest.fixture(scope="module")
def track() -> Track:
    """The Lynmouth fixture track, parsed once."""
    return Track.from_gpx(FIXTURE_DIR / "track.gpx")


@pytest.fixture(scope="module")
def style() -> Style:
    """The packaged default style, read once."""
    return Style.default()


@pytest.fixture(scope="module")
def fetched(tmp_path_factory: pytest.TempPathFactory, track: Track, style: Style) -> Fetched:
    """The fixture fetched once over a copy of the fixture directory."""
    work = tmp_path_factory.mktemp("lynmouth")
    shutil.copytree(FIXTURE_DIR, work, dirs_exist_ok=True)
    cache = Cache(work)
    features, elevation = FixtureFeatures(), FixtureElevation()
    basemap = pipeline.fetch(track, cache, features, elevation, style)
    return Fetched(cache, basemap, tuple(features.calls), tuple(elevation.calls))


@pytest.fixture(scope="module")
def painted(fetched: Fetched, style: Style) -> Plates:
    """The fetched basemap painted once into the cache's plates directory for its key."""
    return pipeline.paint(fetched.basemap, style, fetched.cache.plates_dir(KEY))


class TestFetch:
    """`fetch` reads a filled cache without calling a provider."""

    def test_a_filled_cache_calls_no_provider(self, fetched: Fetched) -> None:
        """Over a copy of the fixture neither provider is called."""
        assert fetched.feature_calls == ()
        assert fetched.elevation_calls == ()

    def test_the_basemap_carries_the_pinned_roads(self, fetched: Fetched) -> None:
        """The fetched basemap holds the fixture box's pinned number of roads."""
        assert len(fetched.basemap.layers.roads) == 35

    def test_the_basemap_carries_both_credits(self, fetched: Fetched) -> None:
        """The basemap's credits are the feature and the elevation provider's, in that order."""
        assert fetched.basemap.credits == (OSM_CREDIT, SRTM_CREDIT)

    def test_the_elevation_source_line_is_the_providers_credit(self, fetched: Fetched) -> None:
        """The basemap's elevation source line is the elevation provider's credit text."""
        assert fetched.basemap.sources[1:] == ("Elevation: NASA SRTM via OpenTopoData",)

    def test_another_providers_elevation_is_not_sourced_to_srtm(
        self, track: Track, style: Style, tmp_path: Path
    ) -> None:
        """A provider owed another credit gives that credit's text as the elevation source line."""
        shutil.copytree(FIXTURE_DIR, tmp_path, dirs_exist_ok=True)
        elevation = _CreditedElevation()
        basemap = pipeline.fetch(track, Cache(tmp_path), FixtureFeatures(), elevation, style)
        assert basemap.sources[1:] == ("Elevation: EU-DEM via a server of our own",)
        assert basemap.credits[1] == elevation.credit

    def test_the_basemap_carries_the_key_the_cache_made(
        self, fetched: Fetched, track: Track
    ) -> None:
        """The fetched basemap's key is the fixture's pinned key and the one the cache computes."""
        cache_key = fetched.cache.key(track, FixtureFeatures(), FixtureElevation())
        assert fetched.basemap.key == KEY == cache_key

    def test_the_basemap_carries_the_track_times(self, fetched: Fetched, track: Track) -> None:
        """The basemap's times are the track's, absent for the untimed fixture track."""
        assert fetched.basemap.track_time is None
        assert track.time is None

    def test_a_point_of_interest_is_marked_and_one_with_no_coordinates_is_dropped(
        self, fetched: Fetched, track: Track, style: Style
    ) -> None:
        """`points_of_interest` reach the basemap by name; a point with no coordinates does not."""
        points = (
            {"name": "Watersmeet", "lat": 51.230678, "lng": -3.828447, "symbol": "house"},
            {"name": "Countisbury"},
        )
        basemap = pipeline.fetch(
            track,
            fetched.cache,
            FixtureFeatures(),
            FixtureElevation(),
            style,
            points_of_interest=points,
        )
        assert [(p["n"], p["sym"]) for p in basemap.points_of_interest] == [("Watersmeet", "house")]
        assert fetched.basemap.points_of_interest == ()

    def test_features_gone_after_the_fetch_raise(
        self, track: Track, style: Style, tmp_path: Path
    ) -> None:
        """Features unlinked before the basemap is built raise `FetchError` naming key and path."""
        cache = Cache(tmp_path)
        with pytest.raises(FetchError) as caught:
            pipeline.fetch(track, cache, FixtureFeatures(), _VanishingElevation(tmp_path), style)
        message = str(caught.value)
        assert KEY in message
        assert str(cache.features_path(KEY)) in message

    @pytest.mark.parametrize(
        "error",
        [
            ProviderError("opentopodata-srtm30m said 'INVALID_REQUEST'"),
            ProviderBudgetExceededError("opentopodata-srtm30m: the budget of 1000 calls is spent"),
        ],
        ids=["provider-error", "budget-spent"],
    )
    def test_a_provider_that_cannot_answer_raises_fetch_error(
        self, error: ProviderError, track: Track, style: Style, tmp_path: Path
    ) -> None:
        """A provider that cannot answer makes `fetch` raise `FetchError` from the provider's error."""
        with pytest.raises(FetchError) as caught:
            pipeline.fetch(
                track, Cache(tmp_path), FixtureFeatures(), _FailingElevation(error), style
            )
        assert caught.value.__cause__ is error
        assert str(error) in str(caught.value)


@pytest.mark.golden
@pytest.mark.xdist_group("test_pipeline_fetch_paint")
class TestPaint:
    """`paint` writes the three plates once, with the route on the card beside them."""

    def test_three_plates_are_written(self, painted: Plates) -> None:
        """The paper, wash and pen plates are written in the plates directory."""
        assert set(painted.paths) == {"paper", "wash", "pen"}
        assert all(path.is_file() for path in painted.paths.values())

    def test_the_hash_is_the_golden_hash(self, painted: Plates) -> None:
        """The painted plates carry the regenerated golden's base hash."""
        assert painted.hash == GOLDEN_HASH

    def test_route_and_strands_have_a_point_per_track_point(self, painted: Plates) -> None:
        """`route_px` and `strands` each hold the fixture track's 400 points."""
        assert len(painted.route_px) == 400
        assert len(painted.strands) == 400

    def test_the_strands_start_where_the_compose_step_drew(self, painted: Plates) -> None:
        """The first three strand points equal the compose step's, within a micro-pixel."""
        want = [pytest.approx(point, abs=1e-6) for point in FIRST_STRANDS]
        assert list(painted.strands[:3]) == want

    def test_a_second_paint_repaints_nothing(
        self, painted: Plates, fetched: Fetched, style: Style
    ) -> None:
        """Painting the same basemap again writes no file and returns the same plates."""
        files = sorted(painted.directory.iterdir())
        before = [path.stat().st_mtime_ns for path in files]
        again = pipeline.paint(fetched.basemap, style, painted.directory)
        assert sorted(painted.directory.iterdir()) == files
        assert [path.stat().st_mtime_ns for path in files] == before
        assert again == painted


def test_a_lettering_only_style_change_leaves_the_base_key_and_the_plates_alone(tmp_path):
    """Changing the hand's seed keeps `base_key`, and `paint` repaints nothing."""
    style = tiny_style()
    basemap = tiny_basemap()
    first = pipeline.paint(basemap, style, tmp_path)
    stamps = {name: path.stat().st_mtime_ns for name, path in first.paths.items()}
    reseeded = tiny_style(label_seed=2)
    assert reseeded.lettering_digest() != style.lettering_digest()
    assert Cache.base_key(basemap, reseeded) == Cache.base_key(basemap, style)
    again = pipeline.paint(basemap, reseeded, tmp_path)
    assert {name: path.stat().st_mtime_ns for name, path in again.paths.items()} == stamps
    assert again.hash == first.hash


class _SurveyFeatures:
    """A features provider that builds its records by hand, with no Overpass JSON anywhere."""

    id = "hand-survey"
    credit = Credit(text="Surveyed on foot", url="https://example.org/", short="surveyed on foot")

    def __init__(self, track: Track) -> None:
        """Lay a road and a river beside the track, and a meadow round its start."""
        beside = tuple((lat + 2e-4, lng) for lat, lng in zip(track.lat, track.lng, strict=True))
        lat, lng = track.lat[0], track.lng[0]
        ring = (
            (lat - 2e-3, lng - 2e-3),
            (lat - 2e-3, lng + 2e-3),
            (lat + 2e-3, lng + 2e-3),
            (lat + 2e-3, lng - 2e-3),
            (lat - 2e-3, lng - 2e-3),
        )
        self.ground = FeaturePayload(
            elements=(
                FeatureWay(id=1, points=beside[:200], tags={"highway": "primary", "ref": "A39"}),
                FeatureWay(
                    id=2, points=beside[200:], tags={"waterway": "river", "name": "East Lyn"}
                ),
                FeatureNode(id=3, lat=lat, lon=lng, tags={"place": "village", "name": "Lynmouth"}),
            )
        )
        self.cover = FeaturePayload(
            elements=(
                FeatureRelation(
                    id=4,
                    members=(FeatureMember(points=ring[:3]), FeatureMember(points=ring[2:])),
                    tags={"landuse": "meadow"},
                ),
            )
        )

    def features(self, box: BoundingBox) -> FeaturePayload:
        """Return the hand-built ground, whatever the box."""
        del box
        return self.ground

    def landcover(self, box: BoundingBox) -> FeaturePayload:
        """Return the hand-built meadow, whatever the box."""
        del box
        return self.cover


def test_a_provider_of_hand_built_records_feeds_fetch(
    tmp_path: Path, track: Track, style: Style
) -> None:
    """Records built without Overpass JSON are cached as the payload's JSON and drawn into the basemap."""
    cache = Cache(tmp_path)
    survey = _SurveyFeatures(track)
    basemap = pipeline.fetch(track, cache, survey, FixtureElevation(), style)
    assert {(road.ref, road.highway) for road in basemap.layers.roads} == {("A39", "primary")}
    assert {river.name for river in basemap.layers.rivers} == {"East Lyn"}
    assert [len(rings) for rings in basemap.layers.cover.values()] == [1]
    key = cache.key(track, survey, FixtureElevation())
    assert cache.features_path(key).read_text() == survey.ground.to_json()
    assert cache.landcover_path(key).read_text() == survey.cover.to_json()
