"""Moving a name off the many roads it was written across, once every name is on the card.

Key names: `spread_crowded`, the pass; `CROWDED_ROADS`, how many roads make a name crowded;
`ROADS_KEPT`, the share of them a better seat lies across fewer than; `leader_faults`, what a leader
does that a reader stumbles on.

A crowded name is tried at the ordinary rails again, at one rail more and at the corners
between them. It leaves the seat it has only for one that is clearly better: cheaper with
every road charged, across fewer than half as many of them, and with a leader that is worse
in nothing but its length.

It runs last, so every name, "start" and "finish" among them, is there to be kept clear of,
and no other name moves because one did. It does not move a journal note, a name with no
leader or a name set along its line, and it draws nothing.

Invariants: a name that is moved lies across fewer than `ROADS_KEPT` of the roads it did; its
leader runs through no more names or leaders, over no more roads, across the route no more
often and beside it no further; a name with no such seat is left exactly as it was.
"""

import math
from dataclasses import replace

import numpy as np

from pyntpot.ink.polyline import Box, Point, meet
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER, TIER_SPAN
from pyntpot.maps.lettering.label_sizing import MeasureTracked, kind_measure
from pyntpot.maps.lettering.placement_costs import (
    LEADER_ROUTE_SLACK_PX,
    Backdrop,
    RouteSegments,
    leader_crossings,
    leader_route_crossings,
    terms_for,
)
from pyntpot.maps.lettering.placement_flat import best_flat, seat_held
from pyntpot.maps.lettering.placement_leaders import sit
from pyntpot.maps.lettering.placement_lines import RoadLines, roads_crossed, roads_under
from pyntpot.maps.lettering.placement_repair import boxes_but, movable
from pyntpot.maps.lettering.placement_report import SeatReport
from pyntpot.maps.lettering.span_clear import seg_in_box

#: How many roads a name with a leader has to lie across before it is crowded. Three or four
#: streets under a name are ordinary on a city card and cost it little; across half a dozen
#: the strokes run through every other letter.
CROWDED_ROADS = 6

#: The share of its roads a crowded name has to come in under to be moved. A longer leader is a
#: cost the reader pays, and a street or two fewer under the name does not repay it.
ROADS_KEPT = 0.5

#: A segment of the route no longer than this, squared, is a point.
_NO_LENGTH = 1e-12


def spread_crowded(
    placed: list[LabelDraft],
    ground: Backdrop,
    fixed: list[Box],
    *,
    measure_tracked: MeasureTracked,
) -> None:
    """Move each crowded name that has a clearly better seat.

    Args:
        placed: The placed names, moved in place.
        ground: What every name on the card is priced against.
        fixed: The boxes of everything that does not move.
        measure_tracked: How wide and tall a name is, tracking included.
    """
    names = movable(placed)
    for lb in names:
        if lb.kind not in NO_LEADER and lb.tier != TIER_SPAN:
            _spread(lb, names, ground, fixed, measure_tracked)


def _spread(
    lb: LabelDraft,
    names: list[LabelDraft],
    ground: Backdrop,
    fixed: list[Box],
    measure_tracked: MeasureTracked,
) -> None:
    """Move one name to its cheapest clearly better seat, if it is crowded and has one."""
    assert lb.box is not None
    boxes = boxes_but(lb, names, fixed)
    prices = ground.prices
    reach = (*prices.leader_rails_px, prices.leader_far_rail_px)
    terms = replace(
        terms_for(lb, ground, boxes, []), reach=reach, further_road=prices.further_road_cost
    )
    under = roads_under(lb.box, terms.road_lines)
    if under < CROWDED_ROADS:
        return
    leaders = [
        other.leader
        for other in names
        if other is not lb and other.leader is not None and other.kind not in NO_LEADER
    ]
    held = seat_held(lb, terms)
    faults = leader_faults(held, boxes, leaders, terms.road_lines, ground)
    trial = replace(lb)
    best_flat(trial, terms, kind_measure(measure_tracked, lb.kind))
    assert terms.tried is not None
    for seat in sorted(terms.tried, key=lambda seat: seat.cost):
        if seat.cost >= held.cost:
            return
        if roads_under(seat.box, terms.road_lines) >= under * ROADS_KEPT:
            continue
        new = leader_faults(seat, boxes, leaders, terms.road_lines, ground)
        if all(now <= was for now, was in zip(new, faults, strict=True)):
            sit(lb, seat)
            if ground.log is not None:
                ground.log.of(lb).moved(seat, "spread")
            return


def leader_faults(
    seat: SeatReport,
    boxes: list[Box],
    leaders: list[tuple[Point, Point]],
    roads: RoadLines,
    ground: Backdrop,
) -> tuple[float, float, float, float, float]:
    """What a seat's leader does that a reader stumbles on, each to be no worse in a new seat.

    Args:
        seat: The seat, its leader pin first.
        boxes: Every other name's box.
        leaders: Every other name's leader.
        roads: The lines the name is charged for crossing.
        ground: The card's route and prices.

    Returns:
        How many names the leader runs through; how many leaders it crosses, or the name lies
        on; how many roads it runs over; how many times it crosses the route; how far it runs beside the route, in display
        pixels.
    """
    assert seat.leader is not None
    pin, foot = seat.leader
    tangled = sum(meet(pin, foot, *other) is not None for other in leaders)
    tangled += sum(seg_in_box(*other, *seat.box) for other in leaders)
    return (
        leader_crossings(pin, foot, boxes),
        float(tangled),
        float(roads_crossed(pin, foot, roads)),
        leader_route_crossings(pin, foot, ground.segments),
        beside_route(pin, foot, ground.segments, ground.prices.route_reach_px),
    )


def beside_route(pin: Point, foot: Point, route: RouteSegments, reach: float) -> float:
    """How far a leader runs beside the route: what lies within `reach` of it, past a plain crossing.

    A leader straight across the route is within `reach` of it for twice that, which is what
    any leader that has to cross pays, so only what is over that counts. The ground beside
    the pin itself, `LEADER_ROUTE_SLACK_PX` of it, is not looked at.
    """
    run = math.dist(pin, foot)
    if not len(route.starts) or run <= LEADER_ROUTE_SLACK_PX:
        return 0.0
    along = np.arange(LEADER_ROUTE_SLACK_PX, run)[:, None, None]
    points = np.array(pin) + along * (np.array(foot) - np.array(pin)) / run
    way = route.ends - route.starts
    square = np.maximum((way * way).sum(axis=1), _NO_LENGTH)
    at = np.clip(((points - route.starts) * way).sum(axis=2) / square, 0.0, 1.0)
    gaps = np.linalg.norm(points - route.starts - at[:, :, None] * way, axis=2)
    near = np.count_nonzero(gaps.min(axis=1) < reach)
    return max(float(near) - 2.0 * reach, 0.0)
