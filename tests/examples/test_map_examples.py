"""The map example scripts paint a small card offline from the preview fixture and name their files apart."""

import contextlib
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.maps import OpenTopoData, OverpassFeatures

from support import REPO_ROOT
from support.examples import run_example
from support.preview_fixture import CONTACT, copy_fixture

#: The display width the cards are painted at, in pixels: small, so each paint takes seconds.
SMALL = 200
#: The display width of a card when no size is given, and the grid's width, in pixels.
DEFAULT, GRID_W = 900, 720


def _fixture_options(tmp_path: Path) -> dict[str, object]:
    """Copy the preview fixture and return the keywords a fixture script takes, with providers that cannot reach a network."""
    cache = copy_fixture(tmp_path)
    return {
        "track": cache / "track.gpx",
        "cache_dir": cache,
        "features": OverpassFeatures(CONTACT, ("http://127.0.0.1:9/api/interpreter",), budget=0),
        "elevation": OpenTopoData(CONTACT, "http://127.0.0.1:9", budget=0),
    }


def _is_a_small_card(path: Path) -> bool:
    """Whether the file is an RGB image, narrower than a card at the default size, that is not one flat colour."""
    with Image.open(path) as card:
        pixels = np.asarray(card)
        return (
            card.mode == "RGB"
            and card.width < DEFAULT
            and bool((pixels.min(axis=(0, 1)) != pixels.max(axis=(0, 1))).all())
        )


class TestPlaceCard:
    """`place_card.py` paints a card at a size, in a theme, named for its place."""

    def test_a_card_with_no_place_is_named_map(self, tmp_path: Path) -> None:
        """Without a place or a theme the script writes `map.png` at the small size asked for."""
        written = run_example(
            "place_card", tmp_path / "out", size=SMALL, **_fixture_options(tmp_path)
        )
        assert written == tmp_path / "out" / "map.png"
        assert _is_a_small_card(written)

    def test_a_card_is_named_for_its_place(self, tmp_path: Path) -> None:
        """A place names the file, so two places painted into one directory are two files."""
        options = _fixture_options(tmp_path)
        first = run_example(
            "place_card", tmp_path / "out", size=SMALL, place="ambleside", **options
        )
        second = run_example("place_card", tmp_path / "out", size=SMALL, place="y-fenni", **options)
        assert first == tmp_path / "out" / "ambleside.png"
        assert second == tmp_path / "out" / "y-fenni.png"
        assert first.is_file()

    def test_a_theme_file_is_read_from_the_working_directory(self, tmp_path: Path) -> None:
        """A relative theme path is read from where the script is run, not from the repository."""
        theme = tmp_path / "elsewhere" / "mine.yaml"
        theme.parent.mkdir()
        theme.write_text((REPO_ROOT / "examples" / "themes" / "oxford.yaml").read_text())
        options = _fixture_options(tmp_path)
        with contextlib.chdir(theme.parent):
            written = run_example(
                "place_card", tmp_path / "out", size=SMALL, theme="mine.yaml", **options
            )
        assert _is_a_small_card(written)


class TestMapStyles:
    """`map_styles.py` paints the card in a packaged theme, named for the theme."""

    def test_two_themes_write_two_files(self, tmp_path: Path) -> None:
        """Each theme's card is `map-<theme>.png`, so the themes share one output directory."""
        options = _fixture_options(tmp_path)
        sepia = run_example("map_styles", tmp_path / "out", figure="sepia", size=SMALL, **options)
        winter = run_example("map_styles", tmp_path / "out", figure="winter", size=SMALL, **options)
        assert sepia == tmp_path / "out" / "map-sepia.png"
        assert winter == tmp_path / "out" / "map-winter.png"
        assert _is_a_small_card(sepia)
        assert _is_a_small_card(winter)

    def test_an_unknown_theme_is_refused(self, tmp_path: Path) -> None:
        """A figure that is not one of the four packaged themes raises before anything is fetched."""
        with pytest.raises(ValueError, match="no such figure"):
            run_example(
                "map_styles", tmp_path / "out", figure="default", **_fixture_options(tmp_path)
            )


class TestHowToRouteInk:
    """`how_to_route_ink.py` paints the violet card and the grid of route inks."""

    def test_the_violet_card_is_painted_at_a_small_size(self, tmp_path: Path) -> None:
        """The violet figure writes `route-ink.png` at the small size asked for."""
        written = run_example(
            "how_to_route_ink", tmp_path / "out", size=SMALL, **_fixture_options(tmp_path)
        )
        assert written == tmp_path / "out" / "route-ink.png"
        assert _is_a_small_card(written)

    def test_the_grid_is_painted_at_its_own_width(self, tmp_path: Path) -> None:
        """The grid figure writes `route-ink-grid.png`, 720 pixels wide whatever the size."""
        written = run_example(
            "how_to_route_ink", tmp_path / "out", figure="grid", **_fixture_options(tmp_path)
        )
        assert written == tmp_path / "out" / "route-ink-grid.png"
        with Image.open(written) as grid:
            assert grid.width == GRID_W


class TestSocialPreview:
    """`social_preview.py` crops the place card and letters the wordmark, in proportion at any size."""

    def test_the_sheet_keeps_its_proportions_at_a_small_size(self, tmp_path: Path) -> None:
        """A small size writes `social-preview.png` twice as wide as it is high, with the wordmark's ink where the paper patch is."""
        written = run_example(
            "social_preview", tmp_path / "out", size=SMALL, **_fixture_options(tmp_path)
        )
        assert written == tmp_path / "out" / "social-preview.png"
        with Image.open(written) as sheet:
            assert sheet.size == (SMALL, SMALL // 2)
            patch = np.asarray(sheet.convert("L"))[14:38, 115:189]
        assert patch.max() > 200
        assert patch.min() < 90
