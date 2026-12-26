"""The placement report: every seat's cost by term, the seat taken, and the seats passed over."""

import dataclasses

import pytest
from PIL import Image

from pyntpot.maps import PlacementReport, PlacementStyle, draw_placement
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_ROAD
from pyntpot.maps.lettering.notes import seat_notes
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import Backdrop
from pyntpot.maps.lettering.placement_leaders import uncross_leaders
from pyntpot.maps.lettering.placement_log import RUNNERS_UP, SeatLog, name_reports
from pyntpot.maps.lettering.placement_metrics import measure_placement
from pyntpot.maps.lettering.placement_report import NameReport
from pyntpot.maps.lettering.placement_water import Water

from support.basemaps import river_label
from support.lettering import flat_dark, map_card
from support.measure import flat_measure

#: A route along the foot of the card, out of every name's way.
ROUTE = [(0.0, 295.0), (400.0, 295.0)]

#: A lane down the card and a tarn, so the names have a road and some water to keep off.
LANE = [(230.0, 0.0), (230.0, 300.0)]
TARN = [(120.0, 80.0), (180.0, 80.0), (180.0, 140.0), (120.0, 140.0)]


def _names() -> list[LabelDraft]:
    """Two landmarks close enough to compete, and a road's number along its line."""
    return [
        LabelDraft(name="Bridge House", kind="monument", px=200.0, py=150.0, size=14.0),
        LabelDraft(name="Stock Ghyll Force", kind="waterfall", px=215.0, py=170.0, size=14.0),
        LabelDraft(
            name="A591",
            kind="road",
            px=100.0,
            py=250.0,
            tier=TIER_ROAD,
            size=12.0,
            baseline=[(float(x), 250.0) for x in range(20, 200, 10)],
        ),
    ]


def _placed(
    names: list[LabelDraft], prices: PlacementStyle, log: SeatLog | None
) -> list[LabelDraft]:
    """The names placed on one card at the prices given, noted in `log` when there is one."""
    ground = Backdrop(map_card(), ROUTE, flat_dark(), [LANE], Water([TARN]), prices, log=log)
    return place(
        names,
        [],
        ground,
        [],
        flat_measure,
        measure_tracked=lambda text, size, tracking: flat_measure(text, size),
    )


def _report(prices: PlacementStyle) -> dict[str, NameReport]:
    """The three names' reports at the prices given, by name."""
    log = SeatLog()
    _placed(_names(), prices, log)
    return {report.name: report for report in name_reports(log)}


def test_reporting_a_placement_seats_every_name_where_it_would_have_gone() -> None:
    """Pricing every seat to the end takes the same seats as giving the dear ones up."""
    plain = _placed(_names(), PlacementStyle(), None)
    assert _placed(_names(), PlacementStyle(), SeatLog()) == plain


def test_the_seat_reported_is_the_one_the_name_holds() -> None:
    """Each report's seat has the box and the leader its label was left with."""
    log = SeatLog()
    placed = _placed(_names(), PlacementStyle(), log)
    held = {lb.name: lb for lb in placed}
    for report in name_reports(log):
        assert report.seat is not None
        lb = held[report.name]
        assert report.seat.box == lb.box
        assert report.seat.along == bool(lb.window)
        assert report.seat.leader == (lb.leader if lb.kind != "road" else None)


@pytest.mark.parametrize(
    "prices",
    [
        pytest.param(PlacementStyle(), id="as shipped"),
        pytest.param(
            PlacementStyle(road_cost=5.0, dark_cost=20.0, leader_cost_per_px=2.0), id="retuned"
        ),
    ],
)
def test_every_term_of_every_seat_is_given_and_none_beats_the_one_taken(
    prices: PlacementStyle,
) -> None:
    """The flat seats share one list of terms, and no runner-up costs less than the seat taken."""
    for report in _report(prices).values():
        assert report.seat is not None
        assert len(report.runners_up) == RUNNERS_UP
        assert report.seats_tried > RUNNERS_UP
        for seat in report.runners_up:
            assert seat.cost + seat.bend >= report.seat.cost + report.seat.bend
            assert {"route", "overlap", "dark", "road", "water", "separation"} <= set(seat.costs)
            assert ("along" in seat.costs) == seat.along
            assert ("wrap" in seat.costs) != seat.along


def test_the_prices_show_in_the_terms_they_set() -> None:
    """The same dark grid costs a name in proportion to `dark_cost`, and only that term moves."""
    shipped = _report(PlacementStyle())["Bridge House"].seat
    dearer = _report(PlacementStyle(dark_cost=300.0))["Bridge House"].seat
    assert shipped is not None
    assert dearer is not None
    assert shipped.costs["dark"] == pytest.approx(0.2 * 150.0)
    assert dearer.costs["dark"] == pytest.approx(0.2 * 300.0)
    assert shipped.costs | {"dark": 0.0} == dearer.costs | {"dark": 0.0}


def test_a_broken_name_is_reported_on_the_lines_it_was_priced_for() -> None:
    """A seat for two lines carries both and what the break cost; one for a line carries none."""
    log = SeatLog()
    name = LabelDraft(name="the long climb out of Keswick", kind="monument", px=200.0, py=150.0)
    _placed([name], PlacementStyle(), log)
    forms = {seat.lines: seat.costs["wrap"] for seat in log.names[0].tried}
    assert forms[("the long climb out of Keswick",)] == 0.0
    assert {len(lines): cost for lines, cost in forms.items()} == {1: 0.0, 2: 26.0}


def test_a_name_with_no_seat_is_reported_as_dropped() -> None:
    """A river off the edge of the card has no seat on the paper, and its report has none."""
    log = SeatLog()
    river = river_label(400.0)
    river.px, river.py = 900.0, 900.0
    river.baseline = [(900.0, 900.0), (980.0, 900.0)]
    assert _placed([river], PlacementStyle(), log) == []
    (report,) = name_reports(log)
    assert report.seat is None
    assert report.seats_tried > 0


def test_two_names_swapped_over_are_reported_where_they_were_left() -> None:
    """A swap that uncrosses two leaders moves both reports, and says it was a swap."""
    log = SeatLog()
    ground = Backdrop(map_card(), ROUTE, flat_dark(), log=log)
    a = LabelDraft(name="Bridge House", kind="monument", px=150.0, py=150.0, size=14.0)
    b = LabelDraft(name="Rydal Cave", kind="cave", px=250.0, py=150.0, size=14.0)
    for lb, x in ((a, 290.0), (b, 110.0)):
        lb.box = (x - 45.0, 92.0, x + 45.0, 108.0)
        lb.flat = True
        lb.leader = ((lb.px, lb.py), (x + (45.0 if x < lb.px else -45.0), 100.0))
        log.open(lb)
    uncross_leaders([a, b], ground)
    reports = name_reports(log)
    assert [report.chosen_by for report in reports] == ["swap", "swap"]
    assert [report.seat and report.seat.box for report in reports] == [a.box, b.box]


def test_a_journal_note_is_reported_too() -> None:
    """The caller's notes are seated before `place`, and their seats are kept as well."""
    log = SeatLog()
    note = LabelDraft(name="Lunch by the beck", kind="note", px=200.0, py=150.0, size=14.0)
    seat_notes([note], Backdrop(map_card(), ROUTE, flat_dark(), log=log), [], flat_measure)
    (report,) = name_reports(log)
    assert report.seat is not None
    assert report.seat.box == note.box


class TestMetrics:
    """The card's score counts what a reader would complain of."""

    def _pinned(self, x: float, to: tuple[float, float], name: str = "Rydal") -> LabelDraft:
        """A landmark pinned at `(x, 200)` with its leader drawn to `to`, its box beyond it."""
        box = (to[0] - 20.0, to[1] - 16.0, to[0] + 20.0, to[1])
        return LabelDraft(
            name=name, kind="cave", px=x, py=200.0, leader=((x, 200.0), to), box=box, flat=True
        )

    def test_crossed_leaders_and_their_lengths_are_counted(self) -> None:
        """Two leaders that cross are one crossing, and the lengths are the straight lines'."""
        pair = [self._pinned(100.0, (160.0, 120.0)), self._pinned(160.0, (100.0, 120.0))]
        got = measure_placement(pair, Water(), ROUTE)
        assert (got.names, got.leaders, got.crossed_leaders) == (2, 2, 1)
        assert got.mean_leader_px == got.longest_leader_px == 100.0

    def test_a_name_on_a_lake_and_a_leader_over_it_are_measured(self) -> None:
        """A name on the tarn is on a lake, and the leader's length over the tarn is given."""
        got = measure_placement([self._pinned(150.0, (150.0, 100.0))], Water([TARN]), ROUTE)
        assert got.on_lakes == 1
        assert got.leader_water_px == pytest.approx(40.0, abs=1.5)

    def test_a_leader_over_the_route_is_counted_once_a_name(self) -> None:
        """A route between the pin and the name is one leader over it."""
        track = [(0.0, 160.0), (400.0, 160.0)]
        got = measure_placement([self._pinned(150.0, (150.0, 100.0))], Water(), track)
        assert got.leaders_over_route == 1

    def test_a_card_with_no_names_scores_nothing(self) -> None:
        """No names, no leaders and no length, and what the caller counted is passed through."""
        got = measure_placement([], Water(), ROUTE, dropped=2, cost=3.0)
        assert (got.names, got.leaders, got.mean_leader_px, got.longest_leader_px) == (0, 0, 0, 0)
        assert (got.dropped, got.cost) == (2, 3.0)


def _whole_report() -> PlacementReport:
    """A report of the three names on the 400 by 300 card."""
    log = SeatLog()
    placed = _placed(_names(), PlacementStyle(), log)
    metrics = measure_placement(placed, Water([TARN]), ROUTE)
    return PlacementReport(width=400, height=300, names=name_reports(log), metrics=metrics)


def test_a_report_reads_back_equal_from_its_json() -> None:
    """What `to_json` writes, `from_json` reads into an equal report."""
    report = _whole_report()
    assert PlacementReport.from_json(report.to_json()) == report


def test_text_that_is_no_report_is_refused() -> None:
    """A JSON document of another shape raises `ValueError`."""
    with pytest.raises(ValueError, match="names"):
        PlacementReport.from_json('{"width": 400, "height": 300}')


def test_the_overlay_draws_every_seat_and_leaves_the_card_alone() -> None:
    """The overlay is a new image marked in both colours, at whatever size the card is."""
    card = Image.new("RGB", (800, 600), "white")
    drawn = draw_placement(card, _whole_report())
    assert drawn.size == card.size
    assert card.getcolors() == [(480000, (255, 255, 255))]
    found = {colour for _count, colour in drawn.getcolors(maxcolors=1 << 24) or []}
    assert {(20, 60, 200), (225, 120, 0)} <= found
    report = _whole_report()
    alone = dataclasses.replace(report, names=(), metrics=report.metrics)
    assert draw_placement(card, alone).tobytes() == card.tobytes()
