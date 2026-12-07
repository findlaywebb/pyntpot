# 012 — plan review (self-review)

No agent tool was available in this session, so the plan-reviewer could not be spawned.
This is a sceptical read of plan revision 1 against the criteria in
`.claude/agents/plan-reviewer.md`, checked against the code. Revision 2 holds the fixes.

**Verdict:** SOUND-WITH-FIXES. The one thing to change: say exactly which exceptions are
caught at which call, because "errors without tracebacks" executed literally becomes a
blanket `except` that hides bugs.

## [BLOCKING]

1. **What is caught was not prescribed.** Revision 1 said "catch the user's errors".
   `Track.from_gpx` raises `OSError`, `xml.etree.ElementTree.ParseError`, `ValueError` and,
   for a `trkpt` with no `lat`, `KeyError` (`maps/track.py`). `letter` raises `ValueError`
   for an unknown road. A `ValueError` caught round the whole run would swallow painter
   bugs. Fixed: a per-step list, and the landmarks file is limited to `landmarks` and
   `notes`, so no `Annotations.roads` error can arise from the command line.
2. **`%(default)s` breaks the reference gate.** `tests/docs/test_reference_pages.py`
   requires each `action.help` string, unformatted, in `cli.md`. Fixed: defaults are
   written into the string when the parser is built.
3. **`print` is banned** (`tests/architecture/test_boundaries.py`), and today every
   line goes to standard error, so `theme list` had no way to standard output. Fixed: a
   non-propagating output logger with a handler `main` adds and removes; the handler is
   made per call, so repeated `main` calls in one process do not double the lines.

## [SHOULD-FIX]

4. **`extends` of a path.** `theme_resolve` reads a relative `extends` from the extending
   file's directory, not the working directory, so writing `--extends` as typed would
   point at the wrong file. Fixed: the path is rewritten relative to the new file.
5. **`--size` default.** A default of 900 would override a theme's own `display_px`
   (an existing test paints a 120-pixel theme). Fixed: default `None`.
6. **The 400-line budget.** One file would pass it. Fixed: three files from the start,
   with the entry point and `build_parser` left where the test modules import them.
7. **The nested `theme` parser and the docs gates.** `test_reference_values._parsers`
   walks one level and `test_docs_commands._USAGE` allows one word after `pyntpot`. The
   plan now names both files and limits the change to the walk.

## [CONSIDER]

8. `theme clone` promises a copy the library cannot write (no serialiser). Named `new`.
9. `--contact` with `--offline` is asked for and never sent. Left required: making it
   conditional is parser logic for no library gain, and the ADR says so.
10. The route-ink test by pixel colour is coarse but pins nothing to this machine; a hash
    would need the pinning machine.
