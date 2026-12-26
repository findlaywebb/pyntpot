"""What a span's name pays for sitting near its own mark.

Key names: `mark_gap`, how far a name sits from the mark beside the route;
`mark_through`, what the mark running through the name costs.

It does not choose a position or move a mark.

Invariants: a name that is not a span's is charged its rail's distance by `mark_gap`
and nothing by `mark_through`.
"""

import math

from pyntpot.ink.polyline import Box, foot_on
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_SPAN
from pyntpot.maps.style_placement import PlacementStyle

#: Below this a distance in pixels is zero.
_ZERO_PX = 1e-6


def mark_gap(box: Box, lb: LabelDraft, fallback: float, slack_share: float) -> float:
    """How far a block sits from the mark it names, for the leaderless cost.

    A rail is the clear space between the anchor and the near edge of the
    block, which is the right measure for a name beside a point and the wrong
    one beside a line. Off the end of a short bracket a wide block clears the
    anchor by one rail and then runs on for its own width, and nothing in the
    cost notices, so a name can read as belonging to nothing.

    A span is measured over the whole block instead: its middle and its four
    corners, each against the nearest point of its own bracket, each allowed
    `slack_share` of the type size, and the five averaged. The middle alone is not enough, because
    a long single line centred on a short bracket has its middle on the mark
    and both its ends in open country; charging the corners is what makes a
    compact two-line block beside the line the cheap answer and a banner across
    it the dear one.
    """
    if lb.tier != TIER_SPAN or not lb.mark:
        return fallback
    x0, y0, x1, y1 = box
    slack = lb.size * slack_share
    at = [((x0 + x1) / 2, (y0 + y1) / 2), (x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    gaps = [
        max((foot_on(p, lb.mark)[0] if len(lb.mark) > 1 else math.dist(p, lb.mark[0])) - slack, 0.0)
        for p in at
    ]
    return sum(gaps) / len(gaps)


def mark_through(box: Box, lb: LabelDraft, prices: PlacementStyle) -> float:
    """What a block across, or inboard of, its own bracket costs.

    Two faults with one measure, because both are about where the block sits
    relative to the line rather than how far off it is: the bracket struck
    through the words, and the block sitting in the gap between the bracket and
    the road it brackets.
    """
    if lb.tier != TIER_SPAN or not lb.mark:
        return 0.0
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    hw, hh = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    cost = 0.0
    for px, py in lb.mark:
        if abs(px - cx) <= hw and abs(py - cy) <= hh:
            cost += prices.span_through_cost
            break
    mid = lb.mark[len(lb.mark) // 2]
    out = (lb.px - mid[0], lb.py - mid[1])
    run = math.hypot(*out)
    if run < _ZERO_PX:
        return cost
    _d, foot = foot_on((cx, cy), lb.mark)
    side = ((cx - foot[0]) * out[0] + (cy - foot[1]) * out[1]) / run
    if side < 0.0:
        cost += prices.span_inboard_cost
    return cost
