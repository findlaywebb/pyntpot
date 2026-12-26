"""A fed route ink reaches the strands and the card, and repaints nothing."""

import dataclasses
import shutil
from typing import NamedTuple

import numpy as np
import pytest
from PIL import Image, ImageChops, ImageStat

from pyntpot.maps import (
    Basemap,
    Cache,
    Lettering,
    Plates,
    Style,
    Track,
    compose,
    fetch,
    letter,
    paint,
)
from pyntpot.maps.compose_steps import route as compose_route

from support.paths import FIXTURE_DIR, KEY
from support.providers import FixtureElevation, FixtureFeatures

#: A blue, fed in place of the theme's red route colour.
FED_COLOUR = "#2050c2"

#: A width fed in place of the theme's route width, in display pixels.
FED_WIDTH_PX = 4.8

#: A thin and a wide fed width, in display pixels, both drawn in the fed colour.
THIN_WIDTH_PX = 2.0
WIDE_WIDTH_PX = 12.0

#: No labels, no spans and no nib plate, so the route is the top mark on the card.
UNLETTERED = Lettering((), (), None)


class Painted(NamedTuple):
    """The fixture fetched and painted once, in the default style."""

    basemap: Basemap
    plates: Plates
    style: Style


@pytest.fixture(scope="module")
def painted(tmp_path_factory: pytest.TempPathFactory) -> Painted:
    """The fixture fetched and painted once over a copy of the fixture directory."""
    work = tmp_path_factory.mktemp("test-place")
    shutil.copytree(FIXTURE_DIR, work, dirs_exist_ok=True)
    style = Style.default()
    track = Track.from_gpx(work / "track.gpx")
    cache = Cache(work)
    basemap = fetch(track, cache, FixtureFeatures(), FixtureElevation(), style)
    plates = paint(basemap, style, cache.plates_dir(KEY))
    return Painted(basemap, plates, style)


def _middle_route_pixel(card: Image.Image, plates: Plates) -> tuple[int, int, int]:
    """The card's colour under the middle strand point, scaled to the card as `compose` scales it."""
    x, y = plates.strands[len(plates.strands) // 2]
    k = card.width / max(plates.card.display[0], 1)
    rgb = np.asarray(card.convert("RGB"))
    red, green, blue = (int(channel) for channel in rgb[round(y * k), round(x * k)])
    return red, green, blue


def _fed_coloured_pixels(card: Image.Image) -> int:
    """How many of the card's pixels are bluer than red by a clear margin, as the fed colour is."""
    rgb = np.asarray(card.convert("RGB")).astype(int)
    return int(np.count_nonzero(rgb[..., 2] - rgb[..., 0] > 64))


@pytest.mark.golden
@pytest.mark.xdist_group("test_route_ink")
class TestFedRouteInk:
    """The fed colour draws the card's route and the fed width spaces its strands."""

    def test_the_card_draws_the_route_in_the_fed_colour(self, painted: Painted) -> None:
        """The fed card's route is bluer than red where the default card's is redder than blue."""
        fed_style = painted.style.with_route_ink(colour=FED_COLOUR)
        default = compose(
            painted.plates, UNLETTERED, painted.basemap, painted.style, attribution=False
        )
        fed = compose(painted.plates, UNLETTERED, painted.basemap, fed_style, attribution=False)
        default_red, _, default_blue = _middle_route_pixel(default, painted.plates)
        fed_red, _, fed_blue = _middle_route_pixel(fed, painted.plates)
        assert default_red > default_blue
        assert fed_blue > fed_red

    def test_a_fed_width_respaces_the_strands_without_repainting(self, painted: Painted) -> None:
        """A fed width keeps the plates and their hash and moves only the doubled-back points."""
        before = {name: path.stat().st_mtime_ns for name, path in painted.plates.paths.items()}
        fed_style = painted.style.with_route_ink(width_px=FED_WIDTH_PX)
        fed = paint(painted.basemap, fed_style, painted.plates.directory)
        after = {name: path.stat().st_mtime_ns for name, path in fed.paths.items()}
        assert fed.hash == painted.plates.hash
        assert after == before
        assert fed.route_px == painted.plates.route_px
        assert len(fed.strands) == len(painted.plates.strands)
        moved = [
            i
            for i, (fed_point, default_point) in enumerate(
                zip(fed.strands, painted.plates.strands, strict=True)
            )
            if fed_point != default_point
        ]
        doubled = {
            i
            for i, (strand_point, route_point) in enumerate(
                zip(painted.plates.strands, list(painted.plates.route_px), strict=True)
            )
            if strand_point != route_point
        }
        assert moved
        assert set(moved) <= doubled

    def test_a_fed_width_draws_a_wider_line_for_a_non_pen_ink(self, painted: Painted) -> None:
        """For an ink that is not the pen, a wider fed width covers more of the card in its colour."""
        assert painted.style.route_ink.drawn_as != "pen"
        thin_style = painted.style.with_route_ink(colour=FED_COLOUR, width_px=THIN_WIDTH_PX)
        wide_style = painted.style.with_route_ink(colour=FED_COLOUR, width_px=WIDE_WIDTH_PX)
        plain = compose(
            painted.plates, UNLETTERED, painted.basemap, painted.style, attribution=False
        )
        thin = compose(painted.plates, UNLETTERED, painted.basemap, thin_style, attribution=False)
        wide = compose(painted.plates, UNLETTERED, painted.basemap, wide_style, attribution=False)
        # The card's rivers are as blue as the fed colour, so what the plain card has is taken off.
        rivers = _fed_coloured_pixels(plain)
        thin_count = _fed_coloured_pixels(thin) - rivers
        assert thin_count > 0
        assert _fed_coloured_pixels(wide) - rivers > 2 * thin_count


#: A pale card the route is drawn on, and a dark ink to draw it in.
PALE = (235, 235, 235)
DARK_INK = "#401018"
DARK_WASH = (60, 60, 60)


def _routed(
    painted: Painted, background: tuple[int, int, int], **changes: str | float
) -> Image.Image:
    """The route drawn in a dark ink over a flat card, with the ink's fields changed as given."""
    style = painted.style.with_route_ink(colour=DARK_INK)
    ink = dataclasses.replace(style.route_ink, **changes)
    card = Image.new("RGB", painted.plates.card.display, background)
    compose_route(card, painted.plates, list(painted.plates.route_px), ink, 1.0)
    return card


def _brightness(card: Image.Image) -> float:
    """The card's mean brightness over every channel."""
    return sum(ImageStat.Stat(card).mean) / 3


@pytest.mark.golden
@pytest.mark.xdist_group("test_route_ink")
class TestRouteBlendAndOpacity:
    """The route ink's `blend` and `opacity` reach the card."""

    def test_multiply_over_a_dark_wash_is_darker_than_normal(self, painted: Painted) -> None:
        """A multiply route over a dark wash darkens it where a normal route would lighten it."""
        normal = _routed(painted, DARK_WASH, blend="normal")
        multiplied = _routed(painted, DARK_WASH, blend="multiply")
        assert _brightness(multiplied) < _brightness(normal)

    def test_a_pen_route_multiplies_too(self, painted: Painted) -> None:
        """A route drawn from the pen plate honours multiply as the solid route does."""
        style = painted.style.with_route_ink(colour="#c8d0ff")
        ink = dataclasses.replace(style.route_ink, drawn_as="pen")
        multiplied = dataclasses.replace(ink, blend="multiply")
        normal = Image.new("RGB", painted.plates.card.display, DARK_WASH)
        darker = normal.copy()
        compose_route(normal, painted.plates, list(painted.plates.route_px), ink, 1.0)
        compose_route(darker, painted.plates, list(painted.plates.route_px), multiplied, 1.0)
        assert _brightness(darker) < _brightness(normal)

    def test_half_opacity_is_lighter_than_full(self, painted: Painted) -> None:
        """A route at opacity 0.5 leaves a pale card lighter than the same route at 1.0."""
        full = _routed(painted, PALE, opacity=1.0)
        half = _routed(painted, PALE, opacity=0.5)
        assert _brightness(half) > _brightness(full)

    def test_a_theme_without_opacity_reads_one(self, painted: Painted) -> None:
        """The theme's ink, which writes no `opacity`, draws exactly as one that says 1.0."""
        absent = _routed(painted, PALE)
        stated = _routed(painted, PALE, opacity=1.0)
        assert ImageChops.difference(absent, stated).getbbox() is None

    def test_an_unknown_blend_is_rejected(self, painted: Painted) -> None:
        """A blend that is neither normal nor multiply raises, naming it."""
        with pytest.raises(ValueError, match="screen"):
            _routed(painted, PALE, blend="screen")

    def test_an_opacity_outside_zero_to_one_is_rejected(self, painted: Painted) -> None:
        """An opacity above one raises, naming it."""
        with pytest.raises(ValueError, match=r"1\.5"):
            _routed(painted, PALE, opacity=1.5)


#: A violet fed as the route colour, and the pink the markers were lettered in before.
VIOLET = "#6a2c91"
PINK = "#c22050"


def _rgb(colour: str) -> np.ndarray:
    """A `#rrggbb` colour as a float RGB triple."""
    return np.array([int(colour[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)


@pytest.mark.golden
@pytest.mark.xdist_group("test_route_ink")
class TestFedColourLettersTheMarkers:
    """A fed route colour letters the "start" and "finish" markers, not just the line."""

    def test_the_start_label_is_lettered_in_the_fed_colour(self, painted: Painted) -> None:
        """The nib plate's inked pixels in the "start" box are nearer the fed violet than the old pink."""
        fed_style = painted.style.with_route_ink(colour=VIOLET)
        default = letter(painted.plates, painted.basemap, None, painted.style)
        assert default.plate_path is not None
        default_bytes = default.plate_path.read_bytes()
        fed = letter(painted.plates, painted.basemap, None, fed_style)
        assert fed.plate_path is not None
        start = next(lb for lb in fed.labels if lb.kind == "marker" and lb.name == "start")
        with Image.open(fed.plate_path) as opened:
            plate = np.asarray(opened.convert("RGBA")).astype(float)
        k = plate.shape[1] / painted.plates.card.display[0]
        assert start.box is not None
        x0, y0, x1, y1 = (round(v * k) for v in start.box)
        box = plate[y0:y1, x0:x1]
        inked = box[box[..., 3] / 255 >= 0.9][:, :3]
        assert len(inked) > 0
        mean = inked.mean(axis=0)
        assert np.linalg.norm(mean - _rgb(VIOLET)) < np.linalg.norm(mean - _rgb(PINK))
        assert fed.plate_path.read_bytes() != default_bytes
