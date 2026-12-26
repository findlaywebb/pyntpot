"""`Cache`: the key over box, margin and providers, the file names, and `ensure`'s order."""

import dataclasses
from pathlib import Path
from typing import override

import pytest

from pyntpot.letters.setting import Mark
from pyntpot.maps import FetchError
from pyntpot.maps.cache import (
    ELEVATION_SAMPLES,
    KEY_LENGTH,
    LANDCOVER_MARGIN_M,
    MARGIN_M,
    Cache,
    FetchMargins,
)
from pyntpot.maps.credit import Credit
from pyntpot.maps.providers.base import (
    Elevation,
    ElevationGrid,
    Features,
    ProviderBudgetExceededError,
    ProviderError,
)
from pyntpot.maps.providers.opentopodata import OpenTopoData
from pyntpot.maps.providers.overpass import OverpassFeatures
from pyntpot.maps.providers.payload import FeaturePayload
from pyntpot.maps.style import Style
from pyntpot.maps.track import BoundingBox, Track

from support.basemaps import tiny_basemap, tiny_style
from support.paths import FIXTURE_DIR, KEY
from support.providers import FixtureElevation, FixtureFeatures

#: The key the Ambleside track gets with the fixture providers at the default margin.
AMBLESIDE_KEY = "f0a137ce97afcb43"


@pytest.fixture(scope="module")
def track() -> Track:
    """The Ambleside fixture track, parsed once."""
    return Track.from_gpx(FIXTURE_DIR / "track.gpx")


class _MirrorFeatures(FixtureFeatures):
    """The fixture feature payloads under another provider's id."""

    id = "overpass-mirror"


class _OtherElevation(FixtureElevation):
    """The fixture elevation grid under another dataset's id."""

    id = "opentopodata-eudem25m"


class _FailingFeatures(FixtureFeatures):
    """The fixture feature payloads, except that one query raises a kept error."""

    def __init__(self, error: ProviderError, failing: str) -> None:
        """Keep the error and the query, `features` or `landcover`, that raises it."""
        super().__init__()
        self._error = error
        self._failing = failing

    @override
    def features(self, box: BoundingBox) -> FeaturePayload:
        """Raise the kept error if this query is the failing one, else answer from the fixture."""
        if self._failing == "features":
            raise self._error
        return super().features(box)

    @override
    def landcover(self, box: BoundingBox) -> FeaturePayload:
        """Raise the kept error if this query is the failing one, else answer from the fixture."""
        if self._failing == "landcover":
            raise self._error
        return super().landcover(box)


class _FailingElevation(FixtureElevation):
    """The fixture elevation provider, whose grid raises a kept error."""

    def __init__(self, error: ProviderError) -> None:
        """Keep the error the grid raises."""
        super().__init__()
        self._error = error

    @override
    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Raise the kept error instead of answering."""
        raise self._error


class _Recorder:
    """One shared record of provider calls and the cache files present at each."""

    def __init__(self, cache: Cache, key: str) -> None:
        """Watch the three payload paths of one key."""
        self.paths = {
            "features": cache.features_path(key),
            "landcover": cache.landcover_path(key),
            "elevation": cache.elevation_path(key),
        }
        self.calls: list[str] = []
        self.present: dict[str, tuple[str, ...]] = {}

    def note(self, call: str) -> None:
        """Record a call and which payload files exist when it is made."""
        self.calls.append(call)
        self.present[call] = tuple(name for name, path in self.paths.items() if path.exists())


class _RecordingFeatures:
    """Fixture feature payloads that report each call to a shared recorder."""

    def __init__(self, recorder: _Recorder) -> None:
        """Wrap a fresh fixture provider."""
        self._inner = FixtureFeatures()
        self._recorder = recorder

    @property
    def id(self) -> str:
        """The wrapped provider's id."""
        return self._inner.id

    @property
    def credit(self) -> Credit:
        """The wrapped provider's credit."""
        return self._inner.credit

    def features(self, box: BoundingBox) -> FeaturePayload:
        """Record the call, then answer from the fixture."""
        self._recorder.note("features")
        return self._inner.features(box)

    def landcover(self, box: BoundingBox) -> FeaturePayload:
        """Record the call, then answer from the fixture."""
        self._recorder.note("landcover")
        return self._inner.landcover(box)


class _RecordingElevation:
    """The fixture elevation grid, reporting each call to a shared recorder."""

    def __init__(self, recorder: _Recorder) -> None:
        """Wrap a fresh fixture provider."""
        self._inner = FixtureElevation()
        self._recorder = recorder

    @property
    def id(self) -> str:
        """The wrapped provider's id."""
        return self._inner.id

    @property
    def credit(self) -> Credit:
        """The wrapped provider's credit."""
        return self._inner.credit

    def grid(self, box: BoundingBox, n: int) -> ElevationGrid:
        """Record the call, then answer from the fixture."""
        self._recorder.note("elevation")
        return self._inner.grid(box, n)


class TestKey:
    """The key derives from the box, the margin and both provider ids only."""

    def test_ambleside_key_is_pinned(self, track: Track, tmp_path: Path) -> None:
        """The Ambleside track with the fixture providers keys to the pinned literal."""
        cache = Cache(tmp_path)
        assert cache.key(track, FixtureFeatures(), FixtureElevation()) == AMBLESIDE_KEY

    def test_shipped_providers_key_to_the_fixture_files(self, track: Track, tmp_path: Path) -> None:
        """The shipped Overpass and OpenTopoData providers give the key the fixture files carry."""
        features = OverpassFeatures("walker@example.org")
        elevation = OpenTopoData("walker@example.org")
        assert Cache(tmp_path).key(track, features, elevation) == AMBLESIDE_KEY == KEY

    @pytest.mark.parametrize(
        ("features", "elevation", "margin_m"),
        [
            (FixtureFeatures, FixtureElevation, 2000.0),
            (_MirrorFeatures, FixtureElevation, MARGIN_M),
            (FixtureFeatures, _OtherElevation, MARGIN_M),
        ],
        ids=["margin", "features-id", "elevation-id"],
    )
    def test_any_input_change_changes_the_key(
        self,
        track: Track,
        tmp_path: Path,
        features: type[FixtureFeatures],
        elevation: type[FixtureElevation],
        margin_m: float,
    ) -> None:
        """Changing the margin or either provider id gives a different key."""
        cache = Cache(tmp_path, FetchMargins(margin_m, max(margin_m, LANDCOVER_MARGIN_M)))
        changed = cache.key(track, features(), elevation())
        assert changed != AMBLESIDE_KEY


class TestLetteringKey:
    """The nib plate's key follows the marks, the base hash and the lettering digest."""

    MARKS = (
        Mark(pts=[(1.0, 2.0), (3.0, 4.0)], role="glyph", ink="label", size=14.0),
        Mark(pts=[(5.0, 6.0), (7.0, 8.0)], role="pin", ink="route", size=14.0),
    )

    def test_the_same_inputs_give_the_same_key(self) -> None:
        """Equal marks, base hash and style key alike, in the 16 hex characters kept."""
        style = Style.default()
        key = Cache.lettering_key(self.MARKS, "base", style)
        assert key == Cache.lettering_key(list(self.MARKS), "base", Style.default())
        assert len(key) == KEY_LENGTH

    def test_a_mark_moved_below_the_rounding_keeps_the_key(self) -> None:
        """A coordinate shifted by less than a thousandth of a pixel does not change the key."""
        style = Style.default()
        nudged = (Mark(pts=[(1.0001, 2.0), (3.0, 4.0)], size=14.0), self.MARKS[1])
        assert Cache.lettering_key(nudged, "base", style) == Cache.lettering_key(
            self.MARKS, "base", style
        )

    @pytest.mark.parametrize("field", ["pts", "ink", "pen"], ids=["point", "ink", "pen"])
    def test_any_drawn_field_of_a_mark_changes_the_key(self, field: str) -> None:
        """Moving a point, or changing a mark's ink or pen tilt, changes the key."""
        style = Style.default()
        first = self.MARKS[0]
        changed = {
            "pts": Mark(pts=[(1.0, 2.5), (3.0, 4.0)], size=14.0),
            "ink": Mark(pts=list(first.pts), ink="water", size=14.0),
            "pen": Mark(pts=list(first.pts), size=14.0, pen=0.2),
        }[field]
        assert Cache.lettering_key((changed, self.MARKS[1]), "base", style) != Cache.lettering_key(
            self.MARKS, "base", style
        )

    def test_the_base_hash_changes_the_key(self) -> None:
        """A repaint of the base plates changes the key of a plate drawn against them."""
        style = Style.default()
        assert Cache.lettering_key(self.MARKS, "one", style) != Cache.lettering_key(
            self.MARKS, "two", style
        )

    def test_the_lettering_digest_changes_the_key(self) -> None:
        """A lettering-only style change changes the key."""
        style = Style.default()
        other = style.model_copy(update={"hand": dataclasses.replace(style.hand, label_seed=9)})
        assert Cache.lettering_key(self.MARKS, "base", other) != Cache.lettering_key(
            self.MARKS, "base", style
        )


class TestPaths:
    """Payload and plate paths sit under the explicit directory."""

    def test_payload_names_are_pinned(self, tmp_path: Path) -> None:
        """The three payload paths use the pinned file names for the key."""
        cache = Cache(tmp_path)
        assert cache.features_path("k") == tmp_path / "overpass-k.json"
        assert cache.landcover_path("k") == tmp_path / "landcover-k.json"
        assert cache.elevation_path("k") == tmp_path / "elevation-k.json"

    def test_plates_dir_is_under_the_directory(self, tmp_path: Path) -> None:
        """The plates directory for a key is `plates/<key>` and is not created."""
        plates = Cache(tmp_path).plates_dir("k")
        assert plates == tmp_path / "plates" / "k"
        assert not plates.exists()

    @pytest.mark.parametrize(
        ("ours", "pinned"),
        [
            (MARGIN_M, 1500.0),
            (LANDCOVER_MARGIN_M, 2600.0),
            (ELEVATION_SAMPLES, 80),
        ],
        ids=["margin", "landcover-margin", "elevation-samples"],
    )
    def test_constants_are_pinned(self, ours: float, pinned: float) -> None:
        """The fetch constants equal their pinned values."""
        assert ours == pinned


class TestEnsure:
    """`ensure` fetches only what is missing, in a fixed order, writing as it goes."""

    def test_fills_an_empty_directory(self, track: Track, tmp_path: Path) -> None:
        """Into an empty directory each provider is called once and the files hold the fixture's payloads."""
        cache = Cache(tmp_path / "cache")
        features, elevation = FixtureFeatures(), FixtureElevation()
        key = cache.ensure(track, features, elevation)
        assert key == AMBLESIDE_KEY
        assert features.calls == ["features", "landcover"]
        assert elevation.calls == ["grid"]
        written = {
            cache.features_path(key): FIXTURE_DIR / f"overpass-{KEY}.json",
            cache.landcover_path(key): FIXTURE_DIR / f"landcover-{KEY}.json",
        }
        for ours, fixture in written.items():
            # A features file is the payload's own JSON, not the provider's reply.
            payload = FeaturePayload.from_json(fixture.read_text())
            assert ours.read_text() == payload.to_json(), ours.name
            assert FeaturePayload.from_json(ours.read_text()) == payload, ours.name
        # The committed elevation file ends in a newline the cache never writes.
        grid = (FIXTURE_DIR / f"elevation-{KEY}.json").read_bytes().removesuffix(b"\n")
        assert cache.elevation_path(key).read_bytes() == grid
        assert sorted(p.name for p in cache.directory.iterdir()) == sorted(
            [*(p.name for p in written), cache.elevation_path(key).name]
        )

    def test_second_ensure_calls_nothing(self, track: Track, tmp_path: Path) -> None:
        """A second `ensure` over a filled directory calls no provider."""
        cache = Cache(tmp_path)
        first = cache.ensure(track, FixtureFeatures(), FixtureElevation())
        features, elevation = FixtureFeatures(), FixtureElevation()
        assert cache.ensure(track, features, elevation) == first
        assert features.calls == []
        assert elevation.calls == []

    def test_order_and_writes_before_the_next_call(self, track: Track, tmp_path: Path) -> None:
        """Features, land cover, elevation in turn, each written before the next call."""
        cache = Cache(tmp_path)
        recorder = _Recorder(cache, AMBLESIDE_KEY)
        features: Features = _RecordingFeatures(recorder)
        elevation: Elevation = _RecordingElevation(recorder)
        assert cache.ensure(track, features, elevation) == AMBLESIDE_KEY
        assert recorder.calls == ["features", "landcover", "elevation"]
        assert recorder.present == {
            "features": (),
            "landcover": ("features",),
            "elevation": ("features", "landcover"),
        }

    @pytest.mark.parametrize(
        ("failing", "error"),
        [
            ("features", ProviderError("every Overpass endpoint refused the query")),
            (
                "landcover",
                ProviderBudgetExceededError("overpass: the budget of 100 queries is spent"),
            ),
            ("grid", ProviderError("opentopodata-srtm30m said 'INVALID_REQUEST'")),
            (
                "grid",
                ProviderBudgetExceededError(
                    "opentopodata-srtm30m: the budget of 1000 calls is spent"
                ),
            ),
        ],
        ids=["features-refused", "landcover-budget-spent", "grid-refused", "grid-budget-spent"],
    )
    def test_a_provider_that_cannot_answer_raises_fetch_error(
        self, track: Track, tmp_path: Path, failing: str, error: ProviderError
    ) -> None:
        """A provider that cannot answer makes `ensure` raise `FetchError` from the provider's error."""
        features: Features = (
            FixtureFeatures() if failing == "grid" else _FailingFeatures(error, failing)
        )
        elevation: Elevation = _FailingElevation(error) if failing == "grid" else FixtureElevation()
        with pytest.raises(FetchError) as caught:
            Cache(tmp_path).ensure(track, features, elevation, force=True)
        assert caught.value.__cause__ is error
        assert str(error) in str(caught.value)


def test_a_base_plate_style_change_changes_the_base_key_and_the_lettering_key():
    """A paper change moves `base_key`, and with it the key of a plate drawn against it."""
    style = tiny_style()
    other = tiny_style(paper_fibre=not tiny_style().paper.paper_fibre)
    basemap = tiny_basemap()
    marks = [Mark(pts=[(1.0, 2.0), (3.0, 4.0)])]
    one, two = Cache.base_key(basemap, style), Cache.base_key(basemap, other)
    assert one != two
    assert Cache.lettering_key(marks, one, style) != Cache.lettering_key(marks, two, style)
