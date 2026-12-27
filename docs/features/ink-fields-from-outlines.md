# Build masks and fields from outlines

GitHub issue: [#282](https://github.com/findlaywebb/pyntpot/issues/282)

**What exists today.** `wash` takes a coverage mask, and since ADR 0106 its strength may be a field.
`Hand.cover` makes a mask from letters and `spatter` makes one from drops. For any other shape the
caller brings the array. The engine has the parts inside it (`blur`, `smoothstep` and
`chamfer_distance` in `ink.noise`), but none is public.

**What was found.** `examples/pictures/painting_kit.py` had to write them again for the showpieces of spec
026. Of the ten pictures:

- 8 use a blur;
- 7 use an eased ramp between two values;
- 4 fill outlines, at three times the size and then averaged, for a smooth edge;
- 2 use the distance from an outline.

**What the feature would add.** A short public set of functions that turn outlines into the arrays
the marks take, so that a first picture needs no other drawing library.

**Possible shape.** A module `ink.fields` with four functions: `fill(outlines, w=, h=)` for a
smooth-edged mask with even-odd holes, `distance(mask)` in pixels, `blur(field, radius_px=)` and
`ramp(field, low, high)`. The last three are thin fronts on what `ink.noise` has. Done when the
painting kit imports all four rather than defining them, and the ten showpieces look as they did.
