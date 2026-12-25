# 0086 — A smoothed stroke may hold its ends

Status: accepted

Issue: #75. `BrushStyle` gains one field, and a theme's `brush` group one key.

## Context

`smooth_path` rounds a path to the brush's width with two edge-padded box passes. Repeating
the end sample past the end averages the end with the samples inside it, so each end of the
stroke is drawn in along the way by about four tenths of the corner radius: 1.41 px of a
19.6 px line under a 3.36 px radius. A mark starts a little late and stops a little short,
and a closed curve gapes where its ends should meet. The maintainer kept that look and asked
for held ends as an option (`specs/001-port/p10-triage.md`, Q6).

## Decision

1. `BrushStyle.stroke_hold_ends` starts and finishes a smoothed stroke where its way does. It
   is off by default. `Brush.hold_ends` carries it to the stamp.
2. With it on, the padding past an end is the path turned half round about that end
   (`2 * end - inner`), not the end repeated. A box mean taken at the end is then the end
   itself, and a straight end stays the same straight line at the same spacing. The two end
   samples are then set to the values they had, which sheds only the running sum's rounding.
3. It is named in `DIGEST_OMITS_AT_DEFAULT`, so no style's digest moves for its being added.

## Rejected

- **Putting the two end samples back and nothing else**: the last step of the path is then
  several samples long, and turns if a corner is near.
- **Blending the last radius back to the raw path**: it brings back a corner that near the
  end, which is what the smoothing is for.

## Consequences

- A held stroke is longer than a drawn-in one by about 0.8 of its corner radius, so its ink,
  its set-down blot and its lift sit further out at each end.
- With the switch off the path is the same bit for bit.
