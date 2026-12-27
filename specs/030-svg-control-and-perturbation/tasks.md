# 030: tasks

Stage 1

- [x] Read the reader, the painter, specs 014, 022 and 023, and the three reference plates.
- [x] Prototype in scratch: the field, redrawing, shared edges, variation, a recipe.
- [x] Agree the split with spec 029: `redraw_line` here; `ruled`, `dashes`, `stipple`, `Pen` and
      `misfit` there.
- [x] `spec.md`, `plan.md`.
- [x] Plan review; the findings in a revision 2.

A. Redrawing (029 waits on this)

- [x] `displacement.py`: the field; its property tests.
- [x] `line_redrawing.py`: `Looseness`, `redraw_line`.
- [x] `shape_redrawing.py`: `redraw`, `Variation`, `vary`, `warp`.
- [x] `shared_edges.py` and `share_edges`.
- [x] ADR 0113, exports, surface snapshot, reference, glossary for A. Commit.

B. Shapes

- [x] `Group` and `Shape.groups`; `placing.py`: `select`, `placed`.
- [x] `mask_tracing.py`; `Shape.from_points`, `Shape.from_mask`.
- [x] `svg_writing.py`: `write_svg`; the round-trip property. Commit.

C. Recipe

- [x] `Sheet._window`; `handling.py`: `Handling`, `Recipe`, the cascade.
- [x] `part_laying.py`, `recipe_painting.py`: `drawing_layers`, `paint_by_recipe`.
- [x] Pens and tints from 029: `Handling.brush` takes a `Pen` or its name, `fill` a tint.
- [x] `line_directions.py`: hatching that follows the lines a selector picks.
- [x] `overlapping.py`, `stroke_laying.py`: a stroke stops at what is in front of it; `open_width`. Commit.
- [x] `crisp_washing.py`: the edge, the rim and the drift of a recipe's wash; `Handling.damp`. Commit.
- [x] `recipe_file.py`: `read_recipe`. Commit.

D. Reader

- [x] `svg_tree.py`; `svg_reader.py` walks it; every test of spec 014 still green.
- [x] `use` and `symbol`; groups filled in.
- [x] `svg_style_sheet.py`.
- [x] Opacity, dashes and caps, in the reader and in `paint_drawing`.
- [x] `gradient.py`, `svg_gradient.py`, in the reader and in both painters. Commit.

E. Command, example, docs

- [x] `pyntpot drawing --recipe`.
- [x] `tortoiseshell.svg`, `dog-rose.svg` and their `.toml`s, `how_to_drawing_recipe.py`, its offline test.
- [x] A drawing's own colours matched as thin washes (`colour_thinning.py`); `Handling.body_varies`.
- [x] The how-to page and its two figures; the older page's list of refusals; the `paint-from-svg` skill.
- [ ] Mutation-test the changed functions; name the survivors here.
- [ ] Gates green.
