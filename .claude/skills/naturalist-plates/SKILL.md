---
name: naturalist-plates
description: Use when painting a plant, an animal, an egg, a shell, a feather, a stone or a cloud as a natural history plate or a page from a field notebook. Triggers include "botanical illustration", "plate after Haeckel", "field notebook page", "specimen drawing", "birds' eggs", "a leaf with labels", "nature journal", "label the parts a, b, c", "herbarium sheet", "it looks airbrushed". Covers solid form, keys and labels, and pages that mix pencil, ink and wash.
---

# naturalist-plates

Load `paint-a-picture` first. If the outline comes from an SVG, load `paint-from-svg` too.

## The one principle

**Form is made of marks, not of a gradient.** Our first bodies were smooth ramps from light to dark, and read as airbrush. A plate lays several thin things one over another, each visible at 1:1.

## A body, in order

1. A flat tint laid by hand, that strays a pixel or two past the outline: `pyntpot.ink.hand_colour`, or a `pyntpot.ink.wash` of a `pyntpot.ink.misfit` mask.
2. A shade that follows the form, by `pyntpot.ink.tint` of a tone made from the shape: `crayon` after a lithograph, `stipple` after an engraving.
3. A few lines where the form turns hard, at a rim, a navel or a mouth, and nowhere else: `pyntpot.ink.hatch` with `angle=rise_angle(field) + np.pi / 2` from `pyntpot.ink.rise_angle`.
4. Markings that foreshorten toward the edge. A spot near the rim is a sliver.
5. A cast shadow in the same grain, fading as it leaves, on the side away from the light only: dots that ran round to the lit side made a halo about a shell.
6. The outline last, in pulls, darker on the shadow side.

How large the dots, how far apart the barbs, and what a cup leaves on a page: [reference/marks.md](reference/marks.md).

Most of this starts from `pyntpot.ink.edge_distance` of the mask, or `pyntpot.ink.line_distances` of a midrib.

## A leaf

- The veins decide everything else. Draw them first; hatch along them; drop the second colour between them with `pyntpot.ink.charge`, `wet` being the leaf.
- Keep veins pale with `pyntpot.ink.resist` at a `grip` of about 0.6. It comes out broken, as if scratched. Ink a finer line beside it, not on it.
- Teeth are small ones on large ones, and no two alike.
- Many leaves from one: `pyntpot.ink.vary`. Its numbers are in `paint-from-svg/reference/looseness.md`.

## Labels and keys

- A small diagram beside each specimen, such as a section through a shell's axis, makes a plate say something.
- Real sizes, from a printed source, at one scale for the whole plate, with a ruled bar. The eggs are at 200 px to the inch, and read back within 2%.
- Parts are lettered, each on a `pyntpot.letters.leader`, and named in a key set as a `pyntpot.letters.paragraph`.
- Pencil for numbers, an engraver's italic for the Latin name, roman for the key.

## A notebook page

The finish is the subject of the page: one study in full colour, the next in line alone, a third given up. Words are quoted exactly from a real text, with its source, or they are plain names. Invent no date, weather or place.

## Worked examples

- `scripts/hazel_leaf.py OUT`: a leaf and a nut, keyed, 680 pixels wide in about four seconds. It draws the kind and not a specimen, so it carries no size. Weak points: hatching all at one angle, and a leaf with no shadow.
- `examples/pictures/birds_eggs.py`: crayon under a thin wash that strays, and markings laid on the solid. `examples/pictures/shells_by_number.py`: stipple, and a graver's lines where the form turns hard.
- `examples/pictures/feathers.py`: every barb a stroke of its own. `examples/pictures/dog_rose.py` and `examples/pictures/butterfly_drawer.py`: our own drawings, by recipe. `examples/pictures/field_notebook.py`: studies left at different stages.
- `examples/pictures/seaweed_cyanotype.py`: a print made by light, in which a plant is a thickness. Branches that cross stop the light twice, a lifted tip goes soft, and the coat runs dry in brush marks at the foot.

## Gotchas

- **A leaf's rust came out as four round blots of one size.** Many small and one large, near the edge, reads as rust.
- **No carried face has the signs for male and female.** Write the words, or draw the signs with `pyntpot.ink.ink_lines`.
