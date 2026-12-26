"""What a card's lettering scores as a whole: leaders, wraps, water and names dropped.

Key names: `measure_placement`, which measures the placed names against the map they sit on;
`LAKE_GRAZE`, the share of a name's box a lake may graze before the name counts as on it.

It places nothing and prices nothing. A leader is measured as the straight line it is priced
as, not as the bent one the nib draws.

Invariants: names whose kind draws no leader are never counted among the leaders.
"""

import itertools
import math
from collections.abc import Sequence

from pyntpot.ink.polyline import Point, meet
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER, TIER_SPAN, Label
from pyntpot.maps.lettering.placement_costs import RouteSegments, leader_route_crossings
from pyntpot.maps.lettering.placement_report import PlacementMetrics
from pyntpot.maps.lettering.placement_water import Water, ink_on_water, on_water

#: The share of a flat name's box a lake may graze: a box is half an em wider than its ink,
#: so a lake may touch a corner of it without touching a letter.
LAKE_GRAZE = 0.05

#: How far apart the points a leader is sampled at are, at most, in display pixels.
_LEADER_STEP_PX = 1.0


def measure_placement(
    labels: Sequence[Label] | Sequence[LabelDraft],
    water: Water,
    route_px: Sequence[Point],
    *,
    dropped: int = 0,
    cost: float = 0.0,
) -> PlacementMetrics:
    """Measure the names placed on one card.

    Args:
        labels: The placed names.
        water: The card's lakes and watercourse strokes.
        route_px: The route the card draws, in display pixels.
        dropped: How many names were left off, which the labels cannot show.
        cost: What the seats cost together, likewise.

    Returns:
        The card's metrics.
    """
    leaders = [
        lb.leader
        for lb in labels
        if lb.leader is not None and lb.kind not in NO_LEADER and lb.tier != TIER_SPAN
    ]
    lengths = [math.dist(*leader) for leader in leaders]
    lakes = Water(water.lakes)
    route = RouteSegments.of(list(route_px))
    return PlacementMetrics(
        names=len(labels),
        dropped=dropped,
        wrapped=sum(len(lb.lines) > 1 for lb in labels),
        on_lakes=sum(
            lb.flat
            and not lb.in_water
            and lb.box is not None
            and on_water(lb.box, lakes, 0.0) >= LAKE_GRAZE
            for lb in labels
        ),
        leaders=len(leaders),
        crossed_leaders=sum(
            meet(*a, *b) is not None for a, b in itertools.combinations(leaders, 2)
        ),
        leaders_over_route=sum(leader_route_crossings(*leader, route) > 0 for leader in leaders),
        leader_water_px=sum(
            ink_on_water(_along(*leader), water) * px
            for leader, px in zip(leaders, lengths, strict=True)
        ),
        mean_leader_px=sum(lengths) / len(lengths) if lengths else 0.0,
        longest_leader_px=max(lengths, default=0.0),
        cost=cost,
    )


def _along(a: Point, b: Point) -> list[Point]:
    """Points evenly along a leader, its ends included."""
    steps = max(math.ceil(math.dist(a, b) / _LEADER_STEP_PX), 1)
    return [
        (a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps)
        for k in range(steps + 1)
    ]
