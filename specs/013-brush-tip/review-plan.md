# 013 — plan review (self-review)

No agent tool was available in this session, so the plan-reviewer could not be spawned. This
is a sceptical read of plan revision 1 against `.claude/agents/plan-reviewer.md`, checked
against the code. Revision 2 holds the fixes.

**Verdict:** SOUND-WITH-FIXES. The one thing to change: what #75's default is, because the
note and the session brief disagree and the difference is every pinned image.

## [BLOCKING]

1. **The switch's default.** The note records the maintainer's ruling (`p10-triage.md`, Q6):
   keep the current look, and make held ends an option, off by default. The brief for this
   session expects pinned images to move, which they do only with it on. Fixed: the switch
   lands off by default, and turning it on is a separate last commit that can be dropped
   without touching anything before it.
2. **A transposed result changes bits outside `tip_band`.** `_organic_fields` takes `std()`
   and `mean()` of what it returns, and numpy adds in memory order. Fixed: the result is
   made C-contiguous, and a test holds it so.
3. **Colour as a mean position along a blend is wrong at a crossing.** Revision 1 carried one
   number a pixel. Where a stroke's blue start crosses its green end, the mean is the middle
   pigment, which was laid by neither. Fixed: one accumulator a pigment.

## [SHOULD-FIX]

4. **The bleed.** `ink_density` wicks density past the paper the stroke was stamped on, where
   no share was laid. Splitting by the raw shares would drop the soft edge. Fixed: the shares
   are blurred by the same bleed first.
5. **The blot.** It is laid outside the weights, so scaling only those would leave a full
   blot on a stroke that starts faint. Fixed: the blot takes the profile's first value.
6. **Blending the ends back.** The note offers it, but a blend back to the raw path brings a
   corner near an end back with it. Fixed: point-reflected padding.

## [CONSIDER]

7. A colour profile could stamp the stroke twice with complementary `dprof`s and no new API.
   Loaded ink saturates (`1 - exp(-acc)`), so both layers would be near full strength
   through most of the blend. Rejected; ADR 0085 says so.
8. Two features and a speed-up are three pull requests by the usual rule. They share one
   file, and the commits are separable, so one spec holds them.
