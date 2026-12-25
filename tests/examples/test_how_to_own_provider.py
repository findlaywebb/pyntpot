"""The own-provider script feeds `fetch` from the Lynmouth fixture's files, with no shipped provider and no network.

The script's `SavedFeatures` and `SavedElevation` are the reader's own providers: they
import no HTTP client, so nothing here could reach a server. The fixture's three payload
files stand in for the files a reader saved. The how-to page that teaches the script
quotes it, and the quotes are held to the script's own text here.
"""

import shutil
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from pyntpot.maps import (
    BoundingBox,
    Cache,
    ElevationGrid,
    FeaturePayload,
    FetchError,
    ProviderError,
    Style,
    Track,
    fetch,
)

from support import REPO_ROOT
from support.examples import load_example
from support.paths import FIXTURE_DIR, KEY
from support.site_pages import fenced_blocks

STEM = "how_to_own_provider"
PAGE = REPO_ROOT / "docs" / "how-to" / "write-a-provider.md"
MARKER = f"<!-- from examples/{STEM}.py -->"
FEATURES = FIXTURE_DIR / f"overpass-{KEY}.json"
LANDCOVER = FIXTURE_DIR / f"landcover-{KEY}.json"
ELEVATION = FIXTURE_DIR / f"elevation-{KEY}.json"
TRACK = FIXTURE_DIR / "track.gpx"
#: Ambleside, in Cumbria: ground the Lynmouth grid does not cover.
AMBLESIDE = BoundingBox(54.43, -3.02, 54.45, -2.96)


@pytest.fixture(scope="module")
def script() -> dict[str, Any]:
    """The script's namespace, loaded once without its main block."""
    return load_example(STEM, f"example_{STEM}")


def test_fetch_fills_an_empty_cache_from_the_saved_files(
    script: dict[str, Any], tmp_path: Path
) -> None:
    """`fetch` calls each provider method once and caches what the files hold under a key made from both ids."""
    features = script["SavedFeatures"](FEATURES, LANDCOVER)
    elevation = script["SavedElevation"](ELEVATION)
    cache = Cache(tmp_path / "cache")
    route = Track.from_gpx(TRACK)

    basemap = fetch(route, cache, features, elevation, Style.default())

    key = cache.key(route, features, elevation)
    assert basemap.key == key != KEY
    for cached_file, saved in (
        (cache.features_path(key), FEATURES),
        (cache.landcover_path(key), LANDCOVER),
    ):
        assert FeaturePayload.from_json(cached_file.read_text()) == FeaturePayload.from_json(
            saved.read_text()
        )
    cached = ElevationGrid.from_json(cache.elevation_path(key).read_text())
    assert cached == ElevationGrid.from_json(ELEVATION.read_text())
    assert basemap.credits == (script["OSM_CREDIT"], script["SRTM_CREDIT"])


class TestIds:
    """An id is stable for the same bytes and changes with them."""

    def test_the_same_files_give_the_same_id(self, script: dict[str, Any], tmp_path: Path) -> None:
        """A copy of the files in another directory gives the id the originals give."""
        copy = tmp_path / "copy.json"
        shutil.copyfile(ELEVATION, copy)
        saved = script["SavedElevation"]
        assert saved(copy).id == saved(ELEVATION).id
        assert saved(copy).id.startswith("saved-elevation-")

    def test_a_changed_file_changes_the_id(self, script: dict[str, Any], tmp_path: Path) -> None:
        """One more byte in the land cover file gives the features provider another id."""
        changed = tmp_path / "landcover.json"
        changed.write_text(LANDCOVER.read_text() + "\n")
        saved = script["SavedFeatures"]
        assert saved(FEATURES, changed).id != saved(FEATURES, LANDCOVER).id

    def test_a_missing_file_is_a_provider_error(
        self, script: dict[str, Any], tmp_path: Path
    ) -> None:
        """A file that is not there raises `ProviderError` naming it."""
        missing = tmp_path / "Lynton.json"
        with pytest.raises(ProviderError, match=r"Lynton\.json cannot be read"):
            script["SavedElevation"](missing)


class TestFailure:
    """A saved file that cannot serve the box fails the way a shipped provider does."""

    def test_a_features_file_that_is_not_a_payload_is_refused(
        self, script: dict[str, Any], tmp_path: Path
    ) -> None:
        """A features file that is not JSON raises `ProviderError` naming it."""
        page = tmp_path / "Lynton.json"
        page.write_text("<html>busy</html>")
        saved = script["SavedFeatures"](page, LANDCOVER)
        with pytest.raises(ProviderError, match=r"Lynton\.json is not a features payload"):
            saved.features(AMBLESIDE)

    def test_a_grid_of_other_ground_is_refused(self, script: dict[str, Any]) -> None:
        """Asked for Ambleside, the Lynmouth grid raises `ProviderError`."""
        with pytest.raises(ProviderError, match="covers"):
            script["SavedElevation"](ELEVATION).grid(AMBLESIDE, 80)

    def test_fetch_raises_fetch_error_from_the_provider(
        self, script: dict[str, Any], tmp_path: Path
    ) -> None:
        """A grid file that is not a grid reaches the caller of `fetch` as `FetchError`."""
        not_a_grid = tmp_path / "elevation.json"
        not_a_grid.write_text("{}")
        features = script["SavedFeatures"](FEATURES, LANDCOVER)
        elevation = script["SavedElevation"](not_a_grid)
        with pytest.raises(FetchError, match="is not an elevation grid"):
            fetch(
                Track.from_gpx(TRACK),
                Cache(tmp_path / "cache"),
                features,
                elevation,
                Style.default(),
            )


@pytest.mark.golden
def test_the_script_paints_the_map_from_its_own_providers(
    script: dict[str, Any], tmp_path: Path
) -> None:
    """From an empty cache, `main` writes an RGB card painted from the saved files."""
    written = script["main"](
        tmp_path / "out",
        track=TRACK,
        features=script["SavedFeatures"](FEATURES, LANDCOVER),
        elevation=script["SavedElevation"](ELEVATION),
        cache_dir=tmp_path / "cache",
    )
    assert written == tmp_path / "out" / "own_provider.png"
    with Image.open(written) as card:
        assert card.mode == "RGB"


def test_the_page_quotes_the_script() -> None:
    """Each block the how-to marks as from the script is the script's own text, and there is one."""
    source = (REPO_ROOT / "examples" / f"{STEM}.py").read_text()
    quotes = [block for block in fenced_blocks(PAGE.read_text()) if block.marker == MARKER]
    assert quotes, f"{PAGE.name} quotes nothing from the script"
    for block in quotes:
        assert block.code in source, f"{PAGE.name}:{block.line} is not the script's text"
