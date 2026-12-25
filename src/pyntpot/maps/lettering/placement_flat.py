"""Setting a name flat beside its anchor, on the cheapest rail, broken over lines when that pays.

Key names: `_place_flat`, one horizontal name tried on every side of its anchor at every
rail of the ladder; `course_anchors`, the points a flat river name may be seated beside
along its own course; `best_flat`, the cheapest answer over every way the name may be
broken; `seat_costs`, what each term of one seat costs, and `seat_held`, the seat a name
moved since holds. The prices the answers are weighed in are the style's (`PlacementStyle`).

It does not set a name along a line, choose the order names are placed in or swap
leaders afterwards, and it draws nothing.

Each position is priced on the water under it and its backing wash too (`water_cost`),
except for a name written on the water.

Invariants: a position on the paper always beats one off it, and the label is left
holding the form and the position that won; a placement being reported (`Terms.tried`)
prices every seat to the end and seats the name where any other would.
"""

import math
from dataclasses import replace
from typing import Any

import numpy as np

from pyntpot.ink.polyline import Box, Point, cumulative_length
from pyntpot.maps.card import Card
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER, TIER_SPAN, Measure
from pyntpot.maps.lettering.label_sizing import WRAP_LEADING, block_size, wrap_forms
from pyntpot.maps.lettering.placement_costs import (
    EDGE_PX,
    Terms,
    box_on_paper,
    darkness,
    leader_crossings,
    leader_route_crossings,
    overlap,
    separation,
)
from pyntpot.maps.lettering.placement_lines import (
    near_route,
    off_own_feature,
    points_of,
    road_cost,
    roads_under,
)
from pyntpot.maps.lettering.placement_marks import mark_gap, mark_through
from pyntpot.maps.lettering.placement_report import SeatReport, total
from pyntpot.maps.lettering.placement_water import water_cost
from pyntpot.maps.lettering.placement_window import on_line

#: The fewest points that make a line.
_FEWEST_FOR_A_LINE = 2

#: The kinds whose flat name may be seated beside any point of its own course,
#: not only beside its anchor, and how many points along it are tried. A river
#: that could not be written along its water still has the whole of its water
#: to be named beside; its anchor may sit in a lake or between two streams with
#: no dry paper within a rail of it.
COURSE_KINDS = ("river",)

COURSE_ANCHORS = 12


#: How many roads a name with a leader has to lie across in its cheapest seat before it is
#: crowded: tried further out, and charged for each road rather than once for them all. Three
#: or four streets under a name are ordinary on a city card and cost it little; across half a
#: dozen the strokes run through every other letter.
CROWDED_ROADS = 6


def best_flat(
    lb: LabelDraft, terms: Terms, measure_fn: Measure, forms: list[list[str]] | None = None
) -> float:
    """The cheapest horizontal answer over every way the name may be broken.

    A name with a leader whose cheapest seat lies across `CROWDED_ROADS` roads or
    more is seated again as a crowded one. The label is left holding whichever form
    won, with the block's own box. `forms` offers only those forms instead of every
    way `wrap_forms` allows, for a caller that has already chosen how the name is
    broken.
    """
    offered = forms or wrap_forms(lb.name, lb.kind, lb.tier)
    first = len(terms.tried or ())
    cost = _best_form(lb, terms, measure_fn, offered)
    assert lb.box is not None
    if lb.tier == TIER_SPAN or lb.kind in NO_LEADER:
        return cost
    if roads_under(lb.box, terms.road_lines) < CROWDED_ROADS:
        return cost
    if terms.tried is not None:
        del terms.tried[first:]
    return _best_form(lb, replace(terms, crowded=True), measure_fn, offered)


def _best_form(lb: LabelDraft, terms: Terms, measure_fn: Measure, forms: list[list[str]]) -> float:
    """Seat the name in the cheapest of the forms offered, and return what it cost.

    A second line is charged `PlacementStyle.wrap_cost`, so it is taken when it buys a
    materially better position and not when it merely ties.
    """
    best: tuple[float, list[str], Any] | None = None
    for form in forms:
        tw, th = block_size(form, lb.size, measure_fn)
        first = len(terms.tried or ())
        cost = _place_flat(lb, tw, th, terms, len(form))
        wrap = terms.prices.wrap_cost * (len(form) - 1)
        cost += wrap
        if terms.tried is not None:
            _note_form(terms.tried, first, tuple(form), wrap)
        state = (lb.box, lb.tx, lb.ty, lb.anchor, lb.leader)
        if best is None or cost < best[0]:
            best = (cost, form, state)
    assert best is not None
    cost, form, state = best
    lb.lines = form if len(form) > 1 else []
    lb.box, lb.tx, lb.ty, lb.anchor, lb.leader = state
    lb.window = []
    lb.flat = True
    return cost


def _note_form(tried: list[SeatReport], first: int, form: tuple[str, ...], wrap: float) -> None:
    """Give the seats noted since `first` the lines they were priced for, and what the break cost."""
    tried[first:] = [
        replace(seat, lines=form, costs=seat.costs | {"wrap": wrap}) for seat in tried[first:]
    ]


def _seat_block(
    lb: LabelDraft,
    chosen: tuple[float, float, float, float, float, int, float, float],
    tw: float,
    th: float,
    nlines: int,
) -> None:
    """Fill the label in with the position the cheapest rail chose."""
    _cost, cx, cy, x0, y0, ox, ax, ay = chosen
    lb.window = []
    lb.flat = True
    lb.box = (x0, y0, x0 + tw, y0 + th)
    lb.tx = (cx + (tw / 2 if ox < 0 else -tw / 2)) if ox else cx
    # The first baseline, not the block's middle: a two-line name is written
    # downwards from here and the block has to stay centred on the box.
    lb.ty = cy + 6 - (nlines - 1) * lb.size * WRAP_LEADING / 2
    lb.anchor = "middle" if not ox else ("end" if ox < 0 else "start")
    lb.leader = ((ax, ay), (cx - ox * tw / 2 if ox else cx, cy))


#: The sides and corners of its anchor a flat name is tried at, as steps across and down.
_SIDES = ((1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1), (0, -1), (0, 1))

#: One place to try a name at: the side, and the gaps left across and down.
type _Step = tuple[int, int, float, float]


def _steps(rails: tuple[float, ...]) -> list[_Step]:
    """Every side at every rail, a corner's gap the same across and down."""
    return [(ox, oy, rail, rail) for ox, oy in _SIDES for rail in rails]


def _far_steps(rails: tuple[float, ...], far: float) -> list[_Step]:
    """The seats `_steps` leaves out: every side at one rail more, and the uneven corners."""
    reach = (*rails, far)
    out: list[_Step] = [(ox, oy, far, far) for ox, oy in _SIDES if not (ox and oy)]
    corners = [side for side in _SIDES if side[0] and side[1]]
    return out + [
        (ox, oy, a, b) for ox, oy in corners for a in reach for b in reach if a != b or a == far
    ]


def _place_flat(
    lb: LabelDraft,
    tw: float,
    th: float,
    terms: Terms,
    nlines: int = 1,
) -> float:
    """One horizontal name beside its anchor, on the cheapest rail that fits.

    A crowded name (`Terms.crowded`) is tried further out as well, and at the
    corners between the rails.

    Fills the label in and returns what that answer cost, so the caller can
    hold it against setting the same name along its own line.
    """
    near_mark = lb.tier == TIER_SPAN or lb.kind in NO_LEADER
    prices = terms.prices
    rails = prices.near_rails_px if near_mark else prices.leader_rails_px
    steps = _steps(rails)
    if terms.crowded:
        steps += _far_steps(rails, prices.leader_far_rail_px)
    chosen = _cheapest(lb, (tw, th), terms, steps)
    assert chosen is not None
    _seat_block(lb, chosen, tw, th, nlines)
    return float(chosen[0])


def _cheapest(
    lb: LabelDraft, size: tuple[float, float], terms: Terms, steps: list[_Step]
) -> tuple[Any, ...]:
    """The cheapest seat some steps from the name's anchors, one on the paper if there is any.

    Returns:
        The cost, the middle, the box's corner, the side and the anchor.
    """
    tw, th = size
    best = None
    on_paper = None
    prices = terms.prices
    near_mark = lb.tier == TIER_SPAN or lb.kind in NO_LEADER
    per_px = prices.near_cost_per_px if near_mark else prices.leader_cost_per_px
    gap_px = prices.span_gap_cost_per_px if lb.tier == TIER_SPAN else per_px
    feature = points_of(lb.baseline)
    for ax, ay in lb.anchors or course_anchors(lb, terms.card):
        pull = 0.0 if lb.anchors else math.dist((ax, ay), (lb.px, lb.py)) * prices.slide_cost_per_px
        for ox, oy, across, down in steps:
            cx = ax + ox * (across + tw / 2) if ox else ax
            cy = ay + oy * (down + th / 2) if oy else ay
            x0, y0 = cx - tw / 2, cy - th / 2
            box = (x0, y0, x0 + tw, y0 + th)
            inside = box_on_paper(box, terms.card)
            # The bar a seat has to get under to change the answer: the cheapest
            # seat so far, and the cheapest on the paper while this one is on it.
            # A placement being reported prices every seat to the end.
            bar = _bar(best, on_paper, inside=inside) if terms.tried is None else math.inf
            foot = (cx - ox * tw / 2 if ox else cx, cy)
            seat = (pull, inside, max(across, down), gap_px, (ax, ay), foot)
            costs = seat_costs(lb, box, terms, seat, feature, bar)
            if costs is None:
                continue
            cost = total(costs)
            if terms.tried is not None:
                leader = None if near_mark else ((ax, ay), foot)
                terms.tried.append(SeatReport(box=box, costs=costs, leader=leader))
            here = (cost, cx, cy, x0, y0, ox, ax, ay)
            if best is None or cost < best[0]:
                best = here
            if inside and (on_paper is None or cost < on_paper[0]):
                on_paper = here
    chosen = on_paper or best
    assert chosen is not None
    return chosen


#: How far under the bar a seat's floor may come and still be priced, far below any price:
#: the floor is added up in another order than the cost, which moves its last digits.
_FLOOR_SLACK = 1e-6


def _bar(best: tuple[Any, ...] | None, on_paper: tuple[Any, ...] | None, *, inside: bool) -> float:
    """The cost a seat has to come in under to change the answer, or infinity.

    A seat changes the answer only by beating the cheapest seat so far, or, when
    it is on the paper, the cheapest one on the paper; the higher of the two
    that applies is the bar.
    """
    if best is None:
        return math.inf
    if not inside:
        return float(best[0])
    return math.inf if on_paper is None else float(max(best[0], on_paper[0]))


def seat_costs(
    lb: LabelDraft,
    box: Box,
    terms: Terms,
    seat: tuple[float, bool, float, float, Point, Point],
    feature: np.ndarray,
    bar: float,
) -> dict[str, float] | None:
    """What each term of one candidate seat costs, or None once it cannot come in under `bar`.

    Every term but the separation reward is never negative, so what the terms priced
    so far come to, less the most that reward can take off, is a floor on the final
    cost. The terms are priced cheapest to work out first and the water, the dearest,
    last, while that floor is still under the bar; they are added up in one fixed
    order whichever way they were priced (`placement_report.total`), so a seat's cost
    does not depend on it.

    Args:
        lb: The label.
        box: The seat's box.
        terms: What the seat is priced against.
        seat: The travel from the label's anchor, whether the box is on the
            paper, the rail, what a pixel of gap costs, the anchor tried and
            where its leader meets the block.
        feature: The label's own line, as `points_of` holds it.
        bar: What the seat has to come in under.
    """
    prices = terms.prices
    pull, inside, dist, gap_px, anchor, foot = seat
    off = 0.0 if inside else prices.off_paper_cost
    # The most the separation reward can take off, so what the seat costs at the least.
    floor = pull + off - prices.separation_cap_px * prices.separation_reward_per_px - _FLOOR_SLACK
    if floor >= bar:
        return None
    gap = mark_gap(box, lb, dist, prices.span_gap_slack) * gap_px
    through = mark_through(box, lb, prices)
    crowd = overlap(box, terms.boxes, prices)
    dark = darkness(box, terms.card, terms.dark) * prices.dark_cost
    leader = lb.tier != TIER_SPAN and lb.kind not in NO_LEADER
    cuts = leader_crossings(anchor, foot, terms.boxes) * prices.leader_label_cost if leader else 0.0
    floor += gap + through + crowd + dark + cuts
    if floor >= bar:
        return None
    route = near_route(box, terms.route_points, lb.size, prices)
    apart = off_own_feature(box, lb, feature, prices)
    floor += route + apart
    if floor >= bar:
        return None
    further = prices.further_road_cost if terms.crowded else 0.0
    road = road_cost(box, terms.road_lines, prices.road_cost, further)
    over = (
        leader_route_crossings(anchor, foot, terms.segments) * prices.leader_route_cost
        if leader
        else 0.0
    )
    if floor + road + over >= bar:
        return None
    water = 0.0 if lb.in_water else water_cost(box, terms.water, lb.size, prices)
    room = separation(box, terms.boxes, prices.separation_cap_px)
    return {
        "slide": pull,
        "off_paper": off,
        "route": route,
        "overlap": crowd,
        "dark": dark,
        "road": road,
        "water": water,
        "own_feature": apart,
        "gap": gap,
        "span_mark": through,
        "leader_label": cuts,
        "leader_route": over,
        "separation": -room * prices.separation_reward_per_px,
    }


def seat_held(lb: LabelDraft, terms: Terms) -> SeatReport:
    """The seat a flat name holds now, priced where it sits, for one moved after it was placed.

    Its gap is charged as the length of its leader, which is what a swap weighs, rather than
    as the rail it was first tried on.
    """
    assert lb.box is not None
    assert lb.leader is not None
    prices = terms.prices
    anchor, foot = lb.leader
    pull = math.dist(anchor, (lb.px, lb.py)) * prices.slide_cost_per_px
    near_mark = lb.tier == TIER_SPAN or lb.kind in NO_LEADER
    per_px = prices.near_cost_per_px if near_mark else prices.leader_cost_per_px
    seat = (pull, box_on_paper(lb.box, terms.card), math.dist(anchor, foot), per_px, anchor, foot)
    costs = seat_costs(lb, lb.box, terms, seat, points_of(lb.baseline), math.inf)
    assert costs is not None
    costs["wrap"] = prices.wrap_cost * (len(lb.text_lines) - 1)
    leader = None if near_mark else lb.leader
    return SeatReport(box=lb.box, costs=costs, lines=tuple(lb.text_lines), leader=leader)


def course_anchors(lb: LabelDraft, card: Card) -> list[Point]:
    """Where a flat name may be seated: beside its anchor, and along its course for a river.

    The anchor comes first. For a kind in `COURSE_KINDS` with a line of its own,
    `COURSE_ANCHORS` more points follow, spread evenly along that line, each on
    the paper; `PlacementStyle.slide_cost_per_px` prices the travel to them.
    """
    out: list[Point] = [(lb.px, lb.py)]
    if lb.kind not in COURSE_KINDS or len(lb.baseline) < _FEWEST_FOR_A_LINE:
        return out
    cum = cumulative_length(lb.baseline)
    for k in range(COURSE_ANCHORS):
        (x, y), _theta = on_line(lb.baseline, cum, cum[-1] * (k + 0.5) / COURSE_ANCHORS)
        if EDGE_PX < x < card.w - EDGE_PX and EDGE_PX < y < card.h - EDGE_PX:
            out.append((x, y))
    return out
