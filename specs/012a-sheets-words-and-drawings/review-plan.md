# 012a — self-review of plan revision 1

Written by the author against `.claude/agents/plan-reviewer.md`; there was no agent tool to
spawn the reviewer, so this is not a fresh pair of eyes.

**Verdict: SOUND-WITH-FIXES.** Most important: do not let the command line become a second place
where pictures are composed.

- **[BLOCKING]** Revision 1 had `cli_letter.py` measure the word, paint the paper and call
  `letter_over`. That is lettering behaviour in the command line, which ADR 0080 forbids.
  *Fixed: `paint_word`.*
- **[BLOCKING]** `letter` raises a plain `ValueError` for a road and for a journal note. With both
  options given the command could not choose a status without reading the message.
  *Fixed: `RoadNotDrawnError`.*
- **[SHOULD-FIX]** Unlettered sheets would have kept the label step out of the public surface, and
  would have been of no use for choosing. *Fixed: the step moves; the ADR states the cost, three
  more public names.*
- **[SHOULD-FIX]** A command for the glyph sheet paints one fixed picture the reference page
  already shows. *Cut, with the reason in the ADR.* The same objection holds, more weakly, for the
  two sheets kept: their pictures are fixed too. They are kept because the issue asks for them,
  and because no page shows all 25 pigments or all 112 brushes in one picture.
- **[SHOULD-FIX]** `--place` that matches nothing was silent, as it is in Python. *Fixed: logged.*
- **[CONSIDER]** `pyntpot.cli` above `maps`. *Rejected in the ADR.*
- **[CONSIDER]** A road is refused only after the plates are painted, a minute's work on a first
  run. The plates are kept, so the next run is quick. *Accepted, and the reference page says so.*
