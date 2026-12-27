# 0110 — A wash worked while it is wet

Status: accepted

Follows spec 027. Amends 0068 and 0114: `Sheet` gains `kind`, and `pyntpot.ink` gains `WetWash`, `Behaviour`,
`BEHAVIOURS` and `fill_paths`.

## Context

`wash` is a mask with an edge, a rim and grain laid on it. Each of those is drawn, so each looks the same wherever it falls,
and nothing can be done to a wash while it is wet: a colour dropped in, a board tilted, a passage lifted.

## Decision

- **One solver, and the marks come out of it.** A film of water runs over the paper by the slope of its own surface, on a grid
  a third of the paper's tooth and never under 3 pixels. Its edge is held by dry paper and dries faster than its middle, so
  water runs out to it and carries pigment there: that is the dark edge, and the same rule makes the ring of a backrun. Pigment
  is afloat, settled or stranded, and is lifted again by water that moves.
- **`WetWash(sheet)` is worked in stages**: `lay`, `fill`, `wait`, `tilt`, `lift`, `dry`. A time is in drying times, where 1 dries a
  full wash. Marks made in one go are laid as a group and then waited on once, because a wait moves all that is wet.
- **`Sheet(kind=)` and no new type of paper.** Six kinds (`hot`, `cold`, `rough`, `xuan`, `washi`, `silk`) say how the paper stands up
  and how it drinks. The relief is drawn from a generator of its own, so with a kind only `paper` changes and with none nothing does.
  `height` is that relief spread evenly over 0 to 1, evened again on a proof, so a brush of pressure `p` touches a share `p` of it.
- **How a pigment behaves is a table by name**, `BEHAVIOURS`, with where each row came from in the row. It is not on `Pigment`,
  because only this asks. A pigment with no row takes a middling one.
- **What `dry` gives is a list of layers for `composite`**, one a pigment. They go in one list with those of `wash` and `charge`, in the order
  painted, over one paper, and are composited once.
- **A proof is the print made small, and costs as much.** The film is always run at the full size and brought down after.
- **An edge laid over dry paint is kept apart from the grid.** The grid is coarser than the edge, so a pixel beside one reads
  the cells on its own side.
- **The flow stays under its stable limit.** The rate times the ease of the paper is held under a half, or a level film rings from
  cell to cell. It did: that was the blotch in flat washes and the curdled ink on raw paper, and it slowed every drop.
- **Water heaped on a wash runs out before anything dries**, in up to 100 steps with no drying, because a drop runs out in seconds.
- **The line of a backrun is found from the time each cell dried**, and drawn at full size on the side that dried first. A jump in that
  time that is steep for a few cells only is not a line. Paper with no size keeps no such line, nor an edge over dry ink.
- **How unevenly paper holds water and buckles comes and goes over a large sheet.** At full strength everywhere it read as a filter.
- **What is drawn and not simulated**: a drop is drawn out into lobes by set eddies as it is let in, and the grain inside a cell is
  placed by the paper's hollows. The film alone gave ovals with blurred edges.

## Alternatives

- **The shallow-water equations**, as `fluid_modulate` runs. They keep a velocity, which paper takes away within a cell, and
  need far shorter steps.
- **A pull toward clear water** to finger a drop. It made no fingers and weakened the backruns.
- **Changing `wash`.** Every map and picture is painted with it.
- **A grid of one pixel.** Nine times the cost, for detail the paper's own height gives.

## Consequences

- No pixel painted before moves: all of it is opt in.
- A sheet with a `kind` is lit as a relief by `paper_plate`, where one without keeps its flat tooth.
- `wait` costs by the area that is wet, and `dry` by the sheet and the number of pigments. Processor time and peak memory, taken on a
  machine with six other jobs on its four cores, so a quiet one is faster:

  | Sheet | Marks | Pigments | Sheet and wash | Marks and waits | Drying | Layers | Peak |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | 200 by 200 | 1 | 1 | 0.2 s | 0.1 s | 0.3 s | 0.1 s | 83 MB |
  | 3,000 by 2,200 | 10 | 5 | 9.1 s | 20.5 s | 35.2 s | 20.1 s | 1,364 MB |

- What is still wrong beside the scans: a drop is a lobed cloud and not fine fingers; two wet strokes that touch on xuan
  leave no pale line between them; granulation is of one size, and strong over a density of
  about 0.5; very wet strokes on silk throw small nibs at the edge; on a level board a large wash has no slow drift of tone.
