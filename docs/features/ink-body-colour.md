# Add a white and pale body colours to the pigments

GitHub issue: [#281](https://github.com/findlaywebb/pyntpot/issues/281)

**What exists today.** `composite` can lay light over dark. A pigment layer's third number is what
the paint shows over black as a share of what it shows over white, and near 1 the paint covers. No
named pigment is anywhere near that: the highest of them is 0.30 (`relief`), and the highest
painter's pigment is `yellow_ochre` at 0.24. A caller has to pass a bare colour and pick the number.

**What was found.** The star chart of spec 026 draws its figures and its grid in pale paint on a
night sky. Two things made that hard to come to:

- The field is called `transparency`, and 1 is the opaque end.
- Paint that covers does so when it is very thin. Over the night a density of 0.03 already hides a
  fifth of what is under it and 0.12 hides half, so densities that suit a wash give solid lines. The
  chart uses 0.025 and 0.13.

**What the feature would add.** Named body colours, such as Chinese white and a warm white, that a
script asks for as it does any other tube, and a passage in the glazing guide on painting light
over dark.

**Possible shape.** Two or three rows in the painter's table with a transparency of 0.95, each with
a source for its Colour Index code, as the other rows have. Then `pigment("chinese_white")` works
in a script, a theme and the colour sheet. Done when the star chart takes its pale paints from the
table, and the guide shows one figure of the same white at four densities over a dark wash.
