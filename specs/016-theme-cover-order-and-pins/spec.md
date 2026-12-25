# 016 — A theme's cover order and pins

GitHub issues: [#147](https://github.com/findlaywebb/pyntpot/issues/147) (the order land
cover paints in) and [#149](https://github.com/findlaywebb/pyntpot/issues/149) (the pin at
the end of a leader).

Decision records: ADR 0092 (the order) and ADR 0093 (the pin).

## Problem

- The order the cover classes paint in is a constant, so "quads on top" (ADR 0053) is the
  only answer any theme can give.
- A leader ends in one pin, an open ring turned to its leader (ADR 0067), fixed in code.

## What this adds

1. `cover.cover_order`: the twelve cover classes, bottom first.
2. `lettering.pin_icon`, `pin_turns`, `pin_angle_deg`, `pin_size_mult` and `pin_gap_mult`:
   which icon a leader ends in, whether it turns to the leader, the angle it takes when it
   does not, its size and the open ring's gap.

## Acceptance criteria

1. With the new fields at their defaults every pixel and every digest is what it was.
   College land stays under the greens and the pin stays the open ring facing its leader.
2. A theme that states an order paints in it: a quad inside college land is green or honey
   as the order says, and college land is washed with the town in both.
3. An order that leaves out, repeats or misspells a class is refused when the theme loads,
   with the file, the key and the line, and by `CoverStyle(...)` in Python.
4. Each icon draws, faces its leader when it turns and takes its angle when it does not.
   The leader meets each icon as ADR 0093 says.
5. An unknown icon, a size that is not above 0 and a gap below 0 are refused at load with
   the file, the key and the line.
6. The order moves the base plates only and the pin fields the lettering only.
7. The schema, the style fields page and the theme how-to hold every new field.
8. No image under `docs/images/` or `tests/golden/` changes.

## Out of scope

- Which classes share a wash. `PAINTED_AS` stays a constant (ADR 0092).
- A pin per kind of name (ADR 0093).
- Making the label placer leave room for a larger pin.
