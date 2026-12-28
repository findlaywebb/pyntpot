"""The map panel: where a place falls and what is there, what each way to make one shows, and what it refuses."""

import logging

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas import MapPanel
from pyntpot.ink import Sheet

BOX = (100.0, 50.0, 1300.0, 950.0)
MAPS = {
    "world": MapPanel.world(BOX),
    "world about 180": MapPanel.world(BOX, 180),
    "globe": MapPanel.globe(BOX, over=(20, 10)),
    "Africa": MapPanel.of(BOX, "Africa"),
    "Antarctica": MapPanel.about(BOX, (0, -90), 30),
    "Mediterranean": MapPanel.between(
        BOX, lngs=(-10, 40), lats=(30, 47), projection=atlas.Mercator(15)
    ),
}


@pytest.mark.parametrize("name", MAPS)
def test_read_undoes_at(name: str) -> None:
    """Every place on a map is read back from its pixel, to a millionth of a degree."""
    panel = MAPS[name]
    lngs, lats = np.meshgrid(np.arange(-179, 180, 13.0), np.arange(-85, 86, 10.0))
    places = np.stack([lngs.ravel(), lats.ravel()], axis=1)
    there = places[panel.shows(places)]
    assert len(there) > 5
    lng, lat = panel.read(panel.at(*there.T))
    assert lat == pytest.approx(there[:, 1], abs=1e-6)
    assert np.abs((lng - there[:, 0] + 180) % 360 - 180).max() < 1e-6


def test_a_place_that_is_not_there_is_refused_by_its_row() -> None:
    """The far side of a globe and a place outside a map of Africa are each refused, with the row and the place."""
    with pytest.raises(ValueError, match="place 1 is at longitude 170 and latitude 0"):
        MAPS["globe"].at([0, 170], [0, 0])
    with pytest.raises(ValueError, match=r"place 2 is at longitude -3\.2 and latitude 55\.9"):
        MAPS["Africa"].at([20, 30, -3.2], [0, 10, 55.9])


def test_a_place_with_no_latitude_is_refused() -> None:
    """A row that is not a number is named, and is not left off the map without a word."""
    with pytest.raises(ValueError, match="place 1 has no longitude or no latitude"):
        MAPS["world"].shows([(0, 0), (10, np.nan)])


@pytest.mark.parametrize(
    ("place", "told"),
    [
        ((-33.9, 151.2), r"latitude 151\.2.*longitude comes first.*\(151\.2, -33\.9\)"),
        ((585_000, 137_000), "latitude 137000.*metres"),
    ],
    ids=["Sydney the wrong way round", "Kent on the National Grid"],
)
def test_a_latitude_past_a_pole_is_refused_with_its_likely_cause(place, told: str) -> None:
    """Sydney with its latitude first is told to turn it round, and a grid's metres to become degrees, wherever a place is taken."""
    world = MapPanel.world(BOX)
    takes = (
        lambda: world.at([0, place[0]], [0, place[1]]),
        lambda: world.shows([(0, 0), place]),
        lambda: world.lines([(0, 0), place]),
        lambda: world.shapes([(0, 0), place, (9, 9)]),
        lambda: world.area_scale([(0, 0), place]),
    )
    for take in takes:
        with pytest.raises(ValueError, match=f"place 1 has the {told}"):
            take()
    for middle in (MapPanel.globe, lambda box, at: MapPanel.about(box, at, 40)):
        with pytest.raises(ValueError, match=told):
            middle(BOX, place)


def test_a_longitude_is_one_place_by_any_of_its_names() -> None:
    """Suva at 178.4 is at -181.6 and at 538.4 as well."""
    world = MapPanel.world(BOX, 180)
    assert world.at([178.4, -181.6, 538.4], -18.1) == pytest.approx(
        np.repeat(world.at(178.4, -18.1), 3, axis=0)
    )


def test_a_way_with_a_place_masked_is_refused() -> None:
    """A gap in a route is refused by its row, and what a mask covers is a gap."""
    route = np.ma.array([(0, 50), (-9999, -9999), (9, 50)], mask=[(0, 0), (1, 1), (0, 0)])
    world = MapPanel.world(BOX)
    for take in (world.lines, world.shapes, world.shows):
        with pytest.raises(ValueError, match="place 1 has no longitude or no latitude"):
            take(route)


def test_shows_tells_near_from_far() -> None:
    """A globe over Africa has Nairobi and not Suva; a point off the map is read as no place."""
    assert MAPS["globe"].shows([(36.8, -1.3), (178.4, -18.1)]).tolist() == [True, False]
    lng, lat = MAPS["globe"].read([(BOX[0], BOX[1])])
    assert np.isnan([lng, lat]).all()


@pytest.mark.parametrize(
    ("which", "projection", "left_out"),
    [
        ("Indonesia", atlas.Azimuthal, ()),
        ("Lesotho", atlas.Conic, ()),
        ("USA", atlas.Conic, ("Alaska", "Hawaii")),
        ("Malaysia", atlas.Azimuthal, ("part of Malaysia",)),
        ("Norway", atlas.Conic, ("Svalbard", "Jan Mayen", "Bouvet Island")),
    ],
    ids=["Indonesia", "Lesotho", "USA", "Malaysia", "Norway"],
)
def test_a_map_of_a_country_has_what_lies_near(which: str, projection, left_out) -> None:
    """Indonesia is whole, and what lies across a sea from the largest piece is left out by name."""
    panel = MapPanel.of(BOX, which)
    assert isinstance(panel.projection, projection)
    assert panel.left_out == left_out


@pytest.mark.parametrize(
    ("which", "places"),
    [
        ("Oceania", [(174.8, -41.3), (178.4, -18.1), (-149.6, -17.5)]),
        ("Southern Europe", [(-3.7, 40.4), (-9.1, 38.7), (1.5, 42.5)]),
        ("Northern Europe", [(-3.2, 55.9), (-6.3, 53.3), (-19.0, 64.8)]),
        ("Africa", [(-23.6, 15.1), (57.6, -20.3), (55.5, -4.7)]),
        (("CHE", "LIE", "NZL"), [(8.2, 46.8), (9.55, 47.15), (174.8, -41.3)]),
    ],
    ids=[
        "Oceania",
        "Southern Europe",
        "Northern Europe",
        "Africa",
        "an inland pair and far islands",
    ],
)
def test_no_country_of_several_goes_missing(which, places) -> None:
    """Wellington, Suva and Papeete are on a map of Oceania, and so for others whose largest piece is not the group's."""
    for box in (BOX, (0.0, 0.0, 300.0, 900.0)):
        assert MapPanel.of(box, which).shows(places).all()


def test_far_pieces_of_several_countries_are_left_out() -> None:
    """A map of France and Spain has Corsica and Majorca and neither Guiana nor the Canaries."""
    panel = MapPanel.of(BOX, ("FRA", "ESP"))
    assert panel.shows([(9.1, 42.2), (3.0, 39.6), (-53, 4), (-15.6, 28.0)]).tolist() == [
        True,
        True,
        False,
        False,
    ]
    assert {"French Guiana", "Canary Islands"} <= {*panel.left_out}


@pytest.mark.parametrize(
    ("lngs", "middle"),
    [((30, 320), 175), ((0, 360), 180), ((-180, 180), 0), ((-169, 191), 11)],
    ids=["the Pacific", "from Greenwich round", "from 180 round", "from the Bering Strait round"],
)
def test_a_stretch_most_of_the_way_round_has_its_own_middle(lngs, middle: float) -> None:
    """New Zealand and Hawaii are between 30 and 320, and on a map of what is; it is cut opposite its middle and nowhere else."""
    panel = MapPanel.between(BOX, lngs=lngs, lats=(-60, 75))
    assert panel.projection == atlas.EqualEarth(middle)
    assert panel.shows([(174.8, -41.3), (-157.8, 21.3), (lngs[0] + 1, 0), (lngs[1] - 1, 0)]).all()


def test_leaving_out_much_of_a_country_is_said(caplog: pytest.LogCaptureFixture) -> None:
    """A map of Malaysia logs one line that names what it lacks, one of France's Corsica none, and a whole one none."""
    with caplog.at_level(logging.INFO, logger="pyntpot.atlas"):
        MapPanel.of(BOX, "Lesotho")
        assert MapPanel.of(BOX, "Malaysia", whole=True).left_out == ()
        assert not caplog.messages
        MapPanel.of(BOX, "Malaysia")
    assert len(caplog.messages) == 1
    assert "leaves out part of Malaysia, 40 per cent of it" in caplog.messages[0]


@pytest.mark.parametrize("name", ["world", "world about 180", "Africa", "Antarctica"])
def test_a_map_chosen_for_you_keeps_areas(name: str) -> None:
    """The size of an area is the same wherever it is on a map that no projection was named for."""
    panel = MAPS[name]
    lngs, lats = np.meshgrid(np.arange(-170, 180, 20.0), np.arange(-80, 81, 10.0))
    places = np.stack([lngs.ravel(), lats.ravel()], axis=1)
    assert panel.area_scale(places[panel.shows(places)]) == pytest.approx(1, abs=1e-3)


def test_a_globe_and_mercator_do_not_keep_areas() -> None:
    """A globe draws an area at its side a half as large at 60 degrees, and Mercator one at 45 twice as large as at the line."""
    assert MAPS["globe"].area_scale([(20, 70)]) == pytest.approx([0.5], abs=1e-3)
    from_line, north = MAPS["Mediterranean"].area_scale([(15, 0), (15, 45)])
    assert north / from_line == pytest.approx(2, abs=1e-2)


def test_a_straight_way_bends_and_is_cut_at_the_edge() -> None:
    """London to Tokyo goes north of both in one piece, and Tokyo to San Francisco is two pieces that end at the edges."""
    panel = MAPS["world"]
    (over,) = panel.lines([(-0.1, 51.5), (139.7, 35.7)])
    ends = panel.at([-0.1, 139.7], [51.5, 35.7])
    assert over[:, 1].min() < ends[:, 1].min() - 50
    pieces = panel.lines([(139.7, 35.7), (-122.4, 37.8)])
    assert len(pieces) == 2
    west, east = panel.rim[:, 0].min(), panel.rim[:, 0].max()
    assert pieces[0][-1, 0] > pieces[0][0, 0]
    assert pieces[1][0, 0] < pieces[1][-1, 0]
    assert west <= pieces[1][0, 0] < pieces[0][-1, 0] <= east


def test_a_way_over_the_pole_reaches_it() -> None:
    """A line from 80 north to 60 north on the far meridian passes the pole and does not go round."""
    pieces = MAPS["world"].lines([(0, 80), (180, 60)])
    _, lats = MAPS["world"].read(np.concatenate(pieces))
    assert lats.max() > 89


def test_opposite_places_have_no_one_way_between_them() -> None:
    """Two places on opposite sides of the Earth are refused, by the rows of both."""
    with pytest.raises(ValueError, match="places 1 and 2 are on opposite sides"):
        MAPS["world"].lines([(10, 5), (0, 0), (180, 0)])


def test_an_area_from_the_caller_is_put_on_the_page() -> None:
    """A square across 180 degrees is two shapes on a map cut there, and one on a map cut at Greenwich."""
    square = [(175, -20), (-175, -20), (-175, -10), (175, -10)]
    assert len(MAPS["world"].shapes(square)) == 2
    assert len(MAPS["world about 180"].shapes(square)) == 1


def test_a_mask_is_the_land() -> None:
    """A mask of Lesotho is one inside it and nothing in Johannesburg, on a proof at half size."""
    panel = MapPanel.of(BOX, "Lesotho")
    sheet = Sheet(w=700, h=500, gran_px=5, scale=0.5)
    mask = panel.mask("Lesotho", sheet)
    inside = (panel.at(28.2, -29.6)[0] * 0.5).astype(int)
    assert mask.shape == (500, 700)
    assert mask[inside[1], inside[0]] == pytest.approx(1)
    assert mask[2, 2] == 0


def test_every_part_of_a_map_counts_disputed_ground_as_the_map_does() -> None:
    """A map made with Crimea in Russia finds it there, by whatever name, and one made without a word in Ukraine."""
    crimea = atlas.countries().lines.names.index("Crimea")
    default = MapPanel.of(BOX, "UKR")
    held = MapPanel.of(BOX, "UKR", disputed="held")
    mine = MapPanel.world(BOX, disputed={"Crimea": "Russia"})
    assert crimea in default.found("Ukraine").parts
    assert crimea not in held.found("Ukraine").parts
    assert crimea in held.found(["RUS", "BLR"]).parts
    assert crimea in mine.found("Europe").only("RUS").parts
    assert crimea in mine.found(None)["RUS"].parts


def test_mercator_has_no_whole_world() -> None:
    """Mercator is refused for the world, because its poles are nowhere, and the message says what to do."""
    with pytest.raises(ValueError, match=r"use MapPanel\.between"):
        MapPanel.world(BOX, projection=atlas.Mercator())


@pytest.mark.parametrize(
    ("lngs", "lats"),
    [((40, -10), (30, 47)), ((-10, 40), (47, 30)), ((-10, 400), (30, 47))],
    ids=["east to west", "north to south", "more than round"],
)
def test_edges_the_wrong_way_round_are_refused(lngs, lats) -> None:
    """A map from east to west, from north to south or more than once round is refused."""
    with pytest.raises(ValueError, match="west to east and south to north"):
        MapPanel.between(BOX, lngs=lngs, lats=lats)


def test_a_box_with_no_room_is_refused() -> None:
    """A box whose right is left of its left is refused."""
    with pytest.raises(ValueError, match="left, top, right, bottom"):
        MapPanel.world((500, 0, 100, 400))


def test_a_country_smaller_than_a_pixel_is_on_the_map() -> None:
    """The Vatican on a map of the world is there to be shaded, and is not refused as off it."""
    world = MapPanel.world((0.0, 0.0, 600.0, 300.0))
    shaded = atlas.Shaded(world, ("VAT",), [1], steps=(5,))
    assert [each.code for each in shaded.groups[0]] == ["VAT"]
