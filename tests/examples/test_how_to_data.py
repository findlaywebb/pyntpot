"""The how-to scripts for vector layers, a wider fetch, many tracks and the plates on disk run offline on fixture caches.

Providers have no budget, so a request would raise before it was sent. The Yr Wyddfa fixture,
recorded at a margin of 3000 m, stands in for a wider fetch.
"""

import json
import logging
import shutil
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.maps import (
    Cache,
    FetchError,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
    vector_layers,
)

from support.examples import load_example
from support.how_to_tasks import (
    AMBLESIDE,
    Y_FENNI,
    YR_WYDDFA,
    copy_fixture,
    offline_elevation,
    offline_features,
    painted_ambleside,
    pixels,
    run_script,
    small_style,
)
from support.paths import AMBLESIDE_KEY, Y_FENNI_KEY, YR_WYDDFA_KEY

SVG = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def painted(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Style]:
    """The Ambleside cache with the small default card's plates painted once, then only read."""
    return painted_ambleside(tmp_path_factory)


class TestVectorLayers:
    """`how_to_vector_layers.py` draws the cached layers as an SVG of its own."""

    def test_the_svg_holds_the_layers_and_the_route(self, tmp_path: Path) -> None:
        """The SVG has 114 roads, 43 rivers, 47 contours at 50 m and a route of 460 points, north up."""
        written = run_script(
            "how_to_vector_layers", tmp_path / "out", copy_fixture(tmp_path, AMBLESIDE)
        )
        assert written == tmp_path / "out" / "own_map.svg"
        root = ET.fromstring(written.read_text())
        paths = list(root.iter(f"{SVG}path"))
        by_class = {
            tag: sum(1 for p in paths if p.get("class") == tag)
            for tag in ("road", "river", "contour")
        }
        assert by_class == {"road": 114, "river": 43, "contour": 47}
        route = next(root.iter(f"{SVG}polyline"))
        assert len((route.get("points") or "").split()) == 460
        assert root.get("viewBox") == "-900.0 -2532.2 5190.2 3432.2"
        # The view box's own proportions, so nothing outside it is drawn.
        assert (root.get("width"), root.get("height")) == ("1000", "661")
        flip = root.find(f"{SVG}g")
        assert flip is not None
        assert flip.get("transform") == "scale(1,-1)"

    def test_an_empty_cache_gives_no_layers(self, tmp_path: Path) -> None:
        """With neither payload cached, `vector_layers` returns `None`, which the script turns into an error."""
        route = Track.from_gpx(AMBLESIDE / "track.gpx")
        assert vector_layers(route, Cache(tmp_path), AMBLESIDE_KEY, Style.default()) is None

    def test_an_origin_moves_the_layers_off_the_track(self) -> None:
        """Given an origin the track's first point is put there, so the layers no longer share a frame with the track."""
        route = Track.from_gpx(AMBLESIDE / "track.gpx")
        cache = Cache(AMBLESIDE)
        plain = vector_layers(route, cache, AMBLESIDE_KEY, Style.default())
        moved = vector_layers(route, cache, AMBLESIDE_KEY, Style.default(), origin=(0.0, 0.0))
        assert plain is not None
        assert moved is not None
        assert plain.bounds == (0.0, 0.0, 3390.2, 1632.2)
        assert moved.bounds != plain.bounds


class TestWiderArea:
    """`how_to_wider_area.py` reads payloads fetched 3000 m round the Yr Wyddfa loop."""

    def test_the_wider_cache_is_found_and_the_default_one_is_not(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """At 3000 m the fixture's payloads are found and the map is painted; at 1500 m none is, and the fetch is refused."""
        caplog.set_level(logging.INFO)
        cache_dir = copy_fixture(tmp_path, YR_WYDDFA)
        track = cache_dir / "track.gpx"
        script = load_example("how_to_wider_area", "example_wider")
        wide = script["wider"](cache_dir, 3000.0)
        assert (
            wide.key(Track.from_gpx(track), offline_features(), offline_elevation())
            == YR_WYDDFA_KEY
        )
        written = run_script("how_to_wider_area", tmp_path / "out", cache=wide, track=track)
        assert written == tmp_path / "out" / "wider.png"
        assert "the card reaches 1957 m past the track; fetched 3000 m" in [
            r.getMessage() for r in caplog.records
        ]
        with pytest.raises(FetchError, match="budget of 0 queries"):
            run_script(
                "how_to_wider_area",
                tmp_path / "again",
                cache=script["wider"](cache_dir, 1500.0),
                track=track,
            )

    def test_the_card_of_a_compact_track_stays_inside_the_default_margin(
        self, tmp_path: Path
    ) -> None:
        """The Ambleside card reaches 1356 m past its track, inside the 1500 m the fetch keeps."""
        cache_dir = copy_fixture(tmp_path, AMBLESIDE)
        script = load_example("how_to_wider_area", "example_wider")
        route = Track.from_gpx(cache_dir / "track.gpx")
        basemap = fetch(
            route, Cache(cache_dir), offline_features(), offline_elevation(), small_style()
        )
        assert round(script["overhang_m"](basemap)) == 1356


class TestManyTracks:
    """`how_to_many_tracks.py` maps two tracks through one cache."""

    def test_each_track_keeps_its_own_payloads_and_plates(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Two tracks make two maps and two plate directories in one cache, and a second run paints nothing."""
        caplog.set_level(logging.INFO)
        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()
        tracks = []
        for fixture in (AMBLESIDE, Y_FENNI):
            for payload in fixture.glob("*.json"):
                shutil.copy(payload, cache_dir / payload.name)
            tracks.append(tmp_path / f"{fixture.name}.gpx")
            shutil.copy(fixture / "track.gpx", tracks[-1])
        script = load_example("how_to_many_tracks", "example_many")
        for _ in range(2):
            written = script["main"](
                tmp_path / "out",
                tracks=tracks,
                cache_dir=cache_dir,
                features=offline_features(),
                elevation=offline_elevation(),
                style=small_style(),
            )
        assert [path.name for path in written] == ["ambleside.png", "y-fenni.png"]
        plated = sorted(p.name for p in (cache_dir / "plates").iterdir())
        assert plated == [Y_FENNI_KEY, AMBLESIDE_KEY]
        messages = [r.getMessage() for r in caplog.records]
        assert sum("are current, nothing repainted" in m for m in messages) == 2
        assert f"ambleside.gpx is cached under {AMBLESIDE_KEY}" in messages


class TestPlatesElsewhere:
    """`how_to_plates_elsewhere.py` writes a map's plates as PNG layers."""

    def test_the_layers_and_the_card_they_make(
        self, painted: tuple[Path, Style], tmp_path: Path
    ) -> None:
        """Four layers and the card are written, and the card is the map composed with a pen route away from the route and the names."""
        cache_dir, base = painted
        style = base.model_copy(update={"route_ink": replace(base.route_ink, drawn_as="pen")})
        plates_dir = cache_dir / "plates" / AMBLESIDE_KEY
        cache = Cache(cache_dir)
        route = Track.from_gpx(cache_dir / "track.gpx")
        basemap = fetch(route, cache, offline_features(), offline_elevation(), style)
        plates = paint(basemap, style, plates_dir)
        lettering = letter(plates, basemap, None, style)
        script = load_example("how_to_plates_elsewhere", "example_plates")
        written = script["export_layers"](plates_dir, tmp_path / "layers")
        assert [path.name for path in written] == [
            "paper.png",
            "wash.png",
            "pen.png",
            "labels.png",
            "card.png",
        ]
        with Image.open(written[2]) as pen, Image.open(written[3]) as labels:
            assert pen.mode == labels.mode == "RGBA"
            ink = np.asarray(pen)[..., 3] > 0
            ink |= np.asarray(labels)[..., 3] > 0
        composed = np.asarray(
            compose(plates, lettering, basemap, style, attribution=False), np.int16
        )
        gap = np.abs(composed - pixels(written[4]))[~ink]
        assert gap.max() <= 3
        assert (gap > 0).mean() < 0.01
        manifest = json.loads((plates_dir / "plates.json").read_text())
        assert manifest["display"] == [450, 320]
