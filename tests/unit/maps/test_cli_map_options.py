"""The options of `pyntpot map` reach the library: size, route ink, names and offline.

Every test runs `pyntpot.maps.cli.main` over a copy of the Ambleside fixture cache, at a
120-pixel display so the painting is quick, and sends no request.
"""

import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.maps.cli import main

from support.paths import FIXTURE_DIR


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    """A copy of the Ambleside fixture cache that a test may paint into."""
    path = tmp_path / "cache"
    shutil.copytree(FIXTURE_DIR, path)
    return path


def _run(cache: Path, out: Path, *options: str) -> int:
    """Run `pyntpot map` over the fixture track at 120 pixels, without attribution, with `options`."""
    argv = ["map", str(FIXTURE_DIR / "track.gpx"), "--cache", str(cache), "--contact", "test"]
    argv += ["--size", "120", "--no-attribution", "-o", str(out), *options]
    return main(argv)


def _pixels(path: Path) -> np.ndarray:
    """Return a PNG's pixels as an RGB array of integers wide enough to subtract."""
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.int16)


def _blue_count(path: Path) -> int:
    """Count a PNG's pixels that are near pure blue, a colour no wash or ink of the map has."""
    pixels = _pixels(path)
    blue = (pixels[..., 2] > 170) & (pixels[..., 0] < 90) & (pixels[..., 1] < 90)
    return int(blue.sum())


def _payloads(directory: Path) -> dict[str, int]:
    """Return each payload file's name and `st_mtime_ns` in a cache directory."""
    return {path.name: path.stat().st_mtime_ns for path in sorted(directory.glob("*.json"))}


class TestSize:
    """`--size` sets the card's display width."""

    def test_size_sets_the_width_of_the_png(self, cache: Path, tmp_path: Path) -> None:
        """`--size 120` writes a PNG 240 pixels wide, the display width supersampled twice."""
        out = tmp_path / "out.png"
        assert _run(cache, out) == 0
        with Image.open(out) as image:
            assert image.width == 240

    def test_size_overrides_the_width_a_theme_sets(self, cache: Path, tmp_path: Path) -> None:
        """`--size 120` over a theme whose display is 300 pixels still writes 240 pixels."""
        theme = tmp_path / "wide.yaml"
        theme.write_text("card:\n  display_px: 300\n", encoding="utf-8")
        out = tmp_path / "out.png"
        assert _run(cache, out, "--style", str(theme)) == 0
        with Image.open(out) as image:
            assert image.width == 240


class TestRouteInk:
    """`--route-colour` and `--route-width` ink the route."""

    def test_the_colour_and_the_width_reach_the_route(self, cache: Path, tmp_path: Path) -> None:
        """A blue route puts blue on a map that had none, and a wider one puts more."""
        plain, thin, wide = (tmp_path / name for name in ("plain.png", "thin.png", "wide.png"))
        assert _run(cache, plain) == 0
        assert _run(cache, thin, "--route-colour", "#0000ff", "--route-width", "2") == 0
        assert _run(cache, wide, "--route-colour", "#0000FF", "--route-width", "6") == 0
        counts = [_blue_count(path) for path in (plain, thin, wide)]
        assert counts[0] == 0
        assert counts[1] > 100
        assert counts[2] > 2 * counts[1]


class TestLandmarks:
    """`--landmarks` letters the caller's landmarks."""

    def test_a_landmarks_file_changes_the_lettering(self, cache: Path, tmp_path: Path) -> None:
        """A map with a landmarks file naming Bridge House differs from the map without it."""
        landmarks = tmp_path / "landmarks.toml"
        landmarks.write_text(
            'landmarks = [{ name = "Bridge House", lat = 54.435, lng = -2.98 }]\n',
            encoding="utf-8",
        )
        plain, lettered = tmp_path / "plain.png", tmp_path / "lettered.png"
        assert _run(cache, plain) == 0
        assert _run(cache, lettered, "--landmarks", str(landmarks)) == 0
        differing = (np.abs(_pixels(plain) - _pixels(lettered)).max(axis=-1) > 8).sum()
        assert differing > 50

    def test_a_journal_note_off_the_card_returns_1(
        self, cache: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A note pinned in Oxford, off the Ambleside card, returns 1 with the file and the reason."""
        landmarks = tmp_path / "landmarks.toml"
        landmarks.write_text(
            'notes = [{ text = "Tea by Radcliffe Camera", lat = 51.7534, lng = -1.2540 }]\n',
            encoding="utf-8",
        )
        out = tmp_path / "out.png"
        assert _run(cache, out, "--landmarks", str(landmarks)) == 1
        assert (
            f"pyntpot map: error: {landmarks}: journal note 'Tea by Radcliffe Camera' is off the card"
            in caplog.text
        )
        assert not out.exists()


class TestPlacesAndRoads:
    """`--place` and `--road` letter the settlements and the roads named."""

    def test_the_names_reach_the_lettering(
        self, cache: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A named place and road, in any case, change the map; a place that is not there is logged."""
        plain, named = tmp_path / "plain.png", tmp_path / "named.png"
        size = ("--size", "450")
        assert _run(cache, plain, *size) == 0
        options = ("--place", "clappersgate", "--place", "Keswick", "--road", "a593")
        with caplog.at_level("INFO"):
            assert _run(cache, named, *size, *options) == 0
        differing = (np.abs(_pixels(plain) - _pixels(named)).max(axis=-1) > 8).sum()
        assert differing > 200
        assert "place 'Keswick' is not lettered: no settlement of that name" in caplog.text
        assert "place 'clappersgate'" not in caplog.text

    def test_a_road_the_map_does_not_draw_returns_2(
        self, cache: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A road of another valley is refused with its name, beside a landmarks file or not."""
        landmarks = tmp_path / "landmarks.toml"
        landmarks.write_text('landmarks = ["Bridge House"]\n', encoding="utf-8")
        out = tmp_path / "out.png"
        options = ("--road", "A593", "--road", "A470", "--landmarks", str(landmarks))
        assert _run(cache, out, *options) == 2
        assert (
            "pyntpot map: error: no road the map draws is numbered or named 'A470'" in caplog.text
        )
        assert not out.exists()

    def test_a_note_beside_a_road_is_still_the_files_failure(
        self, cache: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """With a good road and a note off the card, the status is 1 and the message names the file."""
        landmarks = tmp_path / "landmarks.toml"
        landmarks.write_text(
            'notes = [{ text = "Tea by Radcliffe Camera", lat = 51.7534, lng = -1.2540 }]\n',
            encoding="utf-8",
        )
        options = ("--road", "A593", "--landmarks", str(landmarks))
        assert _run(cache, tmp_path / "out.png", *options) == 1
        assert f"pyntpot map: error: {landmarks}: journal note" in caplog.text


class TestOffline:
    """`--offline` paints from a cache that holds every payload."""

    def test_a_full_cache_paints_offline(self, cache: Path, tmp_path: Path) -> None:
        """Over a full cache `--offline` writes the map and leaves every payload untouched."""
        before = _payloads(cache)
        out = tmp_path / "out.png"
        assert _run(cache, out, "--offline") == 0
        assert _payloads(cache) == before
        assert out.is_file()
