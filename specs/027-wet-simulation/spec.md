# 027: Wet simulation

Decision record: ADR 0110.

## Problem

A wash in `ink` is a coverage mask with decorations: a rim offset from its edge, value noise for
grain, a blur for softness. At full size it reads as a filter. In real watercolour those marks
have one cause, water moving pigment over rough paper, and they agree with each other: the grain is
where the hollows are, the dark edge is where the wash dried last, the soft edge is where the paper
was wet. The same is true of ink on absorbent paper, where the water runs into the sheet and
leaves the carbon behind.

The look was studied on six scans of public-domain watercolours (Homer, Sargent, Hopper, Demuth,
Marin and Wilcox, the Cleveland Museum of Art's open collection) at 3,400 pixels across, and on
scans of ink painting. What they show at full size, and ours did not:

- An edge is broken by the paper's bumps, 5 to 12 pixels across: clean where the brush was loaded, lacy
  where it was dragged.
- A drying line is 1 to 2 pixels wide, low in contrast, and comes and goes along the edge.
- Staining pigments lie almost flat. Only the granulating ones mottle, at 3 to 6 pixels.
- The paper itself is lit from one side, and its relief shows through thin washes.
- Tone changes over the width of a brush, not over the width of a pixel.

## What this adds

1. `Sheet(kind=)`: a sheet as water meets it, with a relief, a sizing and fibres, in six kinds.
2. `WetWash`: a wash worked in stages while it is wet. Lay, wait, drop in, tilt, lift, let dry.
3. `Behaviour`: how each pigment granulates, stains, blossoms and spreads, by pigment name.
4. `fill_paths`: the overlapping, directional paths a hand fills an area with. A brush (spec 037) turns each
   into a mark, and the marks go to the same solver.

## Acceptance criteria

The looks in 1 to 9 come out of one solver. None has a switch, and none is drawn on. That was the aim, and it is not wholly so: the
lobes of a drop, the line of a backrun and where the grain lies inside a cell are drawn, from what the water did (ADR 0110).

- [x] 1. **Paper.** A sheet of a kind has a height that is spread evenly over 0 to 1, so a brush of pressure `p`
      touches a share `p` of it, on a proof too. With no kind a sheet is today's, to the bit. On hot, cold and rough paper half the relief's variance lies in features
      wider than 1.1 to 1.8 teeth. A dry stroke catches the peaks. `paper_plate` lights the relief from
      one side and leaves the mean colour within 1 in 255.
- [x] 2. **Edges.** On cold and rough paper a wash dries darker in the 3 pixels inside its edge than in
      its middle, by a tenth or more. On silk, washi and xuan it does not dry darker at all.
- [x] 3. **Soft and hard.** The same edge laid on wet paper is at least five times as wide as on dry.
- [x] 4. **Backruns.** Water dropped into a half-dry wash leaves a centre under half the wash's density
      inside a ring at least a quarter over it, and the later the drop, the steeper the ring.
- [ ] 5. **Granulation.** The density of an ultramarine wash follows the hollows (correlation with the
      height under -0.5); that of a quinacridone one hardly does (over -0.3). Ultramarine is at -0.78. Quinacridone misses: over three
      sheets it is at -0.38 to -0.46, though its grain is a fifth as strong as ultramarine's. The test asks for that difference in
      strength, and works out quinacridone's correlation without asking anything of it.
- [ ] 6. **Tilt.** At a slope of 0.4 a wash is at least twice as dense at its foot as at its head, and a
      bead forms there. Nothing leaves the paper. The bead forms and the pigment stays on the paper, but the foot falls short: 1.95 times
      the head as its author measured it, and 1.84 to 1.88 over three sheets measured again in the rows the test reads, 20 to 70
      pixels in from each edge. Over the outer 50 pixels, where the bead lies, it is 2.2 to 2.4. The test asks for 1.8.
- [x] 7. **Lifting.** A thirsty brush leaves more of a pigment that stains heavily (perylene maroon) than of one that
      stains less (ultramarine), by a fifth or more.
- [x] 8. **Absorbent paper.** On xuan the water of a full stroke runs 9 pixels or more past where the brush
      touched, and the band it ran into is under half as dark as the stroke. A stroke laid at once
      into a wet one mingles with it; one laid after it has dried keeps an edge at least 1.5 times as steep.
- [x] 9. **Brushwork.** Paths follow the direction given, stay in the area, and sweep all but 10 per cent
      of it at the width they were made for, leaving more bare as the overlap falls. Strokes laid
      close in time merge; strokes laid after the last has dried show their overlap.
- [x] 10. The paper dries: a stroke laid long after a wash has gone has a hard edge again. No pigment is made or lost while the water moves (to 1 part in 1,000), and no field is ever
      negative or not finite.
- [x] 11. The same calls give the same picture. A proof at a third and at a fifth is the print averaged down
      (mean difference under 0.03 in density).
- [ ] 12. A plate of 3,000 by 2,200 under a wash in four pigments takes under 40 seconds of processor time and under
      2 GB. 200 brush marks laid in groups on a 2,400 by 3,600 xuan sheet take under 60. A mark laid as a
      box costs its box, not the sheet, and dries as it would in whole-sheet arrays. The memory is met, at 1.4 GB, and a mark laid by its box
      is the same to the bit. The time is not: the plate took 85 seconds of processor time, with ten marks in five pigments on a busy
      machine. The 200 marks on xuan have never been timed.
- [x] 13. A wrong shape, a negative, a value that is not finite, an unknown kind or pigment, or a pigment
      laid where there is no water raises `ValueError` that names the argument.
- [x] 14. No golden, docs image or pinned hash moves.
- [x] 15. Crops at full size beside the scans, looked at, with what is still wrong said in the ADR.

## Out of scope

- The brush, its footprint and its dry stroke: spec 037. It hands `WetWash.lay` one mark at a time, a box and
  two arrays.
- `wash`, `charge`, `wash_cells`, `bloom` and `fluid_modulate`: they stay as they are.
- A map style that paints with this. The map painter is not touched.
- A new pigment. This spec adds behaviours, keyed by names others register.
- Salt, resist and spatter inside the solver.
