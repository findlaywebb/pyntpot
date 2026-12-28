"""Regions and the lines they share: outlines dissolved, neighbours that cannot part, and a caller's own GeoJSON."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from pyntpot import atlas
from pyntpot.atlas.shared_lines import joined
from pyntpot.atlas.sphere import degrees, holds, vectors


def _feature(name: str, *rings: list[tuple[float, float]], code: str = "") -> dict[str, Any]:
    """An area of a GeoJSON file, each ring closed."""
    closed = [[*ring, *ring[:1]] for ring in rings]
    return {
        "type": "Feature",
        "properties": {"name": name, "code": code or name[:1]},
        "geometry": {"type": "Polygon", "coordinates": closed},
    }


def _file(folder: Path, *features: dict[str, Any]) -> Path:
    """A GeoJSON file with some areas."""
    path = folder / "areas.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": list(features)}))
    return path


def _square(west: float, south: float, size: float) -> list[tuple[float, float]]:
    """A square's corners, anticlockwise."""
    east, north = west + size, south + size
    return [(west, south), (east, south), (east, north), (west, north)]


def test_two_that_meet_have_one_border(tmp_path: Path) -> None:
    """Two squares side by side have one line between them, one coast each, and one outline together."""
    path = _file(tmp_path, _feature("West", _square(0, 0, 2)), _feature("East", _square(2, 0, 2)))
    two = atlas.Regions.read(path, name="name")
    assert len(two.borders()) == 1
    assert len(two.coasts()) == 2
    assert len(two.rings()) == 1
    assert sum(region.square_km for region in two) == pytest.approx(4 * 2 * 12_308, rel=0.01)


def test_a_file_may_begin_with_a_byte_order_mark(tmp_path: Path) -> None:
    """A file as some programs save it, with a mark before its first letter, is read as any other."""
    path = _file(tmp_path, _feature("Ynys Môn", _square(-4, 53, 1)))
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert atlas.Regions.read(path, name="name")[0].name == "Ynys Môn"


def test_an_empty_ring_beside_an_outline_is_no_part_of_an_area(tmp_path: Path) -> None:
    """An area with an outline and an empty hole is that outline."""
    whole, bare = (_feature("A", _square(0, 0, 1), *more) for more in ([], [[]]))
    sizes = [
        atlas.Regions.read(_file(tmp_path, f), name="name")[0].square_km for f in (whole, bare)
    ]
    assert sizes[0] == sizes[1]


@pytest.mark.parametrize("turned", [False, True], ids=["anticlockwise", "clockwise"])
def test_which_way_a_file_runs_does_not_matter(tmp_path: Path, turned: bool) -> None:
    """An area is as large whether its outline runs one way or the other."""
    ring = _square(10, 50, 1)
    path = _file(tmp_path, _feature("A", ring[::-1] if turned else ring))
    assert atlas.Regions.read(path, name="name")["A"].square_km == pytest.approx(7_800, rel=0.02)


def test_an_area_cut_at_180_degrees_is_whole(tmp_path: Path) -> None:
    """Two halves that a file has on either side of 180 degrees are one outline, with no coast between."""
    halves = {
        "type": "Feature",
        "properties": {"name": "Taveuni"},
        "geometry": {
            "type": "MultiPolygon",
            "coordinates": [
                [[(178, -18), (180, -18), (180, -16), (178, -16), (178, -18)]],
                [[(-180, -18), (-179, -18), (-179, -16), (-180, -16), (-180, -18)]],
            ],
        },
    }
    island = atlas.Regions.read(_file(tmp_path, halves), name="name")["Taveuni"]
    assert len(island.rings) == 1
    assert np.ptp(np.unwrap(degrees(island.rings[0])[:, 0], period=360)) == pytest.approx(3)


@pytest.mark.parametrize("lngs", [(178, 181), (-182, -179)], ids=["past 180", "past -180"])
def test_an_area_that_a_file_runs_on_past_180_degrees_is_the_same(
    tmp_path: Path, lngs: tuple[float, float]
) -> None:
    """An outline that goes on to 181, or begins at -182, is the island that a file cut in two has."""
    (west, east), south, north = lngs, -18, -16
    ring = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    whole = {
        "type": "Feature",
        "properties": {"name": "Taveuni"},
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }
    island = atlas.Regions.read(_file(tmp_path, whole), name="name")["Taveuni"]
    assert len(island.rings) == 1
    lng = degrees(island.rings[0])[:, 0] % 360
    assert (lng.min(), lng.max()) == pytest.approx((178, 181))


def test_a_side_runs_straight_in_degrees(tmp_path: Path) -> None:
    """Between two corners 60 degrees apart on one parallel an area's side keeps to it, though the shortest way is far north of it."""
    ring = [(-100, 40), (-40, 40), (-40, 49), (-100, 49), (-100, 40)]
    box = {
        "type": "Feature",
        "properties": {"name": "a box"},
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }
    area = atlas.Regions.read(_file(tmp_path, box), name="name")["a box"]
    lats = degrees(area.rings[0])[:, 1]
    assert len(lats) > 100
    assert lats.max() == pytest.approx(49)
    assert lats.min() == pytest.approx(40)


def test_a_hole_is_left_out_and_what_fills_it_is_its_own(tmp_path: Path) -> None:
    """A square with a hole that another fills has the ring's area, and the two together have no hole."""
    path = _file(
        tmp_path,
        _feature("Round", _square(0, 0, 3), _square(1, 1, 1)[::-1]),
        _feature("Inside", _square(1, 1, 1)),
    )
    two = atlas.Regions.read(path, name="name")
    assert two["Round"].square_km == pytest.approx(8 * two["Inside"].square_km, rel=0.01)
    assert len(two["Round"].rings) == 2
    assert len(two.rings()) == 1


def test_vowel_signs_part_two_names(tmp_path: Path) -> None:
    """Two villages whose names differ by a vowel sign alone, in Hindi or in Thai, are each found by their own."""
    names = ("बाल", "बिल", "กา", "กี")
    path = _file(
        tmp_path,
        *(_feature(name, _square(3 * n, 0, 1), code=str(n)) for n, name in enumerate(names)),
    )
    villages = atlas.Regions.read(path, name="name", code="code")
    assert [villages[name].code for name in names] == ["0", "1", "2", "3"]


def test_a_name_that_finds_two_areas_is_refused(tmp_path: Path) -> None:
    """Of two parishes called Newport neither is found by the name, and the message has the codes that tell them apart."""
    path = _file(
        tmp_path,
        _feature("Newport", _square(-3, 51, 1), code="W06"),
        _feature("Newport", _square(-5, 52, 1), code="W04"),
    )
    two = atlas.Regions.read(path, name="name", code="code")
    for asks in (two.__getitem__, two.only, lambda name: two.named({name: "Casnewydd"})):
        with pytest.raises(
            ValueError, match="'Newport' is 2 regions: ask for one as 'W06' or 'W04'"
        ):
            asks("Newport")
    assert two["W04"] is two.regions[1]
    assert "Newport" in two


def test_two_areas_that_nothing_tells_apart_are_refused(tmp_path: Path) -> None:
    """Of two whose names differ by an accent, each is found as it is written, and neither by a name written a third way."""
    path = _file(tmp_path, _feature("Ros", _square(0, 0, 1)), _feature("Rós", _square(3, 0, 1)))
    two = atlas.Regions.read(path, name="name")
    assert [two[name].name for name in ("Ros", "Rós")] == ["Ros", "Rós"]
    with pytest.raises(ValueError, match="'ros' is 2 regions: ask for one as 'Ros' or 'Rós'"):
        two["ros"]


@pytest.mark.parametrize(
    ("feature", "told"),
    [
        ({"properties": {"title": "A"}}, "area 0 has no property 'name'; it has 'title'"),
        ({"properties": {"name": "A"}, "geometry": {"type": "Point"}}, "'A' is a Point"),
        (
            _feature("Kent", _square(585_000, 137_000, 50_000)),
            "'Kent': place 0 has the latitude 137000.*metres",
        ),
        (
            _feature("Sydney", [(-33, 151), (-34, 151), (-34, 152)]),
            "'Sydney': .*longitude comes first",
        ),
        (_feature("Kent"), "'Kent' has no outline"),
        (_feature("Kent", []), "'Kent' has no outline"),
        (_feature("Kent", [(0, 51), (1, 51)]), "'Kent' has no outline"),
        ({"properties": {"name": "A"}, "geometry": {"type": "Polygon"}}, "'A' has no outline"),
    ],
    ids=[
        "no name",
        "a point",
        "a grid's metres",
        "latitude first",
        "no rings",
        "an empty ring",
        "a line",
        "no coordinates",
    ],
)
def test_a_file_without_areas_is_refused(
    tmp_path: Path, feature: dict[str, Any], told: str
) -> None:
    """A feature with no such property, one that is no area and one that is not in degrees are each refused by what is wrong."""
    with pytest.raises(ValueError, match=told):
        atlas.Regions.read(_file(tmp_path, feature), name="name")


def test_an_enclave_dissolves() -> None:
    """South Africa has a hole where Lesotho is, and the two together have none."""
    alone, both = atlas.countries("ZAF"), atlas.countries("ZAF", "LSO")
    lesotho = vectors([(28.2, -29.6)])[0]
    assert [holds(each.rings(), lesotho) for each in (alone, both)] == [False, True]


def test_a_name_of_the_callers_own_is_lettered_and_the_old_one_still_finds_it() -> None:
    """Germany called Deutschland is found by either name and by its code."""
    named = atlas.countries().named({"DEU": "Deutschland"})
    assert {named[each].name for each in ("Germany", "Deutschland", "DEU")} == {"Deutschland"}


def test_moving_a_part_takes_it_from_one_and_gives_it_to_the_other() -> None:
    """French Guiana counted in Brazil adds to one what it takes from the other."""
    before = atlas.countries()
    after = before.moved("French Guiana", to="BRA")
    lost = before["FRA"].square_km - after["FRA"].square_km
    assert lost == pytest.approx(83_500, rel=0.02)
    assert after["BRA"].square_km - before["BRA"].square_km == pytest.approx(lost, rel=1e-6)


def test_a_part_is_made_a_region_of_its_own_by_its_code() -> None:
    """French Guiana leaves France, is lettered by its name, has a middle of its own, and is still found in it."""
    parted = atlas.countries("Africa", "FRA").parted("GUF", "Réunion")
    guiana = parted["French Guiana"]
    assert (guiana.code, guiana.name, parted["GUF"]) == ("GUF", "French Guiana", guiana)
    assert guiana.middle == pytest.approx((-53.2, 3.9), abs=0.5)
    assert not {*guiana.parts} & {*parted["France"].parts}
    assert parted["FRA"].middle == atlas.countries()["FRA"].middle
    assert guiana in parted.only("France")


def test_a_region_that_is_one_part_is_left_as_it_is() -> None:
    """To part Kenya from Kenya changes nothing."""
    kenya = atlas.countries("KEN")
    assert kenya.parted("Kenya").regions == kenya.regions


def test_lines_are_joined_end_to_end() -> None:
    """Three lines given out of order, that follow on from one another, are one."""
    places = vectors([(0, 0), (1, 0), (2, 1), (3, 1)])
    lines = joined([places[2:4], places[:2], places[1:3]])
    assert len(lines) == 1
    assert np.array_equal(lines[0], places)
