# 0116 — Chinese and Japanese ink

Status: accepted

Follows spec 037. Amends 0068 and 0070.

## Context

An ink painting is made with one soft round brush, and most of what it says is in how that brush is handled: set down on its
point, pressed until it splays, dragged on its side, run dry. A `Brush` cannot do it. It is a row of bristles held at one width,
stamped along a path, and its ends are square. A `Pen` (0112) has a width and no hairs.

Scans of old paintings were looked at one pixel to one: Sesson's bamboo and Sesshu's splashed-ink landscape, both in the Cleveland Museum
of Art's open collection, and flying-white calligraphy. A stroke's edge is crisp where it is wet; its gaps are slivers that run
with the hairs, 5 to 10 pixels wide and 40 to 80 long, where the hairs led, and specks where the paper did.

## Decision

- **A soft brush is a second kind, `Tuft`, and not more settings on `Brush`.** `Brush` and every mark made with one are as they were.
- **Three records and one stroke.** `Tuft` is the brush, `Dip` what it was dipped in, and `BrushStroke` where the hand goes with `press`,
  `lean` and `speed` along the way. A painter keeps one brush and changes the dip, as at a table.
- **The mark is a row of hairs dragged behind a hand.** The tip follows the hand on a tractrix, so it cuts a corner and swings back. Each hair
  has a reach, the share of the paper's tooth it touches, which falls as it runs dry, as the hand speeds up and at the belly of a brush that leans.
- **The tooth a soft brush reads is not the pen's.** It is the sheet's `paper` with hills over 24 pixels taken out, and its `fine` noise, ranked. `paper` alone would turn
  a dry stroke on and off by the hand's breadth, and `grain.tooth` is a pixel wide.
- **`brush_mark` gives a box and two named arrays, the ink and the water.** That is all a wet solver needs to be told, and all it is told: the two are of one shape, so
  the record takes them by name. Whole-sheet arrays would be 69 MB a stroke at 2,400 by 3,600.
- **`lay_strokes` lays strokes dry on dry, or wet together** with a `run_px`. It is all a dry picture needs.
- **It follows the rule for lengths of 0114.** Everything but the points is full-size, and `BrushStroke.scaled` multiplies the points.
  A stroke takes a fixed number of draws however finely it is sampled, so a proof has the print's own hairs: at a third and at half the size, a mark correlates with the
  print's brought down at over 0.95 and lays as much ink within 5%.
- **A stroke's draws are keyed on its seed and its own points**, so equal strokes in two places are not twins, and taking one out moves no hair of the others.
- **Five pigments and five tones.** `pine_soot`, `oil_soot`, `cinnabar`, `azurite` and `malachite` join `PIGMENT_REGISTRY`, last. All five cover, so
  `nearest` answers as it did, and the pigment sheet named no pigments holds those that do not cover, as it did. `INK_TONES` are densities whose lightness steps evenly under the default glazing.

- **Short strokes are worked many at a time.** Taken one by one, a needle spent its time in a thousand calls on small arrays. Now every step takes an axis of strokes: those with as many points,
  steps and hairs go through together, their parts of the fine grid set out like tiles on one. A large stroke is a batch of one, so there is one way of working and not two, and a test holds a crowd to
  the same strokes laid singly. `stamp_many` (0112) has the same plan, and could not be used: it adds up the tracks of a `Brush`, and this mark is the most that any hair reaches.

- **A woodblock print is another craft, and gets its own six names**: `cut_block`, `print_block`, `Impression`, `wood_grain`, `bokashi` and `emboss`. None is a wash, since nothing in a print has
  a pooled rim. Colour and bare fibres were matched by eye with the Metropolitan Museum's scan of Hokusai's great wave.
- **A block is cut in straight facets, each fitted to the outline it replaces.** `traced` and `thinned` alone keep points of the outline, so a facet lay inside the curve and a thin bar came out tapered. Fitted, a line
  keeps its width.
- **The fibres that stay bare are the sheet's and not the block's**, so every colour misses the same places, as on a real sheet. What the baren did is the block's own, by its seed.
- **Register is a shift on the impression**, a number the painter picks for each block. `misfit` (0114) lets an edge stray by the inch, as a colourist does, and a block cannot.

## Alternatives

- **Vocabulary in the engine.** `bamboo_leaf`, `axe_cut` and their kind were planned as public functions. They are a painter's habits, and are retuned with every picture, so they
  live with the pictures. One that three pictures use can be promoted.
- **Pressure in the points, as `(x, y, press)`.** The three things a hand changes do not change at the same places.
- **A brush modelled in three dimensions.** It costs a solver a step, and the mark is all that shows.

## Consequences

- No golden, pinned hash or docs image moves. `pigment-gallery-inks.webp` is new.
- In processor time, on a busy machine, a needle of 60 by 4 pixels takes 1.5 ms and 5,000 of them 7 seconds; one of 130 by 7 takes 3 ms, a leaf of 90 by 600 a sixth of a
  second and a ring 175 wide and 2,500 long 0.8. The box is worked whole, so a long stroke that runs corner to corner costs more than one that runs along an edge.
- A theme's own pigment can no longer be named as one of the five.
