# 030: Drawings redrawn, controlled and read more widely

Decision record: ADR 0113 (`docs/decisions/0113-drawings-redrawn-and-painted-by-recipe.md`).
Follows spec 014. Beside spec 029, which brings `ruled`, `dashes`, `stipple`, `misfit` and `Pen`.

## Problem

`read_svg` keeps a vector's perfect curves and `paint_drawing` lays every fill at one strength,
so a painted drawing looks like a filtered vector: colour meets line exactly, copies are
identical, and a line is one unbroken stroke. A 1786 plate by Playfair, seen at full size, has
its hand-laid colour 2 to 5 pixels off the engraved line, on either side by turns, over runs of
60 to 150 pixels. Nothing in the engine can do that to a drawing.

A caller also cannot say how one part is painted without leaving `paint_drawing` for a script,
and the reader refuses features that most drawing programs write: `use`, `style` elements,
gradients, opacity and dashes.

## What this adds

To `pyntpot.ink`:

1. **Redrawing.** `redraw_line` and `redraw` draw a line or a drawing again, as loosely as a
   `Looseness` says. `vary` changes a whole thing by a `Variation`, so no two copies are alike.
   `warp` moves everything by one smooth field.
2. **Control.** A `Recipe` says how each part is painted, as a `Handling` for each class, id or
   test. `drawing_layers` gives the pigment layers; `paint_by_recipe` gives the picture;
   `read_recipe` reads a recipe from a TOML file, which `pyntpot drawing --recipe` takes.
3. **Making and keeping shapes.** `select`, `placed`, `Shape.from_points`, `Shape.from_mask`,
   `write_svg`.
4. **Reading more.** `use` and `symbol`, `style` elements with simple selectors, opacity, linear
   and radial gradients, dashes and line caps.

## Acceptance criteria

Redrawing

- [x] 1. Each field of `Looseness` and `Variation` works with every other left out, and with
      none set the points come back equal.
- [x] 2. A closed line comes back closed. An open one keeps its two ends, unless `ends_px`,
      `pull_px`, `again` or `shift_px` is set.
- [x] 3. A line is redrawn alike whatever is drawn with it, and in whatever order.
- [x] 4. `warp` cannot fold: past the amount at which it could, it is refused (property test).
- [x] 5. With `share_edges`, two shapes with the same points along a border still meet all along
      it: their masks add up to 1 at every pixel inside. So do an island and the hole it fills. A
      border both ink is inked once.
- [x] 6. Thirty placed copies of one leaf, varied by a recipe, are thirty different outlines, each
      with its midrib still inside its blade.
- [x] 7. Lines and points that are not of a drawing go through `redraw_line`, `vary` and `warp`.

Control

- [x] 8. A part is chosen by class, by id, by everything, or by a function of the shape. A later
      entry wins, field by field.
- [x] 9. For each part: pigment or mix, strength, a graded direction, pool, grain, wash, hatching
      that may follow the drawing's own lines, stipple or nothing, an outline of its own, brush and
      width, a dry gap, or left out. Two recipes on the same shapes and seed lay the same geometry,
      so one may be laid over the other.
- [x] 9a. No fill or stroke shows through an opaque fill in front of it. A stroke stops at the
      outline of what is in front as that was redrawn, short of it or under it by a length the
      caller gives. An outline may be heavier than the open lines within it.
- [x] 9b. A wash has a crisp edge, about a pixel from paint to paper, that wanders a pixel or two
      and dries darker, unless its part is said to be damp.
- [x] 10. A fill or a stroke may be any function of the caller's, with the signature the
      reference states. Neither this spec nor 027 or 029 imports the other for it. (What a recipe calls by
      name it does import: the wash of 027 for `fill="wet"`, and the pens and tints of 029.)
- [x] 11. A recipe in TOML and the same recipe in Python paint the same bytes. A key it does not
      know is refused with the nearest name.

Shapes

- [x] 12. What `write_svg` writes, `read_svg` reads back within 0.05 pixels, with its classes,
      groups, colours, opacities, gradients, dashes and caps.
- [x] 13. `Shape.from_mask` of a shape's mask gives that mask back, holes included: within 8 levels
      of 255 on average over the pixels its edge crosses, and exactly elsewhere.

Reading

- [x] 14. `use`, `style`, opacity, gradients, dashes and caps are read as the SVG specification
      has them, within the subset the docstring lists. Everything outside it is refused with
      the file, the line and the cause, as today.
- [x] 15. A `use` that reaches itself is refused, and one that multiplies without end stops at a
      stated limit.
- [x] 16. `paint_drawing` paints what is newly read: a paler wash, a graded wash, a dashed line.

All of it

- [x] 17. No golden, docs image or pinned hash moves. No existing test changes, save the cases of
      `test_svg_refusals.py` that say `use`, `style`, gradients, opacity and dashes are refused, and
      the pinned defaults of a `Shape`, which has more fields.
- [x] 18. No new dependency; the import contracts pass unchanged.

## Out of scope

- Corners overshot by a ruler, dashes that vary, dots, pen points, and a mask that misses its
  outline: spec 029. A recipe takes its pens and its tints by name, and the rest as functions.
- The wet solver itself: spec 027. A recipe lays the parts of one thing in it, by `fill="wet"`.
- Text, images, clips, masks, filters, patterns, markers, blend modes, nested `svg`: refused.
- Shared borders between shapes that do not have the same points there.
- Curves in a written file: it holds straight pieces, as fine as the tolerance asked for.
