"""Seating the name of the place a route starts in, when it is on the map only for that.

Key name: `seat_start_place`, which seats it once every other name has its seat.

The name is an extra one, on the ground a route sets off from, which is where the word "start"
and the names of the first landmarks are. So it takes what they leave. It is tried round
its place at the settlements' gaps and the landmarks' longer ones, with every corner between
them; it pays for each leader already drawn through a seat what a leader pays to cross a name;
and its gap is measured from the route's first point, because the start is what it names.

It moves no other name and draws nothing.

Invariant: the name is always seated, on the paper if any seat of it is.
"""

import math
from dataclasses import replace

from pyntpot.ink.polyline import Box, Point
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER
from pyntpot.maps.lettering.label_sizing import MeasureTracked, kind_measure
from pyntpot.maps.lettering.placement_costs import Backdrop, terms_for
from pyntpot.maps.lettering.placement_flat import best_flat
from pyntpot.maps.lettering.placement_leaders import sit
from pyntpot.maps.lettering.placement_repair import boxes_but
from pyntpot.maps.lettering.placement_report import SeatReport
from pyntpot.maps.lettering.span_clear import seg_in_box


def seat_start_place(
    lb: LabelDraft,
    placed: list[LabelDraft],
    ground: Backdrop,
    fixed: list[Box],
    *,
    measure_tracked: MeasureTracked,
) -> None:
    """Seat the start place where the names already placed leave it the clearest paper.

    Args:
        lb: The start place's name, not yet seated.
        placed: The names already placed.
        ground: What every name on the card is priced against.
        fixed: The boxes of everything that is not in `placed` or is set along a line.
        measure_tracked: How wide and tall a name is, tracking included.
    """
    prices = ground.prices
    near = prices.near_rails_px
    reach = (*near, *(rail for rail in prices.leader_rails_px if rail > max(near)))
    flat = [other for other in placed if other.flat]
    entry = None if ground.log is None else ground.log.open(lb)
    tried = None if entry is None else entry.tried
    leaders = [other.leader for other in flat if other.leader and other.kind not in NO_LEADER]

    def own(box: Box) -> tuple[float, float]:
        return _gap_and_cuts(box, ground, leaders)

    terms = replace(terms_for(lb, ground, boxes_but(lb, flat, fixed), tried), reach=reach, own=own)
    cost = best_flat(lb, terms, kind_measure(measure_tracked, lb.kind))
    assert lb.box is not None
    sit(lb, SeatReport(box=lb.box, costs={"total": cost}, lines=tuple(lb.text_lines)))
    if entry is not None:
        entry.take("cheapest")


def _gap_and_cuts(
    box: Box, ground: Backdrop, leaders: list[tuple[Point, Point]]
) -> tuple[float, float]:
    """What a seat pays for its gap from the route's first point, and for the leaders through it."""
    prices = ground.prices
    x0, y0, x1, y1 = box
    x, y = ground.route_px[0]
    gap = math.hypot(max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1))
    cut = sum(seg_in_box(*leader, *box) for leader in leaders)
    return gap * prices.near_cost_per_px, cut * prices.leader_label_cost
