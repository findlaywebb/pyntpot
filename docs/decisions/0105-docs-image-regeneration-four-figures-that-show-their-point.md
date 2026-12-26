# 0105 — Docs image regeneration: four figures that show their point

Status: accepted

No issue. Follows spec 021. Run as ADRs 0006 and 0036 set out.

## Context

The audits of spec 021 found four pictures that did not show what the page said of them.

- `route-ink` showed the new route alone, with no default to compare it with.
- `nib-angles` wrote a long name so small that no stroke could be seen to thin.
- `nib-set-down` laid the blot under ink so dark that it hid.
- `wash-granulation-sweep` varied the fibre, whose rows looked alike.

## Decision

- **Four docs images are regenerated**, with their masters. Only the example scripts change; `src/`
  does not. Every other registered image and every map golden paints the same bytes as before.

| Image under `docs/images/` | Size before | Size after | Fraction of pixels changed by over 2 of 255 |
| --- | --- | --- | --- |
| `how-to/route-ink.webp` | 720 x 512 | 720 x 431 | all: the size changed |
| `explanation/nib-angles.webp` | 840 x 386 | 840 x 440 | all: the size changed |
| `explanation/nib-set-down.webp` | 360 x 200 | 360 x 200 | 0.3094 |
| `explanation/wash-granulation-sweep.webp` | 720 x 444 | 720 x 480 | all: the size changed |

- `nib-angles` is stored lossy. At its new size a lossless file is over the 250 KB budget.

## Consequences

- `wash-granulation-sweep` no longer shows the fibre. Its rows are the strength of the grain.
