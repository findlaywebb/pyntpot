"""The placer's working records, and the step that finishes them.

Key names: `LabelDraft`, one name while the placer looks for its seat, and `SpanDraft`,
one stretch of the route while its side, its line and its name are found: both mutable,
written to in place by `maps.lettering.placement` and `maps.lettering.spans`.
`finished` builds the frozen `Label` and `Span` records from them, once, which is what
`letter` returns and what the drawing reads.

A draft carries everything a `Label` or a `Span` does, and beside it what only the search
for a seat reads: a label's `mark`, `anchors` and `span_range`, and a span's `side`,
`rank` and `offset_px`. None of those reaches a finished record.

It places nothing and draws nothing. It does not check that a draft was placed: a draft
finished before the placer has seen it gives a record with no box.

Invariants: `finished` keeps the order it is given; a draft that is both in the labels
and a span's `label` finishes as one object; every list on a draft is a tuple on the
record, with equal items.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from pyntpot.ink.polyline import Box, Point
from pyntpot.letters.setting import DEFAULT_LINE_PX, Align
from pyntpot.maps.lettering.label import SPAN_GROUND, TIER_LANDMARK, Label, Span


@dataclass(kw_only=True)
class LabelDraft:
    """One name on the map: what it is, where it points, and where it sits.

    `px`/`py` are the anchor, the thing the name is about, in display pixels.
    `place` fills in the rest (`home_labels` does for a house): the box the
    name occupies, the point its baseline starts from with the anchor that goes
    with it, and the two ends of its leader when it has one.

    This is the placer's own record, written to in place while a seat is found.
    `finished` turns it into the frozen `Label` that `letter` returns.

    Attributes:
        name: The name as it is written.
        kind: What the name is about, such as `settlement`, `river`, `road`, `marker` or
            a landmark's own kind.
        why: Why it is lettered, carried from the pick or the caller's annotation.
        px: The anchor's x, in display pixels.
        py: The anchor's y, in display pixels.
        tier: The order this name claims its box in; a lower tier goes first.
        size: The type size in display pixels, so a hierarchy can set one kind smaller
            than another without the placer having to know the hierarchy.
        box: The box the name occupies, in display pixels, once it is placed.
        tx: The x its baseline starts from, in display pixels.
        ty: The y its baseline starts from, in display pixels.
        anchor: How the text aligns on `tx`.
        leader: `((x0, y0), (x1, y1))` from the anchor to the text, or None for a label
            that sits on its own mark and needs no leader.
        lines: The name broken into the lines it is actually written on. Empty means one
            line, which is `name`. The placer fills this in when a second line bought a
            better position, and the boxes it claimed are the block's, so what is reserved
            and what is drawn are the same pixels.
        baseline: The line a curved label is set along, in display pixels. Empty is
            horizontal.
        window: The run of that line the placer actually chose, once it has chosen it.
            Empty means it has not, and the hand picks its own window unless `flat`.
        flat: True once the placer has decided this name is set flat. The distinction
            from "no window yet" matters: without it the hand would look for its own
            window for every name the placer had already rejected one for, and the reader
            would see a curve the placer had never defended a box for.
        lift: Which side of its own baseline a curved name sits on: +1 above the line in
            display pixels, -1 below it. A span sets this outboard of the route.
        in_water: True when this name is written *on* its own feature rather than beside
            it. A river drawn at the quarter kilometre it occupies has room for its own
            name in the water, which is where a map puts it; a river drawn at the
            legibility floor has not, and its name stays in the paper beside it.
        feature_px: How wide the thing this name is about was painted, in display pixels.
            A river's name has to clear its own water and a road number its own tarmac,
            and the width of the mark is not the width of the centreline the name is set
            along. Zero on anything that is not drawn as a ribbon.
        intent: A span's meaning, which is what its colour comes from. Empty on anything
            that is not a span.
        mark: The mark this name belongs to, in display pixels: a span's own bracket. With
            no leader drawn, the only thing joining a name to its mark is that the two are
            near each other, and "near" has to be measured against the whole mark and the
            whole block. Measured from the block's middle to the nearest point of the
            bracket, a name set off the end of a short bracket is charged for its own
            width and a compact two-line block beside the middle of it is not, which is
            what pulls a wrapped name in close.
        anchors: The points the placer may hang this name off, in display pixels. Empty
            means the one anchor at `px`/`py`. A span offers several, spread along its own
            bracket, so a name blocked beside the middle of it slides along the line
            rather than away from it.
        span_range: The stretch of route a span's name belongs to, as indices. The route
            costs a name that sits on it, and a span's name is beside the route by
            construction, so its own stretch is exempt: what a span must not do is cross
            some *other* part of the track.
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
    lines: list[str] = field(default_factory=list)
    baseline: list[Point] = field(default_factory=list)
    window: list[Point] = field(default_factory=list)
    flat: bool = False
    lift: float = 1.0
    in_water: bool = False
    feature_px: float = 0.0
    intent: str = ""
    mark: list[Point] = field(default_factory=list)
    anchors: list[Point] = field(default_factory=list)
    span_range: tuple[int, int] | None = None

    @property
    def text_lines(self) -> list[str]:
        """The lines this name is written on: the wrap, or the whole name."""
        return self.lines or [self.name]

    @property
    def lx(self) -> float:
        """The leader's text end, x. The anchor itself when there is no leader."""
        return self.leader[1][0] if self.leader else self.px

    @property
    def ly(self) -> float:
        """The leader's text end, y."""
        return self.leader[1][1] if self.leader else self.py


@dataclass(kw_only=True)
class SpanDraft:
    """One stretch of the track the map annotates, with extent, not a pin.

    A span request states an extent in one of three vocabularies
    (`maps.annotations.SpanRequest`); by the time it is here it has been
    resolved to a pair of indices into the route, because that is the only
    vocabulary the drawing needs. `side`, `rank`, `offset_px`, `line`, `ticks`
    and `label` are filled in by `place_spans`.

    This is the placer's own record, written to in place while its side and its
    place on the offset ladder are found. `finished` turns it into the frozen `Span`
    that `letter` returns.

    Attributes:
        name: The span's name, as it is written.
        kind: What the span is, one of `SPAN_GROUND` or `SPAN_EFFORT`.
        why: Why it is marked, carried from the caller's request.
        intent: One of the intents `maps.lettering_marks.SPAN_INTENT_INK` names, which is
            what decides the colour it is drawn in.
        i0: The index into the route where the span starts.
        i1: The index into the route where the span ends.
        side: +1 is left of the direction of travel, -1 is right, 0 is not yet chosen.
        rank: The rail of the offset ladder, so overlapping spans nest rather than stack
            on each other.
        offset_px: How far the offset line sits from the route, in display pixels.
        line: The offset line in display pixels.
        ticks: The two end ticks, in display pixels.
        label: The span's name as placed, or None before it is.
    """

    name: str
    kind: str = "climb"
    why: str = ""
    intent: str = "note"
    i0: int = 0
    i1: int = 0
    side: int = 0
    rank: int = 0
    offset_px: float = 0.0
    line: list[Point] = field(default_factory=list)
    ticks: list[list[Point]] = field(default_factory=list)
    label: LabelDraft | None = None

    @property
    def ground(self) -> bool:
        """True when this span is a fact about the ground, not about the track."""
        return self.kind in SPAN_GROUND


def finished(
    labels: Sequence[LabelDraft], spans: Sequence[SpanDraft]
) -> tuple[tuple[Label, ...], tuple[Span, ...]]:
    """Build the frozen records `letter` returns from the placer's drafts.

    Args:
        labels: The placed labels, in placement order.
        spans: The placed spans.

    Returns:
        The labels and the spans, each in the order given. A span's name that is also
        among the labels is the same `Label` in both places; a span's name that is not
        is finished for the span alone.
    """
    done: dict[int, Label] = {}

    def label_of(draft: LabelDraft) -> Label:
        if id(draft) not in done:
            done[id(draft)] = _label(draft)
        return done[id(draft)]

    return (
        tuple(label_of(draft) for draft in labels),
        tuple(_span(span, None if span.label is None else label_of(span.label)) for span in spans),
    )


def _label(draft: LabelDraft) -> Label:
    """One draft's finished record, without what only the search reads."""
    return Label(
        name=draft.name,
        kind=draft.kind,
        why=draft.why,
        px=draft.px,
        py=draft.py,
        tier=draft.tier,
        size=draft.size,
        box=draft.box,
        tx=draft.tx,
        ty=draft.ty,
        anchor=draft.anchor,
        leader=draft.leader,
        lines=tuple(draft.lines),
        baseline=_points(draft.baseline),
        window=_points(draft.window),
        flat=draft.flat,
        lift=draft.lift,
        in_water=draft.in_water,
        feature_px=draft.feature_px,
        intent=draft.intent,
    )


def _span(draft: SpanDraft, label: Label | None) -> Span:
    """One span's finished record, without its side and its place on the offset ladder."""
    return Span(
        name=draft.name,
        kind=draft.kind,
        why=draft.why,
        intent=draft.intent,
        i0=draft.i0,
        i1=draft.i1,
        line=_points(draft.line),
        ticks=tuple(_points(tick) for tick in draft.ticks),
        label=label,
    )


def _points(line: Sequence[Point]) -> tuple[Point, ...]:
    """A line as a tuple of `(x, y)` tuples, its values untouched."""
    return tuple((x, y) for x, y in line)
