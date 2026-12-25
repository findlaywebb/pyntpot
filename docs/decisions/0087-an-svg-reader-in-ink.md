# 0087 — An SVG reader in ink

Status: accepted

Issue: #74. Spec: `specs/014-read-svg-drawings/`. Amends ADR 0068 (the public surface).

## Context

The engine paints coverage masks and point lists. A caller with a drawing in an SVG file had
to parse it: the tutorial's script does so by hand, for four path commands. The feature note
asked for a public name, and for a decision between a reader of our own and an optional
dependency.

SVG is a large format, most of which a painting engine has no use for, and a drawing is
often a file from somebody else.

## Decision

1. **The public names**, all in `pyntpot.ink`, because a drawing says nothing about maps:
   - `read_svg(path, *, w, h, margin=0.0, tolerance=0.1) -> list[Shape]`, the painted shapes
     back to front;
   - `Shape`, a frozen value: `lines`, `fill`, `stroke`, `stroke_width`, `evenodd`, `name`,
     `classes`, and `mask(w=, h=)`;
   - `PigmentRegistry.nearest(colour)`, the pigment closest to a colour. It sits on the
     registry, the one place pigments are looked up (ADR 0070), and not on `Shape`, so that a
     caller may keep the drawing's own colour or search a registry of their own.
2. **Points are canvas pixels, y down.** That is what `stamp` and a mask take. The reader is
   given the canvas and fits the drawing to it, because the tolerance a curve is flattened to
   means nothing until the size it is painted at is known. There is no type for the whole
   drawing: once fitted, there is nothing else for it to hold.
3. **No new dependency.** The XML is read by the standard library's expat. Path data is
   interpreted by fontTools' `parse_path`, and affines are its `Transform`: fontTools is
   already a dependency, for `letters`. `ink` may use it, as it uses numpy and Pillow; the
   import contracts are unchanged. Three things are ours:
   - a strict check of path data first, because fontTools' tokeniser skips characters it does
     not know and so draws a malformed path wrongly without a word;
   - flattening, because fontTools turns an arc into cubics accurate to a share of its
     radius, not to a stated tolerance;
   - the elements, styles and transforms, of which fontTools reads only a part.
4. **Refused, not misdrawn.** Every element or property that would change the picture and is
   not read is an error that names the file, the line and the cause. An element the reader
   does not know is refused too. What is ignored is ignored on purpose, and the module's
   docstring lists it: descriptions, definitions, an editor's own namespaces, and line caps
   and joins, which are the brush's.
5. **A file is untrusted.** A document type with an internal subset is refused before it
   declares anything, so there are no entities to expand or open. An external document type is
   accepted, since older tools write one, and never fetched. expat drops an undefined entity
   from an attribute silently in such a file, so the reader looks for one itself and refuses
   it. Elements are handled as they stream past, on the reader's own stack, so nesting cannot
   exhaust Python's. A drawing is held to 1,000,000 points.
6. **`fill_cov` learns the even-odd rule**, as a keyword that is off by default. Editors
   write `fill-rule: evenodd` often enough that refusing it would refuse much of what the
   reader otherwise supports. The nonzero path is unchanged.

## Alternatives rejected

- **An optional dependency** (`svgelements`, `svgpathtools`, `picosvg`). fontTools
  and the standard library already cover the parts that are hard to write, the refusals in 4
  and 5 would still be ours to add in front of any of them, and an extra would split the
  public surface into a part that is always there and a part that may not be.
- **`xml.etree.ElementTree`**, as the tutorial's script uses. It gives no way to refuse a
  document type before its entities are declared. `defusedxml` does, and is a dependency for
  one hook.
- **Resolving `<style>` sheets, `use`, gradients and clips.** Each is a feature of its own.
  A selector engine is the largest, and every editor can write a file without one.
- **Skipping what is not supported, with a warning.** A drawing painted without its text or
  in the wrong colours looks finished, and a log line is easy to miss.
- **Returning each shape's mask ready made.** A mask per shape at full size is memory the
  caller may not want, and a stroked shape has no use for one.

## Consequences

- `examples/svg_drawing.py` keeps its own small reader: the page teaches how a drawing
  becomes masks and points, and a change of flattening would move four pinned images.
- `pyntpot.maps.svg_path.parse_path` stays: it reads back the one form `path_d` writes.
- No command paints a drawing. `docs/features/cli-wider-commands.md` keeps that.
- Widening the subset later is not a breaking change: a file that was refused is read.
