"""How near a name sits to the lines on the map: the roads, the route and its own feature.

Key names: `RoadLines`, the road and watercourse lines with the box round each of their
segments, worked out once a name; `on_road`, whether a box sits on any of them;
`near_route`, what sitting on or beside the route costs; `points_of`, a line's points as
the array the distances are measured over; `off_own` and `off_own_feature`, which leave a
name's own line out of the roads it keeps off and price a name set away from it;
`route_for`, the route a name keeps off, its span's own stretch at `SPAN_OWN_ROUTE_FRAC`.

It does not choose a position and does not move a box, and it knows nothing of the other
names, the water or the dark grid, which `placement_costs` and `placement_water` price.

Invariants: a price is never negative; every distance is measured to a line's points, over
all of them at once.
"""

import itertools
import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.polyline import Box, Point, foot_on
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER
from pyntpot.maps.lettering.span_clear import seg_in_box

#: The fewest points that make a segment.
_FEWEST_FOR_A_SEGMENT = 2

#: How near the track still costs a name something, at the least, in display
#: pixels, and what sitting on it costs. Nine pixels is under half a line
#: height: alone it would let a twenty-pixel name sit ten pixels off the track
#: for nothing and read as written through the route, so the placer passes the
#: larger of this and the name's type size.
ROUTE_REACH_PX = 9.0


ROUTE_ON_COST = 260.0


#: How near its own feature a road or a river name set flat has to stay, in
#: display pixels beyond its own type size, and what a pixel past that costs.
#: A road name a reader cannot join to a road is not a road name: "Keswick
#: Road" sat far enough off its tarmac that the association was a guess.
OWN_FEATURE_SLACK_PX = 6.0


OWN_FEATURE_COST_PX = 3.0


@dataclass(frozen=True, eq=False)
class RoadLines:
    """The lines a name is charged for crossing, with the box round each segment of them.

    A seat is tested against the few segments whose box meets its own, not against all of
    them: a city card holds several hundred and a seat touches one or two.

    Attributes:
        segments: Every segment's two ends.
        boxes: The box round each segment, one row a segment: `x0, y0, x1, y1`.
    """

    segments: list[tuple[Point, Point]]
    boxes: np.ndarray

    @classmethod
    def of(cls, lines: list[list[Point]]) -> "RoadLines":
        """The segments of some polylines; none for a line of fewer than two points."""
        segments = [(a, b) for line in lines for a, b in itertools.pairwise(line)]
        ends = np.array([(*a, *b) for a, b in segments], float).reshape(-1, 4)
        low, high = np.minimum(ends[:, :2], ends[:, 2:]), np.maximum(ends[:, :2], ends[:, 2:])
        return cls(segments, np.hstack([low, high]))


def on_road(box: Box, roads: RoadLines) -> float:
    """Whether a box sits on tarmac at all: 1.0 or 0.0.

    Deliberately not a count. A name that lands on a junction touches five ways
    and is one fault, not five, and counting them made a crossing the most
    expensive thing on the map by an order of magnitude.
    """
    x0, y0, x1, y1 = box
    lo_x, lo_y, hi_x, hi_y = roads.boxes.T
    near = np.flatnonzero((lo_x <= x1) & (hi_x >= x0) & (lo_y <= y1) & (hi_y >= y0))
    return float(any(seg_in_box(*roads.segments[k], x0, y0, x1, y1) for k in near.tolist()))


def points_of(line: list[Point]) -> np.ndarray:
    """A line's points as an `(n, 2)` array; `(0, 2)` for no points."""
    return np.array(line, float).reshape(-1, 2)


def _nearest_px(box: Box, points: np.ndarray) -> float:
    """How far the nearest of some points lies from a box; nought for one inside it."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    hw, hh = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    dx = np.maximum(np.abs(points[:, 0] - cx) - hw, 0.0)
    dy = np.maximum(np.abs(points[:, 1] - cy) - hh, 0.0)
    return math.sqrt((dx * dx + dy * dy).min())


#: How near a crossing line has to run to a name's own feature, and how much of
#: it has to, before it is taken to *be* that feature. The lines come from the
#: same simplified geometry the baseline was chained from, so they coincide
#: exactly; the tolerance is for the arithmetic, not for the map.
OWN_LINE_PX = 2.0


OWN_LINE_FRAC = 0.9


def _is_own_feature(line: list[Point], baseline: list[Point]) -> bool:
    """Whether one crossing line is a piece of the feature a name belongs to."""
    if len(line) < _FEWEST_FOR_A_SEGMENT or len(baseline) < _FEWEST_FOR_A_SEGMENT:
        return False
    near = 0
    for p in line:
        if foot_on(p, baseline)[0] <= OWN_LINE_PX:
            near += 1
    return near >= OWN_LINE_FRAC * len(line)


def off_own(roads: list[list[Point]], lb: LabelDraft) -> list[list[Point]]:
    """The lines a name is charged for crossing, its own feature removed.

    `road_lines` is everything a name should not be laid across, and it holds
    the watercourses as well as the tarmac. For a name set along its own
    feature that includes the feature itself, so without this every candidate
    window would score as "on a road" and the term would cancel out: a river's
    name could not be moved off a bridge because it would be on a road
    wherever it went.

    **A name is not charged for crossing the thing it names.** Everything else
    still counts, which is what leaves a bridge as the one road under a river's
    name that means anything.
    """
    if not lb.baseline:
        return roads
    return [line for line in roads if not _is_own_feature(line, lb.baseline)]


def off_own_feature(box: Box, lb: LabelDraft, feature: np.ndarray) -> float:
    """What sitting away from the thing it names costs a road or a river name.

    A name set flat beside a line still belongs to that line, and with no
    leader drawn the only thing joining them is that they are near each other.
    "Keswick Road" was far enough off its own tarmac that a reader had to
    guess which road it meant. The anchor is one point on a long feature, so
    the distance is measured to the whole centreline rather than to the anchor.
    `feature` is `lb.baseline` as `points_of` holds it.
    """
    if not lb.baseline or lb.kind not in NO_LEADER:
        return 0.0
    near = _nearest_px(box, feature)
    return max(near - lb.size - OWN_FEATURE_SLACK_PX, 0.0) * OWN_FEATURE_COST_PX


def near_route(
    box: Box, route: list[tuple[np.ndarray, float]], reach: float = ROUTE_REACH_PX
) -> float:
    """What sitting on or beside the route costs one box.

    Takes the route in weighted parts, because a span's own stretch counts for
    less than the rest of the track does.

    `reach` is how near counts as near; the placer passes the larger of the
    label's own type size and `ROUTE_REACH_PX`. The cost falls off linearly to
    zero at `reach`, so widening it puts no step in the middle of the costs the
    placer compares.

    Args:
        box: The box being scored.
        route: The route in weighted parts, each its points as `points_of` holds them.
        reach: How far from the track still costs, in display pixels.

    Returns:
        The cost, worst part of the route wins.
    """
    reach = max(reach, 1.0)
    worst = 0.0
    for points, weight in route:
        if not len(points):
            continue
        near = _nearest_px(box, points)
        # The discount a span gets over its own stretch is for sitting *beside*
        # the track, which is where its bracket put it. It is not a licence to
        # write across it: a zero here means a point of the route is inside the
        # block, so the letters have the road through them, and that costs what
        # it costs anybody else. Without this the proximity pull that keeps a
        # short bracket's name beside its bracket bought the last few pixels by
        # crossing the road.
        counts = 1.0 if near <= 0.0 else weight
        if near < reach:
            worst = max(worst, ROUTE_ON_COST * (1.0 - near / reach) * counts)
    return worst


#: What a span's own stretch of route counts for, against every other part of
#: the track. A quarter: enough to break a tie between two windows on the same
#: bracket, not enough to send the name away from the bracket altogether.
SPAN_OWN_ROUTE_FRAC = 0.25


def route_for(
    lb: LabelDraft, route_px: list[Point], thin: list[Point]
) -> list[tuple[list[Point], float]]:
    """The route this label keeps off, and how much each part of it counts.

    A span's bracket is drawn beside its own extent, so its name is near that
    stretch by design, and charging the full price there would rule out the one
    position the span is meant to take. It is not free either: given two windows
    on the same bracket, the one that does not have the track running through
    the middle of the word is the better one, and at a quarter weight the placer
    can say so without the answer being decided by it.
    """
    if lb.span_range is None:
        return [(thin, 1.0)]
    i0, i1 = lb.span_range
    own = [p for j, p in enumerate(thin) if i0 <= j * 3 <= i1]
    rest = [p for j, p in enumerate(thin) if not (i0 <= j * 3 <= i1)]
    out: list[tuple[list[Point], float]] = [(rest, 1.0)] if rest else []
    if own:
        out.append((own, SPAN_OWN_ROUTE_FRAC))
    return out or [(thin, 1.0)]
