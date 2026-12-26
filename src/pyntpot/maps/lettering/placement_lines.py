"""How near a name sits to the lines on the map: the roads, the route and its own feature.

Key names: `RoadLines`, the road and watercourse lines with the box round each of their
segments, worked out once a name; `on_road`, whether a box sits on any of them;
`near_route`, what sitting on or beside the route costs; `points_of`, a line's points as
the array the distances are measured over; `off_own` and `off_own_feature`, which leave a
name's own line out of the roads it keeps off and price a name set away from it;
`route_for`, the route a name keeps off, its span's own stretch at a lower weight.

It does not choose a position and does not move a box, and it knows nothing of the other
names, the water or the dark grid, which `placement_costs` and `placement_water` price.

Invariants: a price is never negative; every distance is measured to a line's points, over
all of them at once.
"""

import itertools
import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.polyline import Box, Point, foot_on, meet
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER
from pyntpot.maps.lettering.span_clear import seg_in_box
from pyntpot.maps.style_placement import PlacementStyle

#: The fewest points that make a segment.
_FEWEST_FOR_A_SEGMENT = 2


@dataclass(frozen=True, eq=False)
class RoadLines:
    """The lines a name is charged for crossing, with the box round each segment of them.

    A seat is tested against the few segments whose box meets its own, not against all of
    them: a city card holds several hundred and a seat touches one or two.

    Attributes:
        segments: Every segment's two ends.
        owners: Which line each segment is of, by its place in the lines given.
        boxes: The box round each segment, one row a segment: `x0, y0, x1, y1`.
    """

    segments: list[tuple[Point, Point]]
    owners: list[int]
    boxes: np.ndarray

    @classmethod
    def of(cls, lines: list[list[Point]]) -> "RoadLines":
        """The segments of some polylines; none for a line of fewer than two points."""
        pairs = [list(itertools.pairwise(line)) for line in lines]
        segments = [pair for line in pairs for pair in line]
        owners = [k for k, line in enumerate(pairs) for _pair in line]
        ends = np.array([(*a, *b) for a, b in segments], float).reshape(-1, 4)
        low, high = np.minimum(ends[:, :2], ends[:, 2:]), np.maximum(ends[:, :2], ends[:, 2:])
        return cls(segments, owners, np.hstack([low, high]))


def roads_under(box: Box, roads: RoadLines) -> int:
    """How many of the lines a box sits on, each counted once however often it crosses."""
    crossed: set[int] = set()
    for k in _near(box, roads):
        owner = roads.owners[k]
        if owner not in crossed and seg_in_box(*roads.segments[k], *box):
            crossed.add(owner)
    return len(crossed)


def _near(box: Box, roads: RoadLines) -> list[int]:
    """The segments whose own box meets a box, the only ones that could cross it."""
    x0, y0, x1, y1 = box
    lo_x, lo_y, hi_x, hi_y = roads.boxes.T
    return np.flatnonzero((lo_x <= x1) & (hi_x >= x0) & (lo_y <= y1) & (hi_y >= y0)).tolist()


def roads_crossed(start: Point, end: Point, roads: RoadLines) -> int:
    """How many of the lines a leader from `start` to `end` runs over, each counted once."""
    pairs = zip(roads.owners, roads.segments, strict=True)
    return len({owner for owner, (a, b) in pairs if meet(start, end, a, b) is not None})


def road_cost(box: Box, roads: RoadLines, first: float, further: float = 0.0) -> float:
    """What the roads under a flat name cost it: `first` for having any, `further` for each more.

    `further` is nought but for a crowded name. A name that lands on a junction touches
    five ways and is one fault, not five; counting them for every name made a crossing the
    most expensive thing on the map by an order of magnitude.
    """
    if not further:
        return first * on_road(box, roads)
    under = roads_under(box, roads)
    return first + (under - 1) * further if under else 0.0


def on_road(box: Box, roads: RoadLines) -> float:
    """Whether a box sits on tarmac at all: 1.0 or 0.0. It stops at the first road it finds."""
    return float(any(seg_in_box(*roads.segments[k], *box) for k in _near(box, roads)))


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


def off_own_feature(box: Box, lb: LabelDraft, feature: np.ndarray, prices: PlacementStyle) -> float:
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
    return max(near - lb.size - prices.own_feature_slack_px, 0.0) * prices.own_feature_cost_per_px


def near_route(
    box: Box, route: list[tuple[np.ndarray, float]], size: float, prices: PlacementStyle
) -> float:
    """What sitting on or beside the route costs one box.

    Takes the route in weighted parts, because a span's own stretch counts for
    less than the rest of the track does.

    How near counts as near is the larger of the name's own type size and
    `prices.route_reach_px`. The cost falls off linearly to zero there, so
    widening it puts no step in the middle of the costs the placer compares.

    Args:
        box: The box being scored.
        route: The route in weighted parts, each its points as `points_of` holds them.
        size: The name's type size, in display pixels.
        prices: What the route costs, and how near it still does.

    Returns:
        The cost, worst part of the route wins.
    """
    reach = max(prices.route_reach_px, size, 1.0)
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
            worst = max(worst, prices.route_cost * (1.0 - near / reach) * counts)
    return worst


def route_for(
    lb: LabelDraft, route_px: list[Point], thin: list[Point], prices: PlacementStyle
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
        out.append((own, prices.span_route_share))
    return out or [(thin, 1.0)]
