"""Properties of a span's mark and of the side named as the outside of its bend.

`span_line` draws a mark that is clear of the route or draws none, and `_convex_side`
never names a side that drew no mark. Together they are why `curved_side` has no
refusal for a broken outside: there is never one to refuse.
"""

import math

from hypothesis import given
from hypothesis import strategies as st

from pyntpot.ink.polyline import Point
from pyntpot.maps.lettering.drafts import SpanDraft
from pyntpot.maps.lettering.span_clear import SPAN_CLEAR_CAPS, clear_of_route
from pyntpot.maps.lettering.span_line import SPAN_OFFSET_CAPS, span_line
from pyntpot.maps.lettering.span_sides import _convex_side

from support.properties import UNTIMED

#: The lettering's cap height in display pixels, as `place_spans` is called.
CAP_PX = 14.0

#: The clearance `place_spans` draws a mark at.
CLEAR_PX = CAP_PX * SPAN_CLEAR_CAPS

#: The turn at each step of a wandering route, in degrees: enough to cross itself.
TURNS = st.lists(st.floats(-25.0, 25.0, allow_nan=False), min_size=30, max_size=160)

#: Where along the route a span starts and ends, as shares of its length.
SHARES = st.tuples(st.floats(0.0, 1.0), st.floats(0.0, 1.0))


def _wander(turns: list[float], step: float = 4.0) -> list[Point]:
    """A route that turns by each of `turns` in order, `step` pixels a point."""
    x, y, heading = 400.0, 300.0, 0.0
    out = [(x, y)]
    for turn in turns:
        heading += math.radians(turn)
        x, y = x + step * math.cos(heading), y + step * math.sin(heading)
        out.append((x, y))
    return out


def _extent(route: list[Point], shares: tuple[float, float]) -> tuple[int, int]:
    """A span's two route indices from two shares of the route, at least three points apart."""
    last = len(route) - 1
    i0, i1 = sorted(round(share * last) for share in shares)
    return (i0, i1) if i1 - i0 >= 2 else (0, last)


@given(TURNS, SHARES, st.sampled_from((1, -1)))
@UNTIMED
def test_a_mark_is_clear_of_the_route_or_is_not_drawn(
    turns: list[float], shares: tuple[float, float], side: int
) -> None:
    """A drawn mark has a segment and keeps its clearance from every strand of the route."""
    route = _wander(turns)
    i0, i1 = _extent(route, shares)
    mark = span_line(route, i0, i1, side, CAP_PX * SPAN_OFFSET_CAPS, clear_px=CLEAR_PX)
    if mark:
        assert len(mark) >= 2
        assert clear_of_route(mark, route, CLEAR_PX)


@given(TURNS, SHARES)
@UNTIMED
def test_the_outside_of_a_bend_is_never_a_side_that_drew_no_mark(
    turns: list[float], shares: tuple[float, float]
) -> None:
    """The side named as the outside drew a mark, and a lone drawn mark is always the outside."""
    route = _wander(turns)
    i0, i1 = _extent(route, shares)
    outside, marks = _convex_side(SpanDraft(name="Wind Hill", i0=i0, i1=i1), route, CAP_PX)
    assert outside == 0 or len(marks[outside]) >= 2
    assert outside != 0 or not (marks[1] or marks[-1]) or (marks[1] and marks[-1])
