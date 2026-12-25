# 012a — plan

Revision 2 (after `review-plan.md`).

## Files

| File | Holds |
| --- | --- |
| `src/pyntpot/ink/drawing.py` | `paint_drawing`, from `how_to_svg_drawing.py` |
| `src/pyntpot/letters/grid_labels.py` | `write_over`, `label_grid`, `LabelStyle`, from `labelled_grid.py` |
| `src/pyntpot/letters/reference_sheets.py` | `paint_pigment_sheet`, from `pigment_gallery.py`; `paint_brush_sheet` |
| `src/pyntpot/letters/word.py` | `paint_word` |
| `src/pyntpot/maps/cli_support.py` | `CommandError` and `reported`, from `cli_map.py`; `save_picture`; option types |
| `src/pyntpot/maps/cli_sheet.py`, `cli_letter.py`, `cli_drawing.py` | one command each |
| `src/pyntpot/maps/cli_map.py` | `--place`, `--road` |
| `src/pyntpot/maps/lettering/picks_roads.py` | `RoadNotDrawnError` |

The scripts that letter a grid import the lettering step from `pyntpot.letters`. The unit tests
of what moved move with it. Docs: the reference pages, `paint-from-the-command-line.md` (new),
the guides named in the spec, the glossary, `BOUNDARIES.md`.

Left alone: `GridSpec` and the paint helpers of `labelled_grid.py`, `glyph_sheet.py`, `word.py`,
`svg_drawing.py`, the import contracts, `tests/golden/`, `docs/images/`.

## Prescribed decisions

- Painted arrays are compared before and after with the files the scripts write, taken from the
  base commit first. `repaint.py` then checks the registered images.
- `save_picture` alone turns a refused suffix (2) and a failed write (1) into messages.
- `read_svg` is called with a margin that always leaves room, a twelfth of the shorter side, so
  each `ValueError` it raises is about the file and is status 1.
- The road error is told apart by its type, never by its text.

## Verification

The gate stack, `repaint.py` on the touched figures, mutation runs on the four new library
modules, and the Ambleside map of the guide painted by the command and by the script and compared.
