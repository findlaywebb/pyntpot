# Simplifying a line loses the tip where it turns back on itself
GitHub issue: [#287](https://github.com/findlaywebb/pyntpot/issues/287)

`pyntpot.ink.polyline.simplify` holds each point against the endless line through the two ends of a
piece, not against the piece between them. A spur that runs out and comes back along itself is
therefore on the line, and its tip is dropped.

- Seen: `simplify([(0, 0), (0, 2), (0, 1)], 0.1)` gives `[(0, 0), (0, 1)]`. The point at 2 is a whole
  unit from what is kept, ten times the tolerance.
- Found while writing SVG files from shapes for spec 030, whose own lines use
  `pyntpot.ink.line_geometry.thinned` instead.
- A fix would measure to the piece and not the line. The maps simplify tracks, shores, roads and
  contours with it, so the map goldens may move: a route with an out-and-back leg is where it would
  show, and is also where it matters.
