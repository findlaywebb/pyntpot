# Let a caller say how wet a sheet is

GitHub issue: [#279](https://github.com/findlaywebb/pyntpot/issues/279)

**What exists today.** `Sheet.wet` is a noise field in 0 to 1, drawn when the sheet is made. It
does two things to every wash. `soften` blurs a density where the field is high, lightly from 0 and
heavily from one half, so an edge is crisp in one place and soft in another. `settle` makes the
wash paler where the field is low (`WashOptions.uneven`). No setting reaches the field. A caller
who wants crisp edges all over has to change the array in place.

**What was found.** All ten showpieces of spec 026 do that: `examples/pictures/painting_kit.py` multiplies
the field by 0.3 to 0.6. At the field as it comes, petals, letters and the bands of an agate lose
their edges in patches. The workaround has a cost. Because `uneven` reads the same field, a drier
sheet is also a paler one, and the scripts lay more pigment to make up for it.

**What the feature would add.** A wetness given when the sheet is made, that moves where edges go
soft and leaves the strength of the wash alone.

**Possible shape.** `Sheet(..., damp=1.0)`, a multiplier in 0 to 1 that only `soften`
reads, with `uneven` still reading the field as it was drawn. Done when:

- 1.0 gives today's picture, byte for byte, and no golden moves;
- at 0 a wash keeps the edge its mask had, everywhere on the sheet;
- the mean density of a flat wash is the same at 0 as at 1;
- `Page.blank` in the painting kit passes it on and no longer changes an array.
