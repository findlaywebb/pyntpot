"""Placed labels and spans as marks: the settings the hand writes and the furniture beside them.

Key names: `marks`, which turns the placed labels and spans of a map into the
marks the nib plate strokes; `label_marks` and `span_marks`, one label's and one
span's; `open_hand`, which opens the style's hand; `box_size`, the hand's width
and height with the room the placer reserves around a name.

A `Label` or a `Span` is a map type and the hand knows neither. Here a label is
translated into a `Setting` (its ink from its kind, tier and intent, its slant
and tracking from its kind, the line it sits on from its window or its feature's
line) and written by `Hand.write`; then the furniture a label is entitled to, a
pin and a leader, a house, an underline, and a span's own line and ticks, is
drawn here as marks and wandered with `Hand.stroke` from the same generator, in
the state the face's glyphs left it, so the same label always draws the same marks.

It places nothing: the window a placer chose stays on the label, and a name the
placer never saw is set along the best window of its feature's line only as a
fallback. It reads no style but the face, the seed, the nib's pen widths and the
lettering's pin fields, and it does not stroke the marks into a plate.

Invariants: one generator a label and one a span, seeded from what names it (the
name and the anchor, or the name, the start index and `span`); a name set along a
line is never upside down; a span never takes a leader.
"""

import logging
import zlib
from collections.abc import Sequence

import numpy as np

from pyntpot.ink.polyline import Point
from pyntpot.letters.hand import Hand
from pyntpot.letters.nib import mark_width_px
from pyntpot.letters.setting import DEFAULT_LINE_PX, Mark, Setting
from pyntpot.letters.style import NibStyle
from pyntpot.maps.lettering.label import NO_LEADER, SPAN_EFFORT, TIER_SPAN, Label, Span
from pyntpot.maps.lettering.label_sizing import KIND_TRACKING
from pyntpot.maps.lettering.placement_lift import lift_baseline, offset_line
from pyntpot.maps.lettering_furniture import leader, underline
from pyntpot.maps.lettering_pins import PinPens, pinned
from pyntpot.maps.lettering_style import LetteringStyle
from pyntpot.maps.lettering_window import baseline
from pyntpot.maps.style import Style

log = logging.getLogger(__name__)

#: The lettering style a caller with no theme in hand gets: the default pin.
_DEFAULT_LETTERING = LetteringStyle()

#: Which ink a kind is written in. The ground is the map's own dark, the water
#: is the water, and the track is the route's colour. Everything else in the
#: hierarchy follows from that one rule.
KIND_INK = {"river": "water", "marker": "route"}

#: How far a kind leans. Water is italic by convention.
KIND_SLANT = {"river": 0.22}

#: How far an effort span's name leans, whatever its kind.
SPAN_EFFORT_SLANT = 0.16

#: Which ink a span's intent is written in: purple for a remark, green for
#: something that went as it should, red for something that went wrong, gold
#: for a best effort. Kept darker than the pigments a watercolour would give,
#: because these are written at a 14 px cap height on a granulated cream ground
#: and a pale one does not read.
SPAN_INTENT_INK = {
    "note": "#5b3f8c",
    "good": "#2f6b3d",
    "warning": "#a3282d",
    "celebration": "#9a7212",
}

#: The user's point of interest, as a small house in display pixels with y down, drawn in
#: the map's own ink on the nib plate, so the map and the page get the same
#: pixels and reserve the same room for it.
HOME_GLYPH = [(-7.0, 1.5), (0.0, -6.5), (7.0, 1.5), (7.0, 8.0), (-7.0, 8.0), (-7.0, 1.5)]


def open_hand(style: Style, trace: str | None = None) -> Hand | None:
    """The style's hand, or None when this machine cannot open its face.

    A machine without the vendored file letters nothing rather than failing
    to draw a map.

    Args:
        style: The style whose face and hand are opened.
        trace: The trace, `centreline` or `outline`; the style's when not given.
    """
    try:
        return Hand(style.face, style.hand, trace)
    except OSError as exc:
        log.info("no face to letter with: %s", exc)
        return None


def box_size(hand: Hand, text: str, size: float, tracking: float = 0.0) -> tuple[float, float]:
    """A name's width and height with the room the placer reserves: half an em more.

    `tracking` is the extra letter spacing the name is written with, in em units
    (its kind's `KIND_TRACKING`), so a curved name's window is as long as the hand
    writes it.
    """
    width, height = hand.measure(text, size, tracking)
    return width + size * 0.5, height


def marks(
    hand: Hand,
    placed: Sequence[Label],
    spans: Sequence[Span],
    nib: NibStyle,
    *,
    lettering: LetteringStyle = _DEFAULT_LETTERING,
) -> list[Mark]:
    """Everything on the label layer, as strokes in display pixels.

    Args:
        hand: The hand that writes and wanders every mark.
        placed: The placed labels, in the order they claimed their boxes.
        spans: The placed spans, whose lines and ticks are drawn too.
        nib: The nib the marks will be stroked with, for the pen widths a
            pin's gap is sized from.
        lettering: The lettering style, for the pin icon a leader ends in.

    Returns:
        The marks, spans first, in the order they are laid down.
    """
    out: list[Mark] = []
    for span in spans:
        out.extend(span_marks(hand, span))
    for lb in placed:
        out.extend(label_marks(hand, lb, nib, lettering=lettering))
    return out


def span_marks(hand: Hand, span: Span) -> list[Mark]:
    """A span's own line and its two end ticks: one gesture with its name.

    The name is not drawn here. It went through the placer with every other
    name and comes back in the placed labels, which is what stops a span from
    claiming paper nothing else knows about.
    """
    out: list[Mark] = []
    ink = SPAN_INTENT_INK.get(span.intent or "note", SPAN_INTENT_INK["note"])
    size = span.label.size if span.label else DEFAULT_LINE_PX
    rng = hand.generator(_crc(span.name, span.i0, "span"))
    if span.line:
        out.append(
            Mark(
                pts=hand.stroke(list(span.line), rng, 0.4),
                role="span",
                ink=ink,
                size=size,
                pen=float(rng.normal(0.0, 0.06)),
            )
        )
    for tick in span.ticks:
        out.append(Mark(pts=hand.stroke(list(tick), rng, 0.25), role="tick", ink=ink, size=size))
    return out


def label_marks(
    hand: Hand, lb: Label, nib: NibStyle, *, lettering: LetteringStyle = _DEFAULT_LETTERING
) -> list[Mark]:
    """One name, and whatever furniture its kind is entitled to.

    `lb.lift` is which side of its own baseline a curved name sits on: above it
    for a river or a road, outboard of the route for a span. `nib` is the nib
    the marks will be stroked with: a pin's gap is sized from its pens.
    `lettering` chooses the pin icon.
    """
    rng = hand.generator(_crc(lb.name, round(lb.px, 1), round(lb.py, 1)))
    track = KIND_TRACKING.get(lb.kind, 0.0)
    width = max(hand.measure(line, lb.size, track)[0] for line in lb.text_lines)
    base = baseline(lb, width) if len(lb.text_lines) == 1 else None
    out = hand.write(_setting(lb, base, track), rng)
    ink = _ink(lb)
    if base is None:
        out.extend(_furniture(hand, lb, rng, ink, nib, lettering))
    if lb.kind == "home":
        pts = hand.stroke([(lb.px + x, lb.py + y) for x, y in HOME_GLYPH], rng, 0.35)
        out.append(Mark(pts=pts, role="span", ink=ink, size=lb.size))
    if base is None and lb.kind == "settlement" and lb.size >= DEFAULT_LINE_PX:
        pts = underline(hand, lb, width, rng)
        out.append(Mark(pts=pts, role="underline", ink=ink, size=lb.size))
    return out


def _crc(*parts: object) -> int:
    """What names one instance, as the number its generator is seeded with."""
    return zlib.crc32("|".join(str(p) for p in parts).encode())


def _ink(lb: Label) -> str:
    """Which ink a label is written in: an ink token, or a colour.

    A span is the one thing on the map whose colour is a judgement rather
    than a category, and the judgement is the payload's `intent`, resolved here
    from `SPAN_INTENT_INK`. A name on the water is written in the water's own
    ink, the colour of the thing it is now written on.
    """
    if lb.tier == TIER_SPAN:
        return SPAN_INTENT_INK.get(lb.intent or "note", SPAN_INTENT_INK["note"])
    if lb.in_water:
        return "in_water"
    return KIND_INK.get(lb.kind, "label")


def _setting(lb: Label, base: list[Point] | None, track: float) -> Setting:
    """The label as the hand is asked to write it: along its lifted line, or flat."""
    slant = KIND_SLANT.get(lb.kind, 0.0)
    if lb.tier == TIER_SPAN and lb.kind in SPAN_EFFORT:
        slant = SPAN_EFFORT_SLANT
    ink = _ink(lb)
    wash = not lb.in_water
    if base is not None:
        walk = tuple(offset_line(base, lift_baseline(lb, lb.lift)))
        return Setting(
            lb.name, lb.size, path=walk, slant=slant, tracking=track, ink=ink, backing_wash=wash
        )
    return Setting(
        lb.name,
        lb.size,
        anchor=(lb.tx, lb.ty),
        align=lb.anchor,
        slant=slant,
        tracking=track,
        ink=ink,
        lines=lb.text_lines,
        backing_wash=wash,
    )


def _furniture(
    hand: Hand,
    lb: Label,
    rng: np.random.Generator,
    ink: str,
    nib: NibStyle,
    lettering: LetteringStyle,
) -> list[Mark]:
    """The pin and the leader a pinned name takes; a span and a kind that is its place take none.

    A span never takes a leader. Its name sits in clear paper beside its own
    bracket, and a connector between two marks a reader can already see belong
    together is one more line on a map that has enough.

    The leader is drawn first, so the pin can face where the wandered leader
    reaches it. `nib` gives the pens the two are drawn with, and `lettering`
    the icon.

    Neither asks for the backing wash: under a long leader it is a pale band
    across whatever the leader crosses.
    """
    ends = lb.leader
    if not ends or lb.kind in NO_LEADER or lb.tier == TIER_SPAN:
        return []
    pens = PinPens(
        icon=mark_width_px(nib, "pin", lb.size), leader=mark_width_px(nib, "leader", lb.size)
    )
    icon, line = pinned(hand, lb, leader(hand, ends, rng), pens, lettering, rng)
    out = [
        Mark(pts=stroke, role="pin", ink=ink, size=lb.size, backing_wash=False) for stroke in icon
    ]
    if line:
        out.append(Mark(pts=line, role="leader", ink=ink, size=lb.size, backing_wash=False))
    return out
