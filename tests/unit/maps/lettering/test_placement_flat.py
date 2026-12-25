"""Setting a name flat beside its anchor, broken over lines when that pays."""

from functools import partial

import pytest

from pyntpot.ink.polyline import Box, Point
from pyntpot.letters.hand import Hand
from pyntpot.letters.style import NibStyle
from pyntpot.maps.card import Card
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_RIVER, TIER_SPAN
from pyntpot.maps.lettering.label_sizing import WRAP_LEADING, block_size
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import (
    EDGE_PX,
    Backdrop,
    RouteSegments,
    Terms,
    leader_route_crossings,
    terms_for,
)
from pyntpot.maps.lettering.placement_flat import CROWDED_ROADS, _place_flat, best_flat
from pyntpot.maps.lettering.placement_lines import RoadLines, roads_under
from pyntpot.maps.lettering.span_clear import seg_in_box
from pyntpot.maps.lettering_marks import box_size, label_marks
from pyntpot.maps.style_placement import PlacementStyle

from support.basemaps import hung_card
from support.lettering import finished_label, flat_dark, map_card, open_hand
from support.measure import flat_measure


def test_a_wrapped_name_is_written_on_the_lines_it_reserved():
    """The box is the block's, and the hand writes the block, not the name."""
    card = map_card()
    route = [(0.0, 295.0), (400.0, 295.0)]
    name = LabelDraft(
        name="the long climb out of Aviemore",
        kind="span",
        tier=TIER_SPAN,
        px=200.0,
        py=150.0,
        size=14.0,
    )
    name.lines = ["the long climb", "out of Aviemore"]
    wide, tall = block_size(name.lines, name.size, flat_measure)
    _place_flat(name, wide, tall, Terms(card, flat_dark(), [], [], [(route, 1.0)]), len(name.lines))
    assert name.box is not None
    assert name.text_lines == name.lines
    assert name.box[3] - name.box[1] == pytest.approx(tall)
    # The two baselines both sit inside the box the placer reserved.
    second = name.ty + name.size * WRAP_LEADING
    assert name.box[1] < name.ty < name.box[3]
    assert name.box[1] < second < name.box[3] + name.size


def test_a_leader_is_not_run_through_a_placed_label():
    """The cheapest unpenalised seat is east, but its leader would cut the label between."""
    card = map_card()
    mark = LabelDraft(
        name="Lake Road Chapel", kind="monument", tier=3, px=200.0, py=150.0, size=14.0
    )
    # A narrow placed label just east of the mark: a seat beyond it overlaps nothing,
    # but the line to that seat passes through it.
    wall = (205.0, 120.0, 213.0, 180.0)
    wide, tall = block_size([mark.name], mark.size, flat_measure)
    # West is taken, so the cheap seat left is the one beyond the wall.
    west = (0.0, 100.0, 196.0, 200.0)
    _place_flat(mark, wide, tall, Terms(card, flat_dark(), [wall, west], [], []))
    assert mark.leader is not None
    assert not seg_in_box(mark.leader[0], mark.leader[1], *wall)


def test_a_leader_is_not_run_across_the_route_beside_its_pin():
    """Bean & Bread's pin sits six pixels west of the track, so its name keeps to the west."""
    card = map_card()
    track = [(206.0, float(y)) for y in range(0, 301, 5)]
    mark = LabelDraft(name="Bean & Bread", kind="cafe", tier=3, px=200.0, py=150.0, size=14.0)
    wide, tall = block_size([mark.name], mark.size, flat_measure)
    # The west half of the card a shade darker, so without the crossing priced the
    # cheapest seat is east of the track, at the end of a leader drawn over it.
    dark = {"w": 2, "h": 1, "v": [[0.1, 0.0]]}
    terms = Terms(card, dark, [], [], [(track, 1.0)], segments=RouteSegments.of(track))
    _place_flat(mark, wide, tall, terms)
    assert mark.leader is not None
    assert mark.box is not None
    assert leader_route_crossings(*mark.leader, terms.segments) == 0.0
    assert mark.box[2] < track[0][0], "the name was not kept to its pin's side of the track"


def _streets(apart: int) -> list[list[Point]]:
    """Streets running down the card that far apart, all ending 85 pixels below the pin."""
    return [[(float(x), 0.0), (float(x), 215.0)] for x in range(0, 401, apart)]


def _bridge() -> LabelDraft:
    """Magdalen Bridge, its pin in the thick of the streets."""
    return LabelDraft(name="Magdalen Bridge", kind="bridge", px=200.0, py=130.0, size=14.0)


def _seated_among(streets: list[list[Point]]) -> LabelDraft:
    """The bridge seated on a card with those streets."""
    ground = Backdrop(map_card(), [(0.0, 295.0), (400.0, 295.0)], flat_dark(), streets)
    name = _bridge()
    best_flat(name, terms_for(name, ground, []), flat_measure)
    return name


class TestACrowdedName:
    """A name whose near seats all lie across many roads is tried further out."""

    def test_it_is_seated_past_the_streets(self) -> None:
        """With a street every eight pixels the clear ground is past the last ordinary rail."""
        streets = _streets(8)
        name = _seated_among(streets)
        assert name.box is not None
        assert name.box[1] - 130.0 == PlacementStyle().leader_far_rail_px
        assert roads_under(name.box, RoadLines.of(streets)) == 0

    def test_a_name_across_a_few_streets_stays_near_its_pin(self) -> None:
        """Streets that cost a name but do not crowd it leave it the ordinary rails."""
        streets = _streets(40)
        name = _seated_among(streets)
        assert name.box is not None
        assert 0 < roads_under(name.box, RoadLines.of(streets)) < CROWDED_ROADS
        assert name.leader is not None
        x0, y0, x1, y1 = name.box
        gap = max(x0 - 200.0, 200.0 - x1, y0 - 130.0, 130.0 - y1)
        assert gap <= max(PlacementStyle().leader_rails_px)

    def test_its_report_holds_each_seat_once(self) -> None:
        """The seats priced before it was known to be crowded give way to the crowded prices."""
        name = _bridge()
        terms = Terms(map_card(), flat_dark(), [], _streets(8), [], tried=[])
        best_flat(name, terms, flat_measure)
        assert terms.tried is not None
        seats = {(seat.box, seat.lines) for seat in terms.tried}
        assert len(seats) == len(terms.tried)
        assert max(seat.costs["road"] for seat in terms.tried) > PlacementStyle().road_cost


def _set_flat(name: LabelDraft, card: Card, taken: list[Box]) -> tuple[list[LabelDraft], Hand]:
    """Place one name with a real hand's measures, as the map does, against the boxes taken."""
    hand = open_hand()
    got = place(
        [name],
        [],
        Backdrop(card, [(0.0, card.h - 5.0), (float(card.w), card.h - 5.0)], flat_dark()),
        taken,
        partial(box_size, hand),
        measure_tracked=partial(box_size, hand),
    )
    return got, hand


#: Where a river with no water to run along is anchored near an edge, and the paper already
#: taken beside it, so the cheap seat lies towards that edge.
EDGE_CASES = (
    ((110.0, 150.0), [(115.0, 0.0, 400.0, 300.0)]),
    ((290.0, 150.0), [(0.0, 0.0, 285.0, 300.0)]),
    ((200.0, 30.0), []),
    ((200.0, 270.0), []),
)


@pytest.mark.parametrize(("anchor", "taken"), EDGE_CASES, ids=["left", "right", "top", "bottom"])
def test_a_tracked_name_set_flat_near_the_edge_is_written_inside_the_paper(
    anchor: Point, taken: list[Box]
) -> None:
    """Every glyph of a river name set flat, as wide as the hand tracks it, stays in its box."""
    card = map_card()
    river = LabelDraft(
        name="Afon Arddu", kind="river", px=anchor[0], py=anchor[1], tier=TIER_RIVER, size=18.0
    )
    got, hand = _set_flat(river, card, taken)
    assert got == [river]
    assert river.box is not None
    _assert_on_paper(river, hand, card)
    xs = [x for mark in label_marks(hand, finished_label(river), NibStyle()) for x, _y in mark.pts]
    assert river.box[0] <= min(xs)
    assert max(xs) <= river.box[2]


def test_a_river_name_on_water_running_off_the_card_slides_along_it_onto_the_paper():
    """A river whose water leaves by the left edge is named on a reach wholly on the paper."""
    card = map_card()
    water = [(-120.0 + x * 4.0, 150.0) for x in range(70)]
    river = LabelDraft(
        name="Afon Arddu", kind="river", px=5.0, py=150.0, tier=TIER_RIVER, size=18.0
    )
    river.baseline = water
    got, hand = _set_flat(river, card, [])
    assert got == [river]
    assert river.window, "the river was not set along its own water"
    _assert_on_paper(river, hand, card)


def _assert_on_paper(name: LabelDraft, hand: Hand, card: Card) -> None:
    """Every point the hand writes for a placed name lies inside the card's torn margin."""
    marks = label_marks(hand, finished_label(name), NibStyle())
    xs = [x for mark in marks for x, _y in mark.pts]
    ys = [y for mark in marks for _x, y in mark.pts]
    assert xs
    assert min(xs) > EDGE_PX
    assert max(xs) < card.w - EDGE_PX
    assert min(ys) > EDGE_PX
    assert max(ys) < card.h - EDGE_PX


def test_a_river_name_with_no_seat_on_the_paper_is_dropped():
    """A river name wider than the paper, with no water to run along, is not lettered at all."""
    card = hung_card(120, 90, 1.0, top=90.0)
    river = LabelDraft(
        name="Afon Nant Peris", kind="river", px=60.0, py=45.0, tier=TIER_RIVER, size=18.0
    )
    got, _hand = _set_flat(river, card, [])
    assert got == []
