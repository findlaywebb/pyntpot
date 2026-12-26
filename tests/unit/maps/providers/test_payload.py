"""The features payload reads Overpass JSON into records and writes the cache's file format."""

import dataclasses
import json

import pytest

from pyntpot.maps.providers.payload import (
    FeatureMember,
    FeatureNode,
    FeaturePayload,
    FeatureRelation,
    FeatureWay,
)

from support.paths import FIXTURE_DIR, KEY

#: An Overpass `out geom` reply around Ambleside: a node, a way and a relation, with the
#: keys the basemap never reads beside the ones it does.
REPLY = json.dumps(
    {
        "version": 0.6,
        "generator": "Overpass API",
        "elements": [
            {
                "type": "node",
                "id": 11,
                "lat": 54.4446,
                "lon": -2.9984,
                "tags": {"place": "village", "name": "Ambleside"},
            },
            {
                "type": "way",
                "id": 22,
                "bounds": {"minlat": 54.435, "minlon": -3.01, "maxlat": 54.445, "maxlon": -2.99},
                "nodes": [1, 2, 3],
                "geometry": [
                    {"lat": 54.4441, "lon": -3.0001},
                    None,
                    {"lat": 54.4452, "lon": -2.9977},
                ],
                "tags": {"highway": "primary", "ref": "A591"},
            },
            {
                "type": "relation",
                "id": 33,
                "members": [
                    {
                        "type": "way",
                        "ref": 5,
                        "role": "outer",
                        "geometry": [{"lat": 54.432, "lon": -3.0}, {"lat": 54.435, "lon": -2.99}],
                    },
                    {"type": "node", "ref": 6, "role": "admin_centre", "lat": 54.431, "lon": -2.97},
                    {
                        "type": "way",
                        "ref": 7,
                        "role": "inner",
                        "geometry": [{"lat": 54.43, "lon": -2.996}],
                    },
                ],
                "tags": {"natural": "wood"},
            },
            {"type": "area", "id": 44, "tags": {"name": "Exmoor"}},
        ],
    }
)

#: The records that reply reads to.
RECORDS = FeaturePayload(
    elements=(
        FeatureNode(
            id=11, lat=54.4446, lon=-2.9984, tags={"place": "village", "name": "Ambleside"}
        ),
        FeatureWay(
            id=22,
            points=((54.4441, -3.0001), (54.4452, -2.9977)),
            tags={"highway": "primary", "ref": "A591"},
        ),
        FeatureRelation(
            id=33,
            members=(
                FeatureMember(points=((54.432, -3.00), (54.435, -2.99)), role="outer"),
                FeatureMember(points=((54.43, -2.996),), role="inner"),
            ),
            tags={"natural": "wood"},
        ),
    )
)

#: The cache file those records write.
WRITTEN = (
    '{"elements": ['
    '{"type": "node", "id": 11, "lat": 54.4446, "lon": -2.9984,'
    ' "tags": {"place": "village", "name": "Ambleside"}}, '
    '{"type": "way", "id": 22, "geometry": [{"lat": 54.4441, "lon": -3.0001},'
    ' {"lat": 54.4452, "lon": -2.9977}], "tags": {"highway": "primary", "ref": "A591"}}, '
    '{"type": "relation", "id": 33, "members": ['
    '{"type": "way", "role": "outer", "geometry": [{"lat": 54.432, "lon": -3.0},'
    ' {"lat": 54.435, "lon": -2.99}]}, '
    '{"type": "way", "role": "inner", "geometry": [{"lat": 54.43, "lon": -2.996}]}],'
    ' "tags": {"natural": "wood"}}]}'
)


class TestFromJson:
    """`from_json` reads an Overpass reply, keeping only what the basemap reads."""

    def test_an_overpass_reply_reads_to_the_pinned_records(self) -> None:
        """A node, a way and a relation read to their records, in the reply's order."""
        assert FeaturePayload.from_json(REPLY) == RECORDS

    def test_an_object_without_elements_is_an_empty_payload(self) -> None:
        """A JSON object naming no elements reads as a payload of none."""
        assert FeaturePayload.from_json("{}") == FeaturePayload()

    def test_an_element_without_tags_has_none(self) -> None:
        """A way with no `tags` and no `geometry` reads with neither."""
        got = FeaturePayload.from_json('{"elements": [{"type": "way", "id": 7}]}')
        assert got == FeaturePayload(elements=(FeatureWay(id=7, points=()),))

    @pytest.mark.parametrize(
        "text",
        [
            "<html>busy</html>",
            "[]",
            '{"elements": 3}',
            '{"elements": [{"type": "node", "id": 1}]}',
            '{"elements": [{"type": "way", "geometry": []}]}',
            '{"elements": [{"type": "way", "id": 1, "geometry": [{"lat": 54.431}]}]}',
        ],
        ids=["not-json", "a-list", "elements-a-number", "node-no-place", "way-no-id", "no-lon"],
    )
    def test_a_malformed_payload_is_a_value_error(self, text: str) -> None:
        """Text that is not a payload raises `ValueError`, never a bare lookup error."""
        with pytest.raises(ValueError, match=r".+"):
            FeaturePayload.from_json(text)


class TestToJson:
    """`to_json` writes the cache's file format, which `from_json` reads back."""

    def test_the_records_write_the_pinned_file(self) -> None:
        """The records write the pinned text, byte for byte."""
        assert RECORDS.to_json() == WRITTEN

    def test_the_file_reads_back_equal(self) -> None:
        """A payload written and read back is the payload."""
        assert FeaturePayload.from_json(WRITTEN) == RECORDS

    def test_a_member_with_no_points_survives_the_round_trip(self) -> None:
        """A relation member with no points is written and read back, not dropped."""
        payload = FeaturePayload(
            elements=(FeatureRelation(id=3, members=(FeatureMember(points=()),)),)
        )
        assert FeaturePayload.from_json(payload.to_json()) == payload

    def test_a_committed_fixture_round_trips(self) -> None:
        """The Ambleside fixture, a raw Overpass reply, reads the same before and after a rewrite."""
        read = FeaturePayload.from_json((FIXTURE_DIR / f"overpass-{KEY}.json").read_text())
        assert len(read.elements) == 2316
        assert FeaturePayload.from_json(read.to_json()) == read


class TestRecords:
    """The payload's records are frozen and built by keyword."""

    @pytest.mark.parametrize(
        "record",
        [
            FeatureNode(id=1, lat=54.445, lon=-3.00),
            FeatureWay(id=2, points=()),
            FeatureMember(points=()),
            FeatureRelation(id=3, members=()),
            FeaturePayload(),
        ],
        ids=["node", "way", "member", "relation", "payload"],
    )
    def test_a_record_is_frozen(self, record: object) -> None:
        """Assigning a field of a payload record raises `FrozenInstanceError`."""
        first = dataclasses.fields(record)[0].name  # ty: ignore[invalid-argument-type]
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(record, first, None)

    def test_a_record_takes_only_keywords(self) -> None:
        """A way built by position raises `TypeError`."""
        with pytest.raises(TypeError):
            FeatureWay(2, ())  # ty: ignore[missing-argument, too-many-positional-arguments]

    def test_a_member_is_an_outer_ring_unless_told(self) -> None:
        """A member built without a role is part of the outer edge."""
        assert FeatureMember(points=()).role == "outer"
