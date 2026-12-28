"""What ground a name means: a continent's land has what lies on it, its table has whole countries, and strewn islands place no map."""

from collections.abc import Callable
from typing import Any

import numpy as np
import pytest

from pyntpot.atlas import (
    Cities,
    City,
    Lakes,
    Land,
    MapPanel,
    Names,
    Rivers,
    Sea,
    Shaded,
    countries,
)
from pyntpot.atlas.areas import land_in, placing, regions_in
from pyntpot.atlas.standing import holds_points
from pyntpot.charts import COPPER_ENGRAVING
from pyntpot.ink import Sheet

BOX = (0.0, 0.0, 600.0, 600.0)
EVERY = countries()
EUROPE = MapPanel.between(BOX, lngs=(-12, 40), lats=(35, 70))
#: Inland of Cayenne.
CAYENNE = (-53.0, 4.0)


def _names(which: str | tuple[str, ...]) -> set[str]:
    """What the regions are called that an area's ground is of."""
    return {region.name for region in land_in(which, EVERY, "restored")}


@pytest.mark.parametrize(
    ("continent", "theirs"),
    [
        ("South America", {"French Guiana"}),
        ("North America", {"Guadeloupe", "Martinique"}),
        ("Africa", {"Réunion", "Mayotte"}),
    ],
    ids=["South America", "North America", "Africa"],
)
def test_a_continents_land_has_what_lies_on_it(continent: str, theirs: set[str]) -> None:
    """French Guiana is on South America's land, not on Europe's, and France has it when France is asked for."""
    assert theirs <= _names(continent)
    assert "France" not in _names(continent)
    assert not theirs & _names("Europe")
    counted = {region.name for region in regions_in(continent, EVERY, "restored")}
    assert not theirs & counted
    france = regions_in("FRA", EVERY, "restored")
    assert land_in("FRA", EVERY, "restored").parts == france.parts


def test_no_ground_is_there_twice() -> None:
    """South America with France, or with French Guiana by name, has each piece once."""
    for which in (("South America", "FRA"), ("South America", "Europe"), ("Africa", "Africa")):
        parts = [part for region in land_in(which, EVERY, "restored") for part in region.parts]
        assert len(parts) == len({*parts})
    both = {*land_in(("South America", "FRA"), EVERY, "restored").parts}
    assert {*regions_in("FRA", EVERY, "restored").parts} <= both


def test_a_continent_painted_has_no_hole() -> None:
    """Cayenne is in the mask of South America, and in no sea round it; the table of South America still has no France."""
    panel = MapPanel.of(BOX, "South America")
    column, row = np.round(panel.at(*CAYENNE)[0]).astype(int)
    land = panel.mask("South America", Sheet(w=600, h=600, gran_px=5))
    assert land[row, column]
    at = panel.at(*CAYENNE)
    for part, inside in (
        (Land(panel, "#c9b27c", of="South America"), 1),
        (Sea(panel, round="South America"), 0),
    ):
        colours = part.drawn(COPPER_ENGRAVING).colours
        shapes = [ring for each in colours for ring in (*each.shapes, *each.holes)]
        assert np.sum([holds_points(ring, at) for ring in shapes]) % 2 == inside
    with pytest.raises(ValueError, match="row 0: no region is called 'France'"):
        Shaded(panel, ["France"], [1.0], [1], ["#ffffff", "#c9b27c"], among="South America")


def test_strewn_islands_do_not_place_a_continent() -> None:
    """The United States' outlying islands draw no map of North America into the Pacific, and are on one that names them."""
    panel = MapPanel.of(BOX, "North America")
    mexico_city, palmyra = (-99.1, 19.4), (-162.1, 5.9)
    assert panel.shows([mexico_city, palmyra]).tolist() == [True, False]
    america = regions_in(("North America",), EVERY, "restored")
    assert "UMI" in {region.code for region in america}
    assert "UMI" not in {region.code for region in placing("North America", america)}
    assert "UMI" in {region.code for region in placing(("North America", "UMI"), america)}


def test_islands_where_people_live_do() -> None:
    """Cabo Verde, Mauritius and Seychelles are on a map of Africa."""
    africa = regions_in("Africa", EVERY, "restored")
    assert {"CPV", "MUS", "SYC"} <= {region.code for region in placing("Africa", africa)}


@pytest.mark.parametrize(
    ("make", "name"),
    [
        (lambda which: Cities(EUROPE, which), "Paris"),
        (lambda which: Names(EUROPE, which), "France"),
        (lambda which: Rivers(EUROPE, which), "Rhine"),
        (lambda which: Lakes(EUROPE, of=which), "Lake Ladoga"),
        (lambda which: Land(EUROPE, of=which), "FRA"),
    ],
    ids=["cities", "names", "rivers", "lakes", "land"],
)
def test_a_gap_among_what_is_asked_for_is_refused_by_its_row(
    make: Callable[[Any], object], name: str
) -> None:
    """A name that is None, empty, NaN or masked is told of with its row's number, and an array of names is read as a list is."""
    make(np.array([name]))
    make({name: 1.0}.keys())
    with pytest.raises(ValueError, match="this is a mapping of 1"):
        make({name: "La France"})
    for given in (
        [name, None],
        np.array([name, None], object),
        np.array([name, np.nan], object),
        [name, ""],
        np.ma.array([name, name], mask=[False, True]),
    ):
        with pytest.raises(ValueError, match="row 1 has no name"):
            make(given)


@pytest.mark.parametrize(
    ("at", "told"),
    [
        ((48.0, 150.0), r"Cities: Ely: place 0 has the latitude 150.*is it \(150, 48\)"),
        ((np.nan, 50.0), "Cities: Ely: place 0 has no longitude"),
        ((5.0, np.ma.masked), "Cities: Ely: place 0 has no longitude or no latitude"),
    ],
    ids=["swapped", "NaN", "masked"],
)
def test_a_city_of_the_callers_that_is_nowhere_is_refused_by_name(at: Any, told: str) -> None:
    """The message has whose place is wrong, and what is wrong with it."""
    with pytest.raises(ValueError, match=told):
        Cities(EUROPE, [City("Ely", at)])
