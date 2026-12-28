"""Every part of an atlas on a globe, on the whole Earth and on a country: where each may stand, and that what is painted is the same picture at any size."""

from dataclasses import fields

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas.page_cutting import on_page_shapes
from pyntpot.atlas.standing import square_px
from pyntpot.charts import COPPER_ENGRAVING, GOUACHE, LITHOGRAPH, Chart, ChartPart, Manner
from pyntpot.charts import paint_chart as painted

SIZE = (480, 400)
BOX = (10.0, 10.0, 470.0, 390.0)


def _maps(box: tuple[float, float, float, float]) -> dict[str, atlas.MapPanel]:
    """A map of each kind in a box."""
    return {
        "globe": atlas.MapPanel.globe(box, over=(15, 20)),
        "world": atlas.MapPanel.world(box),
        "country": atlas.MapPanel.of(box, "Kenya"),
    }


MAPS = _maps(BOX)
_LNGS, _LATS = np.arange(-179.0, 180, 2), np.arange(-89.0, 90, 2)
#: Ranges that run north and south all round the Earth, 3,000 metres from foot to top.
HEIGHTS = atlas.Surface(
    1500 + 1500 * np.sin(np.radians(24 * _LNGS)) * np.ones((len(_LATS), 1)), _LNGS, _LATS
)
SOME = ("Kenya", "Uganda")
#: The names that have room on each kind of map.
NAMED = {"globe": "continents", "world": "continents", "country": "countries"}


def _parts(kind: str, on: atlas.MapPanel) -> list[ChartPart]:
    """Each part that stands on a kind of map: all but the frame of degrees, and on a globe none that wants equal areas."""
    discs = atlas.Discs(on, SOME, (4, 1), most=4, radius_px=12)
    parts: list[ChartPart] = [
        atlas.Tints(on, HEIGHTS, (1000, 2000)),
        atlas.ReliefWash(on, HEIGHTS),
        atlas.Hachures(on, HEIGHTS),
        atlas.Land(on, edged_px=6),
        atlas.Sea(on, lined=3),
        atlas.Rivers(on),
        atlas.Lakes(on),
        atlas.Graticule(on),
        atlas.Isolines(on, HEIGHTS, (1500,)),
        atlas.Flows(on, ["Uganda"], ["Kenya"], [6], px_each=1),
        discs,
        atlas.AmountKey(discs, 4, "Of each", (20, 300)),
        atlas.Cities(on, rank=1),
        atlas.Names(on, NAMED[kind]),
    ]
    if kind != "globe":
        shaded = atlas.Shaded(on, SOME, (1, 2), steps=(1.5,), among=SOME)
        parts += [shaded, atlas.StepsKey(shaded, "Of each", (380, 300))]
        parts.append(atlas.Dots(on, SOME, (3, 2), each=1))
    return parts


@pytest.mark.parametrize("kind", MAPS)
def test_every_part_has_something_on_every_map(kind: str) -> None:
    """None is empty on a globe, on the whole Earth or on Kenya, at a size that has room for names."""
    large = _maps((0, 0, 1000, 800))[kind]
    for part in _parts(kind, large):
        drawn = part.drawn(COPPER_ENGRAVING)
        assert any(len(getattr(drawn, field.name) or ()) for field in fields(drawn)), part


@pytest.mark.parametrize("kind", MAPS)
@pytest.mark.parametrize(
    "manner", [COPPER_ENGRAVING, LITHOGRAPH, GOUACHE], ids=["wash", "crayon", "gouache"]
)
def test_every_part_is_painted_in_every_manner(kind: str, manner: Manner) -> None:
    """All at once on one sheet, on each kind of map that has a place for them, with ink on it and no number that is not one."""
    parts = _parts(kind, MAPS[kind])
    if kind == "country":
        parts.append(atlas.DegreeFrame(MAPS[kind]))
    image = painted(Chart(SIZE, parts, manner=manner), seed=1, scale=0.5)
    assert image.shape == (200, 240, 3)
    assert np.isfinite(image).all()
    assert image.min() < 0.35


@pytest.mark.parametrize("kind", MAPS)
def test_a_map_is_the_same_at_every_size(kind: str) -> None:
    """At a half of its size, at its own and at twice it a map of every part has the same colours in the same places, square by square."""
    chart = Chart(SIZE, _parts(kind, MAPS[kind]))
    half, own, twice = (
        painted(chart, seed=1, scale=scale)
        .reshape(10, round(40 * scale), 12, round(40 * scale), 3)
        .mean(axis=(1, 3))
        for scale in (0.5, 1.0, 2.0)
    )
    assert np.ptp(own.mean(axis=2)) > 0.4
    assert np.abs(half - own).max() < 0.05
    assert np.abs(twice - own).max() < 0.05


def test_what_a_globe_has_no_place_for_is_refused() -> None:
    """On a globe a frame of degrees has no side to stand on, and dots would be thinner at the middle than at the limb; shading is for the caller to accept."""
    globe = MAPS["globe"]
    with pytest.raises(ValueError, match="does not fill its box"):
        atlas.DegreeFrame(globe)
    wide = ("Kenya", "Portugal")
    with pytest.raises(ValueError, match="Dots: this map draws"):
        atlas.Dots(globe, wide, (3, 2), each=1)
    with pytest.raises(ValueError, match="accept_unequal_areas=True"):
        atlas.Shaded(globe, wide, (1, 2), steps=(1.5,))
    atlas.Shaded(globe, wide, (1, 2), steps=(1.5,), accept_unequal_areas=True)


@pytest.mark.parametrize("middle", [0, 90, 178, -179.9, 180])
@pytest.mark.parametrize("country", ["Fiji", "Russia", "Antarctica"])
def test_a_country_is_whole_wherever_the_earth_is_cut(country: str, middle: float) -> None:
    """Across 180 degrees or round a pole, a country has the area it has on the sphere on a map of the world about any meridian."""
    on = atlas.MapPanel.world((0, 0, 2000, 1000), projection=atlas.EqualEarth(middle))
    region = atlas.countries()[country]
    outlines, holes = on_page_shapes(region.rings, on)
    flat = sum(map(square_px, outlines)) - sum(map(square_px, holes))
    # Fiji is a few pixels at this size, whose coast is thinned to half of one.
    within = 0.1 if country == "Fiji" else 0.01
    assert flat / on.px_each**2 * 6371.0088**2 == pytest.approx(region.square_km, rel=within)


@pytest.mark.parametrize(
    ("which", "kind"),
    [
        ("Norway", atlas.Conic),
        ("Africa", atlas.Azimuthal),
        ("Kenya", atlas.Azimuthal),
        ("Antarctica", atlas.Azimuthal),
        (
            ("Africa", "North America", "South America", "Asia", "Europe", "Oceania"),
            atlas.EqualEarth,
        ),
    ],
    ids=["a northern country", "a continent", "at the line", "round a pole", "the Earth"],
)
def test_the_projection_suits_the_place(which: str | tuple[str, ...], kind: type) -> None:
    """A map says in `projection` which was chosen for it: a cone, the plane that touches the middle or an oval."""
    on = atlas.MapPanel.of(BOX, which)
    assert isinstance(on.projection, kind)
    if which == "Antarctica":
        assert abs(on.read([(240, 200)])[1][0]) > 80
