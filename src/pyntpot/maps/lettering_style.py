"""The lettering style group: which names a map letters, where, and the pin a leader ends in.

Key type: `LetteringStyle`, the group a theme sets under `lettering`.

It feeds only the lettering, so changing it strokes the nib plate again and repaints no base
plate. It draws and places nothing: `lettering_pins` draws the icon these fields choose, and
the hand's own look (its face, nib and seed) is `letters`'.

Invariants: the defaults are the default look, and its pin is the open ring that faces its
leader.
"""

from dataclasses import dataclass, field
from typing import Literal

from pyntpot.maps.style_placement import PlacementStyle


@dataclass(frozen=True, kw_only=True)
class LetteringStyle:
    """Which names a map letters, how many and where, and the pin at the end of a leader.

    Attributes:
        label_max: The landmark cap. The ground carries its own names and the landmarks
            compete with them; three leaves room for both. Spans have their own cap in
            `lettering.spans.SPAN_MAX`.
        labels: Letter the map at all. Off, the lettering stage opens no hand: it places no
            labels or spans and draws no nib plate. The attribution follows `compose`'s
            `attribution` flag alone.
        label_ground: Letter the settlements, the watercourses and the roads the box holds,
            as the hierarchy asks: a settlement beside its dot with no leader, a river along
            its own water in spaced italic, a road number along its own tarmac.
        label_geom_tol_px: How far a named road or watercourse is simplified before a label
            is set along it, in display pixels.
        home_glyph: Letter the user's marked places, each under its own name.
        pin_icon: What a leader ends in: `open_ring`, `closed_ring`, `dot`, `cross`, `flag`
            or `none`. With `none` the leader runs bare to the place it names.
        pin_turns: Turn the icon to face its leader. Off, it faces `pin_angle_deg`.
        pin_angle_deg: Which way an icon that does not turn faces, in degrees with y down: 0
            is right, 90 down and -90 up. An open ring faces with its gap, a cross with the
            space between two arms and a flag with its staff, which stays upright.
        pin_size_mult: Multiplies the icon's size, which follows the type size. The label
            placer does not leave more room for a larger one.
        pin_gap_mult: Multiplies the open ring's gap, which fits the pens that draw it and
            its leader. At 0 the ring is closed; at most half of the ring opens.
        placement: What the placer charges a name for where it sits.
        placement_repair: Once every name is placed, seat the flat ones again, the worst
            placed first, keeping a move that leaves the card better as a whole. Slower.
    """

    label_max: int = 3
    labels: bool = True
    label_ground: bool = True
    label_geom_tol_px: float = 8.0
    home_glyph: bool = True
    pin_icon: Literal["open_ring", "closed_ring", "dot", "cross", "flag", "none"] = "open_ring"
    pin_turns: bool = True
    pin_angle_deg: float = 0.0
    pin_size_mult: float = 1.0
    pin_gap_mult: float = 1.0
    placement: PlacementStyle = field(default_factory=PlacementStyle)
    placement_repair: bool = False
