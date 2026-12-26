"""What a name costs where it sits against the card, the other names and its own leader.

Key names: `overlap`, `separation`, `darkness` and `box_on_paper`, which price one box
against the other names, the painted plates and the paper's edge; `leader_crossings` and
`leader_route_crossings`, which count what a leader segment cuts: the placed boxes, and the
route (`RouteSegments`) past the pin it leaves (`LEADER_ROUTE_SLACK_PX`); `Backdrop`, what
every name on the card is priced against, and `Terms`, what one name is, which `terms_for`
works out.

It does not price the roads, the route or a name's own feature under a box
(`placement_lines`) or the water (`placement_water`), does not choose a position and does
not move a box; a caller adds these prices up.

Invariants: a price is never negative; no price here asks whether the box is on the
paper, which `box_on_paper` answers for the caller.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

import numpy as np

from pyntpot.ink.polyline import Box, Point
from pyntpot.maps.card import Card
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.placement_lines import RoadLines, off_own, points_of, route_for
from pyntpot.maps.lettering.placement_log import SeatLog
from pyntpot.maps.lettering.placement_report import SeatReport
from pyntpot.maps.lettering.placement_water import Water
from pyntpot.maps.lettering.span_clear import seg_in_box
from pyntpot.maps.style_placement import PlacementStyle

#: The fewest points that make a segment.
_FEWEST_FOR_A_SEGMENT = 2

#: Every how-manyth route point the placer prices the route at.
_ROUTE_THINNING = 3

#: How far inside the card's edge a name's box has to stay, in display pixels.
#: The edge is a constraint and never a penalty: a name in the torn margin is
#: not a cheaper answer than an awkward one on the paper, it is not an answer.
EDGE_PX = 14.0


#: How near its anchor a leader may meet the route without it counting as a
#: crossing, in display pixels: the pin's ring (`lettering_furniture.pin`, never
#: under 2.2 px) and half the route's pen. A pin set on the track has the track
#: through its ring, and a leader leaving it touches the track there whichever
#: way it goes; past this the leader has crossed the route.
LEADER_ROUTE_SLACK_PX = 4.0


#: Below this a cross product is zero: the two segments run parallel.
_PARALLEL = 1e-12


@dataclass(frozen=True, eq=False)
class RouteSegments:
    """The drawn route as arrays of segment ends, so a leader is priced against all of it at once.

    Attributes:
        starts: Each segment's first point, `(n, 2)` display pixels.
        ends: Each segment's last point, `(n, 2)`.
    """

    starts: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))
    ends: np.ndarray = field(default_factory=lambda: np.zeros((0, 2)))

    @classmethod
    def of(cls, route_px: list[Point]) -> "RouteSegments":
        """The segments of a polyline; none for fewer than two points."""
        if len(route_px) < _FEWEST_FOR_A_SEGMENT:
            return cls()
        pts = np.asarray(route_px, dtype=float)
        return cls(pts[:-1], pts[1:])


@dataclass(frozen=True)
class Backdrop:
    """What every name on the card is priced against: the map, the route and the roads.

    Attributes:
        card: The card, for its size in display pixels.
        route_px: The track in display pixels.
        dark: The painter's dark grid, `{"w", "h", "v"}`.
        roads: Named road centrelines in display pixels. A name laid across one is
            costed, never forbidden.
        water: The lakes and watercourse strokes a flat name and its backing
            wash keep off.
        prices: What each fault of a seat costs, from the style.
        repair: Whether the flat names are seated again once all are placed.
        log: Where every seat tried is kept, when the placement is to be reported.
    """

    card: Card
    route_px: list[Point]
    dark: dict[str, Any]
    roads: list[list[Point]] = field(default_factory=list)
    water: Water = field(default_factory=Water)
    prices: PlacementStyle = field(default_factory=PlacementStyle)
    repair: bool = False
    log: SeatLog | None = None

    @property
    def thin(self) -> list[Point]:
        """The route, thinned, which is what a name is priced against."""
        return self.route_px[::_ROUTE_THINNING] or self.route_px

    @cached_property
    def segments(self) -> RouteSegments:
        """The whole route, unthinned, as segments, which is what a leader is priced against."""
        return RouteSegments.of(self.route_px)


@dataclass(frozen=True)
class Terms:
    """What one name is priced against where it is tried: the card and the map so far.

    Attributes:
        card: The card, for its size in display pixels.
        dark: The painter's dark grid, `{"w", "h", "v"}`.
        boxes: What is already on the map.
        roads: The lines the name is charged for crossing, its own feature
            already removed.
        route: The route in weighted parts, for the route cost.
        water: The lakes and watercourse strokes, for the water cost.
        segments: The whole route as segments, for what a leader crossing it costs.
        prices: What each of them costs.
        reach: The gaps a hard name is tried at, every one across with every one down, in
            place of its ordinary rails; empty for any other name.
        further_road: What each road under the name after the first costs.
        own: What a seat's gap and the leaders through it cost, for a name priced on them
            otherwise than by its rail and its own leader; None for any other name.
        tried: Where every seat priced is kept, when the placement is to be reported.
    """

    card: Card
    dark: dict[str, Any]
    boxes: list[Box]
    roads: list[list[Point]]
    route: list[tuple[list[Point], float]]
    water: Water = field(default_factory=Water)
    segments: RouteSegments = field(default_factory=RouteSegments)
    prices: PlacementStyle = field(default_factory=PlacementStyle)
    reach: tuple[float, ...] = ()
    further_road: float = 0.0
    own: Callable[[Box], tuple[float, float]] | None = None
    tried: list[SeatReport] | None = None

    @cached_property
    def road_lines(self) -> RoadLines:
        """The roads as segments and their boxes, worked out once for all of a name's seats."""
        return RoadLines.of(self.roads)

    @cached_property
    def route_points(self) -> list[tuple[np.ndarray, float]]:
        """The route's weighted parts as arrays of points, worked out once likewise."""
        return [(points_of(part), weight) for part, weight in self.route]


def terms_for(
    lb: LabelDraft, ground: Backdrop, boxes: list[Box], tried: list[SeatReport] | None = None
) -> Terms:
    """What one name is priced against: the backdrop, less its own line and its own stretch.

    Args:
        lb: The name.
        ground: What every name on the card is priced against.
        boxes: What is already on the map.
        tried: Where to keep every seat priced, or None not to.
    """
    return Terms(
        ground.card,
        ground.dark,
        boxes,
        off_own(ground.roads, lb),
        route_for(lb, ground.route_px, ground.thin, ground.prices),
        ground.water,
        ground.segments,
        ground.prices,
        tried=tried,
    )


def leader_crossings(start: Point, end: Point, boxes: list[Box]) -> float:
    """How many placed boxes a leader segment passes through, as a count."""
    return float(sum(seg_in_box(start, end, *box) for box in boxes))


def leader_route_crossings(start: Point, end: Point, segments: RouteSegments) -> float:
    """How many times a leader from its pin at `start` crosses the route, as a count.

    A crossing within `LEADER_ROUTE_SLACK_PX` of the pin is not counted: that is
    the pin sitting on the track, which the leader cannot help. Every crossing
    past it is a line drawn over the route, which a reader follows to the wrong
    side of the track or mistakes for a turn off it.
    """
    if not len(segments.starts):
        return 0.0
    a = np.asarray(start, dtype=float)
    r = np.asarray(end, dtype=float) - a
    run = math.hypot(r[0], r[1])
    if run <= LEADER_ROUTE_SLACK_PX:
        return 0.0
    s = segments.ends - segments.starts
    ca = segments.starts - a
    den = r[0] * s[:, 1] - r[1] * s[:, 0]
    live = np.abs(den) >= _PARALLEL
    den = np.where(live, den, 1.0)
    t = (ca[:, 0] * s[:, 1] - ca[:, 1] * s[:, 0]) / den
    u = (ca[:, 0] * r[1] - ca[:, 1] * r[0]) / den
    # Half open along the route, so a leader through a vertex meets one of its two
    # segments: closed at both ends it would count twice, open at both, not at all.
    cut = live & (t > LEADER_ROUTE_SLACK_PX / run) & (t < 1.0) & (u >= 0.0) & (u < 1.0)
    return float(np.count_nonzero(cut))


def overlap(box: Box, boxes: list[Box], prices: PlacementStyle) -> float:
    """What the area a box shares with what is already placed costs."""
    x0, y0, x1, y1 = box
    total = 0.0
    for bx0, by0, bx1, by1 in boxes:
        wide = min(x1, bx1) - max(x0, bx0)
        tall = min(y1, by1) - max(y0, by0)
        if wide > 0 and tall > 0:
            total += prices.overlap_cost + wide * tall * prices.overlap_cost_per_px2
    return total


def separation(box: Box, boxes: list[Box], cap_px: float) -> float:
    """How far a box sits from the nearest thing already on the map.

    Capped, because past `cap_px` more room is not something a
    reader can tell apart, and uncapped it would drag every name to the corner
    of the card furthest from the rest.
    """
    if not boxes:
        return cap_px
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    best = cap_px
    for bx0, by0, bx1, by1 in boxes:
        dx = max(bx0 - cx, 0.0, cx - bx1)
        dy = max(by0 - cy, 0.0, cy - by1)
        best = min(best, math.hypot(dx, dy))
    return best


def darkness(box: Box, card: Card, dark: dict[str, Any]) -> float:
    """Mean darkness of the painter's own grid under a box."""
    gw, gh, grid = dark["w"], dark["h"], dark["v"]
    x0, y0, x1, y1 = box
    gx0 = max(int(x0 / card.w * gw), 0)
    gx1 = min(int(x1 / card.w * gw) + 1, gw)
    gy0 = max(int(y0 / card.h * gh), 0)
    gy1 = min(int(y1 / card.h * gh) + 1, gh)
    cells = [grid[r][c] for r in range(gy0, gy1) for c in range(gx0, gx1)]
    return float(sum(cells) / len(cells)) if cells else 0.3


def box_on_paper(box: Box, card: Card) -> bool:
    """Whether a box is wholly inside the torn margin, on the paper."""
    x0, y0, x1, y1 = box
    return x0 > EDGE_PX and x1 < card.w - EDGE_PX and y0 > EDGE_PX and y1 < card.h - EDGE_PX
