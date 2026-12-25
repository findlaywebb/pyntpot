"""The map's third stage: letter painted plates with names and spans.

Key names: `letter`, which picks what a map names, anchors it on the card,
seats the caller's journal notes first (`lettering.notes`), resolves the caller's span requests onto the route, places every name and span
measured by the hand, and strokes them into a nib plate beside the plates;
`Lettering`, what it hands back: the placed labels and the placed spans, as frozen
records, and the nib plate's path; `seat_names`, the picking and seating alone, which
`letter` and the placement report share.

Everything route-shaped that `letter` reads is `Plates.strands`, the route as
it is drawn: the ground names, the road numbers and the route markers are
picked against it, the names are placed clear of it, the plate is stroked
beside it, and a span is resolved on its arc length. A span request resolves
by point index, by kilometre along the strands, and by seconds from the start
when the basemap carries the track's times; one stated in seconds over a
basemap without times does not land and is left out. When there are no
annotations, or none of their landmarks lands, the basemap's leading
candidates are lettered instead. The caller's named roads replace the picked
ones.

It does not paint the base plates and it does not compose the map. It reads
no configuration from the environment. When there is no hand to letter with
(the style turns lettering off, or the face cannot be opened) it places
nothing and writes no plate.

Invariants: every name is measured with the hand, never with a flat
per-character width; `Lettering.labels` is in placement order, the user's own
places first; `plate_path` is `None` exactly when nothing was stroked, and
otherwise names a file inside `Plates.directory`.
"""

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

from pyntpot.ink.polyline import Point, cumulative_length
from pyntpot.ink.sheet import Canvas
from pyntpot.letters import nib
from pyntpot.letters.hand import Hand
from pyntpot.letters.style import NibGroups
from pyntpot.maps import lettering_marks
from pyntpot.maps.annotations import Annotations
from pyntpot.maps.basemap import Basemap
from pyntpot.maps.cache import Cache
from pyntpot.maps.lettering.drafts import LabelDraft, SpanDraft, finished
from pyntpot.maps.lettering.label import Label, Span
from pyntpot.maps.lettering.notes import note_labels, seat_notes
from pyntpot.maps.lettering.picks import (
    ground_labels,
    home_labels,
    journal_heuristic,
    journal_picks,
    route_markers,
)
from pyntpot.maps.lettering.picks_lines import NamedLines, named_lines, road_lines
from pyntpot.maps.lettering.picks_roads import named_roads, pick_roads
from pyntpot.maps.lettering.placement import place
from pyntpot.maps.lettering.placement_costs import Backdrop
from pyntpot.maps.lettering.placement_log import SeatLog
from pyntpot.maps.lettering.placement_water import water_from
from pyntpot.maps.lettering.spans import resolve_spans
from pyntpot.maps.plates import Plates, dark_array
from pyntpot.maps.style import Style

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Lettering:
    """What a map is lettered with, and the plate it was stroked into.

    Attributes:
        labels: The placed labels, in placement order.
        spans: The placed spans, each resolved from a span request onto the
            route.
        plate_path: The nib plate, or `None` when nothing was stroked.
    """

    labels: tuple[Label, ...]
    spans: tuple[Span, ...]
    plate_path: Path | None


def letter(
    plates: Plates, basemap: Basemap, annotations: Annotations | None, style: Style
) -> Lettering:
    """Place a map's names and spans and stroke them into a nib plate.

    Args:
        plates: The painted plates: their strands are the route lettered
            against, their darkness keeps names on light ground, and the nib
            plate is written beside them.
        basemap: The basemap the plates were painted from, for the places, the
            candidates, the named lines, the projection and the track's times.
        annotations: The caller's landmarks, places, span requests and journal
            notes, or
            `None` to letter the basemap's leading candidates.
        style: The style the map is lettered in.

    Returns:
        The placed labels and spans and the nib plate; empty, with no plate,
        when there is no hand to letter with.

    Raises:
        ValueError: A journal note is off the card or has no seat, or a road named
            in `annotations.roads` is not drawn on the card.
    """
    hand = lettering_marks.open_hand(style) if style.lettering.labels else None
    if hand is None:
        log.info("no hand to letter %s with, nothing is lettered", plates.directory)
        return Lettering((), (), None)
    seated = seat_names(plates, basemap, annotations, style, hand)
    labels, marked = finished(seated.labels, seated.spans)
    plate = draw_plate(plates, labels, marked, list(plates.strands), style)
    return Lettering(labels, marked, plate)


@dataclass(frozen=True)
class SeatedNames:
    """Every name and span seated, still as the placer's drafts, and what they were priced against.

    Attributes:
        labels: The names, in placement order; one dropped for want of a seat is not there.
        spans: The spans, each with its line.
        ground: What the names were priced against.
    """

    labels: list[LabelDraft]
    spans: list[SpanDraft]
    ground: Backdrop


def seat_names(
    plates: Plates,
    basemap: Basemap,
    annotations: Annotations | None,
    style: Style,
    hand: Hand,
    *,
    log: SeatLog | None = None,
) -> SeatedNames:
    """Pick a map's names and spans and seat them, drawing nothing.

    Args:
        plates: The painted plates.
        basemap: The basemap they were painted from.
        annotations: What the caller asked for, or `None`.
        style: The style the map is lettered in.
        hand: The hand every name is measured with.
        log: Where to keep every seat tried, or `None` not to.

    Returns:
        The seated names and spans.

    Raises:
        ValueError: As `letter`.
    """
    measure = partial(lettering_marks.box_size, hand)
    card = basemap.card
    strands = list(plates.strands)
    lines = named_lines(basemap, style.lettering.label_geom_tol_px)
    home, taken = home_labels(basemap, card, style, measure)
    ground = _ground(basemap, lines, strands, annotations, style)
    anchored = _anchored(basemap, annotations, style)
    spans = _spans(plates, basemap, annotations, strands)
    dark = plates.manifest.dark
    backdrop = Backdrop(
        card,
        strands,
        {"w": dark.w, "h": dark.h, "v": dark.values},
        road_lines(lines, card),
        water_from(basemap),
        style.lettering.placement,
        style.lettering.placement_repair,
        log,
    )
    # Notes are seated before any other name; `place` is told their boxes and never sees them.
    notes, taken = seat_notes(
        note_labels(annotations, basemap, style.nib.label_size_px), backdrop, taken, measure
    )
    placed = (
        home
        + notes
        + place(
            ground + anchored,
            spans,
            backdrop,
            taken,
            measure,
            measure_tracked=partial(lettering_marks.box_size, hand),
        )
    )
    return SeatedNames(placed, spans, backdrop)


def _ground(
    basemap: Basemap,
    lines: NamedLines,
    strands: list[Point],
    annotations: Annotations | None,
    style: Style,
) -> list[LabelDraft]:
    """The caller's named roads always, and the ground when the style letters it.

    The ground is the settlements, rivers, picked road numbers and route
    markers; named roads replace the picked ones.
    """
    named = (
        named_roads(basemap, lines, basemap.card, annotations.roads)
        if annotations is not None and annotations.roads
        else []
    )
    if not style.lettering.label_ground:
        return named
    card = basemap.card
    return (
        ground_labels(basemap, lines, card, strands, annotations)
        + (named or pick_roads(basemap, lines, card, strands))
        + route_markers(strands)
    )


def _anchored(basemap: Basemap, annotations: Annotations | None, style: Style) -> list[LabelDraft]:
    """The landmarks to letter, the caller's or the leading candidates, anchored on the card."""
    cap = style.lettering.label_max
    wanted = journal_picks(annotations, basemap, cap) if annotations is not None else []
    if not wanted:
        wanted = journal_heuristic(basemap, cap)
    card = basemap.card
    anchored: list[LabelDraft] = []
    for entry in wanted:
        if "x" in entry:
            x, y = card.xy(entry["x"], entry["y"])
        else:
            x, y = card.xy(*basemap.projection(entry["lat"], entry["lng"]))
        if 0 < x < card.w and 0 < y < card.h:
            anchored.append(
                LabelDraft(
                    name=entry["name"],
                    kind=entry.get("kind", ""),
                    why=entry.get("why", ""),
                    px=x,
                    py=y,
                    size=style.nib.label_size_px,
                )
            )
    return anchored


def _spans(
    plates: Plates, basemap: Basemap, annotations: Annotations | None, strands: list[Point]
) -> list[SpanDraft]:
    """The caller's span requests resolved onto the strands' arc length and the track's times."""
    times = list(basemap.track_time) if basemap.track_time is not None else []
    return resolve_spans(annotations, times, cumulative_length(strands, plates.card.scale))


def draw_plate(
    plates: Plates,
    placed: Sequence[Label],
    spans: Sequence[Span],
    route_px: list[Point],
    style: Style,
    trace: str | None = None,
) -> Path | None:
    """Stroke the placed names and spans into an RGBA plate beside the plates.

    The lettering is raster because the ink is: `stamp` deposits into a numpy
    accumulator gated on the paper's own height, and there is no path out of
    that to vector. So the label layer is a fourth plate, and the page and the
    map both draw the same pixels instead of each approximating them.

    It is cached on `Cache.lettering_key`, kept in a JSON sidecar beside the
    plate: the marks to be stroked, the base plates' hash and the style's
    lettering digest, so a moved name, pin, leader or span line, a repaint of
    the base plates or another hand all change it. A plate on disk whose key
    does not match is stroked again, never reused, so yesterday's names are
    never lettered over today's map.

    Args:
        plates: The painted plates, beside which the nib plate is written.
        placed: The placed labels.
        spans: The placed spans.
        route_px: The track in display pixels.
        style: The style the map is lettered in; its brush style makes the
            lettering's brushes and ink pads.
        trace: The trace, `centreline` or `outline`; the style's when not given.

    Returns:
        The path to the plate, or None when there is nothing to draw or no
        hand to draw it with.
    """
    if not placed and not spans:
        return None
    hand = lettering_marks.open_hand(style, trace)
    if hand is None:
        return None
    root = plates.directory
    stem = f"labels-{hand.trace}"
    path, side = root / f"{stem}.webp", root / f"{stem}.json"
    marks = lettering_marks.marks(hand, placed, spans, style.nib, lettering=style.lettering)
    if not marks:
        return None
    key = Cache.lettering_key(marks, plates.hash, style)
    if path.exists() and side.exists():
        try:
            if json.loads(side.read_text()).get("key") == key:
                return path
        except (OSError, ValueError):  # a half-written key is not a crash
            pass
    card = plates.card
    rw, rh = card.render
    surface = nib.NibSurface(
        Canvas(*card.box, rw, rh),
        card.render_scale,
        dark_array(plates.manifest.dark, rh, rw),
        plates.manifest.gran_px,
    )
    face = replace(style.face, label_trace=hand.trace)
    written = nib.nib_plate(
        marks, surface, NibGroups(style.nib, face, style.hand, style.brush, style.paper), path
    )
    if written is not None:
        side.write_text(json.dumps({"key": key, "face": hand.font.name, "trace": hand.trace}))
    return written
