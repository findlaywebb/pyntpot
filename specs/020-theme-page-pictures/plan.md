# 020: plan

## Approach

**One script, `examples/how_to_theme.py`.** `main(out_dir, *, track, cache_dir, features, elevation,
figure="first")` follows the docs image contract (`tests/support/docs_images.py`). `FIGURES` maps a
name to a `Figure`: its cells, its columns, the card width to paint at and the window of the map a
cell shows. A `Cell` is a lettered name, a theme (a packaged name or a file) and the fields set over
it, for a cell that shows one value of a setting. Each cell runs `fetch`, `paint`, `letter`,
`compose`, is cropped, resized with Lanczos and laid on grid paper, and its name is lettered above
it, as `how_to_water.py` does. Pin fields move no plate, so the pin cells share one paint.

The control cell of a comparison is the snippet's own base theme.

| figure | fixture | cells |
| --- | --- | --- |
| `themes` | ambleside | the five packaged themes and `my-theme.yaml` |
| `first` | ambleside | `sepia`, `my-theme.yaml` |
| `transparency` | ambleside | the wood at 0.03 and at 0.9, close on the woods |
| `colours` | ambleside | `sepia`, `names.yaml` |
| `palette` | ambleside | the route in each of the ten words of `plain`, over `pen-and-ink` |
| `pigments` | ambleside | cerulean, `loch_blue`, `slate` |
| `extends` | ambleside | `parent.yaml`, `child.yaml`, `child-route.yaml` |
| `effects` | ambleside | `default`, `effects.yaml` |
| `reserve` | ambleside | `default`, `reserve.yaml` |
| `unions` | ambleside | 4 pixel casings without a union, and with one, close on a join |
| `cover-order` | oxford | `bold`, `cover-order.yaml` |
| `pins` | oxford | the six `pin_icon` values, twice their usual size |
| `pin-angle` | oxford | `pins-fixed.yaml` turned and fixed, `pins.yaml` turned and at 0 |

The built-in presets reuse `how-to/line-effects-presets.webp`, and relief its existing picture.
`override.yaml` has no picture: overriding `loch` recolours no field its parent set, so the map does
not change, and the page says so.

**The snippets are files.** `examples/themes/how-to/` holds each snippet a figure paints. Every file
not named `compare-*` equals the page's one non-broken block of that name; a `compare-*` file is a
control the page only describes. Every file is named by a cell, and every file loads. A cell that
sweeps a value sets it in code. `tests/docs/test_theme_snippets.py` gains the test. Snippets whose
effect sepia hides change their base to `default` or `bold`. The page gains blocks for
`transparency.yaml` and `child-route.yaml`.

**The closing section.** `map_styles.py` paints Oxford as it stands: four more registry entries,
`map-styles/oxford-<theme>.webp`, with the `oxford` fixture. The five `preview/*.webp` images, their
masters, their registry module and share go. The page stops naming the preview script, which
`examples/README.md` still lists, and tells the reader to paint their own route again instead.
What this gives up is the exact pixel pin of the preview card; its mean colour, size and labels
stay pinned for every theme in `test_theme_preview.py`, and Skye's docs image pins a coast exactly.

## Files to touch

- New: `examples/how_to_theme.py`, `examples/themes/how-to/*.yaml`,
  `tests/examples/test_how_to_theme.py`, `tests/support/docs_images_020.py`, the images and masters.
- Changed: `docs/how-to/write-a-theme.md`, `docs/gallery.md`, `examples/README.md`,
  `tests/support/{docs_images,docs_budgets,golden_shards}.py`, `tests/docs/test_theme_snippets.py`.
- Removed: `tests/support/docs_images_008a.py`, `docs/images/preview/`,
  `tests/golden/docs/preview/`.

## Files to leave alone

`src/`, the fixtures, `examples/map_styles.py`, `examples/theme_preview.py`, every other image.

## Tests

- `test_how_to_theme.py`: an unknown figure is refused; on one cheap figure, the cells differ where
  they should (golden).
- The snippet and file test above. The existing gates cover the rest: registry, captions, gallery,
  budgets, theme snippets, and the pin of each new image.
- Mutation testing does not apply: no function in `ink` or `letters` changes.

## Risks

- **Golden time.** Thirteen figures of two to ten paints, and four Oxford maps. Card widths are kept small, and
  `golden_shards.COSTS` gets the measured seconds; the PR gives the increase.
- **A difference too small to see.** Each picture is looked at before it is committed; a snippet or
  window that does not show its point changes.
