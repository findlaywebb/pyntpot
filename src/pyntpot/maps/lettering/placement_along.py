"""Setting a name along a road, river or bracket line at the cheapest window of it.

Key names: `place_along`, the window of a line a name is set along, tried on both sides
of the line where the kind allows it; `_window_shape`, whether a window bends too far to
read; `_ground_cost`, what a window costs a reader, on the terms the flat answer is
scored on; the constants that say how far a window may turn and bow. The prices are the
style's (`PlacementStyle`).

It does not set a name flat, choose the order names are placed in or swap leaders
afterwards, and it draws nothing.

Invariants: a window is used only when it is straight enough to read for its kind, and
the cost returned is on the same scale as the flat answer so the two can be compared.
"""

import math

from pyntpot.ink.polyline import Box, Point, cumulative_length, length
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_SPAN
from pyntpot.maps.lettering.placement_costs import (
    Terms,
    box_on_paper,
    darkness,
    overlap,
    separation,
)
from pyntpot.maps.lettering.placement_lift import (
    INK_ASCENT_CAPS,
    INK_DESCENT_CAPS,
    MAX_LOCAL_TILT_DEG,
    MAX_TILT_DEG,
    TILT_EXEMPT_KINDS,
    curved_boxes,
    lift_middle,
    line_tilt,
    offset_line,
    reading,
    tilt_max,
)
from pyntpot.maps.lettering.placement_lines import near_route, on_road
from pyntpot.maps.lettering.placement_report import SeatReport, total
from pyntpot.maps.lettering.placement_water import along_water_cost
from pyntpot.maps.lettering.placement_window import (
    MAX_BOW_FRAC,
    MAX_TURN_DEG,
    line_bow,
    line_window,
    turning,
)
from pyntpot.maps.lettering.span_line import resample

#: The kinds whose name may sit on either side of the line it follows. A river
#: and a road are lines on the ground with paper on both sides of them, and
#: which side reads better is a question about what is underneath, not about
#: the feature: it is answered by the same cost as everything else.
TWO_SIDED_KINDS = ("river", "road")


#: What a span's own bracket may do, which is more than a river's water may.
#: A river is a fact about the ground and the reader meets its name without
#: having been following the water; a span's name and its bracket are one
#: gesture drawn together, and the eye arrives at the name already travelling
#: along the line, so it forgives a curve a river's name could not take.
SPAN_MAX_TURN_DEG = 115.0


SPAN_MAX_BOW_FRAC = 0.19


def _window_shape(
    lb: LabelDraft, window: list[Point], turn_max: float, bow_max: float
) -> tuple[float, float, float] | None:
    """How a window of the line bends, or None when the name may not be set on it.

    Returns:
        `(turn, tilt, bow)`: how far the window turns, how far its chord leaves
        the horizontal, and how far it bows off that chord as a share of it.
    """
    turn = turning(window)
    if turn > turn_max:
        return None
    chord = math.dist(window[0], window[-1]) or 1.0
    bow = line_bow(window) / chord
    if bow > bow_max:
        return None
    tilt = line_tilt(window)
    # A river follows its own bend whatever the bearing. Everything else
    # still has a steep window refused outright: a name read by tilting the
    # head is a worse fault than a name that does not follow its feature,
    # and a span's bracket is a line the renderer drew rather than a fact
    # about the ground, so it earns less patience than water does.
    if lb.kind not in TILT_EXEMPT_KINDS and (
        tilt > MAX_TILT_DEG or tilt_max(window) > MAX_LOCAL_TILT_DEG
    ):
        return None
    return turn, tilt, bow


def ink_band(lb: LabelDraft, window: list[Point], side: float) -> list[Point]:
    """Points over the ink of a name set along a window: its middle line and both edges.

    The band is the one the pen writes, `INK_ASCENT_CAPS` and `INK_DESCENT_CAPS`
    of the type size about `lift_middle`, so a point here is a point of a letter.
    """
    middle = lift_middle(lb, side)
    half = lb.size * (INK_ASCENT_CAPS + INK_DESCENT_CAPS) / 2
    return [p for off in (-half, 0.0, half) for p in offset_line(window, middle + off)]


def _ground_cost(
    lb: LabelDraft, window: list[Point], cells: list[Box], terms: Terms, side: float
) -> dict[str, float]:
    """What each term of a window costs a reader, per box, on the terms the flat answer is scored on.

    What it sits on, how near the route and the roads it is, how much room it
    has, and the water under its letters. That is what decides whether the name
    is set along the line at all.
    """
    prices = terms.prices
    n = len(cells)
    # A river's window is not choosing whether to follow the
    # water, only which reach of it, so the terms that describe the
    # ground under the name are discounted: crossing a pale wash or a
    # thin lane is ordinary cartography. Overlap with another label is
    # not discounted.
    soft = prices.river_ground_share if lb.kind in TILT_EXEMPT_KINDS else 1.0
    crowd = sum(overlap(box, terms.boxes, prices) for box in cells) / n
    # A name written on the water is not charged for the water being
    # dark: that is the ground it was sent to sit on, and charging it
    # would send the name off down the river to its palest reach.
    dark_frac = 0.0 if lb.in_water else soft
    dark = sum(darkness(box, terms.card, terms.dark) for box in cells) / n
    dark = dark * prices.dark_cost * dark_frac
    # A curved name has to keep off the route as much as a flat one
    # does, or a span name is written straight across the track it
    # belongs to.
    route = sum(near_route(box, terms.route_points, lb.size, prices) for box in cells) / n
    # The share of the name that lies on tarmac, so a long name
    # clipping one lane at its tail is not scored as if the whole of it
    # were on a road.
    # A name on the water pays a route's price for a road under it. A
    # discount is right for a name in paper clipping a lane; a bridge
    # drawn through the letters of a river's name is not ordinary
    # cartography, and a name across a bridge is worse when there is a
    # clear reach of water just beside it.
    road_cost = prices.in_water_road_cost if lb.in_water else prices.road_cost * soft
    road = (sum(on_road(box, terms.road_lines) for box in cells) / n) * road_cost
    # Water under the letters, its own stroke included, is a letter painted
    # over; not discounted, for the reason overlap is not. A name written on
    # the water is not charged for it.
    water = 0.0
    if not lb.in_water:
        water = along_water_cost(ink_band(lb, window, side), terms.water, prices)
    mid = window[len(window) // 2]
    apart = min(separation(box, terms.boxes, prices.separation_cap_px) for box in cells)
    return {
        "overlap": crowd,
        "dark": dark,
        "route": route,
        "road": road,
        "water": water,
        "slide": math.dist(mid, (lb.px, lb.py)) * prices.slide_cost_per_px,
        "separation": -apart * prices.separation_reward_per_px,
    }


def _note_window(terms: Terms, cells: list[Box], costs: dict[str, float], bend: float) -> None:
    """Keep a window's cost when the placement is to be reported, the reward for the line with it."""
    if terms.tried is not None:
        costs = costs | {"along": -terms.prices.along_reward}
        seat = SeatReport(box=box_round(cells), costs=costs, along=True, bend=bend)
        terms.tried.append(seat)


def box_round(cells: list[Box]) -> Box:
    """The box round every small box a curved name takes."""
    x0, y0, x1, y1 = zip(*cells, strict=True)
    return (min(x0), min(y0), max(x1), max(y1))


def _sides(lb: LabelDraft) -> tuple[float, ...]:
    """The sides of its line a curved name is tried on."""
    # A span's bracket is a contour and a contour can loop, so which side of it
    # is "away from the route" is not one answer for the whole line: read once
    # at the bracket's middle and applied everywhere, it can write "the long
    # climb out of Keswick" on the inside of its own bracket with the track
    # running through the word. Both sides are candidates and the route cost
    # decides, which is what it is for.
    # The same for a river and a road. A name set along its own water has two
    # sides to sit on and the better one is chosen rather than assumed; the
    # cost already knows what is under each, so both
    # are offered and it decides. Nothing here can reject a window for its
    # side: if the preferred side is blocked the other one is taken, and the
    # name still follows the bend.
    if lb.tier == TIER_SPAN or lb.kind in TWO_SIDED_KINDS:
        return (lb.lift, -lb.lift)
    return (lb.lift,)


def _read_side(window: list[Point], side: float) -> tuple[list[Point], float]:
    """The window the name reads along, and the side it lifts to once that is settled."""
    read = reading(window)
    # Turning the window round turns its normal round with it, so the side the
    # name lifts to has to turn as well or the boxes the placer defended and
    # the pixels the hand writes are on opposite sides of the line.
    if read is not window:
        return read, -side
    return read, side


def place_along(
    lb: LabelDraft,
    tw: float,
    th: float,
    terms: Terms,
    apart_from: list[float] | None = None,
) -> tuple[float, list[Box], list[Point], float, float] | None:
    """The run of its own line a curved name is set on, and the boxes it takes.

    Every window of the right length along the whole feature is a candidate,
    not just the one nearest the anchor. A river label may go anywhere along
    its water and that freedom is the point: it is what lets the Derwent move
    upstream and out of the Braemar names rather than sit on top of them.

    Args:
        lb: The label, carrying the whole feature as its `baseline`.
        tw: How wide the name is.
        th: How tall it is.
        terms: The card, the dark grid, what is already on the map, the
            named road centrelines for the crossing cost and the route in
            weighted parts for the route cost.
        apart_from: How far along this same line each window this name already
            took started, in pixels of run. This is what stops the major
            river's two names converging on the same reach of water. Measured
            along the water rather than across the map: a river doubles back,
            and two points half a kilometre apart on the water can be a
            hundred pixels apart on the paper, which is what left the second
            "Eden" with no window at all.

    Returns:
        `(cost, boxes, window, at, side)`: what the chosen window costs on the
        same scale the flat answer is scored on, the boxes the text would
        occupy, the run of line it would sit on, how far along the line it
        starts, and which side of it the name lifts to. None when no window on
        this line is usable.
    """
    prices = terms.prices
    want = tw * 1.02
    span = lb.tier == TIER_SPAN
    turn_max = SPAN_MAX_TURN_DEG if span else MAX_TURN_DEG
    bow_max = SPAN_MAX_BOW_FRAC if span else MAX_BOW_FRAC
    line = resample(lb.baseline, max(want / 24.0, 2.0))
    if length(line) < want:
        return None
    apart = max(length(line) * RIVER_REPEAT_FRAC, want)
    cum = cumulative_length(line)
    sides = _sides(lb)
    best: tuple[float, list[Point], list[Box], float, float, float] | None = None
    step = max(len(line) // 60, 1)
    for i in range(0, len(line), step):
        window = line_window(line, i, want)
        if window is None:
            break
        shape = _window_shape(lb, window, turn_max, bow_max)
        if shape is None:
            continue
        turn, tilt, bow = shape
        here = cum[i]
        if any(abs(here - other) < apart for other in apart_from or []):
            continue
        for side in sides:
            cells = curved_boxes(window, lb, th, side)
            if not all(box_on_paper(box, terms.card) for box in cells):
                continue
            # Two scores, because two different questions are being asked.
            #
            # `ground` is what this position costs a reader. It is what decides
            # whether the name is set along the line at all.
            #
            # The shape terms are added only to choose between windows on the
            # same line. They must not go into the comparison with the flat
            # answer: a river that bends is not thereby better off in clear
            # paper, and pricing its own curvature against a horizontal
            # alternative meant nothing was ever set along anything.
            costs = _ground_cost(lb, window, cells, terms, side)
            ground = total(costs)
            tilt_term = 0.0 if lb.kind in TILT_EXEMPT_KINDS else tilt * prices.tilt_cost_per_deg
            pick = ground + turn * prices.turn_cost_per_deg + tilt_term + bow * prices.bow_cost
            _note_window(terms, cells, costs, pick - ground)
            if best is None or pick < best[0]:
                best = (pick, window, cells, ground, here, side)
    if best is None:
        return None
    _pick, window, cells, cost, at, side = best
    read, side = _read_side(window, side)
    return cost, cells, read, at, side


#: How far apart two names of the same river have to be before the second
#: is worth setting, as a share of the river's whole baseline and never less
#: than the name's own width. Under this the two would read as one repeated
#: name rather than as the same river met twice.
RIVER_REPEAT_FRAC = 0.35
