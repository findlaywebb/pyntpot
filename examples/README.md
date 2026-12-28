# Examples

The [tutorials](https://findlaywebb.github.io/pyntpot/tutorials/) and the [how-to guides](https://findlaywebb.github.io/pyntpot/how-to/) on the documentation site walk through these scripts.

Every picture in the docs is painted by one of these scripts, or by one in [`pictures/`](pictures/README.md). Each script has
`main(out_dir, ...)`, which writes one image and returns its path, and a command line that
calls it. A script imports only pyntpot's public names, numpy and Pillow, so you can copy
one into your own project and run it there. `trees.py` also needs `tree_limbs.py` beside it.

Run a script from anywhere with an output directory:

```bash
uv run python examples/wash.py out/
```

A map script also takes a track, a cache directory and a contact, and a theme where it
says so. A theme is a packaged theme's name or a `.yaml` file, read from the directory you
run the script in, as `pyntpot map --style` reads it:

```bash
uv run python examples/place_card.py walk.gpx cache/ out/ you@example.org --theme examples/themes/ambleside.yaml
```

An output's name is hyphenated. Scripts that paint several pictures name each file apart (`map-sepia.png`, `ambleside.png`,
`fern-family.png`), so one `out/` holds them all.

`PIGMENTS` are named for what a map washes with them (`water`, `wood`) and are pale. A new
picture that is not a map takes `PAINTERS_PIGMENTS`, the tubes a painter buys, which are three
to nine times as strong at the same density. Several older pictures keep the map's pigments.

## Teaching scripts

These are written to be read and copied. The page that walks through each is named beside it.

| Script | What it paints | Page |
| --- | --- | --- |
| `paper.py`, `wash.py`, `brush_stroke.py`, `pigments.py`, `nib_line.py`, `lettering.py`, `composition.py` | The seven rungs: paper, a wash, brush strokes, two pigments, a pen line, a lettered name, and all of them on one sheet | [Paint a watercolour](../docs/tutorials/paint-a-watercolour/index.md) |
| `route_map.py` | A route map from a GPX track | [Your first map](../docs/tutorials/first-map.md) |
| `curves.py` | A rose, a spirograph and a Lissajous figure | [Curves](../docs/tutorials/painting-with-python/curves.md) |
| `kaleidoscope.py` | One motif repeated by mirror and rotation, or each move alone (`--figure moves`) | [Symmetry](../docs/tutorials/painting-with-python/symmetry.md) |
| `fern.py`, `trees.py` | A Barnsley fern and a recursive tree, each alone or as a family of nine (`--figure family`); the fern also with each part in its own colour (`--figure maps`) | [Fractals](../docs/tutorials/painting-with-python/fractals.md) |
| `svg_drawing.py` | An SVG drawing, flat, washed, inked and painted | [Vector drawing](../docs/tutorials/painting-with-python/vector-drawing.md) |
| `derwentwater.py` | A lake view built from hill washes, with a lettered name, whole or in four stages (`--figure stages`) | [Pictures](../docs/tutorials/painting-with-python/pictures.md) |
| `how_to_own_shapes.py` | A wash, a line and a name from your own points | [Paint your own shapes](../docs/how-to/paint-your-own-shapes.md) |
| `how_to_dark_paper.py` | A Moon in chalk on dark paper, or the six toned papers (`--figure papers`) | [Paint light on dark paper](../docs/how-to/paint-light-on-dark-paper.md) |
| `how_to_wet_wash.py` | Six washes worked while wet, or ink creeping on paper that drinks (`--figure ink`) | [Work a wash while it is wet](../docs/how-to/work-a-wash-while-it-is-wet.md) |
| `how_to_svg_drawing.py` | Any SVG drawing, its fills washed and its strokes inked | [Paint an SVG drawing](../docs/how-to/paint-an-svg-drawing.md) |
| `how_to_drawing_recipe.py` | A drawing redrawn by hand and painted by a recipe in a TOML file | [Redraw and paint a drawing](../docs/how-to/redraw-and-paint-a-drawing.md) |
| `how_to_hand_drawn_chart.py` | A chart ruled, coloured by hand, framed and lettered as in 1786 | [Draw a chart by hand](../docs/how-to/draw-a-chart-by-hand.md) |
| `how_to_route_ink.py` | The route in another colour, width and pen | [Change the route ink](../docs/how-to/change-the-route-ink.md) |
| `how_to_line_effects.py` | A cased road and a lifted route from a theme file | [Case, light or shadow a line](../docs/how-to/case-light-or-shadow-a-line.md) |
| `how_to_water.py` | One map without and with water-lines, two spacings of them (`--figure close-lines`), or bridges (`--figure bridges`) | [Draw water-lines and bridges](../docs/how-to/draw-water-lines-and-bridges.md) |
| `cased_stroke.py` | A cased, lit and shadowed stroke from the `pyntpot.ink` primitives | [Cased strokes](../docs/tutorials/painting-with-python/cased-strokes.md) |
| `opening_curves.py`, `opening_symmetry.py`, `opening_fractals.py`, `opening_pictures.py`, `opening_vector_drawing.py`, `opening_cased_strokes.py` | The short program each painting tutorial opens with | [Painting with Python](../docs/tutorials/painting-with-python/index.md) |
| `how_to_theme.py` | What each theme on the page changes, side by side (`--figure pins`) | [Write a theme](../docs/how-to/write-a-theme.md) |
| `how_to_names_on_the_map.py` | One map lettered several ways: stretches, chosen names, notes (`--figure intents`) | [Mark a stretch of the route](../docs/how-to/mark-a-stretch-of-the-route.md) |
| `map_comparisons.py` | One part of a map with one setting changed: seeds, relief, card size, contour interval (`--figure relief`) | [Get another variation](../docs/how-to/get-another-variation.md) |
| `period_lettering.py` | A small engraved plate, a naturalist's page (`--figure notebook`) or a chart in crayon and flat colour (`--figure poster`) | [Letter in a period face](../docs/how-to/letter-in-a-period-face.md) |
| `lettering_comparisons.py` | One name written several ways: traced two ways, with each command option, in two title inks (`--figure words`) | [Use another font](../docs/how-to/use-another-font.md) |
| `map_styles.py` | One route map in each of four packaged themes | [Write a theme](../docs/how-to/write-a-theme.md) |
| `place_card.py` | A place's route map at a size, in a theme, with its curated landmarks from `places.toml` | [Letter your own landmarks](../docs/how-to/letter-your-own-landmarks.md) |

## Finished pictures

`pictures/` holds one script for each picture in the [gallery](../docs/pictures/index.md), with the helpers and the data they share.
[Its README](pictures/README.md) says how to add one.

`look.py` shows any of these scripts' pictures, or an image of your own, whole and as a sheet of crops at 1:1, beside a second image if you give one:

```bash
uv run python examples/look.py examples/pictures/koi.py out/
```

`themes/` holds the example theme files, with the theme page's snippets in `themes/how-to/`, and `drawings/` the SVG files that `svg_drawing.py`, `how_to_svg_drawing.py` and `how_to_drawing_recipe.py` read, the last with their recipes.

## Docs build scripts

These paint the figures, reference sheets and site furniture of the docs, and `theme_preview.py`
a card the tests check every theme on. They are kept to
the same rules as the teaching scripts, but they are built for one page each, and some lean
on this repository: `theme_preview.py` reads the fixture in `tests/fixtures/preview/`, and
`social_preview.py` imports `place_card.py` from beside itself.

| Script | What it paints |
| --- | --- |
| `tutorial_grids.py` | The watercolour tutorial's variation grids |
| `wash_stages.py`, `nib_stages.py` | The explanation pages' stage-by-stage figures |
| `map_stages.py`, `painting_stages.py` | A route map taken apart, by stage or by plate, and a small painting built up a layer at a time |
| `style_field_maps.py` | One map at several values of one style field |
| `setting_grids.py`, `relief_grid.py` | One picture across a range of one setting |
| `line_effect_grids.py`, `line_effect_reasons.py` | The line effect sweeps and the essay's two figures |
| `brush_sheet.py`, `brush_gallery.py`, `pigment_gallery.py`, `glyph_sheet.py` | The reference sheets: every brush id, pigment and glyph |
| `theme_preview.py` | A theme's preview card, from the synthetic preview fixture |
| `word.py`, `social_preview.py` | The wordmark and the repository's social preview |
| `site_theme.py` | The docs site's paper, rule, header and stylesheet |
| `labelled_grid.py`, `line_effect_scenes.py`, `tree_limbs.py` | Not run on their own: the helpers the grid scripts import, and the limbs `trees.py` paints |

The registry of which script paints which docs image is `tests/support/docs_images.py`; the finished pictures' is the family files in `pictures/`.
