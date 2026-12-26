"""The how-to scripts for places and roads and for a title on a picture run offline and letter what their guides say.

The places and roads run on the Ambleside fixture cache with providers that cannot reach a
network, painted 450 pixels wide. The title script runs on a picture made in the test.
"""

import logging
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pyntpot.maps import Annotations, Cache, Style, Track, fetch, letter, paint

from support.examples import load_example
from support.how_to_tasks import (
    AMBLESIDE,
    copy_fixture,
    lettered_names,
    offline_elevation,
    offline_features,
    painted_ambleside,
    pixels,
    run_script,
)


@pytest.fixture(scope="module")
def painted(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Style]:
    """The Ambleside cache with the small default card's plates painted once, then only read."""
    return painted_ambleside(tmp_path_factory)


class TestPlacesAndRoads:
    """`how_to_places_and_roads.py` letters the settlements and roads it is asked for."""

    def test_the_script_letters_its_places_and_its_road(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The two named places are lettered, and A593 is the only road, in place of the picked A591."""
        caplog.set_level(logging.INFO)
        written = run_script(
            "how_to_places_and_roads", tmp_path / "out", copy_fixture(tmp_path, AMBLESIDE)
        )
        assert written == tmp_path / "out" / "places.png"
        lettered = sorted(r.getMessage() for r in caplog.records if "lettered" in r.getMessage())
        assert lettered == [
            "lettered road A593",
            "lettered settlement Ambleside",
            "lettered settlement Clappersgate",
            "lettered settlement Rydal",
            "lettered settlement Waterhead",
        ]

    def test_without_annotations_the_map_picks_its_own(self, painted: tuple[Path, Style]) -> None:
        """With none, the map letters Ambleside and Rydal and the road A591, and not the hamlets."""
        found = lettered_names(painted, None)
        assert ("Ambleside", "settlement") in found
        assert ("A591", "road") in found
        assert not {"Clappersgate", "Waterhead", "A593"} & {name for name, _ in found}

    def test_a_place_too_far_from_the_route_is_not_lettered(
        self, painted: tuple[Path, Style]
    ) -> None:
        """Elterwater lies 1690 m off the route, past the 1500 m a place may be, so naming it letters nothing new."""
        assert lettered_names(painted, Annotations(places=("Elterwater",))) == lettered_names(
            painted, None
        )

    def test_a_name_that_is_no_place_is_ignored(self, painted: tuple[Path, Style]) -> None:
        """A place that matches nothing is left out and does not stop the map."""
        assert lettered_names(painted, Annotations(places=("Nowhere",))) == lettered_names(
            painted, None
        )

    def test_a_road_is_matched_without_regard_to_case(self, painted: tuple[Path, Style]) -> None:
        """`a593` letters the road `A593`."""
        assert ("A593", "road") in lettered_names(painted, Annotations(roads=("a593",)))

    def test_a_road_too_short_to_letter_gives_back_the_picked_roads(
        self, painted: tuple[Path, Style], caplog: pytest.LogCaptureFixture
    ) -> None:
        """Naming only Greenbank Road, drawn but short, logs so and letters the roads the map picks."""
        caplog.set_level(logging.INFO)
        found = lettered_names(painted, Annotations(roads=("Greenbank Road",)))
        assert "road Greenbank Road is too short on this card to letter" in caplog.text
        assert found == lettered_names(painted, None)

    @pytest.mark.parametrize(
        ("name", "number"),
        [("Rothay Road", "A593"), ("Lake Road", "A591"), ("Rydal Road", "A591")],
        ids=["rothay", "lake", "rydal"],
    )
    def test_a_numbered_road_is_lettered_by_its_number(
        self, painted: tuple[Path, Style], name: str, number: str
    ) -> None:
        """Naming a road by its name letters the number it carries."""
        assert (number, "road") in lettered_names(painted, Annotations(roads=(name,)))

    def test_an_unnumbered_road_is_lettered_by_its_name(self, tmp_path: Path) -> None:
        """At the default card size, naming Under Loughrigg Road, which has no number, letters its name."""
        cache_dir = copy_fixture(tmp_path, AMBLESIDE)
        style, cache = Style.default(), Cache(cache_dir)
        route = Track.from_gpx(cache_dir / "track.gpx")
        basemap = fetch(route, cache, offline_features(), offline_elevation(), style)
        plates = paint(basemap, style, cache.plates_dir(basemap.key))
        lettering = letter(plates, basemap, Annotations(roads=("Under Loughrigg Road",)), style)
        assert ("Under Loughrigg Road", "road") in {(lb.name, lb.kind) for lb in lettering.labels}

    def test_a_settlement_asked_for_as_a_landmark_is_lettered_as_a_place(
        self, painted: tuple[Path, Style]
    ) -> None:
        """Naming Clappersgate as a landmark letters it as a `place`, and the usual landmarks are gone."""
        found = lettered_names(painted, Annotations(landmarks=("Clappersgate",)))
        assert ("Clappersgate", "place") in found
        assert "Pelter Bridge" not in {name for name, _ in found}

    def test_a_road_the_map_does_not_draw_is_refused(self, painted: tuple[Path, Style]) -> None:
        """A name no drawn road carries raises `ValueError` and names it."""
        with pytest.raises(
            ValueError, match="no road the map draws is numbered or named 'Mill Lane'"
        ):
            lettered_names(painted, Annotations(roads=("Mill Lane",)))


class TestTitleOnPicture:
    """`how_to_title_on_picture.py` letters a title over a picture and touches only its foot."""

    @pytest.fixture
    def picture(self) -> np.ndarray:
        """A dark-footed picture 480 by 320 pixels: a colour ramp, darkened below row 200."""
        rows, columns = np.mgrid[0:320, 0:480]
        ramp = [0.2 + 0.5 * columns / 480, 0.35 + 0.2 * rows / 320, 0.45 + 0 * columns]
        pixels_ = np.stack(ramp, -1).astype(np.float32)
        pixels_[200:] *= 0.4
        return pixels_

    def test_only_the_foot_changes_and_the_picture_is_not_written_into(
        self, picture: np.ndarray
    ) -> None:
        """The title is written within rows 240 to 320, and the array passed in is untouched."""
        original = picture.copy()
        title = load_example("how_to_title_on_picture", "example_title")["title_picture"]
        out = title(picture, "Rydal Water")
        assert np.array_equal(picture, original)
        changed = np.abs(out - original).sum(-1) > 0
        rows = np.flatnonzero(changed.any(axis=1))
        assert rows.min() >= 240
        assert out.shape == original.shape

    def test_a_light_ink_shows_on_a_dark_foot(self, picture: np.ndarray) -> None:
        """The default ink is darker than the foot, and `#fff6e0` is brighter than anything in it."""
        title = load_example("how_to_title_on_picture", "example_title")["title_picture"]
        dark, light = title(picture, "Rydal Water"), title(picture, "Rydal Water", ink="#fff6e0")
        foot = slice(240, 320)
        assert dark[foot].min() < picture[foot].min()
        assert light[foot].max() > 0.9 > picture[foot].max()

    def test_a_picture_that_is_not_three_channel_is_refused(self, picture: np.ndarray) -> None:
        """A four-channel array raises `ValueError` naming its shape, which is why the script converts to RGB."""
        title = load_example("how_to_title_on_picture", "example_title")["title_picture"]
        with pytest.raises(
            ValueError, match=r"image must be \(h, w, 3\), got shape \(320, 480, 4\)"
        ):
            title(np.dstack([picture, picture[..., :1]]), "Rydal Water")

    def test_a_picture_file_is_read_and_the_result_written(
        self, picture: np.ndarray, tmp_path: Path
    ) -> None:
        """`main` reads a PNG and writes `titled.png` of the same size."""
        source = tmp_path / "picture.png"
        Image.fromarray((picture * 255).astype(np.uint8)).save(source)
        script = load_example("how_to_title_on_picture", "example_title")
        written = script["main"](tmp_path / "out", source, "Rydal Water")
        assert written == tmp_path / "out" / "titled.png"
        assert pixels(written).shape == (320, 480, 3)
