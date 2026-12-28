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
- [x] `wet_filling.py`: `Handling.fill` of `"wet"` and `Handling.wait`. Commit.
- [ ] Mutation-test the changed functions. Not finished: `wet_filling.py` was written later and is not in the count, and the survivors are not all
      settled. Before it, 5,091 mutants in 22 modules were each run against the unit tests of this spec alone, and 652 survived. They fall in five kinds:
  - What nothing tested, and now is: paint at another `Sheet.scale` (hatching, rules, gaps, the crisp edge, a caller's stroke), a graded
    fill that is translucent, a part off the plate, a gap under a pixel, a line that runs off the plate, the seed of a recipe's warp, the
    long way across a slanted thing, strokes of two kinds in one ink.
  - Code that no output depended on: the colour of an outline whose ink is named. Removed.
  - Equivalent, as read and not proved: the words and the ranges that key a generator, `strict=` on lists of one length, `float32` said twice, a clip that
    nothing reaches, `<` for `<=` on a value that is never met, and what only decides how strokes are shared out between batches.
  - Not settled: `line_geometry` (98). It is shared with the older modules, whose tests this run did not select.
  - **Open, and worth a test:** how a second pull of a line is set aside and how far a line goes over itself again (`_set_aside`, `_pulls`,
    `_second_pass` in `line_redrawing.py`), the drift of a crisp wash (`Drift.of`), meetings of three edges (`shared_edges.py`), and the
    options of a written gradient (`svg_writing.py`).
  - **The review's fixes before the release**, sampled: of the 108 mutants drawn at random from the functions it changed here and in 029,
    88 are of this spec, and 10 survived. Six are killed by new tests: a gap that is not finite, a butt dot under a brush, the dashes between two
    that meet, a stroke that runs off to the left or up, a point too far away on one axis only, and an arc's large flag. Four change
    nothing, as read: `strict=` on lists of one length, the number the first group is told apart by, the spacing that is checked when none is given,
    and an element with no id held against a rule for `#None`. No survivor showed a fault. Of 13 changes by hand to the limits
    and the other numbers those functions go by, three survived, and are killed now: `wait` and `outline_px` under 0, and `body_varies` just over 10.
- [x] Gates green. The two tests of the picture gallery that waited for other specs' pictures pass since those were merged.
