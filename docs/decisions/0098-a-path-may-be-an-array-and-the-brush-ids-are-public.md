# 0098 — A name's path may be an array, and the brush ids are public

Status: accepted

Issue: #63. It amends ADR 0068: `pyntpot.ink` gains `brush_ids`, and `Setting.path` takes
more than it did. Nothing is removed or renamed, and no pixel moves.

## Context

The examples are the code a newcomer copies, and two of their awkward passages came from the
library.

- `Setting.path` was typed `tuple[Point, ...]`. A path is built in numpy, so six scripts
  unpacked an array into a tuple of float pairs before they could letter along it.
- `pyntpot.ink` builds a brush from an id and exported no list of ids. `brush_sheet.py` and
  `brush_gallery.py` each held a copy of the private table, kept in step by tests.

## Decision

1. `Setting(path=...)` takes a sequence of `(x, y)` points or an `(n, 2)` array. The setting
   copies it to a tuple of float pairs when it is built, so a setting is still frozen and
   hashable, equal points make equal settings, and a later change to the array changes
   nothing. Points that are not pairs raise `ValueError`.
2. `brush_ids()`, which `ink.brush` already had, is exported from `pyntpot.ink`: every id
   `brush_from_id` takes, by prefix, then row, then column.

## Rejected

- **A second constructor for arrays**: two ways to say one thing.
- **Exporting the brush sheet's tables**: a caller needs the ids, and the treatments' numbers
  are free to change while they are private.
- **A public call that shrinks a nib plate**: the two scripts that still wrote a plate to a
  file, `nib_stages.py` and `glyph_sheet.py`, need no more than `letter_over`.

## Consequences

- `Setting.path` reads as the wider type to a type checker, though it is always a tuple.
