"""The carried countries: found by every name in use, as large as they are, and disputed ground where a caller counts it."""

from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas import carried
from pyntpot.atlas.country_names import told_apart
from pyntpot.atlas.sphere import degrees

#: Areas in square kilometres, from the United Nations' Demographic Yearbook, water inside and all.
PUBLISHED = {
    "ISL": 103_000,
    "ZAF": 1_221_037,
    "LSO": 30_355,
    "UKR": 603_550,
    "BRA": 8_515_767,
    "AUS": 7_692_024,
    "KEN": 580_367,
    "EGY": 1_002_450,
    "MNG": 1_564_116,
    "CHE": 41_285,
    "CAN": 9_984_670,
    "JPN": 377_975,
    "NZL": 268_021,
    "IRL": 70_273,
    "BOL": 1_098_581,
    "NGA": 923_768,
    "KAZ": 2_724_900,
    "MDG": 587_041,
    "PRY": 406_752,
    "POL": 312_696,
}

#: Each place of the reference's table: the part, its country by default, its country as it is held, and whether a line
#: of it is drawn broken.
PLACES = [
    ("Crimea", "UKR", "RUS", True),
    ("Golan Heights", "SYR", "ISR", True),
    ("Northern Cyprus", "CYP", "CYN", True),
    ("Cyprus No Mans Area", "CYP", "CNM", True),
    ("West Bank", "PSE", "PSE", True),
    ("Gaza", "PSE", "PSE", True),
    ("East Jerusalem", "PSE", "ISR", True),
    ("Western Sahara", "ESH", "ESH", True),
    ("Western Sahara, held by Morocco", "ESH", "MAR", True),
    ("Taiwan", "TWN", "TWN", False),
    ("Kosovo", "XKX", "XKX", False),
    ("Somaliland", "SOL", "SOL", True),
    ("Jammu and Kashmir", "IND", "IND", True),
    ("Azad Kashmir", "PAK", "PAK", True),
    ("Gilgit-Baltistan", "PAK", "PAK", True),
    ("Aksai Chin", "CHN", "CHN", True),
    ("Shaksgam Valley", "CHN", "CHN", True),
    ("Siachen Glacier", "KAS", "KAS", True),
    ("Arunachal Pradesh", "IND", "IND", True),
    ("Abkhazia", "GEO", "GEO", False),
    ("South Ossetia", "GEO", "GEO", False),
    ("Transnistria", "MDA", "MDA", False),
    ("Southern Kuril Islands", "RUS", "RUS", False),
    ("Hala'ib Triangle", "EGY", "EGY", True),
    ("Abyei", "SDN", "SDN", True),
    ("Essequibo", "GUY", "GUY", True),
    ("Falkland Islands", "FLK", "FLK", False),
    ("Gibraltar", "GIB", "GIB", False),
    ("Paracel Islands", "CHN", "CHN", False),
    ("Spratly Islands", "PGA", "PGA", False),
    ("Scarborough Reef", "SCR", "SCR", False),
]


def _country_of(regions: atlas.Regions, part: str) -> str:
    """The code of the country that a part is counted in."""
    number = regions.lines.names.index(part)
    return next(region.code for region in regions if number in region.parts)


@pytest.mark.parametrize(
    ("asked", "name"),
    [
        ("Eswatini", "Eswatini"),
        ("Swaziland", "Eswatini"),
        ("Turkey", "Türkiye"),
        ("turkiye", "Türkiye"),
        ("Cape Verde", "Cabo Verde"),
        ("DR Congo", "Democratic Republic of the Congo"),
        ("Congo, Rep.", "Republic of the Congo"),
        ("Ivory Coast", "Côte d'Ivoire"),
        ("Burma", "Myanmar"),
        ("Czech Republic", "Czechia"),
        ("Great Britain", "United Kingdom"),
        ("U.S.A.", "United States"),
        ("St. Lucia", "Saint Lucia"),
        ("ISL", "Iceland"),
        ("is", "Iceland"),
        ("Wales", "Wales"),
        ("Bosnia Herzegovina", "Bosnia and Herzegovina"),
        ("Congo (DRC)", "Democratic Republic of the Congo"),
        ("Tanzania (the United Republic of)", "Tanzania"),
        ("Micronesia (Fed. States of)", "Micronesia"),
        ("Kosovo (under UNSC res. 1244)", "Kosovo"),
    ],
    ids=lambda value: value,
)
def test_a_country_is_found_by_the_names_in_use(asked: str, name: str) -> None:
    """An old name, a table's name, a code of two or three letters and a part's name each find one place."""
    assert [region.name for region in atlas.countries(asked)] == [name]


def test_two_pieces_of_a_country_with_one_name_are_found_by_their_numbers() -> None:
    """The set has Russia in two pieces called that, in Asia and in Europe, and neither is taken for the whole."""
    pieces = atlas.parts_of("RUS")
    with pytest.raises(ValueError, match=r"'Russia' is 2 regions: ask for one as 0 or 1$"):
        pieces["Russia"]
    assert pieces[0].square_km > pieces[1].square_km > 3_500_000
    assert len(pieces.only("Russia")) == len(pieces)


def test_a_country_goes_before_a_group_of_its_name() -> None:
    """Micronesia is the Federated States and not the seven countries of the region, which are found by what they lie in."""
    assert [region.code for region in atlas.countries("Micronesia")] == ["FSM"]
    group = atlas.countries(*(r.code for r in atlas.countries() if "Micronesia" in r.within))
    assert {region.code for region in group} == {"FSM", "GUM", "KIR", "MHL", "MNP", "NRU", "PLW"}
    assert atlas.MapPanel.of((0, 0, 400, 400), "Micronesia").shows([(158.2, 6.9)]).all()


def test_accents_are_forgiven_where_a_letter_is_the_same_without_them() -> None:
    """A Latin or a Greek letter is alike with its accent and without, and a Russian letter with a breve is another."""
    assert told_apart("Réunion") == told_apart("REUNION") == "reunion"
    assert told_apart("Αθήνα") == told_apart("ΑΘΗΝΑ")
    assert told_apart("Бийск") != told_apart("Бииск")


def test_no_name_finds_two_countries() -> None:
    """Every name and code of the set is one country's, whichever way disputed ground is counted."""
    for view in ("restored", "held"):
        owners: dict[str, str] = {}
        for region in atlas.countries(disputed=view):
            for name in region.called:
                assert owners.setdefault(told_apart(name), region.name) == region.name


@pytest.mark.parametrize(
    ("asked", "told"),
    [
        ("Untied Kingdom", "is it 'United Kingdom'?"),
        ("Congo", "is it 'Democratic Republic of the Congo' or 'Republic of the Congo'?"),
        ("Korea", "is it 'South Korea' or 'North Korea'?"),
        ("Zzyzx", "no region is called 'Zzyzx'$"),
    ],
    ids=["a slip", "two countries", "two Koreas", "nothing like it"],
)
def test_a_name_that_finds_nothing_is_refused_with_the_nearest(asked: str, told: str) -> None:
    """A slip is offered what it is most like, a name of two countries both of them, and nonsense nothing."""
    with pytest.raises(ValueError, match=told.replace("?", r"\?")):
        atlas.countries(asked)


def test_a_continent_is_its_countries() -> None:
    """Africa has Lesotho and not Spain, and two continents asked for together are both there."""
    africa = atlas.countries("Africa")
    assert "LSO" in africa
    assert "ESP" not in africa
    both = atlas.countries("Africa", "South America")
    assert len(both) == len(africa) + len(atlas.countries("South America"))


@pytest.mark.parametrize(
    ("asked", "has", "has_not"),
    [("Western Africa", "Ghana", "Kenya"), ("caribbean", "Jamaica", "Mexico")],
    ids=["Western Africa", "the Caribbean"],
)
def test_a_region_of_the_world_is_its_countries(asked: str, has: str, has_not: str) -> None:
    """A part of a continent that the United Nations counts by is found by its name, whatever the case."""
    names = {region.name for region in atlas.countries(asked)}
    assert has in names
    assert has_not not in names


@pytest.mark.parametrize(("code", "square_km"), PUBLISHED.items(), ids=PUBLISHED)
def test_a_country_is_as_large_as_it_is(code: str, square_km: float) -> None:
    """Twenty countries have the area the United Nations publishes, within two parts in a hundred."""
    assert atlas.countries()[code].square_km == pytest.approx(square_km, rel=0.02)


def test_the_long_border_is_on_its_parallel() -> None:
    """Canada and the United States meet at 49 degrees north, to a fiftieth of one, from Lake of the Woods to the sea."""
    every = atlas.countries()
    ours, theirs = every["CAN"].parts, every["USA"].parts
    met = [
        degrees(line)
        for line, (left, right) in zip(every.lines.bent, every.lines.sides.tolist(), strict=True)
        if (left in ours and right in theirs) or (left in theirs and right in ours)
    ]
    points = np.concatenate(met)
    along = points[(points[:, 0] > -122) & (points[:, 0] < -96)]
    assert np.ptp(along[:, 0]) > 25
    assert along[:, 1] == pytest.approx(49, abs=0.02)


def test_a_country_across_180_degrees_is_whole() -> None:
    """Russia's largest outline goes on past 180 degrees, with no side along it."""
    ring = max(atlas.countries()["RUS"].rings, key=len)
    lngs = degrees(ring)[:, 0]
    assert lngs.max() > 179
    assert lngs.min() < -170
    along = [pair for pair in pairwise(180 - np.abs(lngs)) if max(pair) < 1e-3]
    assert not along


def test_the_set_is_small() -> None:
    """The carried file is under half a megabyte."""
    assert Path(carried.__file__).with_name("natural-earth.npz").stat().st_size < 500_000


@pytest.mark.parametrize(
    ("part", "restored", "held", "broken"), PLACES, ids=[place[0] for place in PLACES]
)
def test_disputed_ground_counts_where_the_reference_says(
    part: str, restored: str, held: str, broken: bool
) -> None:
    """Each place of the reference's table is in the country it gives, by default and as it is held, and has the line it gives."""
    assert _country_of(atlas.countries(), part) == restored
    assert _country_of(atlas.countries(disputed="held"), part) == held
    lines = atlas.countries().lines
    touch = (lines.sides == lines.names.index(part)).any(axis=1)
    assert bool(lines.disputed[touch].any()) == broken


def test_the_two_views_differ_in_six_parts() -> None:
    """Nothing is counted in another country by default but the places that the reference names."""
    default, held = atlas.countries(), atlas.countries(disputed="held")
    differ = {
        name
        for name in default.lines.names
        if any(default.lines.names.index(name) in region.parts for region in default)
        and _country_of(default, name) != _country_of(held, name)
    }
    assert differ == {
        "Crimea",
        "Golan Heights",
        "East Jerusalem",
        "Northern Cyprus",
        "Cyprus No Mans Area",
        "Western Sahara, held by Morocco",
    }


def test_islands_in_an_ocean_are_in_the_continent_of_their_part_of_it() -> None:
    """Mauritius and Seychelles are in Africa and the Maldives in Asia, though the survey has them in no continent."""
    assert {"Mauritius", "Seychelles"} <= {each.name for each in atlas.countries("Africa")}
    assert "Maldives" in atlas.countries("Asia")


def test_western_sahara_is_broken_with_morocco_alone() -> None:
    """Its line with Morocco and the one between its parts are disputed, and those with Algeria and Mauritania are not."""
    lines = atlas.countries().lines
    ours = {lines.names.index(n) for n in ("Western Sahara", "Western Sahara, held by Morocco")}
    for name, broken in (("Morocco", True), ("Algeria", False), ("Mauritania", False)):
        other = lines.names.index(name)
        with_it = [
            bool(told)
            for sides, told in zip(lines.sides.tolist(), lines.disputed, strict=True)
            if other in sides and ours.intersection(sides)
        ]
        assert with_it
        assert set(with_it) == {broken}


def test_a_mapping_moves_places_over_the_default() -> None:
    """Crimea and Somaliland go where they are put, a country moved whole is gone, and the Golan Heights stay by default."""
    mine = atlas.countries(disputed={"Crimea": "Russia", "Somaliland": "Somalia"})
    assert _country_of(mine, "Crimea") == "RUS"
    assert _country_of(mine, "Somaliland") == "SOM"
    assert _country_of(mine, "Golan Heights") == "SYR"
    assert "SOL" not in mine
    assert sum(region.square_km for region in mine) == pytest.approx(
        sum(region.square_km for region in atlas.countries()), rel=1e-6
    )


@pytest.mark.parametrize(
    ("disputed", "refusal", "told"),
    [
        ({"Crimeaa": "Russia"}, ValueError, "is it 'Crimea'"),
        ({"Crimea": "Rusia"}, ValueError, "is it 'Russia'"),
        ("mine", ValueError, "'restored', 'held' or places by name"),
    ],
    ids=["no such place", "no such country", "no such view"],
)
def test_a_setting_that_means_nothing_is_refused(disputed, refusal, told) -> None:
    """A place, a country or a view that there is none of is refused, with the nearest name."""
    with pytest.raises(refusal, match=told):
        atlas.countries(disputed=disputed)


def test_the_falklands_and_gibraltar_are_undisputed_and_plainly_named() -> None:
    """Neither has a disputed line on it, nor a second name lettered after the first."""
    every = atlas.countries()
    for code, name in (("FLK", "Falkland Islands"), ("GIB", "Gibraltar")):
        assert every[code].name == name
        assert not atlas.countries(code).disputed_lines()
        assert atlas.countries().named({code: "Another"})[code].name == "Another"


def test_the_parts_of_a_country_are_regions() -> None:
    """The United Kingdom's parts have its four nations, and a part says which country it is in."""
    parts = atlas.parts_of("GBR")
    assert {"England", "Scotland", "Wales", "Northern Ireland"} <= {part.name for part in parts}
    assert "United Kingdom" in parts["Wales"].within
