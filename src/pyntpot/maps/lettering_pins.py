"""The icon a leader ends in, and where the leader meets it.

Key names: `pinned`, which draws the icon a `LetteringStyle` chooses for one label and
returns its strokes with the leader cut to meet it; `PinPens`, how wide the icon and the
leader are drawn.

An icon faces its leader, or a fixed angle when the style turns that off: an open ring with
its gap, a cross with the space between two arms, a flag with its staff. A flag stands
upright whichever way it faces, and its cloth flies to the other side. A leader runs to the
middle of a dot, to the foot of a flag's staff and to the place itself where there is no icon.
It stops at the edge of a closed ring and of a cross, so neither fills in, and passes into an
open ring only through its gap.

It decides nothing about which label takes a pin, and it strokes nothing into a plate.
Invariants: the leader is drawn before its icon and is only ever cut short here, never
redrawn; every icon stands on the label's anchor; every size is in display pixels.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.polyline import Point
from pyntpot.letters.hand import Hand
from pyntpot.maps.lettering.label import Label
from pyntpot.maps.lettering_furniture import (
    gap_half_angle,
    leader_angle,
    pin,
    pin_gap_px,
    pin_radius,
    ring_crossing,
)
from pyntpot.maps.lettering_style import LetteringStyle

#: How far an icon's strokes wander: a pin ring's own amount.
_WANDER = 0.2

#: A dot's outer turn, as a share of the pin ring's radius: it is solid, so at the ring's
#: own size it would weigh more than the name.
_DOT_RADIUS = 0.6

#: How far apart a dot's turns lie, as a share of the pen, so they overlap and leave no paper.
_DOT_PITCH_PENS = 0.7

#: How many points one turn of a dot or a closed ring takes.
_SIDES = 14

#: A cross's arm, as a multiple of the pin ring's radius: at the ring's own radius the pen
#: fills the space between the arms, and the cross reads as a blot.
_ARM = 1.5

#: A flag's staff, and its cloth's length and depth, as multiples of the pin ring's radius.
_STAFF, _CLOTH, _HOIST = 3.4, 2.4, 1.7


@dataclass(frozen=True, kw_only=True)
class PinPens:
    """How wide a pin's icon and its leader are drawn, in display pixels.

    Attributes:
        icon: The icon's pen.
        leader: The leader's pen.
    """

    icon: float
    leader: float


def pinned(
    hand: Hand,
    lb: Label,
    line: list[Point],
    pens: PinPens,
    style: LetteringStyle,
    rng: np.random.Generator,
) -> tuple[list[list[Point]], list[Point]]:
    """The strokes of a label's pin icon, and its leader as it meets the icon.

    Args:
        hand: The hand that wanders the icon.
        lb: The label, for its anchor and type size.
        line: The wandered leader, from the anchor to the name.
        pens: How wide the icon and the leader are drawn.
        style: Which icon, which way it faces, and its size and gap.
        rng: The generator the icon's wander is drawn from, after the leader's own.

    Returns:
        The icon's strokes, none for `none`, and the leader: `line` itself where it runs to
        the anchor, else `line` from the icon's edge outwards. A leader that never leaves
        the icon is empty.
    """
    centre = (lb.px, lb.py)
    radius = pin_radius(lb) * style.pin_size_mult
    towards = leader_angle(line, centre, radius)
    facing = towards if style.pin_turns else math.radians(style.pin_angle_deg)
    gap = pin_gap_px(pens.leader, pens.icon) * style.pin_gap_mult
    if style.pin_icon == "closed_ring" or (style.pin_icon == "open_ring" and gap <= 0):
        ring = _closed_ring(centre, radius, towards)
        return [hand.stroke(ring, rng, _WANDER)], _from_edge(line, centre, radius)
    if style.pin_icon == "open_ring":
        arc = pin(hand, lb, rng, gap_at=facing, gap_px=gap, radius=radius)
        spare = gap_half_angle(radius, gap) - gap_half_angle(radius, pens.leader + pens.icon)
        enters = abs(math.remainder(towards - facing, math.tau)) <= spare
        return [arc], line if enters else _from_edge(line, centre, radius)
    if style.pin_icon == "cross":
        arm = radius * _ARM
        strokes = [hand.stroke(s, rng, _WANDER) for s in _cross(centre, arm, facing)]
        return strokes, _from_edge(line, centre, arm)
    if style.pin_icon == "none":
        return [], line
    solid = style.pin_icon == "dot"
    shape = _dot(centre, radius, pens.icon) if solid else _flag(centre, radius, facing)
    return [hand.stroke(shape, rng, _WANDER)], line


def _from_edge(line: list[Point], centre: Point, radius: float) -> list[Point]:
    """`line` from where it first reaches `radius` from `centre`; empty when it never does."""
    crossing = ring_crossing(line, centre, radius)
    if crossing is None:
        return []
    index, point = crossing
    return [point, *line[index:]]


def _closed_ring(centre: Point, radius: float, towards: float) -> list[Point]:
    """A whole ring, begun where the leader meets it and run one side past its start.

    The nib draws a stroke in a little at each end, so a ring that only met itself would
    show a nick there.
    """
    return [_polar(centre, radius, towards + math.tau * i / _SIDES) for i in range(_SIDES + 2)]


def _dot(centre: Point, radius: float, pen: float) -> list[Point]:
    """A dot scribbled solid: a spiral out from the centre, closed with one full turn."""
    outer = radius * _DOT_RADIUS
    turns = max(math.ceil(outer / (pen * _DOT_PITCH_PENS)), 1) if pen > 0 else 1
    wound = turns * _SIDES
    return [
        _polar(centre, outer * min(i / wound, 1.0), math.tau * i / _SIDES)
        for i in range(wound + _SIDES + 1)
    ]


def _cross(centre: Point, radius: float, facing: float) -> list[list[Point]]:
    """Two strokes crossing at the centre, `facing` halfway between two of their arms."""
    return [
        [
            _polar(centre, radius, facing + turn),
            centre,
            _polar(centre, radius, facing + turn + math.pi),
        ]
        for turn in (math.pi / 4, -math.pi / 4)
    ]


def _flag(foot: Point, radius: float, facing: float) -> list[Point]:
    """An upright flag in one stroke from its foot, its cloth flying away from `facing`."""
    x, y = foot
    side = -1.0 if math.cos(facing) >= 0 else 1.0
    top = y - radius * _STAFF
    return [
        foot,
        (x, top),
        (x + side * radius * _CLOTH, top + radius * _HOIST / 2),
        (x, top + radius * _HOIST),
    ]


def _polar(centre: Point, radius: float, angle: float) -> Point:
    """The point at `radius` and `angle` from `centre`, y down."""
    return centre[0] + radius * math.cos(angle), centre[1] + radius * math.sin(angle)
