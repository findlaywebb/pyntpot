# 035: Natural history plates

Follows spec 032 (the gallery) and draws on 030 (drawings from SVG) and 028 (lettering faces).

## Problem

The gallery's `natural-history` family is empty. A plate of eggs or a page of a field notebook is what a watercolour
library is first asked for, and is the hardest test of its marks: form has to come from strokes and dots, no two of a thing may be the
same, and a naturalist will see at once what is drawn wrong.

## Acceptance criteria

- [x] N1: the eggs of 34 British birds at one scale, each of the length and breadth its source gives. Three
      read back off the finished picture are within 2%.
- [ ] N9: nine British butterflies in a drawer, painted from one SVG drawing of our own through recipes. The hatching
      follows the veins, no wing is the mirror of its fellow, and one specimen is worn.
- [ ] N7: a dog rose from one SVG drawing of our own: shoot, flower, petal, sepals, fruit and seed, lettered with a key.
      The characters a flora names it by can be counted on the plate.
- [ ] N4: a spread of a field notebook, with a study left unfinished. The words quoted are exactly those of
      `texts.json`, each with its author's name.
- [ ] Every plate is 2,400 to 3,600 pixels on its long side, is painted in about 90 seconds of processor time, which is a guide and not a gate, and paints the same again.
- [ ] Nothing is invented: a size, a colour or a date has a source, or the entry says that it is of the kind and not of a specimen. No
      collector, place of capture or observation is made up.
- [ ] No plate carries a real artist's signature, or could pass as the original of one.
- [ ] Each is in the gallery with its alt text, how it was painted, and the source and licence of its data.

## Out of scope

- N2, N3, N5, N6, N8 and N10 to N13, which another painter adds to this family and to this spec.
- Any change to `src/`.
