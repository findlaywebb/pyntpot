"""Seating the name of the place a route starts in once every other name has its seat."""

import pytest

from pyntpot.ink.polyline import Box
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_MARKER, TIER_SETTLEMENT, TIER_START_PLACE
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import Backdrop, box_on_paper
from pyntpot.maps.lettering.placement_log import SeatLog, name_reports
from pyntpot.maps.lettering.span_clear import seg_in_box

from support.lettering import flat_dark, map_card
from support.measure import flat_measure

#: A route that sets off from the middle of the card and runs east.
ROUTE = [(200.0 + 4.0 * k, 150.0) for k in range(45)]


def _measure(text: str, size: float, tracking: float) -> tuple[float, float]:
    """The flat measure, which takes no tracking."""
    return flat_measure(text, size)


def _start() -> LabelDraft:
    """The word where the route begins."""
    return LabelDraft(name="start", kind="marker", tier=TIER_MARKER, px=200.0, py=150.0, size=9.0)


def _lynmouth(tier: int = TIER_START_PLACE) -> LabelDraft:
    """The village the route begins in, mapped at its first point."""
    return LabelDraft(name="Lynmouth", kind="settlement", tier=tier, px=200.0, py=150.0, size=12.0)


def _church() -> LabelDraft:
    """A landmark in the village, on a leader."""
    return LabelDraft(name="Saint Mary the Virgin", kind="church", px=180.0, py=158.0, size=14.0)


def _placed(
    *names: LabelDraft, taken: list[Box] | None = None, log: SeatLog | None = None
) -> dict[str, LabelDraft]:
    """The names placed together, by name."""
    ground = Backdrop(map_card(), ROUTE, flat_dark(), log=log)
    placed = place(list(names), [], ground, taken or [], flat_measure, measure_tracked=_measure)
    return {lb.name: lb for lb in placed}


def _shared(a: Box | None, b: Box | None) -> bool:
    """Whether two boxes share any ground."""
    assert a is not None
    assert b is not None
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


class TestTheStartPlace:
    """An extra name takes the seat the others leave it, and leaves theirs alone."""

    def test_the_word_start_keeps_its_seat_beside_the_first_point(self) -> None:
        """Lynmouth put "start" across the river mouth: with and without it the word stays put."""
        alone = _placed(_church(), _start())
        both = _placed(_church(), _start(), _lynmouth())
        assert list(both) == ["Saint Mary the Virgin", "start", "Lynmouth"]
        for name, lb in alone.items():
            assert both[name].box == lb.box

    def test_seated_in_its_ordinary_turn_it_would_take_that_seat(self) -> None:
        """The same name placed with the settlements moves the word, so the order is what keeps it."""
        alone = _placed(_church(), _start())
        early = _placed(_church(), _start(), _lynmouth(TIER_SETTLEMENT))
        assert early["start"].box != alone["start"].box

    def test_it_keeps_clear_of_the_names_and_the_leaders_already_there(self) -> None:
        """No other name shares its ground, and no leader runs through its letters."""
        placed = _placed(_church(), _start(), _lynmouth())
        lynmouth, church = placed["Lynmouth"], placed["Saint Mary the Virgin"]
        assert not _shared(lynmouth.box, placed["start"].box)
        assert not _shared(lynmouth.box, church.box)
        assert church.leader is not None
        assert lynmouth.box is not None
        assert not seg_in_box(*church.leader, *lynmouth.box)

    def test_it_is_seated_even_where_every_seat_is_taken(self) -> None:
        """The start is always named: on a card with no clear paper it still has a seat on it."""
        lynmouth = _placed(_lynmouth(), taken=[(0.0, 0.0, 400.0, 300.0)])["Lynmouth"]
        assert lynmouth.box is not None
        assert box_on_paper(lynmouth.box, map_card())

    def test_its_report_measures_the_gap_from_the_first_point(self) -> None:
        """The seat reported is the one it holds, and its gap is what lies between it and the start."""
        log = SeatLog()
        lynmouth = _placed(_start(), _lynmouth(), log=log)["Lynmouth"]
        report = name_reports(log)[-1]
        assert report.name == "Lynmouth"
        assert report.seat is not None
        assert report.seat.box == lynmouth.box
        x0, y0, x1, y1 = report.seat.box
        across = max(x0 - 200.0, 0.0, 200.0 - x1)
        down = max(y0 - 150.0, 0.0, 150.0 - y1)
        assert report.seat.costs["gap"] == 4.0 * (across**2 + down**2) ** 0.5

    @pytest.mark.parametrize(
        "px", [40.0, 120.0, 200.0, 330.0], ids=lambda px: f"church-at-{px:.0f}"
    )
    def test_a_reported_placement_seats_it_where_an_unreported_one_does(self, px: float) -> None:
        """Dropping the seats that cannot win, which a report does not do, changes no seat."""
        church = LabelDraft(name="Saint John", kind="church", px=px, py=140.0, size=14.0)
        again = LabelDraft(name="Saint John", kind="church", px=px, py=140.0, size=14.0)
        quick = _placed(church, _start(), _lynmouth())["Lynmouth"]
        full = _placed(again, _start(), _lynmouth(), log=SeatLog())["Lynmouth"]
        assert (quick.box, quick.leader, quick.lines) == (full.box, full.leader, full.lines)
