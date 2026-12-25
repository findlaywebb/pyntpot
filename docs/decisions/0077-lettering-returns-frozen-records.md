# 0077 — Lettering returns frozen records (amends 0068)

Status: accepted

Spec: `specs/011-frozen-lettering-records-and-typed-features/`. Issue: #191. It amends
0068, which stays as written.

## Context

ADR 0068 made `Label` and `Span` public and keyword-only and left them mutable, because
the placer wrote their fields in place at about thirty sites. It said writing to a
returned one was unsupported, and it let twelve of their fields, the placer's working
state, change without an ADR until the records were frozen. Every other record 0068 made
public is frozen. Two things followed from the exception: a caller could change a placed
label by accident, and a returned record carried fields that mean nothing once the search
for a seat is over.

## Decision

1. **`Label` and `Span` are `@dataclass(frozen=True, kw_only=True)`.** Assigning to a
   field raises `FrozenInstanceError`. Their sequence fields are tuples: `Label.lines` is
   `tuple[str, ...]`, `Label.baseline` and `Label.window` are `tuple[Point, ...]`,
   `Span.line` is `tuple[Point, ...]` and `Span.ticks` is `tuple[tuple[Point, ...], ...]`.
   `Label.text_lines` returns a tuple.
2. **The placer works on its own records.** `LabelDraft` and `SpanDraft`
   (`maps.lettering.drafts`) are mutable and private to the lettering: no `__all__` names
   them and no public signature reaches them. `finished` builds the public records from
   them once, after the last name is placed, and `letter` hands those to the drawing and
   returns them. A span's name that is also among the labels is one object in both
   places.
3. **A field stays on the public record when the drawing reads it.** The drawing is
   `maps.lettering_marks`, `maps.lettering_furniture` and `maps.lettering_window`: what
   turns a record into the marks the nib strokes. A field that only the search for a
   seat reads leaves the record.
   - Dropped from `Label`: `mark`, `anchors` and `span_range`.
   - Dropped from `Span`: `side`, `rank` and `offset_px`.
   - Kept, of the fields 0068 called working state: `Label.tx` and `ty` (where the
     baseline of a flat name starts, which `anchor` aligns on), `window` (the run of line
     a curved name is set along), `flat`, `lift` (which side of that line the name is on)
     and `in_water` (which picks its ink and its backing wash). A caller that draws the
     names for itself needs each of them.
4. **0068's exception is closed.** Every field of `Label` and `Span` is now bound by
   0068's rule for records: removing or renaming one needs an ADR, and adding one with a
   default is additive.

## Consequences

- Breaking for a caller that read one of the six dropped fields, assigned to a returned
  record, or compared a sequence field with a list. The pull request title carries `!`.
- No placement and no pixel moves. The placer's statements are unchanged apart from the
  type they name, and every value the drawing passes to the hand is equal to what it
  passed before: the Lynmouth lettering, with and without spans, gives the same labels,
  the same spans and a byte-identical nib plate before and after.
- `maps.lettering.placement_lift.lift_px` and `lift_baseline` take a draft or a finished
  `Label`, because the placer reserves with them and the drawing writes with them. Two
  types are not three, so there is no protocol (rule of three).
- `flat` and `baseline` stay although an empty `window` implies both for a placed name:
  the drawing still reads them for a `Label` that never went through the placer. Folding
  `window`, `flat` and `lift` into one path field is a later decision.
