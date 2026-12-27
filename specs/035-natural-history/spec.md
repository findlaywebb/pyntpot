# 035: Natural history plates

Follows spec 032 (the gallery) and draws on 030 (drawings from SVG) and 028 (lettering faces).

## Problem

The gallery's `natural-history` family is empty. A plate of eggs or a page of a field notebook is what a watercolour
library is first asked for, and is the hardest test of its marks: form has to come from strokes and dots, no two of a thing may be the
same, and a naturalist will see at once what is drawn wrong.

## Acceptance criteria

- [x] N1: the eggs of 34 British birds at one scale, each of the length and breadth its source gives. Three
      read back off the finished picture are within 2%.
      Measured against the plate's own rule in the audit of December 2026: the guillemot, the raven and the kestrel, long and broad.
- [x] N9: nine British butterflies in a drawer, painted from one SVG drawing of our own through recipes. The hatching
      follows the veins, no wing is the mirror of its fellow, and one specimen is worn.
- [x] N7: a dog rose from one SVG drawing of our own: shoot, flower, petal, sepals, fruit and seed, lettered with a key.
      The characters a flora names it by can be counted on the plate.
- [x] N4: a spread of a field notebook, with a study left unfinished. The words quoted are exactly those of
      `texts.json`, each with its author's name.
- [ ] Every plate is 2,400 to 3,600 pixels on its long side, is painted in about 90 seconds of processor time, which is a guide and not a gate, and paints the same again.
      Met but for `werner_colours`, which is 3,640 pixels wide, 40 over. Times were kept for two only, and one is well past the
      guide: the seaweeds take about 60 seconds and the dog rose 159.
- [x] Nothing is invented: a size, a colour or a date has a source, or the entry says that it is of the kind and not of a specimen. No
      collector, place of capture or observation is made up.
- [x] No plate carries a real artist's signature, or could pass as the original of one.
- [ ] Each is in the gallery with its alt text, how it was painted, and the source and licence of its data.
      Met but for `werner_colours`: its entry names Syme's book of 1821 as the source and does not say that it is in the public
      domain. The data's README does.

Of the pictures that joined the family afterwards, one line each:

- [x] N2, `shells_by_number`: twelve shells from four numbers each, which are lettered beside them. The entry says that the numbers were
      chosen by eye and that no specimen was measured.
- [x] N3, `seaweed_cyanotype`: three seaweeds in white on blue. The entry says that they are grown by a rule and copy no plate of
      Anna Atkins's.
- [x] N5, `radiolaria`: fourteen skeletons built by the rule of their kind. The entry says that no figure of Haeckel's is copied.
- [x] N8, `feathers`: three feathers barb by barb, one left half in pencil. The entry says that they were drawn from no specimen.
- [x] N12, `werner_colours`: all 110 colours, numbered and named as Syme has them. A swatch is within 6 levels of 255 of its
      colour on average, and the furthest, no. 97, is 20 off.
- [x] N13, `oak_slice`: the 319 rings of a measured core, 1652 to 1970, along a pencilled line. The dots for 1700, 1800 and 1900 are
      within 0.1 mm of the data.
- [ ] N6, mushrooms after Beatrix Potter. Not painted: the user asked for no more new pictures.
- [ ] N10, leaves by their veins. Not painted: the user asked for no more new pictures.
- [ ] N11, clouds after Luke Howard. Not painted: the user asked for no more new pictures.

## Out of scope

- N2, N3, N5, N6, N8 and N10 to N13, which were another painter's, and are listed above.
- Any change to `src/`.
