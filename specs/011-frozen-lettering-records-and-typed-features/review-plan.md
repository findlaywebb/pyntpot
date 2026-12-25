# 011 — plan review

A self-review against `.claude/agents/plan-reviewer.md`'s criteria: this session could
not start the plan-reviewer agent. It reviews revision 1 of `plan.md`; revision 2 folds
every finding in.

**Verdict:** `SOUND-WITH-FIXES`. The most important change: say which side of the freeze
the drawing is on, and prove the claim "no value reaching the hand changes" with a
recorded dump, not with the goldens' tolerance alone.

## [BLOCKING]

1. **Which records the drawing reads was left open.** Revision 1 said "the placer works
   on drafts" and nothing about `draw_plate`. If the drawing took drafts, the rule "a
   field stays when the drawing reads it" would be unverifiable, and `maps/attribution.py`
   (which builds a `Label` for the drawing) would have to build a draft. Fixed: the
   drawing takes the frozen records, `letter` freezes before `draw_plate`, and the two
   functions shared across the freeze (`lift_px`, `lift_baseline`) are named.
2. **Tuples reaching code written for lists.** `lettering_window.baseline` returns
   `lb.window` as the path the hand walks, and `span_marks` strokes `span.line`. A tuple
   there is a different type into `hand.stroke` and `offset_line`. Fixed: the plan names
   the three conversion points and requires a list at each.
3. **The goldens run with a tolerance on this machine, so they cannot prove "nothing
   moved".** Fixed: a before/after dump of every field and the nib plate's sha256 is the
   proof; it was recorded on the base before any edit.

## [SHOULD-FIX]

4. **A span whose name was dropped.** `place` can drop a span's name (`dedupe_names`, or
   no seat on the paper) while `span.label` still points at the draft. A memo keyed only
   on the placed list would lose it. Fixed: `finished` finishes a span's label through
   the same memo whether or not it was placed.
5. **Where the constants live.** `TIER_*`, `SPAN_GROUND` and the rest are imported from
   `label.py` by about twenty modules. Moving them to `drafts.py` would be churn in files
   other branches are editing. Fixed: they stay; `drafts.py` imports them.
6. **Slice B, the drops in `from_json`.** "Drops what the basemap never read" is a claim
   about six readers. Fixed: each drop is checked by reading every committed fixture both
   ways before the readers move.
7. **Slice B, speed.** Records for 35 MB of JSON cost time, and the suite has benchmark
   budgets. Fixed: measured first, reported, no budget touched.

## [CONSIDER]

8. **Replace in place of drafts.** The note offers `dataclasses.replace` at each write
   site. It was rejected: the three fields only the search reads would still need a home
   beside the record, about thirty write sites and every list that holds a label by
   identity would change, and the diff would run through the files other branches are
   editing. Drafts change type names only.
9. **Dropping `flat` and `baseline` too.** On a placed label `flat` is implied by an
   empty `window`. But `lettering_window.baseline` reads both for a label that never went
   through `place` (a test pins that), so they stay, and folding them into one path field
   is out of scope.
10. **The key in slice B.** The note expects the key to change. It does not need to: the
    file format stays readable and the provider's `id` still names its queries. Keeping
    it is what lets every committed fixture stand untouched; ADR 0078 says so.
