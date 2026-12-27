# 030: tasks

Stage 1

- [x] Read the reader, the painter, specs 014, 022 and 023, and the three reference plates.
- [x] Prototype in scratch: the field, redrawing, shared edges, variation, a recipe.
- [x] Agree the split with spec 029: `redraw_line` here; `ruled`, `dashes`, `stipple`, `Pen` and
      `misfit` there.
- [x] `spec.md`, `plan.md`.
- [ ] Plan review; the findings in a revision 2.

A. Redrawing (029 waits on this)

- [ ] `displacement.py`: the field; its property tests.
- [ ] `line_redrawing.py`: `Looseness`, `redraw_line`.
- [ ] `shape_redrawing.py`: `redraw`, `Variation`, `vary`, `warp`.
- [ ] `shared_edges.py` and `share_edges`.
- [ ] ADR 0113, exports, surface snapshot, reference, glossary for A. Commit.

B. Shapes

- [ ] `Group` and `Shape.groups`; `placing.py`: `select`, `placed`.
- [ ] `contouring.py`; `Shape.from_points`, `Shape.from_mask`.
- [ ] `svg_writing.py`: `write_svg`; the round-trip property. Commit.

C. Recipe

- [ ] `Sheet._window`; `handling.py`: `Handling`, `Recipe`, the cascade.
- [ ] `part_laying.py`, `recipe_painting.py`: `drawing_layers`, `paint_by_recipe`.
- [ ] `"stipple"` from 029's `stipple`.
- [ ] `recipe_file.py`: `read_recipe`. Commit.

D. Reader

- [ ] `svg_tree.py`; `svg_reader.py` walks it; every test of spec 014 still green.
- [ ] `use` and `symbol`; groups filled in.
- [ ] `svg_style_sheet.py`.
- [ ] Opacity, dashes and caps, in the reader and in `paint_drawing`.
- [ ] `gradient.py`, `svg_gradient.py`, in the reader and in both painters. Commit.

E. Command, example, docs

- [ ] `pyntpot drawing --recipe`.
- [ ] `butterfly.svg`, `butterfly.toml`, `how_to_drawing_recipe.py`, its offline test.
- [ ] The how-to page and its figure; the older page's list of refusals.
- [ ] Mutation-test the changed functions; name the survivors here.
- [ ] Gates green.
