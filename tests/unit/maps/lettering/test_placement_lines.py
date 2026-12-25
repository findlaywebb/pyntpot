"""How near a name sits to the lines on the map: the roads, its own feature and the route."""

import itertools
import math
import random

import pytest

from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_ROAD
from pyntpot.maps.lettering.picks_lines import road_lines
from pyntpot.maps.lettering.placement_lines import (
    RoadLines,
    near_route,
    off_own,
    off_own_feature,
    on_road,
    points_of,
    road_cost,
    roads_crossed,
    roads_under,
)
from pyntpot.maps.lettering.span_clear import seg_in_box
from pyntpot.maps.style_placement import PlacementStyle

from support.basemaps import hung_card, river_label

#: The shipped prices.
PRICES = PlacementStyle()

#: Boxes the size of a name, spread over a 400 by 300 card by a fixed generator.
BOXES = [
    (x, y, x + 60.0, y + 16.0)
    for rng in (random.Random(115),)
    for x, y in ((rng.uniform(0.0, 340.0), rng.uniform(0.0, 284.0)) for _ in range(200))
]

#: A line that wanders across the card, off its edge and back over itself.
WANDER = [
    (200.0 + 230.0 * math.sin(k / 9.0), 150.0 + 120.0 * math.sin(k / 5.0)) for k in range(120)
]


def test_a_road_name_stays_near_the_road_it_names():
    """Aviemore Road sat far enough off its tarmac to be a guess."""
    # With no leader drawn, the only thing joining a road name to its road is
    # that they are near each other, so distance from its own centreline is a
    # cost in its own right.
    tarmac = [(float(x), 150.0) for x in range(20, 380, 5)]
    near = LabelDraft(
        name="A361", kind="road", px=200.0, py=150.0, tier=TIER_ROAD, size=14.0, baseline=tarmac
    )
    far = LabelDraft(
        name="A361", kind="road", px=200.0, py=150.0, tier=TIER_ROAD, size=14.0, baseline=tarmac
    )
    close = (0.0, 0.0, 40.0, 40.0)
    assert off_own_feature(close, far, points_of(tarmac), PRICES) > 0.0
    assert off_own_feature((190.0, 140.0, 230.0, 160.0), near, points_of(tarmac), PRICES) == 0.0


def test_a_name_is_not_charged_for_crossing_the_thing_it_names():
    """`road_lines` holds the watercourses as well as the tarmac."""
    # For a name set along its own feature that includes the feature itself, so
    # every candidate window scored as "on a road" and the term cancelled out: the
    # Severn could not be moved off a bridge because it was on a road wherever it
    # went.
    water = [(100.0, 400.0), (800.0, 400.0)]
    bridge = [(500.0, 300.0), (500.0, 500.0)]
    name = river_label(40.0)
    kept = off_own([water, bridge], name)
    assert kept == [bridge]
    # A name beside its feature is filtered the same way; everything else stays.
    assert off_own([bridge], name) == [bridge]


def test_an_unnamed_lane_and_a_watercourse_both_cost_a_name_that_crosses_them():
    """A mark on the paper is a mark on the paper, named or not."""
    # Only the named roads were charged, so a label could be laid across an
    # unnamed lane for nothing and a settlement could sit on its own river.
    card = hung_card(400, 300, 1.0)

    named = {
        "roads": [{"n": "A361", "c": "major", "d": [[0, -10], [400, -10]]}],
        "rivers": [{"n": "Lyn", "c": "major", "d": [[0, -60], [400, -60]]}],
        "crossings": [[[0, -120], [400, -120]]],
    }
    lines = road_lines(named, card)
    assert len(lines) == 3, "the lanes and the water are not in the crossing cost"
    for y in (10.0, 60.0, 120.0):
        assert on_road((100.0, y - 4, 200.0, y + 4), RoadLines.of(lines)) == 1.0


def test_a_box_is_on_a_road_exactly_when_one_of_its_segments_touches_it():
    """Testing only the segments whose box is near gives the answer testing every one does."""
    lines = [WANDER, [(50.0, 40.0)], [(20.0, 280.0), (380.0, 20.0)]]
    roads = RoadLines.of(lines)
    every = [
        any(seg_in_box(a, b, *box) for line in lines for a, b in itertools.pairwise(line))
        for box in BOXES
    ]
    assert [bool(on_road(box, roads)) for box in BOXES] == every
    assert len(set(every)) == 2, "the boxes do not try both answers"


def test_each_road_under_a_box_is_counted_once_however_often_it_crosses() -> None:
    """A lane that doubles back under a name is one road, and two lanes are two."""
    back = [(110.0, 0.0), (110.0, 200.0), (130.0, 200.0), (130.0, 0.0)]
    other = [(0.0, 105.0), (300.0, 105.0)]
    beyond = [(0.0, 250.0), (300.0, 250.0)]
    box = (100.0, 100.0, 160.0, 116.0)
    assert roads_under(box, RoadLines.of([back])) == 1
    assert roads_under(box, RoadLines.of([back, beyond, other])) == 2


def test_each_road_a_leader_runs_over_is_counted_once() -> None:
    """A leader meets a lane that doubles back twice and it is one road; one it stops short of is none."""
    back = [(110.0, 0.0), (110.0, 200.0), (130.0, 200.0), (130.0, 0.0)]
    other = [(140.0, 0.0), (140.0, 200.0)]
    beyond = [(200.0, 0.0), (200.0, 200.0)]
    assert roads_crossed((100.0, 100.0), (160.0, 100.0), RoadLines.of([back])) == 1
    assert roads_crossed((100.0, 100.0), (160.0, 100.0), RoadLines.of([back, beyond, other])) == 2
    assert roads_crossed((100.0, 100.0), (160.0, 100.0), RoadLines.of([])) == 0


def test_further_roads_cost_only_what_they_are_priced_at() -> None:
    """Any number of roads costs the first's price, and each further one its own when it has one."""
    lanes = RoadLines.of([[(x, 0.0), (x, 300.0)] for x in (110.0, 120.0, 130.0)])
    box = (100.0, 100.0, 160.0, 116.0)
    assert road_cost(box, lanes, 90.0) == 90.0
    assert road_cost(box, lanes, 90.0, 20.0) == 130.0
    assert road_cost((200.0, 100.0, 260.0, 116.0), lanes, 90.0, 20.0) == 0.0


def test_a_box_on_a_card_with_no_roads_is_on_none():
    """No lines, and a line of one point, are nothing to sit on."""
    assert on_road(BOXES[0], RoadLines.of([])) == 0.0
    assert on_road(BOXES[0], RoadLines.of([[(100.0, 100.0)]])) == 0.0


class TestNearRoute:
    """The route costs a name by its nearest point, each part at its own weight."""

    BOX = (100.0, 100.0, 160.0, 120.0)

    @pytest.mark.parametrize(
        ("point", "gap"),
        [
            pytest.param((165.0, 110.0), 5.0, id="beside"),
            pytest.param((130.0, 94.0), 6.0, id="above"),
            pytest.param((163.0, 124.0), 5.0, id="off a corner"),
        ],
    )
    def test_the_cost_falls_off_with_the_distance_to_the_box(
        self, point: tuple[float, float], gap: float
    ) -> None:
        """The price is full on the box and falls in a straight line to nothing at the reach."""
        route = [(points_of([(0.0, 0.0), point]), 1.0)]
        assert near_route(self.BOX, route, 20.0, PRICES) == pytest.approx(260.0 * (1 - gap / 20.0))
        assert near_route(self.BOX, [(points_of([(130.0, 89.0)]), 1.0)], 5.0, PRICES) == 0.0

    def test_a_part_at_a_lower_weight_is_dear_again_under_the_name(self) -> None:
        """A span's own stretch is discounted beside the name and full price through it."""
        beside, through = points_of([(130.0, 130.0)]), points_of([(130.0, 110.0)])
        assert near_route(self.BOX, [(beside, 0.25)], 20.0, PRICES) == 260.0 * 0.5 * 0.25
        assert near_route(self.BOX, [(through, 0.25)], 20.0, PRICES) == 260.0

    def test_the_dearest_part_sets_the_cost_and_an_empty_one_costs_nothing(self) -> None:
        """Parts are not added up, and a part with no points is passed over."""
        near, far = points_of([(130.0, 125.0)]), points_of([(130.0, 135.0)])
        got = near_route(self.BOX, [(points_of([]), 1.0), (far, 1.0), (near, 1.0)], 20.0, PRICES)
        assert got == 260.0 * 0.75
