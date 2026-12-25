"""`pyntpot map` answers a failure the user can fix with one line and a status, never a traceback.

Every test runs `pyntpot.maps.cli.main` and none paints: each stops before the first
stage, or at a fetch that an empty cache and `--offline` refuse.
"""

from pathlib import Path

import pytest

from pyntpot.maps.cli import main

from support.paths import FIXTURE_DIR

_GPX = '<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>{}</trkseg></trk></gpx>'


def _argv(track: Path, tmp_path: Path, *options: str) -> list[str]:
    """Return the `pyntpot map` arguments for a track, a cache and an output under `tmp_path`."""
    return [
        "map",
        str(track),
        "--cache",
        str(tmp_path / "cache"),
        "--contact",
        "test",
        "-o",
        str(tmp_path / "out.png"),
        *options,
    ]


def _written(tmp_path: Path, name: str, text: str) -> Path:
    """Write `text` to a file under `tmp_path` and return its path."""
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


class TestTrackErrors:
    """A track that cannot be read returns 1 with one `pyntpot map: error:` line."""

    def test_a_missing_gpx_file_returns_1(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A track path that names no file returns 1 and logs the path with the reason."""
        missing = tmp_path / "lynmouth.gpx"
        assert main(_argv(missing, tmp_path)) == 1
        assert f"pyntpot map: error: {missing}: No such file or directory" in caplog.text
        assert not (tmp_path / "out.png").exists()

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("Lynmouth to Watersmeet", "is not a GPX file: "),
            (_GPX.format('<trkpt lat="51.23" lon="-3.83"/>'), "a track needs at least two points"),
            (_GPX.format('<trkpt lon="-3.83"/><trkpt lon="-3.82"/>'), "a trkpt has no lat"),
            (
                _GPX.format(
                    '<trkpt lat="51.23" lon="-3.83"><time>2026-10-24T09:30:00</time></trkpt>'
                    '<trkpt lat="51.22" lon="-3.81"><time>2026-10-24T09:40:00</time></trkpt>'
                ),
                "GPX time '2026-10-24T09:30:00' has no time zone",
            ),
        ],
        ids=["not-xml", "one-point", "no-latitude", "time-without-zone"],
    )
    def test_a_bad_gpx_file_returns_1(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture, text: str, message: str
    ) -> None:
        """A file that is not a GPX track returns 1 and logs why after the file's path."""
        track = _written(tmp_path, "track.gpx", text)
        assert main(_argv(track, tmp_path)) == 1
        assert f"pyntpot map: error: {track}" in caplog.text
        assert message in caplog.text
        assert not (tmp_path / "cache").exists()


class TestOptionErrors:
    """An option value the library refuses returns 2, as a theme with a problem does."""

    @pytest.mark.parametrize(
        ("options", "message"),
        [
            (("--route-colour", "red"), "route colour 'red' is not a # and six hexadecimal digits"),
            (("--route-width", "0"), "route width 0.0 px is not a finite number above zero"),
            (("--margin-m", "20001"), "margin 20001.0 m is outside 0 to 20000 m"),
        ],
        ids=["route-colour", "route-width", "margin"],
    )
    def test_a_refused_value_returns_2(
        self,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
        options: tuple[str, ...],
        message: str,
    ) -> None:
        """A value outside what the library takes returns 2 and logs the library's message."""
        assert main(_argv(FIXTURE_DIR / "track.gpx", tmp_path, *options)) == 2
        assert f"pyntpot map: error: {message}" in caplog.text
        assert not (tmp_path / "cache").exists()

    def test_an_empty_contact_returns_2(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """An empty `--contact` returns 2 and logs that a provider needs a contact."""
        argv = _argv(FIXTURE_DIR / "track.gpx", tmp_path)
        argv[argv.index("--contact") + 1] = ""
        assert main(argv) == 2
        assert "pyntpot map: error: Overpass needs a contact string" in caplog.text

    @pytest.mark.parametrize("size", ["0", "-5", "wide"], ids=["zero", "negative", "word"])
    def test_a_size_below_one_pixel_exits_2(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], size: str
    ) -> None:
        """`--size` below 1, or not a whole number, exits 2 in `argparse`'s own words."""
        with pytest.raises(SystemExit) as raised:
            main(_argv(FIXTURE_DIR / "track.gpx", tmp_path, f"--size={size}"))
        assert raised.value.code == 2
        assert "pyntpot map: error: argument --size: " in capsys.readouterr().err


class TestLandmarksErrors:
    """A landmarks file that cannot be read returns 1 before anything is fetched."""

    def test_a_missing_landmarks_file_returns_1(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A `--landmarks` path that names no file returns 1 and logs the path with the reason."""
        missing = tmp_path / "landmarks.toml"
        argv = _argv(FIXTURE_DIR / "track.gpx", tmp_path, "--landmarks", str(missing))
        assert main(argv) == 1
        assert f"pyntpot map: error: {missing}: No such file or directory" in caplog.text

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("landmarks = [", " is not TOML: "),
            (
                'roads = ["A39"]\n',
                ": unknown key roads; a landmarks file holds landmarks and notes",
            ),
            (
                'landmarks = [{ nme = "Watersmeet", lat = 51.22, lng = -3.81 }]\n',
                (
                    ": landmarks.0.name: Field required; "
                    "landmarks.0.nme: Extra inputs are not permitted"
                ),
            ),
            (
                'notes = [{ text = "Tea at Watersmeet", lat = 51.22 }]\n',
                ": notes.0.lng: Field required",
            ),
        ],
        ids=["not-toml", "unknown-key", "misspelt-field", "note-without-longitude"],
    )
    def test_a_bad_landmarks_file_returns_1(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture, text: str, message: str
    ) -> None:
        """A landmarks file that is not TOML, or not landmarks and notes, returns 1 and says why."""
        landmarks = _written(tmp_path, "landmarks.toml", text)
        argv = _argv(FIXTURE_DIR / "track.gpx", tmp_path, "--landmarks", str(landmarks))
        assert main(argv) == 1
        assert f"pyntpot map: error: {landmarks}{message}" in caplog.text
        assert caplog.text.count("\n") == 1
        assert not (tmp_path / "cache").exists()


class TestOffline:
    """`--offline` refuses to fetch what the cache lacks."""

    def test_an_empty_cache_offline_returns_1_and_fetches_nothing(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Over an empty cache `--offline` returns 1, logs the budget refusal and caches no payload."""
        assert main(_argv(FIXTURE_DIR / "track.gpx", tmp_path, "--offline")) == 1
        assert (
            "pyntpot map: error: a provider could not answer: "
            "Overpass budget of 0 queries spent on this provider"
        ) in caplog.text
        assert list((tmp_path / "cache").glob("*.json")) == []
        assert not (tmp_path / "out.png").exists()


class TestHelp:
    """`pyntpot map --help` gives the defaults."""

    def test_help_shows_the_defaults(self, capsys: pytest.CaptureFixture[str]) -> None:
        """The help holds the margin's default, the land cover floor and the default width."""
        with pytest.raises(SystemExit) as raised:
            main(["map", "--help"])
        assert raised.value.code == 0
        text = " ".join(capsys.readouterr().out.split())
        assert "(default: 1500)" in text
        assert "no less than 2600" in text
        assert "900 unless it says otherwise" in text
