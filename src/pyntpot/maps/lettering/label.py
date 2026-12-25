"""What the map letters: a name's `Label` and a climb's `Span`.

Key types: `Label`, one name with its anchor, kind, tier, size and the box or window the
placer gave it; `Span`, one effort or climb with the line drawn beside the route, its
end ticks and its name; `Measure`; the `TIER_*` order in which names
claim their boxes. `Label` and `Span` are the finished, frozen records `letter` returns
and the drawing reads. The placer's own mutable records, and the step that finishes them
into these, are in `maps.lettering.drafts`; the rules that size and wrap a name are in
`maps.lettering.label_sizing`.

It places nothing and draws nothing, and it knows no hand: a caller supplies the
`Measure`, `measure(text, size) -> (width, height)` in display pixels. A record carries
nothing that only the search for a seat reads.

Invariants: a lower tier claims its box first; a `Label` or a `Span` cannot be assigned
to, and every sequence on one is a tuple.
"""

from collections.abc import Callable
from dataclasses import dataclass

from pyntpot.ink.polyline import Box, Point
from pyntpot.letters.setting import DEFAULT_LINE_PX, Align

#: The order names claim their boxes in. A settlement cannot move, because it is
#: its place; a river can slide along its own water but not off it; a climb's
#: span line and a landmark's leader can both accommodate. So the ones that
#: cannot move go first. Lower places first.
TIER_PLACE = 10

TIER_SETTLEMENT = 20

TIER_RIVER = 30

TIER_ROAD = 40

TIER_SPAN = 50

TIER_LANDMARK = 60

TIER_MARKER = 70

#: The place the route starts in, when it is named only for that. It is an extra name, so it
#: takes what the others leave: "start" keeps the seat beside the first point.
TIER_START_PLACE = 80

#: The kinds whose name sits on its own mark, so a leader would only decorate.
NO_LEADER = ("settlement", "river", "road", "marker")

#: The kinds whose name is dropped when no seat for it, along its line or flat,
#: is on the paper. The water and the tarmac still read without their name; a
#: place, a marker or a name the caller asked for keeps its fallback.
OFF_PAPER_DROPPED_KINDS = ("river", "road")

#: `measure(text, size) -> (width, height)`, both in display pixels.
Measure = Callable[[str, float], tuple[float, float]]


@dataclass(frozen=True, kw_only=True)
class Label:
    """One name on the map: what it is, where it points, and where it sits.

    `px`/`py` are the anchor, the thing the name is about, in display pixels. The rest
    is where the placer seated it: the box the name occupies, the point its baseline
    starts from with the alignment that goes with it, the two ends of its leader when it
    has one, and the run of line it is set along when it is curved.

    A `Label` is a finished value and cannot be assigned to. `letter` returns them and
    the drawing reads them.

    Attributes:
        name: The name as it is written.
        kind: What the name is about, such as `settlement`, `river`, `road`, `marker` or
            a landmark's own kind.
        why: Why it is lettered, carried from the pick or the caller's annotation.
        px: The anchor's x, in display pixels.
        py: The anchor's y, in display pixels.
        tier: The order this name claimed its box in; a lower tier went first.
        size: The type size in display pixels.
        box: The box the name occupies, in display pixels, or None for a name that was
            never placed.
        tx: The x its baseline starts from, in display pixels.
        ty: The y its baseline starts from, in display pixels.
        anchor: How the text aligns on `tx`.
        leader: `((x0, y0), (x1, y1))` from the anchor to the text, or None for a label
            that sits on its own mark and needs no leader.
        lines: The name broken into the lines it is written on. Empty means one line,
            which is `name`. The box is the block's, so what is reserved and what is
            drawn are the same pixels.
        baseline: The line of the feature a curved label can be set along, in display
            pixels. Empty for a name with no line of its own.
        window: The run of `baseline` the name is set along. Empty for a name set flat,
            and for one that was never placed.
        flat: True when the placer decided this name is set flat, so the hand looks for
            no window of its own.
        lift: Which side of its own line a curved name sits on: +1 above the line in
            display pixels, -1 below it. A span's name sits outboard of the route.
        in_water: True when this name is written on its own feature, as a wide river's
            is, and not beside it.
        feature_px: How wide the thing this name is about was painted, in display pixels,
            which is what a curved name clears. Zero on anything that is not drawn as a
            ribbon.
        intent: A span's meaning, which is what its colour comes from. Empty on anything
            that is not a span's name.
    """

    name: str
    kind: str = ""
    why: str = ""
    px: float = 0.0
    py: float = 0.0
    tier: int = TIER_LANDMARK
    size: float = DEFAULT_LINE_PX
    box: Box | None = None
    tx: float = 0.0
    ty: float = 0.0
    anchor: Align = "start"
    leader: tuple[Point, Point] | None = None
    lines: tuple[str, ...] = ()
    baseline: tuple[Point, ...] = ()
    window: tuple[Point, ...] = ()
    flat: bool = False
    lift: float = 1.0
    in_water: bool = False
    feature_px: float = 0.0
    intent: str = ""

    @property
    def text_lines(self) -> tuple[str, ...]:
        """The lines this name is written on: the wrap, or the whole name."""
        return self.lines or (self.name,)

    @property
    def lx(self) -> float:
        """The leader's text end, x. The anchor itself when there is no leader."""
        return self.leader[1][0] if self.leader else self.px

    @property
    def ly(self) -> float:
        """The leader's text end, y."""
        return self.leader[1][1] if self.leader else self.py


#: Every extent a span can be drawn for. The first group is the ground, the
#: second the track, and which group a kind is in decides which side of the
#: route it sits on. A span is not only a climb: any stretch of the track
#: worth remarking on is one, which is what `steady`, `fade` and `best_effort`
#: are for.
SPAN_GROUND = ("climb", "drag", "descent", "road", "water")

SPAN_EFFORT = ("fast", "hard_set", "best_effort", "fade", "walk", "headwind", "steady", "other")


@dataclass(frozen=True, kw_only=True)
class Span:
    """One stretch of the track the map annotates, with extent, not a pin.

    A span request states an extent in one of three vocabularies
    (`maps.annotations.SpanRequest`); by the time it is here it has been resolved to a
    pair of indices into the route, and the placer has drawn its line beside the route
    and seated its name.

    A `Span` is a finished value and cannot be assigned to. `letter` returns them and the
    drawing reads them.

    Attributes:
        name: The span's name, as it is written.
        kind: What the span is, one of `SPAN_GROUND` or `SPAN_EFFORT`.
        why: Why it is marked, carried from the caller's request.
        intent: One of the intents `maps.lettering_marks.SPAN_INTENT_INK` names, which is
            what decides the colour it is drawn in.
        i0: The index into the route where the span starts.
        i1: The index into the route where the span ends.
        line: The line drawn beside the route, in display pixels.
        ticks: The two end ticks, in display pixels.
        label: The span's name as placed, or None when it has none. A name that is also
            in `Lettering.labels` is the same object there.
    """

    name: str
    kind: str = "climb"
    why: str = ""
    intent: str = "note"
    i0: int = 0
    i1: int = 0
    line: tuple[Point, ...] = ()
    ticks: tuple[tuple[Point, ...], ...] = ()
    label: Label | None = None

    @property
    def ground(self) -> bool:
        """True when this span is a fact about the ground, not about the track."""
        return self.kind in SPAN_GROUND
