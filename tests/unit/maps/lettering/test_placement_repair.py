"""The repair pass seats flat names again and never leaves the card dearer."""

import pytest

from pyntpot.ink.polyline import Box
from pyntpot.maps import Style
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import Backdrop, terms_for
from pyntpot.maps.lettering.placement_flat import best_flat
from pyntpot.maps.lettering.placement_log import SeatLog, name_reports
from pyntpot.maps.lettering.placement_repair import card_cost, repair_seats

from support.lettering import flat_dark, map_card
from support.measure import flat_measure

#: A route along the foot of the card, out of every name's way.
ROUTE = [(0.0, 295.0), (400.0, 295.0)]


def _measure(text: str, size: float, tracking: float) -> tuple[float, float]:
    """The flat measure, which takes no tracking."""
    return flat_measure(text, size)


def _crowd() -> list[LabelDraft]:
    """Five landmarks round one valley, near enough that each wants another's room."""
    pins = {
        "Rydal Cave": (190.0, 150.0),
        "Loughrigg Terrace": (205.0, 160.0),
        "Bridge House": (220.0, 145.0),
        "Stock Ghyll Force": (200.0, 135.0),
        "White Moss": (215.0, 170.0),
    }
    return [
        LabelDraft(name=name, kind="monument", px=x, py=y, size=14.0)
        for name, (x, y) in pins.items()
    ]


def _placed(*, repair: bool, log: SeatLog | None = None) -> tuple[list[LabelDraft], Backdrop]:
    """The five names placed, repaired or not, and what they were priced against."""
    ground = Backdrop(map_card(), ROUTE, flat_dark(), repair=repair, log=log)
    return place(_crowd(), [], ground, [], flat_measure, measure_tracked=_measure), ground


def test_the_pass_is_off_unless_the_style_asks() -> None:
    """The default style places each name once."""
    assert Style().lettering.placement_repair is False


def test_a_repaired_card_costs_less_and_keeps_every_name() -> None:
    """On a crowded card the names' cost falls, and the same names are on it in the same order."""
    plain, ground = _placed(repair=False)
    repaired, _ground = _placed(repair=True)
    assert [lb.name for lb in repaired] == [lb.name for lb in plain]
    assert card_cost(repaired, ground, []) < card_cost(plain, ground, [])


def test_a_name_seated_before_the_others_came_moves_off_them() -> None:
    """A name with another laid over it is seated clear of it, and the other stays put."""
    ground = Backdrop(map_card(), ROUTE, flat_dark())
    early, late = _crowd()[:2]
    for lb in (early, late):
        best_flat(lb, terms_for(lb, ground, []), flat_measure)
    assert early.box is not None
    late.box = early.box
    before = card_cost([early, late], ground, [])
    repair_seats([early, late], ground, [], measure_tracked=_measure)
    assert card_cost([early, late], ground, []) < before
    assert _shared(early.box, late.box) == 0.0


def test_a_card_with_nothing_to_gain_is_left_as_it_is() -> None:
    """One name alone has the cheapest seat already, so it is put back exactly."""
    ground = Backdrop(map_card(), ROUTE, flat_dark())
    (name,) = place(_crowd()[:1], [], ground, [], flat_measure, measure_tracked=_measure)
    held = (name.box, name.tx, name.ty, name.anchor, name.leader, name.lines)
    repair_seats([name], ground, [], measure_tracked=_measure)
    assert (name.box, name.tx, name.ty, name.anchor, name.leader, name.lines) == held


def test_a_move_by_the_pass_is_reported_as_one() -> None:
    """The report says which seats the pass chose, and holds the box each name was left with."""
    log = SeatLog()
    placed, _ground = _placed(repair=True, log=log)
    reports = name_reports(log)
    assert "repair" in {report.chosen_by for report in reports}
    for report, lb in zip(reports, placed, strict=True):
        assert report.seat is not None
        assert report.seat.box == lb.box
        assert report.seat.lines == tuple(lb.text_lines)


def _shared(a: Box | None, b: Box | None) -> float:
    """The area two boxes share."""
    assert a is not None
    assert b is not None
    wide, tall = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(wide, 0.0) * max(tall, 0.0)


@pytest.mark.parametrize("fixed", [[], [(100.0, 100.0, 180.0, 116.0)]], ids=["none", "a note"])
def test_a_second_pass_finds_nothing_more(fixed: list[Box]) -> None:
    """The pass settles: run again on its own answer it moves nothing."""
    placed, ground = _placed(repair=True)
    repair_seats(placed, ground, fixed, measure_tracked=_measure)
    boxes = [lb.box for lb in placed]
    repair_seats(placed, ground, fixed, measure_tracked=_measure)
    assert [lb.box for lb in placed] == boxes
