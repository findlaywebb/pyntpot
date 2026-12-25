# 015: plan review (self-review)

No agent tool was available in this session, so the plan-reviewer was not spawned. This is a
sceptical read of the plan against `.claude/agents/plan-reviewer.md` and the code.

**Verdict:** SOUND-WITH-FIXES.

## [BLOCKING]

1. **"The same seats" must survive a change in the order prices are added.** Floating point
   sums depend on order, and mirrored seats tie. Fixed: the cost is always added up in one
   order; only the give-up test adds them in another, with slack far below any price.
2. **The give-up test hides seats from the report.** A seat given up early has no full price,
   so a runner-up would be missing. Fixed: a reported placement prices every seat in full,
   and a test holds its labels equal to an unreported one's.
3. **A theme price below nought breaks the give-up test**, which relies on every term but the
   separation reward being nought or more. Fixed: every price has a range of 0 or more.

## [SHOULD-FIX]

4. **A new group field moves every digest.** `placement` joins `DIGEST_OMITS_AT_DEFAULT`.
5. **The repair pass could cycle.** It keeps a move only when the total falls, and has a cap.
6. **Metrics as gates.** Gate only those today's cards already meet; report the rest.

## [CONSIDER]

7. The wrap price against the best one-line seat, and the leader priced as drawn, are in the
   note as candidates; they are tried only if time and the images support them.
