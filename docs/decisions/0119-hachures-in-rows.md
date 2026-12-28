# 0119 — Hachures in rows

Status: accepted

No issue. Follows specs 023 and 026. Amends 0068: `pyntpot.ink` gains `hatch_rows`, `HatchedRows` and `Light`.

## Context

Maps of the nineteenth century showed hills by strokes that run straight down the fall. On the sheets of Guillaume-Henri Dufour's survey of Switzerland
they stand in rows, each between two heights, so that a stroke's length is the slope: short where it is steep, long where it is gentle. The rows
are what the eye reads as ground.

`hatch` (0107) cannot draw them. It starts strokes anywhere, of about one length, and spaces them by tone. The gallery's Yr Wyddfa was drawn with it and looked like fur.
The map's own hachures (`maps.relief_strokes`) are seeded on a grid of metres for an SVG layer. The picture was painted again with rows made in a script, and an atlas needs the same for
the relief of a continent.

## Decision

- **`hatch_rows(height, row=...)` takes heights and gives strokes and their widths**, and inks nothing. `HatchedRows` holds what `ink_lines` takes, `lines` and `widths`. Widths come with
  the strokes because a hachure's darkness is its width, and both are read from the one slope.
- **Two lengths, and the rest is in proportion.** `row` is a height in the field's own unit, and `spacing_px` how far apart the strokes stand where it is steepest. How narrow a row is on ground as
  dark as it gets, how wide on ground left bare as level, the longest stroke and the finest are all so many spacings. A sheet drawn finer is the same drawing.
- **It knows no metres.** A slope is only ever a row's width on the paper, so a mountain at 3 metres a pixel and a continent at 3 kilometres need no other setting.
- **`Light` holds the azimuth and the two darknesses**, `lit` and `shaded`: what a light does to a hill, apart from how the hill is cut. The ink grows as the slope to the power 0.55 and the shade to the power 1.3, matched by eye
  with a square of Dufour's sheet.
- **White is where strokes stop.** One ends where the fall has turned 37 degrees or eased to two fifths, so a crest and a hollow are paper. Where strokes run together every other one ends. A level's line too short for seven strokes has none, or each
  spike in a radar's heights would be a star. A stroke is followed in whole steps, and the shortest
  allowed falls between two of them: on one of them, rounding chose which strokes were drawn.
- **A mask takes strokes out and moves no other.** A stroke that is not drawn is followed all the same, since those beside it keep clear of it. So a name can be moved without the hill changing round it.
- **The same strokes on a proof.** A ring of a level starts level with its own middle, at its rightmost, and not wherever a grid was first crossed; its strokes divide it evenly; and their unevenness is drawn from the seed, the level's
  number and where its line lies. Three hills sampled twice as finely have the same strokes to a pixel and a half in 998 of 1,000, and three times as finely in 980. The rest are where a count of strokes rounds the other way.
- **One walk for every level line.** `level_tracing` follows a level of a field, leaving out ground whose height is not finite, and `mask_tracing` now walks by it. It is not public.

## Alternatives

- **A list of levels instead of one height.** The script had it. Over a continent rows of unequal height were wanted because lowland and mountain differ a hundredfold; a root of the heights with one `row` does that and falls the
  same way, so one number is enough.
- **A tone and an angle, as `hatch` takes.** A caller could then shade as they like, and would have to be told where a row ends as well.
- **Widths from a function of their own.** They need the slope, the row and the light again.
- **Rows with ends laid exactly on their two heights.** Even edges on gentle ground read as terraces.

## Consequences

- No golden, docs image or pinned hash moves; `traced` gives what it gave, to the bit. The gallery's hachures are painted with it.
- 36,000 strokes over 1,300 by 984 pixels take 3 seconds of processor time and 120 MB, and 13,000 over a continent 2,000 by 1,600 take 2.4. It is about a tenth of a millisecond a stroke, and 35 a row
  for each million pixels.
- Heights with grain in them draw badly, a crest at every grain. Smoothing is the caller's, who knows what is grain.
