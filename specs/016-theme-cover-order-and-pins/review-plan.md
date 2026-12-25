# 016 — plan review (self-review)

A sceptical read of plan revision 1 against `.claude/agents/plan-reviewer.md`, checked
against the code. No agent was spawned for it. Revision 2 holds the fixes.

**Verdict:** SOUND-WITH-FIXES. The one thing to change: say where the leader stops for each
icon, because running it to the centre turns a closed ring back into the dot of issue #130.

## [BLOCKING]

1. **How the leader meets each icon was open.** Fixed: ADR 0093 has a row per icon. An open
   ring that does not turn lets the leader in only where the leader comes through its gap.
2. **`cover_order` is in `CONSUMER_ONLY`**, and a test refuses a name in both it and a group.
   Fixed: it leaves the list.
3. **The digest rule.** Without `DIGEST_OMITS_AT_DEFAULT` every theme's digests move. Fixed.

## [SHOULD-FIX]

4. **`style_groups.py` would pass 400 lines** with the pin fields. Fixed: `LetteringStyle`
   takes a module of its own.
5. **`pin_px` cannot state today's look**, which is a share of the type size with a floor.
   Fixed: a multiplier on the size and on the gap, 1 by default.
6. **A flag turned like a ring lies on its side.** Fixed: a flag stays upright, and facing
   chooses the side its cloth flies to.
7. **A basemap fetched in one style and painted in another** would ignore the second's
   order with nothing said. Fixed: said in `pipeline`, the field and the how-to.

## [CONSIDER]

8. Letting a theme set `PAINTED_AS` needs its own check across an `extends` chain, and
   `campus` has no pigment to fall back on. Left out, with the reason in ADR 0092.
