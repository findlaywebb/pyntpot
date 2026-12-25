"""Moving a name off the many roads it was written across, once every name is on the card."""

from dataclasses import replace

import pytest

from pyntpot.ink.polyline import Box, Point
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_MARKER
from pyntpot.maps.lettering.notes import NOTE_KIND, seat_notes
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import Backdrop, RouteSegments, terms_for
from pyntpot.maps.lettering.placement_flat import best_flat
from pyntpot.maps.lettering.placement_lines import RoadLines, roads_under
from pyntpot.maps.lettering.placement_log import SeatLog, name_reports
from pyntpot.maps.lettering.placement_report import SeatReport
from pyntpot.maps.lettering.placement_spread import CROWDED_ROADS, beside_route, leader_faults
from pyntpot.maps.lettering.span_clear import seg_in_box
from pyntpot.maps.style_placement import PlacementStyle

from support.lettering import flat_dark, map_card
from support.measure import flat_measure

#: A route along the foot of the card, out of every name's way.
FOOT = [(0.0, 295.0), (400.0, 295.0)]

#: The pin of the crowded name on every card here.
PIN = (200.0, 130.0)


def _measure(text: str, size: float, tracking: float) -> tuple[float, float]:
    """The flat measure, which takes no tracking."""
    return flat_measure(text, size)


def _streets(*, through: int = 0) -> list[list[Point]]:
    """Streets down the card every eight pixels, ending 85 pixels below the pin.

    No street runs through the pin itself, so the way straight down from it is open. Every
    `through`-th street runs on to the foot of the card.
    """
    ends = [280.0 if through and k % through == 0 else 215.0 for k in range(50)]
    return [[(8.0 * k + 4.0, 0.0), (8.0 * k + 4.0, end)] for k, end in enumerate(ends)]


def _portree() -> LabelDraft:
    """Portree, a name too short to break, its pin in the thick of the streets."""
    return LabelDraft(name="Portree", kind="town", px=PIN[0], py=PIN[1], size=14.0)


#: A box already taken west of the way down.
WEST = (60.0, 140.0, 150.0, 280.0)


def _finish() -> LabelDraft:
    """The word where the route ends, its cheapest seat clear of `WEST` across the way down."""
    return LabelDraft(name="finish", kind="marker", tier=TIER_MARKER, px=170.0, py=190.0, size=9.0)


def _card(
    names: list[LabelDraft],
    streets: list[list[Point]],
    taken: list[Box] | None = None,
    log: SeatLog | None = None,
) -> list[LabelDraft]:
    """The names placed on a card with those streets."""
    ground = Backdrop(map_card(), FOOT, flat_dark(), streets, log=log)
    return place(names, [], ground, taken or [], flat_measure, measure_tracked=_measure)


def _ordinary(streets: list[list[Point]]) -> LabelDraft:
    """Portree in its cheapest ordinary seat, alone on the card."""
    name = _portree()
    ground = Backdrop(map_card(), FOOT, flat_dark(), streets)
    best_flat(name, terms_for(name, ground, []), flat_measure)
    return name


def _gap(name: LabelDraft) -> float:
    """How far a placed name is from the pin, across or down, whichever is more."""
    assert name.box is not None
    x0, y0, x1, y1 = name.box
    return max(x0 - PIN[0], PIN[0] - x1, y0 - PIN[1], PIN[1] - y1)


#: The furthest an ordinary seat is from its pin.
LAST_RAIL = max(PlacementStyle().leader_rails_px)


def _under(name: LabelDraft, streets: list[list[Point]]) -> int:
    """How many streets a placed name lies across."""
    assert name.box is not None
    return roads_under(name.box, RoadLines.of(streets))


class TestACrowdedName:
    """A name across many roads moves to a seat that is clearly better, or not at all."""

    def test_it_is_seated_past_the_streets(self) -> None:
        """With a street every eight pixels the clear ground is past the last ordinary rail."""
        streets = _streets()
        assert _under(_ordinary(streets), streets) >= CROWDED_ROADS
        (name,) = _card([_portree()], streets)
        assert _under(name, streets) == 0
        assert _gap(name) == PlacementStyle().leader_far_rail_px

    def test_a_name_across_a_few_streets_stays_in_its_ordinary_seat(self) -> None:
        """Streets that cost a name but do not crowd it leave it where it was."""
        streets = _streets()[::3]
        was = _ordinary(streets)
        assert 0 < _under(was, streets) < CROWDED_ROADS
        assert _card([_portree()], streets)[0].box == was.box

    def test_a_few_streets_fewer_do_not_buy_a_longer_leader(self) -> None:
        """Shepherd's Ice Cream went twice as far out to lie across half as many streets."""
        streets = _streets(through=2)
        (name,) = _card([_portree()], streets)
        assert _under(name, streets) >= CROWDED_ROADS
        assert _gap(name) <= LAST_RAIL

    def test_its_leader_is_not_run_through_a_marker_word(self) -> None:
        """Portree's leader ran through "finish", which is seated after it."""
        name, finish = _card([_portree(), _finish()], _streets(), [WEST])
        assert finish.box is not None
        assert seg_in_box(PIN, (PIN[0], 220.0), *finish.box), "the word is not in the way"
        assert name.leader is not None
        assert not seg_in_box(*name.leader, *finish.box)

    def test_no_other_name_moves_for_it(self) -> None:
        """The pass moves the crowded name alone, so "finish" keeps the seat it would have had."""
        ordinary = _ordinary(_streets())
        assert ordinary.box is not None
        (alone,) = _card([_finish()], _streets(), [ordinary.box])
        name, finish = _card([_portree(), _finish()], _streets())
        assert name.box != ordinary.box
        assert finish.box == alone.box

    def test_a_journal_note_is_left_where_it_is(self) -> None:
        """The Storr's note was sent up the side of the route: a note is not moved."""
        streets = _streets()
        ground = Backdrop(map_card(), FOOT, flat_dark(), streets)
        note = replace(_portree(), kind=NOTE_KIND)
        seat_notes([note], ground, [], flat_measure)
        assert _under(note, streets) >= CROWDED_ROADS
        assert _gap(note) <= LAST_RAIL

    def test_the_report_says_the_pass_moved_it(self) -> None:
        """The report holds the seat the name was left in, and that this pass chose it."""
        log = SeatLog()
        (name,) = _card([_portree()], _streets(), log=log)
        (report,) = name_reports(log)
        assert report.chosen_by == "spread"
        assert report.seat is not None
        assert report.seat.box == name.box
        assert report.seat.leader == name.leader


def _faults(
    foot: Point,
    *,
    boxes: list[Box] | None = None,
    leaders: list[tuple[Point, Point]] | None = None,
    roads: list[list[Point]] | None = None,
    route: list[Point] | None = None,
) -> tuple[float, ...]:
    """What a leader from the pin to a foot is charged with, its name past the foot."""
    box = (foot[0], foot[1] - 8.0, foot[0] + 80.0, foot[1] + 8.0)
    seat = SeatReport(box=box, costs={}, leader=(PIN, foot))
    ground = Backdrop(map_card(), route or FOOT, flat_dark())
    return leader_faults(seat, boxes or [], leaders or [], RoadLines.of(roads or []), ground)


class TestLeaderFaults:
    """Each thing a leader does that a reader stumbles on is counted on its own."""

    def test_a_clear_leader_has_none(self) -> None:
        """A leader over open ground is charged with nothing."""
        assert _faults((260.0, 130.0)) == (0.0, 0.0, 0.0, 0.0, 0.0)

    def test_a_name_it_runs_through_is_counted(self) -> None:
        """A word between the pin and the name is one fault."""
        assert _faults((260.0, 130.0), boxes=[(220.0, 120.0, 240.0, 140.0)])[0] == 1.0

    def test_another_leader_is_counted_where_it_crosses_and_where_the_name_lies_on_it(self) -> None:
        """One leader across this one and one under the name are two."""
        across = ((230.0, 100.0), (230.0, 160.0))
        under = ((300.0, 100.0), (300.0, 160.0))
        assert _faults((260.0, 130.0), leaders=[across, under])[1] == 2.0

    def test_a_road_it_runs_over_is_counted_once(self) -> None:
        """Christ Church's leader ran over six roads: each counts, however often it is met."""
        back = [(220.0, 0.0), (220.0, 200.0), (230.0, 200.0), (230.0, 0.0)]
        other = [(240.0, 0.0), (240.0, 200.0)]
        beyond = [(270.0, 0.0), (270.0, 200.0)]
        assert _faults((260.0, 130.0), roads=[back, other, beyond])[2] == 2.0

    def test_crossing_the_route_is_counted(self) -> None:
        """A leader straight across the track crosses it once, and does not run beside it."""
        track = [(230.0, 0.0), (230.0, 295.0)]
        assert _faults((260.0, 130.0), route=track)[3:] == (1.0, 0.0)

    def test_running_along_the_route_is_counted(self) -> None:
        """The Storr's leader ran up beside the track without a crossing to show for it."""
        track = [(200.0, 135.0), (400.0, 135.0)]
        crossings, beside = _faults((280.0, 130.0), route=track)[3:]
        assert crossings == 0.0
        assert beside == pytest.approx(76.0 - 18.0)


@pytest.mark.parametrize("foot", [(203.0, 130.0), (200.0, 130.0)], ids=["within the ring", "none"])
def test_a_leader_that_never_leaves_the_pin_runs_beside_nothing(foot: Point) -> None:
    """The ground beside the pin is not looked at, so a leader that short has no fault."""
    route = RouteSegments.of([(200.0, 0.0), (200.0, 295.0)])
    assert beside_route(PIN, foot, route, 9.0) == 0.0


def test_a_card_with_no_route_has_nothing_to_run_beside() -> None:
    """No route, no fault."""
    assert beside_route(PIN, (260.0, 130.0), RouteSegments(), 9.0) == 0.0
