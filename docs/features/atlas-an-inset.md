# Show a second map on the same sheet, and point at a country too small for its figure

GitHub issue: [#293](https://github.com/findlaywebb/pyntpot/issues/293)

**What exists today.** A `MapPanel` is a box of the sheet, and a chart may have two. When one stands over another, as Alaska
does beside the other states, the first map's coasts, borders, water-lines and graticule run on through the second. `Drawn`
can clear a shape, but clears it of the whole chart, the second map with it. In `examples/pictures/statistical_map_kit.py`
the function `cut_out` cuts the first map's lines at a box by hand.

`MapPanel.of` leaves far-off pieces of a country out and says which: French Guiana from France, Alaska and Hawaii from the
United States. They can be put on a map of their own, and only beside the first one.

A country too small for its name or its figure goes without, and the log says which. On a map of Europe with a number for each
country these are Luxembourg, Slovenia, Montenegro and the like.

**What the feature would add.** Two things that a reader wants for the same reason: a place that the main map can't show at
its own size.

- *An inset.* A map that stands on another, with a border or none, with nothing of the first map inside it. The first map's
  parts have to stop at its edge: lines, washes, water-lines and names.
- *A figure beside a small country, with a fine line to it.* The figure stands at sea or in an emptier country near by, and a
  row of them stands in a column, as old maps have the small states of Germany. `Names` and `Discs` both want it.

**Possible shapes.** For the inset, `MapPanel(..., bare=[box])`: the panel then answers that nothing is there, and every
part is cut there as it is at the edge of the map, because they all ask the panel. The other way is `Drawn.clear` that belongs to
the parts before it; that is smaller, but leaves names under the inset. For the figures, `Names(on, …, outside=True)`, with
the lines among what it draws.

**Open question** (for the maintainer). Should `MapPanel.of("FRA")` say how to make insets of what it leaves out, or make them?

An outcome its spec could adopt: a map of the United States with Alaska and Hawaii in two boxes at its foot has no line of the
first map in either box; and a map of Europe with a figure for each country has one for Luxembourg.
