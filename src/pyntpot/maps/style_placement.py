"""What the placer charges a name for where it sits: every price in one value a theme can set.

Key type: `PlacementStyle`, held by `LetteringStyle.placement` and set by a theme under
`lettering.placement`. The placer (`maps.lettering.placement`) tries a name in many seats
and takes the cheapest; these are the numbers it adds up. All are in one currency, so what
matters is how two of them compare: a road under a name costs what 225 pixels of leader do.

It prices nothing itself and holds no limit that is not a price or the measure of one: how
far a curved name may turn, how near the card's edge a name may come and which kinds of name
draw a leader are the placer's own rules.

Invariants: every default is the number the shipped cards are lettered with; no field is
negative (`theme_ranges`), which is what lets the placer give a seat up before all of it is
priced.
"""

from dataclasses import dataclass

# Why the numbers are what they are, field by field. A price is worth what it buys in another.
#
# road_cost: Not a constraint: sometimes there is nowhere else, and a name that vanished would
#   be worse than one that crosses a lane. It is priced against the leader, so this buys about
#   two hundred pixels of one. That ratio is the rule: a longer leader is a cheaper thing to
#   spend than a road crossing, and "Braemar Castle" should step left rather than let "Castle"
#   sit on the tarmac.
# further_road_cost: On Oxford, "Magdalen Bridge" lies across eleven streets beside its pin and
#   across four a hundred pixels off. Anything from 8 to 80 seats it there; at 5 it stays.
# route_reach_px: Nine pixels is under half a line height: alone it would let a twenty-pixel
#   name sit ten pixels off the track for nothing and read as written through the route, so the
#   placer takes the larger of this and the name's type size.
# span_route_share: A quarter: enough to break a tie between two windows on the same bracket,
#   not enough to send the name away from the bracket altogether.
# water_cost: A letter on a lake is hidden by it and the lake is washed out by the name's
#   backing, so a fifth of a box on water is already dearer than a road under it.
# water_under_cost: So a name moves a rail further out rather than lose a letter to a lake.
# water_under_share: A tenth of the letters is a letter lost. Less costs in proportion, so a
#   pond grazing one serif does not outweigh a seat a long leader away.
# leader_rails_px: Four, because with a road crossing priced at ninety the placer needs
#   somewhere further out to step to.
# leader_label_cost: Equal to a road crossing, and for the same reason: a line cutting through
#   another name makes both hard to read, but sometimes there is nowhere else.
# leader_route_cost: Equal to a road crossing: a line over the track reads as a turn off it or
#   sends the reader to the wrong side of it, but a pin hemmed in by the route on every side
#   still has to be named.
# near_cost_per_px: Far dearer than a leader's pixel, and for the reason the leader exists: with
#   no line drawn between them, the only thing joining a name to its mark is that they are near
#   each other. A span, a settlement, a river that could not be set along its water and a road
#   all take these two.
# separation_reward_per_px: Absence of collision is not the same as being legible: where several
#   positions are all valid the one furthest from everything already on the map is the one to
#   take.
# separation_cap_px: A name this far from its nearest neighbour is as separated as a reader can
#   tell.
# slide_cost_per_px: Light, because the freedom to slide along the whole feature is the point;
#   not zero, because with the separation reward and nothing pulling back, two names of one
#   river both run to opposite corners of the card and neither ends up where the river is worth
#   naming.
# wrap_cost: Above a rail of leader and below a road crossing: worth having to get off the
#   route, not worth having to save a few pixels of separation. On one cached track, "the long
#   climb out of Keswick" saves 56.7 by a break and "the A591 climb past Ambleside" saves 1.6;
#   anything from about 2 to about 56 separates those two cases, and 26 is the middle of that
#   window.
# own_feature_cost_per_px: A road name a reader cannot join to a road is not a road name:
#   "Keswick Road" sat far enough off its tarmac that the association was a guess.
# span_gap_cost_per_px: Heavier than `near_cost_per_px`, because a bracket is a mark the
#   renderer drew and a reader has nothing else to go on: a river name near the wrong bend is
#   still on the right river, and a span name near the wrong bracket belongs to nothing at all.
# span_gap_slack: A block set immediately beside the middle of a bracket has its middle about
#   one line height off it however tight the placement is, so a gap cost with no slack in it is
#   a magnet: it pulls the name onto the bracket and then onto the road the bracket belongs to.
#   With the first line height and a half free, the cost says nothing about the placements that
#   are near enough and everything about the ones that are not.
# span_through_cost: A little above a road crossing, so a name beside its own line always beats
#   a name over it: the gap cost alone pulls the block onto the line, the bracket struck through
#   it.
# span_inboard_cost: The order the eye crosses should be route, line, name. A name in the gap
#   between the bracket and its road has the mark reading as a rule drawn under it; without this
#   the rails walk the block straight back over the outboard anchors.
# along_reward: A river written along its water and a span written along its bracket both say
#   something a horizontal name cannot, so the curve wins ties and near-ties; it does not win
#   when the only window left puts the name on top of two others.
# river_ground_share: A river follows its bend, so these terms decide only which bend, and at
#   full price they would decide it wrongly: a river crossing a pale wash or a thin lane is
#   ordinary cartography. Overlap with another name is not discounted.
# in_water_road_cost: Priced with the route rather than with a road: a name in clear paper
#   clipping a lane is ordinary, and a river's name with a bridge drawn through its letters is
#   not.


@dataclass(frozen=True, kw_only=True)
class PlacementStyle:
    """What each fault of a seat costs a name, and what clear space is worth.

    Attributes:
        road_cost: A road or a watercourse's line under a name set flat, once however many.
        further_road_cost: Each further road under a crowded name, one that lies across many
            roads and is tried further out. Any other name is charged once.
        route_cost: The route running through a name; less in proportion beside it.
        route_reach_px: How near the route still costs a name, in display pixels, at the
            least; a name larger than this is charged from its own size away.
        span_route_share: What a span's own stretch of the route counts for, against the rest.
        overlap_cost: Sharing any ground with another name, for each name.
        overlap_cost_per_px2: Each square display pixel shared with another name.
        dark_cost: Ground as dark as the dark grid goes; paler ground costs in proportion.
        off_paper_cost: A seat off the paper, which is taken only when there is no other.
        water_cost: A name and its backing wash wholly on water; less in proportion.
        water_under_cost: Water under the letters themselves, on top of `water_cost`.
        water_under_share: The share of the letters on water that costs all of
            `water_under_cost`.
        leader_cost_per_px: Each display pixel of gap a leader spans.
        leader_rails_px: The gaps tried between a pin and its name, in display pixels.
        leader_far_rail_px: One gap more, tried only for a crowded name.
        leader_label_cost: A leader drawn through a placed name, for each name.
        leader_route_cost: A leader drawn across the route, for each time past its own pin.
        near_cost_per_px: Each display pixel between a name with no leader and its mark.
        near_rails_px: The gaps tried between a mark and a name with no leader, in display
            pixels.
        separation_reward_per_px: What each display pixel of clear space round a name earns.
        separation_cap_px: The clear space past which more earns nothing, in display pixels.
        slide_cost_per_px: Each display pixel a name slides along its feature from its anchor.
        wrap_cost: Each line a name is broken over after the first.
        own_feature_cost_per_px: Each display pixel a flat road or river name sits too far
            from its own line.
        own_feature_slack_px: How far from its own line that is, in display pixels past the
            name's size.
        span_gap_cost_per_px: Each display pixel a span's name sits too far from its bracket.
        span_gap_slack: How far from its bracket that is, as a multiple of the name's size.
        span_through_cost: A span's name written across its own bracket.
        span_inboard_cost: A span's name on the route's side of its own bracket.
        along_reward: What setting a name along its own line is worth against setting it flat.
        river_ground_share: What the dark grid and the roads count for under a river's name set
            along its water, against any other name.
        in_water_road_cost: A road through a river's name written on its water.
        turn_cost_per_deg: Each degree a window of a line turns, between windows of one line.
        tilt_cost_per_deg: Each degree a window leans off the horizontal, likewise.
        bow_cost: A window that bows as far as it is long; less in proportion, likewise.
    """

    road_cost: float = 90.0
    further_road_cost: float = 20.0
    route_cost: float = 260.0
    route_reach_px: float = 9.0
    span_route_share: float = 0.25
    overlap_cost: float = 6.0
    overlap_cost_per_px2: float = 0.5
    dark_cost: float = 150.0
    off_paper_cost: float = 400.0
    water_cost: float = 480.0
    water_under_cost: float = 160.0
    water_under_share: float = 0.1
    leader_cost_per_px: float = 0.4
    leader_rails_px: tuple[float, float, float, float] = (16.0, 30.0, 46.0, 64.0)
    leader_far_rail_px: float = 90.0
    leader_label_cost: float = 90.0
    leader_route_cost: float = 90.0
    near_cost_per_px: float = 4.0
    near_rails_px: tuple[float, float, float, float] = (7.0, 12.0, 20.0, 30.0)
    separation_reward_per_px: float = 0.55
    separation_cap_px: float = 90.0
    slide_cost_per_px: float = 0.22
    wrap_cost: float = 26.0
    own_feature_cost_per_px: float = 3.0
    own_feature_slack_px: float = 6.0
    span_gap_cost_per_px: float = 14.0
    span_gap_slack: float = 1.5
    span_through_cost: float = 110.0
    span_inboard_cost: float = 150.0
    along_reward: float = 70.0
    river_ground_share: float = 0.35
    in_water_road_cost: float = 320.0
    turn_cost_per_deg: float = 1.5
    tilt_cost_per_deg: float = 0.8
    bow_cost: float = 400.0
