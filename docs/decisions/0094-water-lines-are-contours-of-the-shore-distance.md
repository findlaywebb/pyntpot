# 0094 — Water-lines are contours of the distance from the shore

Status: accepted

Issue: #210. `BasemapStyle` gains five fields, and a theme's `basemap` group five keys.

## Context

A lake or the sea is a flat wash with an edge. Nothing echoes the shore into the water.
Water-lining, the engravers' and hand cartographers' convention of parallel lines that ripple
away from the land, each fainter and further apart than the last, gives water a drawn texture.

## Decision

1. The painter traces contours of the distance from the shore and lays each as a brush stroke
   (`maps.painter.water_lines`). `water_lines` is how many, 0 by default;
   `water_line_gap_px` (5) the first line's distance; `water_line_growth` (1.35) each gap
   against the last; `water_line_width_px` (1.1) and `water_line_brush` (`RIV5-a`, a nib in the
   rivers' ink) the first stroke. Widths and gaps are display pixels, as every other line's are.
2. One distance field covers the lakes and the sea together. The nearest shore of a point is
   its own lake's, so two lakes are never lined into each other, and a lake open to the sea has
   no false shore at the mouth.
3. The card's edge is not a shore: a line runs off it.
4. A line is drawn only where the water is open beyond it: where, one gap further out, it is
   deeper by three quarters of the gap. Elsewhere it stops with the brush's own lift. So a
   narrow bay, a channel and a tarn are lined less or not at all, with no width threshold for
   rivers. A river drawn as a stroke has no filled water and is not lined.
5. The distance is smoothed by 0.6 of the first gap before it is traced, so the lines round off
   the shore's survey detail as a hand would.
6. The ink fades along the distance, from 0.8 of the brush's to a quarter of that, and the last
   line is a third thinner than the first. These, the smoothing and the openness are constants
   of the painter, chosen by eye on Skye, Lynmouth, Ambleside, Yr Wyddfa and Oxford.
7. The lakes' lines are trimmed to the ribbon with their wash; the sea's run to the card's edge
   with its own. A sea not painted to the edge (`sea_to_edge` off) has neither.
8. The five fields are in `DIGEST_OMITS_AT_DEFAULT`, so no style's digest moves for them, and
   at 0 nothing is computed: no pixel moves.

## Alternatives not taken

- **Shade the distance field instead of tracing it.** Cheaper, but every line is a perfect
  offset at one weight. Strokes take the brush's wobble, reload and lift.
- **On in the default theme or a packaged one.** The current look is kept; a theme turns it on.
- **A field for the fade.** One number more for a taste that four lines on five cards did not
  ask to vary.

## Consequences

- The traced field costs one chamfer distance and a contour a line on a grid of two display
  pixels: about a second on a 900-pixel card of lakes, and five on the whole of Skye, whose lakes
  and sea are each lined over a long shore.
- Where a watercourse's stroke is drawn over its own mapped water, as on Llyn Llydaw, the lines
  there lie under the stroke and mostly do not show.
- An islet smaller than the smoothing is not ringed by the first line.
