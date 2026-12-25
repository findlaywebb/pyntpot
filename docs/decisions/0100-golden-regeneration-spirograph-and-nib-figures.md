# 0100 — Golden regeneration: the spirograph as one stroke, and two nib figures through `letter_over`

Status: accepted

Issues: #171, #63. Run as ADRs 0006 and 0036 set out.

## Context

- `examples/curves.py` painted the spirograph as 16 strokes, whose joins showed as breaks in
  the line. `stamp_along` (ADR 0085) paints it as one stroke whose pigments change along it.
- `examples/nib_stages.py` laid two figures' lettering through a plate file. `letter_over`
  does it in memory, and rounds the last level of a few pixels differently.

## Decision

- **Three docs images are regenerated**, with their masters where those changed. Every other
  registered image, and Lynmouth, paints the same bytes as before.

| Image under `docs/images/` | Fraction of pixels changed | Largest change, of 255 |
| --- | --- | --- |
| `curves/spirograph.webp` | 0.175759 | 171 |
| `explanation/nib-backing.webp` | 0.000319 | 5 |
| `explanation/nib-ground.webp` | 0.000000 | 2 |

## Consequences

- The spirograph's line has no breaks, and its green end is a little stronger, because the
  density along a stroke multiplies the ink before it saturates.
