"""The how-to scripts for relief, a font, seeds and a wash colour run offline and change what their guides say.

Each runs on a fixture cache with shipped providers whose budget is 0, so a request would raise
before it was sent. Cards are painted 450 pixels wide and not supersampled; the look is otherwise
the default.
"""

import logging
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from fontTools.ttLib import TTFont

from pyntpot.letters import FaceStyle, Hand, HandStyle
from pyntpot.letters.font import DEFAULT_FONT
from pyntpot.maps import Cache, Style, Track, vector_layers

from support.examples import load_example
from support.how_to_tasks import (
    AMBLESIDE,
    PREVIEW,
    copy_fixture,
    differs,
    painted_ambleside,
    painted_card,
    pixels,
    plate_arrays,
    run_script,
    small_style,
)
from support.paths import AMBLESIDE_KEY


@pytest.fixture(scope="module")
def painted(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Style]:
    """The Ambleside cache with the small default card's plates painted once, then only read."""
    return painted_ambleside(tmp_path_factory)


class TestRelief:
    """`how_to_relief.py` paints the card at three relief strengths and counts contours."""

    def test_each_strength_paints_its_own_card_and_contours_are_counted(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Strength 0 and 2 differ from the default's own 1, which is the default card, and contours follow the interval."""
        caplog.set_level(logging.INFO)
        cache_dir = copy_fixture(tmp_path, AMBLESIDE)
        written = run_script("how_to_relief", tmp_path / "out", cache_dir)
        assert [path.name for path in written] == ["relief-0.png", "relief-1.png", "relief-2.png"]
        none, default, heavy = (pixels(path) for path in written)
        assert differs(none, default)
        assert differs(heavy, default)
        reference = painted_card(copy_fixture(tmp_path / "ref", AMBLESIDE), small_style())
        assert np.array_equal(default, reference)
        counts = [r.getMessage() for r in caplog.records if "contour lines" in r.getMessage()]
        assert counts == ["28 contour lines every 100 m", "90 contour lines every 25 m"]

    def test_relief_off_is_strength_nought(self, tmp_path: Path) -> None:
        """`cover.relief` set to false and `relief_strength` 0 paint the same card."""
        cards = []
        for number, update in enumerate(({"relief": False}, {"relief_strength": 0.0})):
            style = small_style()
            style = style.model_copy(update={"cover": replace(style.cover, **update)})
            cards.append(painted_card(copy_fixture(tmp_path / str(number), AMBLESIDE), style))
        assert np.array_equal(cards[0], cards[1])

    @pytest.mark.parametrize(
        ("mode", "layer"),
        [("contours", "contours"), ("hachures", "hachures"), ("bands", "hillshade_bands")],
        ids=["contours", "hachures", "bands"],
    )
    def test_the_mode_fills_one_vector_layer_and_leaves_the_card_alone(
        self, painted: tuple[Path, Style], mode: str, layer: str, tmp_path: Path
    ) -> None:
        """`hillshade_mode` fills one relief layer of `vector_layers`, and paints the same card as `off`."""
        cache_dir, style = painted
        route = Track.from_gpx(cache_dir / "track.gpx")
        moded = style.model_copy(update={"basemap": replace(style.basemap, hillshade_mode=mode)})
        found = vector_layers(route, Cache(cache_dir), AMBLESIDE_KEY, moded)
        assert found is not None
        filled = {
            name for name in ("contours", "hachures", "hillshade_bands") if getattr(found, name)
        }
        assert filled == {layer}
        first = painted_card(copy_fixture(tmp_path / "a", AMBLESIDE), style)
        second = painted_card(copy_fixture(tmp_path / "b", AMBLESIDE), moded)
        assert np.array_equal(first, second)

    def test_the_raster_mode_carries_an_image_and_off_carries_nothing(
        self, painted: tuple[Path, Style]
    ) -> None:
        """`raster` gives a hillshade image and no lines, and `off` gives no relief at all."""
        cache_dir, style = painted
        route = Track.from_gpx(cache_dir / "track.gpx")
        raster = style.model_copy(
            update={"basemap": replace(style.basemap, hillshade_mode="raster")}
        )
        found = vector_layers(route, Cache(cache_dir), AMBLESIDE_KEY, raster)
        assert found is not None
        assert found.hillshade_image is not None
        off = vector_layers(route, Cache(cache_dir), AMBLESIDE_KEY, style)
        assert off is not None
        assert (off.contours, off.hachures, off.hillshade_bands, off.hillshade_image) == (
            (),
            (),
            (),
            None,
        )


def _widen_face(target: Path) -> Path:
    """Write a copy of the vendored face with every glyph half as wide again, and return its path."""
    font = TTFont(str(DEFAULT_FONT))
    glyphs = font["glyf"]
    for name in glyphs.keys():  # noqa: SIM118 -- a fontTools table, not a dict
        glyph = glyphs[name]
        if glyph.isComposite() or glyph.numberOfContours == 0:
            continue
        glyph.coordinates.scale((1.5, 1.0))
        glyph.recalcBounds(glyphs)
    metrics = font["hmtx"].metrics
    for name, (advance, side) in list(metrics.items()):
        metrics[name] = (round(advance * 1.5), round(side * 1.5))
    font.save(str(target))
    return target


class TestOwnFont:
    """`how_to_own_font.py` letters the map in the font file it is given."""

    def test_the_hand_opens_the_face_and_measures_with_it(self, tmp_path: Path) -> None:
        """A face half as wide again sets the same name half as wide again."""
        wide = _widen_face(tmp_path / "wide.ttf")
        with_face = load_example("how_to_own_font", "example_font")["with_face"]
        style = with_face(Style.default(), wide)
        assert style.face.label_face == str(wide)
        plain = Hand(FaceStyle(), HandStyle()).measure("Rydal Water", 30.0)[0]
        made = Hand(style.face, style.hand).measure("Rydal Water", 30.0)[0]
        assert made == pytest.approx(1.5 * plain, rel=0.01)

    def test_the_map_is_lettered_in_the_face_and_the_plates_are_kept(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The nib plate records the face's name, and the map is written at the card's size."""
        caplog.set_level(logging.INFO)
        cache_dir = copy_fixture(tmp_path, AMBLESIDE)
        wide = _widen_face(tmp_path / "wide.ttf")
        with_face = load_example("how_to_own_font", "example_font")["with_face"]
        style = with_face(small_style(), wide)
        written = run_script("how_to_own_font", tmp_path / "out", cache_dir, style=style)
        assert written == tmp_path / "out" / "own_face.png"
        assert pixels(written).shape == (320, 450, 3)
        sidecar = (cache_dir / "plates" / AMBLESIDE_KEY / "labels-centreline.json").read_text()
        assert '"face": "wide"' in sidecar
        assert any("in wide.ttf" in r.getMessage() for r in caplog.records)

    def test_a_face_that_cannot_be_opened_leaves_the_map_unlettered(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A path with no file is logged by `letter`, the map is still written and carries no names."""
        caplog.set_level(logging.INFO)
        cache_dir = copy_fixture(tmp_path, AMBLESIDE)
        with_face = load_example("how_to_own_font", "example_font")["with_face"]
        missing = with_face(small_style(), tmp_path / "none.ttf")
        written = run_script("how_to_own_font", tmp_path / "out", cache_dir, style=missing)
        assert written.exists()
        assert any("no face to letter with" in r.getMessage() for r in caplog.records)
        assert not list((cache_dir / "plates" / AMBLESIDE_KEY).glob("labels-*.webp"))


class TestSeeds:
    """`how_to_seeds.py` paints the map again with each seed, and each seed field redraws what its guide says."""

    def test_each_seed_paints_another_map(self, tmp_path: Path) -> None:
        """Three seeds paint three maps that differ from each other, and nothing is fetched."""
        written = run_script("how_to_seeds", tmp_path / "out", copy_fixture(tmp_path, AMBLESIDE))
        assert [path.name for path in written] == ["seed-1.png", "seed-2.png", "seed-3.png"]
        first, second, third = (pixels(path) for path in written)
        assert differs(first, second) and differs(second, third) and differs(first, third)

    @pytest.mark.parametrize(
        ("group", "field", "changes"),
        [
            ("paper", "sheet_seed", {"paper", "wash", "pen"}),
            ("wash", "bloom_seed", {"wash"}),
            ("wash", "sea_variation_seed", {"wash"}),
            ("wash", "silhouette_deform_seed", {"wash"}),
            ("wash", "fluid_seed", {"wash"}),
            ("brush", "ink_seed", {"wash", "pen"}),
            ("cover", "dither_seed", {"wash"}),
            ("hand", "label_seed", set()),
        ],
        ids=["sheet", "bloom", "sea", "silhouette", "fluid", "ink", "dither", "label"],
    )
    def test_a_seed_redraws_what_the_guide_says(
        self, tmp_path: Path, group: str, field: str, changes: set[str]
    ) -> None:
        """On the preview fixture, which has a sea, moving one seed by one redraws these plates and leaves every name where it was."""
        base = plate_arrays(copy_fixture(tmp_path / "a", PREVIEW), small_style())
        style = small_style()
        current = getattr(style, group)
        moved = style.model_copy(
            update={group: replace(current, **{field: getattr(current, field) + 1})}
        )
        other = plate_arrays(copy_fixture(tmp_path / "b", PREVIEW), moved)
        seen = {name for name in ("paper", "wash", "pen") if differs(base[name], other[name])}
        assert seen == changes
        if field == "label_seed":
            assert differs(base["nib"], other["nib"])
        assert base["places"] == other["places"]


class TestWashColour:
    """`how_to_wash_colour.py` lays one wash in three pigments named three ways."""

    def test_each_disc_takes_its_pigment(self, tmp_path: Path) -> None:
        """The discs are green, crimson and orange: sap green, `#b8215e` and the pigment nearest `#c4572a`."""
        written = load_example("how_to_wash_colour", "example_colour")["main"](tmp_path)
        card = pixels(written)
        left, middle, right = (
            card[85:115, cx - 15 : cx + 15].reshape(-1, 3).mean(0) for cx in (80, 240, 400)
        )
        assert left[1] > left[0]
        assert left[1] > left[2]
        assert left[1] > 0x6B  # paler than sap green at full strength
        assert middle[0] > middle[1] + 40
        assert middle[2] > middle[1]
        assert right[0] > right[1] > right[2]

    def test_the_layer_carries_transparency_only_for_a_pigment_that_has_one(self) -> None:
        """A key gives a three-member layer and a bare `#rrggbb` gives two, and a misspelt key names the nearest."""
        script = load_example("how_to_wash_colour", "example_colour")
        density = np.zeros((2, 2), np.float32)
        assert len(script["layer"](density, "sap_green")) == 3
        assert len(script["layer"](density, "#b8215e")) == 2
        with pytest.raises(ValueError, match="did you mean sap_green"):
            script["layer"](density, "sap_gren")
