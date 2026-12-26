# 024 — Salt, resist and spatter

Decision record: ADR 0108. First used by spec 026.

## Problem

A watercolourist has three ways to break a wash that a brush cannot do: salt dropped on it
while it is wet, a resist (masking fluid or a candle) that keeps it off the paper, and paint
flicked from a brush. The engine has none of them.

## Acceptance criteria

- [ ] `salt` returns a density with pale stars where the crystals lay, only where there was
      paint, and leaves the density it was given as it was.
- [ ] `resist` keeps a wash off the marks given: all of it at `grip=1`, and only on the paper's
      high places below that, more of them the higher the grip.
- [ ] `spatter` returns a coverage mask of drops for `wash`: `count` of them, their radii inside
      `size_px`, spread evenly or by a field.
- [ ] Each repeats for a seed. No golden, docs image or pinned hash moves.

## Out of scope

- Lifting with a dry brush (a multiplication the caller can write), gouache, metal leaf.
