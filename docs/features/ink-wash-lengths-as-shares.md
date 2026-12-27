# Give a wash's lengths as shares of the picture

GitHub issue: [#280](https://github.com/findlaywebb/pyntpot/issues/280)

**What exists today.** Every length a wash has is in render pixels: `rim_px` and `bleed_px` in
`WashOptions`, `gran_px` on the sheet, `gap_px` in `wash_cells`, `reach_px` in `charge`. The two
blurs in `soften`, 1.6 and 4.4 pixels, are constants. So the same picture asked for at another size
is another picture.

**What was found.** A square wash with a `rim_px` of 7, its rim measured as the share of the width
that is a tenth denser than the middle:

| Width in pixels | Rim, as a share of the width |
| --- | --- |
| 300 | 7.3% |
| 600 | 3.7% |
| 1200 | 1.8% |
| 2400 | 0.9% |

Every showpiece of spec 026 works out its width over the width it was designed at, and multiplies
its lengths by that. Even so a small copy is not the large one made smaller, because
nothing can scale the blurs in `soften`.

**What the feature would add.** One number that says how many pixels a unit of the design is, which
every length is multiplied by.

**Possible shape.** `Canvas` already keeps display pixels and render pixels apart by its scale.
`Sheet` could carry the same scale, 1.0 when not given, and `wash`, `wash_cells`, `charge`, `salt`
and `soften` multiply their lengths by it. Done when:

- a scale of 1.0 gives today's picture, byte for byte;
- a picture painted at twice the size and twice the scale, then halved, has the same rim width and
  the same softness of edge as the original, within a pixel;
- a showpiece needs its `k` only for its own shapes.

The noise fields are drawn a pixel at a time, so the grain itself would still differ between sizes.
