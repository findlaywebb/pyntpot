# 014 — Read SVG drawings

GitHub issue: [#74](https://github.com/findlaywebb/pyntpot/issues/74). Decision record:
ADR 0087 (`docs/decisions/0087-an-svg-reader-in-ink.md`).

## Problem

The engine paints masks and point lists. A caller with a drawing in an SVG file has to
parse it: path data, curves, transforms, colours. `examples/svg_drawing.py` does so for a
subset of four path commands, in its own code.

## What this adds

To `pyntpot.ink`:

- `read_svg(path, *, w, h, margin=0.0, tolerance=0.1) -> list[Shape]`: the drawing's
  painted shapes, back to front, fitted to a `w` by `h` pixel canvas, curves flattened to
  within `tolerance` pixels;
- `Shape`: one shape's `lines` (point lists `stamp` takes), `fill`, `stroke`,
  `stroke_width`, `evenodd`, `name`, `classes`, and `mask(w=, h=)`, the coverage mask
  `wash` takes;
- `PigmentRegistry.nearest(colour)`: the pigment closest to a drawing's colour.

## Acceptance criteria

1. Paths with every command (`MLHVCSQTAZ`, both cases), `rect` (rounded too), `circle`,
   `ellipse`, `line`, `polyline` and `polygon`, under nested `g` transforms, land where the
   SVG specification puts them. No point of a curve is further than `tolerance` from its
   line (property test).
2. Fill and stroke are read from attributes and `style`, inherited through `g` and `svg`,
   with SVG's defaults (black fill, no stroke, width 1).
3. A file that cannot be read faithfully raises `ValueError` naming the file, the line and
   the cause: an unsupported element, gradient, opacity, dash, clip, stylesheet, unit or
   malformed number or path. What is ignored is listed in the docstring.
4. Untrusted input: an internal DTD subset (so every entity declaration) is refused, an
   undefined entity is refused and never dropped, nothing but the named file is opened, and
   deep nesting or a huge curve ends in a `ValueError` or a result, not a crash.
5. `Shape.mask` honours `nonzero` and `evenodd` and equals the engine's own coverage.
6. `examples/drawings/fell.svg` reads as its 17 paths, and a how-to script paints a drawing
   through the reader in an offline test.
7. No new dependency, the import contracts pass unchanged, and no file under
   `docs/images/` or `tests/golden/` changes.

## Out of scope

- A command: `docs/features/cli-wider-commands.md` keeps it.
- Text, images, `use`, gradients, clipping, masking, CSS stylesheets: refused.
- Choosing brushes, or painting: the caller does both.
- Moving `examples/svg_drawing.py` onto the reader, which would move four pinned images.
