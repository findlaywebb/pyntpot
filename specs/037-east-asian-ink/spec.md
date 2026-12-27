# 037: Chinese and Japanese ink

Decision record: ADR 0116. First used by the pictures of this spec, in `examples/pictures/`.

## Problem

`Brush` is a row of bristles at a fixed width, stamped along a line. It cannot come to a point, splay under
the hand, lean on its side, trail round a turn or run out, and those are what an ink painting is made of: a
bamboo leaf is one press and one lift. There is no soot ink among the pigments, no way to print from a block of
wood, no gold ground and no seal.

## What the originals show at 1:1

Public-domain scans, read at full size; the numbers are pixels of the museum's file.

| Work | What was read from it |
| --- | --- |
| Sesson Shukei, *Bamboo and Plum*, 1500s. Cleveland 2015.503, CC0 | A leaf is one tone with an edge 1 to 2 px soft and no dark rim. It ends in a point or in two. A stem is pale where the brush lands and leaves, streaked finely along its length, and stops ragged short of the joint. The joint is thick at both ends and thin in the middle |
| Yueshan Daozong, calligraphy, c. 1660 to 1709. Cleveland 2003.353, CC0 | Flying white: a clump of hairs parts from the body and runs beside it for 700 px, leaving a ribbon of bare paper with single hairs in it |
| Ikkyu Sojun, calligraphy, 1400s. Cleveland 2015.511, CC0 | A dry brush breaks on the paper in soft-edged patches 4 to 8 px across, not in single pixels, and ends in tines |
| Sesshu Toyo, splashed-ink landscape, 1400s. Wikimedia Commons | The side of the brush gives a slab with a blunt start and a torn end, its gaps 40 to 80 px long and 2 to 6 wide |
| Muqi, *Six Persimmons*, 1200s. Wikimedia Commons, 491 px only | A fruit is one or two turns of a wide wet brush, the turns still visible |
| Katsushika Hokusai, *The Great Wave*, c. 1831. Metropolitan Museum, DP130155 | Flat colour flecked with bare fibre 2 to 3 px across, no pooled edge, colour and key line 1 to 4 px out of register, the graded sky streaked by the wiping |

## Acceptance criteria

The brush:

- [x] A stroke is a path with pressure, lean and speed along it, a tuft and what the tuft was dipped in. The
      same stroke gives the same mark whatever is painted before it.
- [x] The mark is as wide as the pressure says and comes to a point as the pressure goes to nothing. The tip
      trails behind the hand and swings round after a turn, over the tuft's own length.
- [x] With the lean at 0 the tip runs down the middle. At 1 or -1 it runs along one edge, and the belly breaks first.
- [x] A loaded short stroke has no gap inside its edge. A stroke that runs dry breaks along the hairs, the
      gaps longer than they are wide, and with the tuft's `grain` turned up it breaks on the paper's tooth.
- [x] The tone can differ between tip and belly and from one edge to the other within one stroke.
- [x] An entry or an exit may be hidden: the tip is tucked back, and the end is round.
- [x] A mark hands over its ink, an amount, and its water, a depth, for a wet solver, and also paints alone.
- [x] Strokes laid wet into one another keep no line where they overlap.
- [x] A proof at a third of the size, by `Sheet.scale`, has the same strokes in the same places.

The strokes: bamboo stem, node, leaf and branch; orchid leaf; plum branch and petal; pine needles; axe-cut,
hemp-fibre and raindrop texture; moss dots; a water line.

- [x] Each is a function of where it goes, a width or a size, a tone and a seed, and returns strokes, so that a
      painter can change one before laying it. They live beside the pictures, in `ink_strokes_kit.py`, `ink_plants_kit.py` and
      `ink_plum_kit.py`, and not in the package.
- [x] No two of a kind are twins: no two bamboo nodes have the same shape.

Ink, block, gold and seal:

- [x] Two soots: pine soot, which is cool and matt, and oil soot, which is warm. Five named tones step evenly in
      lightness under the default glazing.
- [x] A block prints flat with bare fibre showing, its grain, the marks of the baren, a shift off register and a
      graded tone; a drawn line can be made to look cut; a block with no ink on it presses the paper.
- [ ] A ground of gold leaf in squares, darker where they overlap and rubbed through in places. There is none: it was dropped for time, and
      the skill `paint-a-picture` says so.
- [ ] A seal in cinnabar paste, unevenly pressed, from any figure, cut in relief or sunk. The package has none. `seal` in the pictures'
      `ink_page_kit.py` presses one of two figures, a leaf or a mountain, in relief, and none sunk.
- [x] No golden, docs image or pinned hash moves, and no font or dependency is added to the package.

The pictures:

- [ ] The pictures, stage 3, one script each: at least ten of C1 to C13 in the art direction, each judged at 1:1
      beside the work it is after. There are seven. The other three were dropped for time, and `clear_morning` and `sudden_shower` were
      painted from memory with no scan beside them.

## A correction

The brief for this work had the soots the other way round. Pine soot is the bluish, matt ink and oil soot the
brown-black one.

## Out of scope

- What the water does once it is on the paper: feathering, wet in wet, backruns. That is spec 027.
- Western pens (029), white and pale body colours and toned papers (031).
- Vertical lettering as an API: `Hand.cover` already sets a column, one character a line.
- An artist's seal or signature, or any work whose maker died after 1950.
