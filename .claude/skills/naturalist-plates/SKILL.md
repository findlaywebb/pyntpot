---
name: naturalist-plates
description: Use when painting a plant, an animal, an egg, a shell, a feather, a stone or a cloud as a natural history plate or a page from a field notebook. Triggers include "botanical illustration", "plate after Haeckel", "field notebook page", "specimen drawing", "birds' eggs", "a leaf with labels", "nature journal", "label the parts a, b, c", "herbarium sheet", "it looks airbrushed". Covers solid form, keys and labels, and pages that mix pencil, ink and wash.
---

# naturalist-plates

Load `paint-a-picture` first. If the outline comes from an SVG, load `paint-from-svg` too.

## The one principle

**Form is made of marks, not of a gradient.** Our first bodies were smooth ramps from light to dark, and read as airbrush. A plate turns a form with several thin things laid one over another, each visible at 1:1.

## A body, in order

From the egg plate, the best so far:

1. A flat tint laid by hand, that strays a pixel or two past the outline: `pyntpot.ink.hand_colour`, or a `pyntpot.ink.wash` of a `pyntpot.ink.misfit` mask.
2. A stippled shade that follows the form: `pyntpot.ink.stipple` of a tone made from the shape.
3. Fine hatching across the contour, only at the turn of the light: `pyntpot.ink.hatch` with `angle=rise_angle(field) + np.pi / 2` from `pyntpot.ink.rise_angle`.
4. Markings that foreshorten toward the edge. A spot near the rim is a sliver.
5. A cast shadow, stippled, that fades as it leaves.
6. The outline last, in pulls, darker on the shadow side.

`pyntpot.ink.edge_distance` of the mask is the field most of this starts from; `pyntpot.ink.line_distances` of a midrib gives which side of it you are on, and how far along.

## A leaf

- The veins decide everything else. Draw them first; hatch along them; drop the second colour between them with `pyntpot.ink.charge`, `wet` being the leaf.
- Keep veins pale with `pyntpot.ink.resist` at a `grip` of about 0.6. The line then comes out broken, as a scratched one does. Ink a finer line beside it, not on it.
- Teeth are small ones on large ones, and no two alike. One saw-tooth repeated is the first thing the eye finds.
- Many leaves from one: `pyntpot.ink.vary`. Its numbers are in `paint-from-svg/reference/looseness.md`.

## Labels and keys

- Real sizes, from a printed source, at one scale for the whole plate, with a ruled bar. The eggs are at 200 px to the inch. Read three back off the finished picture; they came within 2%.
- Parts are lettered a, b, c, each on a `pyntpot.letters.leader`, and named in a key set as a `pyntpot.letters.paragraph`. The leader stops at the part, and does not cross it.
- Pencil for numbers, an engraver's italic for the Latin name, roman for the key. Sizes are in `paint-a-picture/reference/lettering.md`.
- Leave the pencil guide lines under the title.

## A notebook page

The same subject, unfinished, and the finish is the subject of the page: one study in full colour, the next in line alone, a third given up. Words are quoted exactly from a real text, with its source, or they are plain names. Do not write an observation that nobody made: no invented date, weather or place.

## Worked example

`scripts/hazel_leaf.py OUT` paints a leaf and a nut, keyed and named, 680 pixels wide in about six seconds. It is a drawing of the kind and not of one specimen, so it carries no size. Its weak points: the hatching is all at one angle, and the nut has no cast shadow.

## Gotchas

- **The leaf's rust came out as four round blots of one size** the first time. Many small and one large, near the edge, reads as rust.
- **A blade from a few widths can end square.** Give the last tenth a long thin point.
- **No carried face has the signs for male and female.** Write the words, or draw the signs with `pyntpot.ink.ink_lines`.
