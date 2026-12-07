"""The features payload: the nodes, ways and relations a features provider returns.

Key types: `FeaturePayload`, what `Features.features` and `Features.landcover` return,
an ordered tuple of `FeatureNode` (a tagged point), `FeatureWay` (a tagged line or ring
of `(lat, lon)` points) and `FeatureRelation` (a tagged group of `FeatureMember` rings,
each `outer` or `inner`, which is how an area with holes is stated). All are frozen and
keyword-only, and all are exported from `pyntpot.maps`.

Tags are OpenStreetMap's keys and values, because that is the vocabulary the basemap
classifies by: `highway`, `waterway`, `natural`, `landuse`, `place`, `name`, `ref` and
the rest. A provider backed by another source states its data in those tags. An `id` is
whatever integer the source knows an element by; the basemap reads it only to tell one
unnamed road or stream from another, so two unnamed ways must not share one.

`FeaturePayload.to_json` and `FeaturePayload.from_json` are the fetch cache's features
and land cover file format. It is the part of an Overpass API reply (`out geom`) the
basemap reads, so `from_json` reads such a reply directly, and reads the files earlier
versions cached. From an element it keeps `type`, `id`, `tags`, a node's `lat` and
`lon`, a way's `geometry` and a relation's `members` that carry geometry, each with its
`role`; it leaves out everything else, a `null` geometry point and an element of any
other type included.

This module fetches nothing, projects nothing and classifies nothing. It does not check
that a tag means anything, that a ring closes or that an id is unique.

Invariants: the elements keep the order they were given in, because the order of the
basemap's layers follows it; `from_json(payload.to_json()) == payload`; a coordinate is
the float that was read, never rounded.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Self


@dataclass(frozen=True, kw_only=True)
class FeatureNode:
    """One tagged point: a settlement, a peak, a landmark.

    Attributes:
        id: The integer the source knows this point by.
        lat: Its latitude, in degrees.
        lon: Its longitude, in degrees.
        tags: Its OpenStreetMap tags, key to value.
    """

    id: int
    lat: float
    lon: float
    tags: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class FeatureWay:
    """One tagged line, or one ring when its first point is its last.

    Attributes:
        id: The integer the source knows this way by. Two unnamed roads, or two unnamed
            streams, must not share one.
        points: Its `(lat, lon)` points in degrees, in the way's own order.
        tags: Its OpenStreetMap tags, key to value.
    """

    id: int
    points: tuple[tuple[float, float], ...]
    tags: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class FeatureMember:
    """One line of a relation: a ring, or a piece of one, of an area.

    Attributes:
        points: Its `(lat, lon)` points in degrees, in order. The pieces of one ring are
            joined end to end by the basemap.
        role: `inner` for a hole in the area; anything else is its outer edge.
    """

    points: tuple[tuple[float, float], ...]
    role: str = "outer"


@dataclass(frozen=True, kw_only=True)
class FeatureRelation:
    """One tagged area made of several rings: a lake with an island, a wood with a clearing.

    Attributes:
        id: The integer the source knows this relation by.
        members: Its rings, or the pieces of them, in the relation's own order.
        tags: Its OpenStreetMap tags, key to value.
    """

    id: int
    members: tuple[FeatureMember, ...]
    tags: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class FeaturePayload:
    """What a features provider returns for a box: its elements, in order.

    Attributes:
        elements: The nodes, ways and relations. The order is kept: the basemap's roads,
            rivers and areas come out in it.
    """

    elements: tuple[FeatureNode | FeatureWay | FeatureRelation, ...] = ()

    def to_json(self) -> str:
        """Return the payload in the fetch cache's features file format."""
        return json.dumps({"elements": [_element_json(element) for element in self.elements]})

    @classmethod
    def from_json(cls, text: str) -> Self:
        """Read a payload from the fetch cache's features file format, or an Overpass reply.

        A JSON object with no `elements` is an empty payload.

        Raises:
            ValueError: When the text is not JSON, is not an object, or holds a node, way
                or relation without its `id` or its coordinates.
        """
        data = json.loads(text)
        try:
            read = [_element(entry) for entry in data.get("elements", [])]
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"not a features payload: {exc!r}") from exc
        return cls(elements=tuple(element for element in read if element is not None))


def _points(geometry: list[dict[str, Any] | None] | None) -> tuple[tuple[float, float], ...]:
    """An Overpass `geometry` array as `(lat, lon)` points, its `null` points left out."""
    return tuple([(float(g["lat"]), float(g["lon"])) for g in geometry or () if g is not None])


def _tags(entry: dict[str, Any]) -> dict[str, str]:
    """An element's tags, every key and value as text."""
    return {str(key): str(value) for key, value in (entry.get("tags") or {}).items()}


def _element(entry: dict[str, Any]) -> FeatureNode | FeatureWay | FeatureRelation | None:
    """One element of the file format as its record, or None for a type the basemap never reads."""
    kind = entry.get("type")
    if kind == "node":
        return FeatureNode(
            id=int(entry["id"]),
            lat=float(entry["lat"]),
            lon=float(entry["lon"]),
            tags=_tags(entry),
        )
    if kind == "way":
        return FeatureWay(
            id=int(entry["id"]), points=_points(entry.get("geometry")), tags=_tags(entry)
        )
    if kind == "relation":
        members = tuple(
            FeatureMember(points=_points(member["geometry"]), role=str(member.get("role") or ""))
            for member in entry.get("members") or []
            if member.get("geometry") is not None
        )
        return FeatureRelation(id=int(entry["id"]), members=members, tags=_tags(entry))
    return None


def _geometry_json(points: tuple[tuple[float, float], ...]) -> list[dict[str, float]]:
    """Points as an Overpass `geometry` array."""
    return [{"lat": lat, "lon": lon} for lat, lon in points]


def _element_json(element: FeatureNode | FeatureWay | FeatureRelation) -> dict[str, Any]:
    """One record as an element of the file format."""
    if isinstance(element, FeatureNode):
        return {
            "type": "node",
            "id": element.id,
            "lat": element.lat,
            "lon": element.lon,
            "tags": dict(element.tags),
        }
    if isinstance(element, FeatureWay):
        return {
            "type": "way",
            "id": element.id,
            "geometry": _geometry_json(element.points),
            "tags": dict(element.tags),
        }
    return {
        "type": "relation",
        "id": element.id,
        "members": [
            {"type": "way", "role": member.role, "geometry": _geometry_json(member.points)}
            for member in element.members
        ],
        "tags": dict(element.tags),
    }
