"""Setting a name flat beside its anchor, on the cheapest rail, broken over lines when that pays.

Key names: `_place_flat`, one horizontal name tried on every side of its anchor at every
rail of the ladder; `course_anchors`, the points a flat river name may be seated beside
along its own course; `best_flat`, the cheapest answer over every way the name may be
broken; `ROAD_CROSS_COST`, `LEADER_CROSS_LABEL_COST`, `LEADER_CROSS_ROUTE_COST`,
`LEADER_COST_PX`, `SEPARATION_WEIGHT` and `WRAP_COST`, the prices the answers are weighed in.

It does not set a name along a line, choose the order names are placed in or swap
leaders afterwards, and it draws nothing.

Each position is priced on the water under it and its backing wash too (`water_cost`),
except for a name written on the water.

Invariants: a position on the paper always beats one off it, and the label is left
holding the form and the position that won.
"""

import math
from typing import Any

import numpy as np

from pyntpot.ink.polyline import Box, Point, cumulative_length
from pyntpot.maps.card import Card
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER, TIER_SPAN, Measure
from pyntpot.maps.lettering.label_sizing import WRAP_LEADING, block_size, wrap_forms
from pyntpot.maps.lettering.placement_costs import (
    EDGE_PX,
    SEPARATION_CAP_PX,
    Terms,
    box_on_paper,
    darkness,
    leader_crossings,
    leader_route_crossings,
    overlap,
    separation,
)
from pyntpot.maps.lettering.placement_lines import (
    ROUTE_REACH_PX,
    near_route,
    off_own_feature,
    on_road,
    points_of,
)
from pyntpot.maps.lettering.placement_marks import SPAN_MARK_COST_PX, mark_gap, mark_through
from pyntpot.maps.lettering.placement_water import water_cost
from pyntpot.maps.lettering.placement_window import on_line

#: The fewest points that make a line.
_FEWEST_FOR_A_LINE = 2

#: What a name laid across a road costs. Not a constraint: sometimes there is
#: nowhere else, and a name that vanished would be worse than one that crosses
#: a lane. It is priced against the leader, which costs `LEADER_COST_PX` a
#: pixel, so this buys about two hundred pixels of leader. That ratio is the
#: rule: a longer leader is a cheaper thing to spend than a road crossing, and "Braemar Castle" should step left rather than let
#: "Castle" sit on the tarmac.
ROAD_CROSS_COST = 90.0


#: What a leader drawn through a placed label costs, for each label it crosses.
#: Equal to a road crossing, and for the same reason: a line cutting through
#: another name makes both hard to read, but sometimes there is nowhere else,
#: so it is a price and not a ban.
LEADER_CROSS_LABEL_COST = ROAD_CROSS_COST


#: What a leader drawn across the route costs, for each time it crosses it past
#: its own pin. Equal to a road crossing: a line over the track reads as a turn
#: off it or sends the reader to the wrong side of it, but a pin hemmed in by
#: the route on every side still has to be named, so it is a price and not a ban.
LEADER_CROSS_ROUTE_COST = ROAD_CROSS_COST


#: What a pixel of leader costs, so the two are directly comparable.
LEADER_COST_PX = 0.4


#: How far a candidate may reach from its anchor before the leader is silly.
#: Four rails, because with a road crossing priced at ninety the placer needs
#: somewhere further out to step to.
LEADER_RAILS = (16.0, 30.0, 46.0, 64.0)


#: What clear space is worth. Absence of collision is not the same as being
#: legible: where several positions are all valid the one furthest from
#: everything already on the map is the one to take, and this is what a pixel
#: of that distance is worth against the rest of the cost.
SEPARATION_WEIGHT = 0.55


#: Where a leaderless name sits, in display pixels of clear space from the mark
#: it belongs to, and what a pixel of that gap costs. Far tighter than a
#: leadered label's, and for the reason the leader exists: with no line drawn
#: between them, the only thing joining a name to its mark is that they are
#: near each other, so the name has to stay near. A span, a settlement, a river
#: that could not be set along its water and a road all take these.
NEAR_RAILS = (7.0, 12.0, 20.0, 30.0)


NEAR_GAP_COST_PX = 4.0


#: What a pixel of travel away from where a name started costs, set along its
#: line or flat beside a point further along its course. Light, because the
#: freedom to slide along the whole feature is the point; not zero, because with
#: the separation reward and nothing pulling back, two names of one river both
#: run to opposite corners of the card and neither ends up where the river is
#: worth naming.
ANCHOR_PULL = 0.22


#: The kinds whose flat name may be seated beside any point of its own course,
#: not only beside its anchor, and how many points along it are tried. A river
#: that could not be written along its water still has the whole of its water
#: to be named beside; its anchor may sit in a lake or between two streams with
#: no dry paper within a rail of it.
COURSE_KINDS = ("river",)

COURSE_ANCHORS = 12


#: What a second line costs, so it is taken only when it buys a materially
#: better position rather than whenever it is marginally cheaper. Priced above
#: a rail of leader and below a road crossing: worth having to get off the
#: route, not worth having to save a few pixels of separation.
#:
#: Chosen by argument first and now measured against a card that exercises it.
#: On one cached track, "the long climb out of Keswick" costs 190.4 on
#: one line and 133.7 on its best two, so a break buys 56.7; "the A591 climb
#: past Ambleside" costs 107.1 against 105.5, so a break buys 1.6. Anything
#: from about 2 to about 56 separates those two cases, and 26 is the middle of
#: that window: the first wraps, the second does not, and neither is close to
#: the edge.
WRAP_COST = 26.0


def best_flat(
    lb: LabelDraft, terms: Terms, measure_fn: Measure, forms: list[list[str]] | None = None
) -> float:
    """The cheapest horizontal answer over every way the name may be broken.

    A second line is charged `WRAP_COST`, so it is taken when it buys a
    materially better position and not when it merely ties. The label is left
    holding whichever form won, with the block's own box. `forms` offers only
    those forms instead of every way `wrap_forms` allows, for a caller that has
    already chosen how the name is broken.
    """
    best: tuple[float, list[str], Any] | None = None
    for form in forms or wrap_forms(lb.name, lb.kind, lb.tier):
        tw, th = block_size(form, lb.size, measure_fn)
        cost = _place_flat(lb, tw, th, terms, len(form))
        cost += WRAP_COST * (len(form) - 1)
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


def _place_flat(
    lb: LabelDraft,
    tw: float,
    th: float,
    terms: Terms,
    nlines: int = 1,
) -> float:
    """One horizontal name beside its anchor, on the cheapest rail that fits.

    Fills the label in and returns what that answer cost, so the caller can
    hold it against setting the same name along its own line.
    """
    offs = [(1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1), (0, -1), (0, 1)]
    near_mark = lb.tier == TIER_SPAN or lb.kind in NO_LEADER
    rails = NEAR_RAILS if near_mark else LEADER_RAILS
    per_px = NEAR_GAP_COST_PX if near_mark else LEADER_COST_PX
    gap_px = SPAN_MARK_COST_PX if lb.tier == TIER_SPAN else per_px
    feature = points_of(lb.baseline)
    best = None
    on_paper = None
    for ax, ay in lb.anchors or course_anchors(lb, terms.card):
        pull = 0.0 if lb.anchors else math.dist((ax, ay), (lb.px, lb.py)) * ANCHOR_PULL
        for ox, oy in offs:
            for dist in rails:
                cx = ax + ox * (dist + tw / 2 if ox else 0)
                cy = ay + oy * (dist + th / 2 if oy else 0)
                if not ox:
                    cx = ax
                x0, y0 = cx - tw / 2, cy - th / 2
                box = (x0, y0, x0 + tw, y0 + th)
                inside = box_on_paper(box, terms.card)
                # The bar a seat has to get under to change the answer: the cheapest
                # seat so far, and the cheapest on the paper while this one is on it.
                bar = _bar(best, on_paper, inside=inside)
                foot = (cx - ox * tw / 2 if ox else cx, cy)
                seat = (pull, inside, dist, gap_px, (ax, ay), foot)
                cost = _seat_cost(lb, box, terms, seat, feature, bar)
                if cost is None:
                    continue
                here = (cost, cx, cy, x0, y0, ox, ax, ay)
                if best is None or cost < best[0]:
                    best = here
                if inside and (on_paper is None or cost < on_paper[0]):
                    on_paper = here
    chosen = on_paper or best
    assert chosen is not None
    _seat_block(lb, chosen, tw, th, nlines)
    return chosen[0]


#: The most the separation reward can take off a seat's cost: what lets a seat be
#: given up before all of it is priced.
_SEPARATION_MAX = SEPARATION_CAP_PX * SEPARATION_WEIGHT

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


def _seat_cost(
    lb: LabelDraft,
    box: Box,
    terms: Terms,
    seat: tuple[float, bool, float, float, Point, Point],
    feature: np.ndarray,
    bar: float,
) -> float | None:
    """What one candidate seat costs, or None once it cannot come in under `bar`.

    Every term but the separation reward is never negative, so what the terms priced
    so far come to, less the most that reward can take off, is a floor on the final
    cost. The terms are priced cheapest to work out first and the water, the dearest,
    last, while that floor is still under the bar; they are added up in one fixed
    order whichever way they were priced, so a seat's cost does not depend on it.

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
    pull, inside, dist, gap_px, anchor, foot = seat
    placing = pull if inside else pull + 400
    floor = placing - _SEPARATION_MAX - _FLOOR_SLACK
    if floor >= bar:
        return None
    gap = mark_gap(box, lb, dist) * gap_px
    through = mark_through(box, lb)
    crowd = overlap(box, terms.boxes)
    dark = darkness(box, terms.card, terms.dark) * 150
    leader = lb.tier != TIER_SPAN and lb.kind not in NO_LEADER
    cuts = leader_crossings(anchor, foot, terms.boxes) * LEADER_CROSS_LABEL_COST if leader else 0.0
    floor += gap + through + crowd + dark + cuts
    if floor >= bar:
        return None
    route = near_route(box, terms.route_points, max(ROUTE_REACH_PX, lb.size))
    apart = off_own_feature(box, lb, feature)
    floor += route + apart
    if floor >= bar:
        return None
    road = on_road(box, terms.road_lines) * ROAD_CROSS_COST
    over = (
        leader_route_crossings(anchor, foot, terms.segments) * LEADER_CROSS_ROUTE_COST
        if leader
        else 0.0
    )
    if floor + road + over >= bar:
        return None
    water = 0.0 if lb.in_water else water_cost(box, terms.water, lb.size)
    cost = placing + route + crowd + dark + road + water + apart + gap + through + cuts + over
    return cost - separation(box, terms.boxes) * SEPARATION_WEIGHT


def course_anchors(lb: LabelDraft, card: Card) -> list[Point]:
    """Where a flat name may be seated: beside its anchor, and along its course for a river.

    The anchor comes first. For a kind in `COURSE_KINDS` with a line of its own,
    `COURSE_ANCHORS` more points follow, spread evenly along that line, each on
    the paper; `ANCHOR_PULL` prices the travel to them.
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
