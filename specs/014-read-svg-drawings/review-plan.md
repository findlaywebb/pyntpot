# 014 — plan review (self-review)

No agent tool was available, so the plan-reviewer could not be spawned. This is a sceptical
read of plan revision 1 against `.claude/agents/plan-reviewer.md`, checked against the code
and the installed fontTools and expat. Revision 2 holds the fixes.

**Verdict:** SOUND-WITH-FIXES. The one thing to change: revision 1 handed path data straight
to fontTools, which misdraws malformed input in silence.

## [BLOCKING]

1. **fontTools' tokeniser drops what it does not know.** It collects numbers with
   `findall`, so `M 0 0 L 5 x 5` loses the `x` and `007` reads as three numbers. Fixed: a
   strict grammar pass first, which hands fontTools normalised tokens only.
2. **`ElementTree` cannot refuse entities.** It hides expat's DOCTYPE hook. Fixed: expat
   directly, with an internal subset refused at the DOCTYPE, before any entity is declared.
3. **An undefined entity vanishes.** Tried: with an external DOCTYPE, `d="a&foo;b"` reaches
   the handler as `ab`, with no error and no skipped-entity call. Fixed: the byte search.

## [SHOULD-FIX]

4. **Arc accuracy.** fontTools' cubics are off by about 0.03% of the radius: more than a
   tenth of a pixel on a circle of 500. Fixed: arcs are flattened here.
5. **`evenodd` is common** in exported files and `fill_cov` fills nonzero only. Refusing it
   would refuse much of the supported subset. Fixed: one keyword on `fill_cov`.
6. **Recursion.** A recursive walk of nested groups fails on a hostile file. Fixed: a
   streaming reader with an explicit stack.
7. **The number pattern must not backtrack.** Numbers may follow one another with no
   separator, so one pattern for a whole list is exponential. Fixed: scan one at a time.

## [CONSIDER]

8. A `Drawing` type holding the size and shapes: dropped, since fitting on reading leaves
   nothing for it to hold.
9. Moving `examples/svg_drawing.py` onto the reader would move pinned images. Left.
