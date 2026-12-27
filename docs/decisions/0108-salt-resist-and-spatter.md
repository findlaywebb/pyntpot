# 0108 — Salt, resist and spatter

Status: accepted

No issue. Follows spec 024. Amends 0068: `pyntpot.ink` gains `salt`, `resist` and `spatter`.

## Context

A watercolourist breaks a wash in three ways a brush cannot: salt dropped on it while it is wet, a
resist that keeps it off the paper, and paint flicked from a brush. The engine had none of them.
`reserve` is a line effect that lays the paper back over a finished picture; it is not a resist.

## Decision

- **`salt` and `resist` take a density and return a new one.** They may be used on several washes
  together, and are not settings of a wash.
- **One function for masking fluid and wax.** They differ in how much of the paper they hold, which is one
  number, `grip`. Below 1 the paper's highest places are held first, ranked over the whole sheet, so
  a mark on a high part of the sheet holds more.
- **`spatter` returns a coverage mask**, so its drops are washed like anything else, edge and all.
- **Each crystal draws from its own keyed generator**, so one more moves none of the others.

## Alternatives

- **A dark fringe that follows each ray of a star.** Tried by eye; it looked drawn. The ring is round.
- **Multiplying the rings of crystals that crowd together.** Tried; thirty crystals took a density of 0.6 to 0.94,
  so a salted wash came out darker. The strongest ring counts.
- **A `Salt` record on `WashOptions`.** Salt acts on what is wet, which may be several washes.

## Consequences

- No golden, docs image or pinned hash moves.
- The pigment `salt` lifts is not all put back in the ring, so a salted wash is paler overall, as a real one is
  once the salt is brushed off with what it drank.
