# 014 — plan

Revision 2 (after `review-plan.md`).

## Approach

A streaming reader on the standard library's `xml.parsers.expat`, which gives the hooks
(`StartDoctypeDeclHandler`) that `ElementTree` hides, and needs no tree. Path data is
checked against the SVG grammar here and then interpreted by fontTools' `parse_path`,
already a dependency, which drives a pen; affine arithmetic is fontTools' `Transform`.
Flattening is ours, because fontTools' arcs are cubics accurate to a share of the radius,
not to a tolerance.

| File in `src/pyntpot/ink/` | Holds |
| --- | --- |
| `svg.py` | `Shape`, `read_svg`, and the module contract: the supported subset |
| `svg_reader.py` | `SvgReader`, the expat handlers and the stack of open elements |
| `svg_look.py` | which presentation properties are read, refused or ignored; colours |
| `svg_outline.py` | the pen, and each element's outline as calls on it |
| `svg_grammar.py` | numbers, lengths, transforms and path data, strictly |
| `flatten.py` | `cubic` and `arc`: a curve as points within a tolerance |

`svg_reader.py` yields `Outline` records; `svg.py` turns them into `Shape`s, so the import
runs one way.

### Prescribed decisions

- **Units.** Points are canvas pixels, y down, what `stamp` and a mask use. The `viewBox`
  (or `width` and `height` without one) is scaled uniformly and centred inside the margin.
- **Tolerance.** In pixels. Segments per cubic: `ceil(sqrt(B / (8 t)))`, `B` the largest
  second derivative; per arc the same with `B = r sweep^2`, and at least one a quarter turn.
  Flattened in the element's own units at `t` over the transform's largest stretch.
- **Errors.** Helpers raise a bare `ValueError(cause)`. `read_svg` alone adds the file and
  the line. `OSError` passes through.
- **Unknown means refused.** An element not listed is an error. A property that changes the
  picture and is not read is an error unless it holds its default. Other properties are
  ignored. Hidden subtrees and definitions are skipped unchecked, but for `style` elements.
- **DOCTYPE.** Accepted without an internal subset (older tools write one) and never
  fetched. expat then drops an undefined entity in an attribute silently, so the bytes of
  such a file are searched for a reference to any but the five predefined entities.
- **Limits.** `MAX_POINTS` (1,000,000) for a drawing.
- **`fill_cov`** gains `evenodd: bool = False`, keyword-only; the default path is unchanged.

## Files to touch

- The six modules above; `ink/__init__.py`, `ink/raster.py`, `ink/pigment_registry.py`.
- `tests/unit/ink/test_svg*.py`, `test_flatten.py`, `tests/support/svg.py`, `test_raster.py`,
  `test_pigment_registry.py`; `tests/property/test_svg.py`;
  `tests/unit/test_public_api.py`; `tests/architecture/public_surface.txt`.
- `examples/how_to_svg_drawing.py`, `examples/README.md`, `tests/examples/`.
- `docs/how-to/paint-an-svg-drawing.md` with its index and nav rows, `docs/reference/ink.md`,
  `docs/tutorials/painting-with-python/vector-drawing.md` and the docstring of
  `examples/svg_drawing.py` (both say pyntpot does not read SVG), `GLOSSARY.md`,
  `BOUNDARIES.md`, ADR 0087 and its index row, `docs/features/cli-wider-commands.md`;
  `docs/features/ink-read-svg-drawings.md` deleted.

## Files to leave alone

`docs/images/`, `tests/golden/`, `pyproject.toml`, `src/pyntpot/maps/` (its `parse_path`
reads the format `path_d` writes, not SVG at large), `src/pyntpot/letters/`, the painting
code of `examples/svg_drawing.py`, `CHANGELOG.md`.

## Test plan

Unit: each command, element, property, refusal and attack, on files written to `tmp_path`,
with pinned coordinates. Property: curves within tolerance; relative and absolute path data
agree; a transform on the element equals the transform on the points; arbitrary path text
gives lines or `ValueError`, nothing else. Then mutation testing of the new functions.
