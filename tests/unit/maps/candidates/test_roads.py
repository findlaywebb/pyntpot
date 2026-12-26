"""Named roads from the features payload, and the roads a stretch of track runs along."""

import pytest

from pyntpot.maps.candidates.climbs import cumulative
from pyntpot.maps.candidates.roads import named_roads, rank_roads
from pyntpot.maps.projection import track_projection
from pyntpot.maps.providers.payload import FeaturePayload, FeatureWay

from .conftest import Route

#: A short track due north from the Ambleside box's south-west corner, one sample every 44 m.
LATS = [54.4400 + 4e-4 * i for i in range(40)]
LNGS = [-3.0100] * 40


def _way(tags: dict[str, str], coords: list[tuple[float, float]]) -> FeatureWay:
    """One way with its points."""
    return FeatureWay(id=1, points=tuple(coords), tags=tags)


def _alongside(first: int, last: int) -> list[tuple[float, float]]:
    """A line two metres east of the track between two samples."""
    return [(LATS[i], LNGS[i] + 3e-5) for i in range(first, last + 1)]


class TestNamedRoads:
    """Which ways of a payload are roads with something to call them."""

    def test_a_road_is_named_by_its_name_or_failing_that_its_number(self) -> None:
        """A way with a name keeps it, and one with only a `ref` is called by the number."""
        proj, _ = track_projection(LATS, LNGS)
        payload = FeaturePayload(
            elements=(
                _way({"highway": "primary", "name": "Rydal Road", "ref": "A591"}, _alongside(0, 5)),
                _way({"highway": "secondary", "ref": "B5286"}, _alongside(5, 10)),
            )
        )
        roads = named_roads(payload, proj)
        assert [(r["name"], r["ref"], r["kind"]) for r in roads] == [
            ("Rydal Road", "A591", "primary"),
            ("B5286", "B5286", "secondary"),
        ]

    @pytest.mark.parametrize(
        "way",
        [
            _way({"name": "Rydal Hall"}, _alongside(0, 5)),
            _way({"highway": "track"}, _alongside(0, 5)),
            _way({"highway": "footway", "name": "Loughrigg Fell"}, _alongside(0, 0)),
        ],
        ids=["not-a-highway", "no-name-or-number", "one-point"],
    )
    def test_a_way_with_nothing_to_call_it_by_is_left_out(self, way: FeatureWay) -> None:
        """No highway tag, no name or number, or fewer than two points: not a named road."""
        proj, _ = track_projection(LATS, LNGS)
        assert named_roads(FeaturePayload(elements=(way,)), proj) == []

    def test_the_fixture_holds_named_roads_projected_into_card_metres(
        self, ambleside: Route
    ) -> None:
        """The cached payload yields 312 named roads, Langdale Road first, each point a pair."""
        roads = named_roads(ambleside.payload, ambleside.projection)
        assert len(roads) == 312
        assert (roads[0]["name"], roads[0]["kind"], len(roads[0]["pts"])) == (
            "Langdale Road",
            "tertiary",
            13,
        )


class TestRankRoads:
    """The ranking of the roads one stretch of track runs along."""

    def test_the_longest_run_is_first_and_each_names_its_stretch(self) -> None:
        """Two roads beside the track rank by metres run, and carry the span asked about."""
        proj, pts = track_projection(LATS, LNGS)
        payload = FeaturePayload(
            elements=(
                _way({"highway": "residential", "name": "Stockghyll Lane"}, _alongside(0, 14)),
                _way({"highway": "primary", "name": "Lake Road"}, _alongside(14, 39)),
            )
        )
        dist = cumulative(LATS, LNGS)
        ranked = rank_roads(named_roads(payload, proj), tuple(pts), dist, (0, 39))
        assert [(c.rank, c.name, c.detail["order"]) for c in ranked] == [
            (1, "Lake Road", 2),
            (2, "Stockghyll Lane", 1),
        ]
        assert all(c.kind == "road" and c.span == (0, 39) for c in ranked)
        assert all(c.at_m is None and c.where is None for c in ranked)

    def test_a_road_run_for_less_than_a_hundred_metres_is_dropped(self) -> None:
        """A road the track only brushes is not worth a number."""
        proj, pts = track_projection(LATS, LNGS)
        payload = FeaturePayload(
            elements=(_way({"highway": "track", "name": "Millans Park"}, _alongside(0, 1)),)
        )
        dist = cumulative(LATS, LNGS)
        assert rank_roads(named_roads(payload, proj), tuple(pts), dist, (0, 39)) == []

    def test_no_roads_is_no_candidates(self) -> None:
        """An empty road list ranks nothing."""
        _, pts = track_projection(LATS, LNGS)
        assert rank_roads([], tuple(pts), cumulative(LATS, LNGS), (0, 39)) == []

    def test_the_fixture_stretch_runs_along_four_named_roads(self, ambleside: Route) -> None:
        """The whole fixture track runs along Rydal Road for 1019 m, then three shorter roads."""
        roads = named_roads(ambleside.payload, ambleside.projection)
        dist = cumulative(ambleside.track.lat, ambleside.track.lng)
        ranked = rank_roads(roads, ambleside.line, dist, (0, len(ambleside.line) - 1))
        assert [(c.rank, c.name, c.detail["metres"], c.detail["order"]) for c in ranked] == [
            (1, "Rydal Road", 1019, 8),
            (2, "A591", 776, 5),
            (3, "Vicarage Road", 291, 1),
            (4, "Compston Road", 119, 9),
        ]
