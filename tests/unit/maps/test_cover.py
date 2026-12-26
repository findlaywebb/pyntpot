"""Land cover rings read from the cached land cover payload."""

import json
from pathlib import Path

import pytest

from pyntpot.maps.cache import Cache
from pyntpot.maps.cover import COVER_ORDER, PAINTED_AS, coastline_chains, cover_rings
from pyntpot.maps.projection import track_projection
from pyntpot.maps.rings import point_in_ring
from pyntpot.maps.sea import sea_from_coast

#: A short synthetic track inside the Ambleside box.
LATS = [54.4400 + 2e-5 * i for i in range(60)]
LNGS = [-3.0100 + 0.00040 * i for i in range(60)]


def test_the_tag_lookup_takes_the_last_class_that_matches(tmp_path: Path) -> None:
    """A way tagged both ways is the one further down the table, which is the wood."""
    way = {
        "type": "way",
        "id": 1,
        "tags": {"landuse": "meadow", "natural": "wood"},
        "geometry": [
            {"lat": 54.4400, "lon": -3.0100},
            {"lat": 54.4400, "lon": -3.0080},
            {"lat": 54.4420, "lon": -3.0080},
            {"lat": 54.4420, "lon": -3.0100},
            {"lat": 54.4400, "lon": -3.0100},
        ],
    }
    (tmp_path / "landcover-iTAGS.json").write_text(json.dumps({"elements": [way]}))
    proj, _ = track_projection(LATS, LNGS)
    clip = (-9000.0, -9000.0, 9000.0, 9000.0)
    assert list(cover_rings("iTAGS", proj, clip, 2.0, Cache(tmp_path))) == ["wood"]


def test_a_box_with_no_land_cover_cached_is_bare_paper(tmp_path: Path) -> None:
    """Where nobody has drawn a field the ground stays paper, and that is honest."""
    proj, _ = track_projection(LATS, LNGS)
    clip = (-100.0, -100.0, 100.0, 100.0)
    assert cover_rings("iNONE", proj, clip, 2.0, Cache(tmp_path)) == {}


def _square(tags: dict[str, str]) -> dict[str, object]:
    """Return a closed way inside the Ambleside box carrying the given tags."""
    return {
        "type": "way",
        "id": 1,
        "tags": tags,
        "geometry": [
            {"lat": 54.4400, "lon": -3.0100},
            {"lat": 54.4400, "lon": -3.0080},
            {"lat": 54.4420, "lon": -3.0080},
            {"lat": 54.4420, "lon": -3.0100},
            {"lat": 54.4400, "lon": -3.0100},
        ],
    }


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ({"landuse": "education"}, ["campus"]),
        ({"amenity": "university"}, ["campus"]),
        ({"amenity": "college"}, ["campus"]),
        ({"amenity": "university", "leisure": "garden"}, ["meadow"]),
    ],
    ids=["education-land", "university", "college", "college-garden-stays-meadow"],
)
def test_education_land_is_campus_ground(
    tmp_path: Path, tags: dict[str, str], expected: list[str]
) -> None:
    """Colleges and schools are campus ground; a garden tag on one still wins."""
    (tmp_path / "landcover-iEDU.json").write_text(json.dumps({"elements": [_square(tags)]}))
    proj, _ = track_projection(LATS, LNGS)
    clip = (-9000.0, -9000.0, 9000.0, 9000.0)
    assert list(cover_rings("iEDU", proj, clip, 2.0, Cache(tmp_path))) == expected


def test_campus_is_washed_as_built_and_labelled_below_the_greens() -> None:
    """Campus takes the built ground's pigment, and a meadow is labelled over it."""
    assert PAINTED_AS["campus"] == "built"
    assert COVER_ORDER.index("campus") < COVER_ORDER.index("meadow")
    assert COVER_ORDER.index("meadow") < COVER_ORDER.index("built")


def test_the_coast_is_cut_at_the_card_edge_and_its_land_is_not_sea(tmp_path: Path) -> None:
    """A coast surveyed a kilometre between vertices still ends on the card edge, land and all."""
    way = {
        "type": "way",
        "id": 1,
        "tags": {"natural": "coastline"},
        "geometry": [{"lat": 54.4406, "lon": -2.971 - 0.0145 * k} for k in range(6)],
    }
    (tmp_path / "overpass-iCOAST.json").write_text(json.dumps({"elements": [way]}))
    proj, _ = track_projection(LATS, LNGS)
    clip = (-2000.0, -3000.0, 2000.0, 3000.0)
    chains = coastline_chains("iCOAST", proj, clip, Cache(tmp_path))
    assert len(chains) == 1
    assert chains[0][0][0] == pytest.approx(clip[2])
    assert chains[0][-1][0] == pytest.approx(clip[0])
    sea = sea_from_coast(chains, clip)
    _, y_coast = proj(54.4406, -3.00)
    assert any(point_in_ring(0.0, y_coast + 1500.0, ring) for ring in sea)
    assert not any(point_in_ring(0.0, y_coast - 1500.0, ring) for ring in sea)
