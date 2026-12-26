"""Places the route ran past, and climbs grounded in them, in roads and in features."""

import pytest

from pyntpot.maps.candidates.climbs import rank_climbs
from pyntpot.maps.candidates.landmarks import rank_landmarks
from pyntpot.maps.candidates.places import ground_climbs, place_view, rank_places
from pyntpot.maps.candidates.roads import named_roads
from pyntpot.maps.providers.payload import FeatureNode, FeaturePayload
from pyntpot.maps.track import Track

from .conftest import Route


def _hill(track: Track) -> Track:
    """The fixture track with a synthetic profile: 60 m up, a long descent, then 130 m up."""
    n = len(track.lat)
    ele = tuple(
        100.0 + (i * 0.4 if i < 150 else 60 - (i - 150) * 0.2 if i < 250 else 10 + (i - 250) * 0.5)
        for i in range(n)
    )
    return Track(lat=track.lat, lng=track.lng, ele=ele)


class TestRankPlaces:
    """The settlements the route came near, in the order it passed them."""

    def test_the_fixture_route_passes_its_settlements_in_order(self, skye: Route) -> None:
        """Lusa, Ashaig, Breakish, Breacais Ìosal and Skulamus first, each with its off-route metres."""
        placed = rank_places(skye.payload, skye.projection, skye.track, skye.line)
        assert [
            (c.rank, c.name, c.detail["kind"], c.detail["km"], c.detail["off_route_m"])
            for c in placed[:5]
        ] == [
            (1, "Lusa", "hamlet", 0.1, 209),
            (2, "Ashaig", "hamlet", 1.2, 35),
            (3, "Breakish", "village", 2.69, 32),
            (4, "Breacais Ìosal", "hamlet", 2.99, 643),
            (5, "Skulamus", "hamlet", 4.19, 35),
        ]
        assert [c.rank for c in placed] == list(range(1, 19))

    def test_a_place_carries_where_it_was_passed_and_where_it_is(self, skye: Route) -> None:
        """`span` is the nearest sample twice, `at_m` the metres there and `where` the card point."""
        lusa = rank_places(skye.payload, skye.projection, skye.track, skye.line)[0]
        assert lusa.kind == "place"
        assert lusa.span == (1, 1)
        assert lusa.at_m == pytest.approx(100.0408, abs=1e-4)
        assert lusa.where == pytest.approx((5217.8189, 21183.0565), abs=1e-4)
        assert lusa.detail["lat"] == 57.2557425
        assert lusa.detail["lng"] == -5.8144597

    def test_a_node_that_is_not_a_settlement_or_is_unnamed_is_left_out(self, skye: Route) -> None:
        """Only a city, town, village, hamlet or suburb with a name can be a place."""
        payload = FeaturePayload(
            elements=(
                FeatureNode(
                    id=1, lat=57.2557, lon=-5.8145, tags={"place": "farm", "name": "Harrapool"}
                ),
                FeatureNode(id=2, lat=57.2557, lon=-5.8145, tags={"place": "village"}),
            )
        )
        assert rank_places(payload, skye.projection, skye.track, skye.line) == []

    def test_a_settlement_further_than_seven_hundred_metres_off_is_left_out(
        self, skye: Route
    ) -> None:
        """The route never went near it, so it cannot be what a climb is out of."""
        payload = FeaturePayload(
            elements=(
                FeatureNode(
                    id=1, lat=57.2700, lon=-5.8145, tags={"place": "village", "name": "Broadford"}
                ),
            )
        )
        assert rank_places(payload, skye.projection, skye.track, skye.line) == []


def test_a_place_view_keeps_only_the_keys_asked_for() -> None:
    """The default view is name, kind, kilometre and off-route metres, without coordinates."""
    row = {
        "name": "Rydal",
        "kind": "village",
        "km": 6.92,
        "off_route_m": 227,
        "lat": 54.4472,
        "lng": -2.9797,
    }
    assert place_view(row) == {
        "name": "Rydal",
        "kind": "village",
        "km": 6.92,
        "off_route_m": 227,
    }
    assert place_view(row, ("name",)) == {"name": "Rydal"}


class TestGroundClimbs:
    """Climbs given the language someone on the track would use for them."""

    def test_a_climb_gains_its_grounds_beside_its_own_row(self, skye: Route) -> None:
        """The first synthetic climb is out of Lusa, through five places, up to Duisdeil Mòr."""
        track = _hill(skye.track)
        climbs = rank_climbs(track, skye.line)
        placed = rank_places(skye.payload, skye.projection, track, skye.line)
        grounded = ground_climbs(climbs, placed, [], [], track, skye.line)
        detail = grounded[0].detail
        assert detail["from"] == {
            "name": "Lusa",
            "kind": "hamlet",
            "km": 0.1,
            "off_route_m": 209,
            "km_before_climb": -0.1,
        }
        assert [p["name"] for p in detail["through"]] == [
            "Ashaig",
            "Breakish",
            "Breacais Ìosal",
            "Skulamus",
            "Ceannloch",
        ]
        assert detail["to"]["name"] == "Duisdeil Mòr"
        assert detail["to"]["km_after_top"] == 0.4
        assert [(n["name"], n["distance_m"], n["direction"]) for n in detail["near_start"]] == [
            ("Lusa", 246, "north-west"),
            ("Ashaig", 1226, "south-west"),
            ("Breakish", 2666, "south-west"),
        ]
        assert detail["roads"] == []
        assert detail["features"] == []
        assert list(detail)[-7:] == [
            "from",
            "through",
            "to",
            "near_start",
            "near_top",
            "roads",
            "features",
        ]

    def test_grounding_returns_new_climbs_and_leaves_the_input_alone(self, skye: Route) -> None:
        """The climbs passed in keep their detail; the grounded ones are different objects."""
        track = _hill(skye.track)
        climbs = rank_climbs(track, skye.line)
        before = [dict(c.detail) for c in climbs]
        placed = rank_places(skye.payload, skye.projection, track, skye.line)
        grounded = ground_climbs(climbs, placed, [], [], track, skye.line)
        assert [dict(c.detail) for c in climbs] == before
        assert all("from" not in c.detail for c in climbs)
        assert all("from" in c.detail for c in grounded)
        assert [(g.rank, g.span, g.at_m) for g in grounded] == [
            (c.rank, c.span, c.at_m) for c in climbs
        ]

    def test_a_climb_names_the_roads_it_runs_on(self, skye: Route) -> None:
        """The first synthetic climb runs along two roads, the longer first; the second, along the A851 alone."""
        track = _hill(skye.track)
        roads = named_roads(skye.payload, skye.projection)
        grounded = ground_climbs(rank_climbs(track, skye.line), [], [], roads, track, skye.line)
        assert [c.detail["roads"] for c in grounded] == [
            [
                {"name": "A851", "metres": 10575, "order": 2},
                {"name": "A87", "metres": 4394, "order": 1},
            ],
            [{"name": "A851", "metres": 14720, "order": 1}],
        ]

    def test_a_climb_offers_the_named_features_beside_it_nearest_first(self, skye: Route) -> None:
        """Features within 600 m of the climb come nearest first; a place or a far one is left."""
        track = _hill(skye.track)
        x, y = skye.line[40]
        entries = [
            {"n": "Talisker Distillery", "cls": "attraction", "x": x + 40.0, "y": y, "d": 40},
            {"n": "Christ Church", "cls": "worship", "x": x, "y": y + 30.0, "d": 30},
            {"n": "Portree", "cls": "place", "x": x, "y": y + 5.0, "d": 5},
            {"n": "Beinn Edra", "cls": "summit", "x": x + 5000.0, "y": y, "d": 5000},
        ]
        landmarks = rank_landmarks(entries, skye.projection)
        grounded = ground_climbs(rank_climbs(track, skye.line), [], landmarks, [], track, skye.line)
        assert grounded[0].detail["features"] == [
            {"name": "Christ Church", "class": "worship", "distance_m": 30},
            {"name": "Talisker Distillery", "class": "attraction", "distance_m": 40},
        ]

    def test_a_climb_with_nothing_to_ground_it_says_so_honestly(self, skye: Route) -> None:
        """No places, roads or landmarks: `from` and `to` are `None` and the lists are empty."""
        track = _hill(skye.track)
        grounded = ground_climbs(rank_climbs(track, skye.line), [], [], [], track, skye.line)
        detail = grounded[0].detail
        assert (detail["from"], detail["to"]) == (None, None)
        assert (detail["through"], detail["near_start"], detail["roads"], detail["features"]) == (
            [],
            [],
            [],
            [],
        )
