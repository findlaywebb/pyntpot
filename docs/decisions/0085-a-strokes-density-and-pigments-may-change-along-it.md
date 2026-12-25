# 0085 — A stroke's density and pigments may change along it

Status: accepted

Issue: #171. It amends ADR 0068: `pyntpot.ink` gains `stamp_along`, `Along`,
`pigment_densities` and `ink_aux`. Nothing is removed or renamed, and no pixel moves.

## Context

`stamp` varied one thing along a stroke, its width (`wprof`). A stroke that runs paler or
changes colour had to be cut up: the spirograph in `examples/curves.py` stamps 16 pieces,
each with a tip of its own, and the joins show as breaks in the line.

The feature note proposed a `dprof` keyword on `stamp`. `stamp` already takes six
arguments, the lint budget's limit (`max-args = 6`), and a colour profile would be one more.

## Decision

1. `Along(width=, density=, mix=)` holds what changes along one stroke. It is a frozen,
   keyword-only value type, as `WashOptions` is for a wash, and every field is inert when it
   is not given.
2. `stamp_along(acc, pts, b, rng, along, aux=None)` stamps a stroke with it. `stamp` is
   unchanged, signature and pixels, and is `stamp_along` with `Along(width=wprof)`.
3. `density` multiplies the ink each stamp adds, before the reservoir and the break texture
   are weighed by it, so the ratios the paper gate reads hold. The set-down blot takes the
   profile's first value. It is a multiplier on the ink, not on the finished density: the
   accumulator saturates (`1 - exp(-acc)`), so half the ink is more than half the density
   where the brush is loaded.
4. `mix` is each pigment's share along the stroke, `(samples, pigments)`. Each pigment's
   share of the ink is laid into an accumulator of its own, opened by
   `ink_aux(shape, brush, pigments=n)`. Each row is scaled to sum to one, so how much ink is
   laid is `density`'s alone to say.
5. `pigment_densities(dens, aux, brush)` shares one density out among the pigments, as the
   ink at each pixel was, into one density a `PigmentLayer` each. They sum to the density
   that was split. The shares are read through the brush's own bleed, because the bleed
   carries density past the paper the bristles touched. `PigmentLayer` still holds one
   pigment.
6. `ink_aux` becomes public. `stamp` and `ink_density` already took its result, and a mix
   cannot be kept without it.
7. A profile that is negative, not finite or the wrong shape raises `ValueError` before
   anything is laid or drawn. `width` keeps `wprof`'s behaviour, which checks nothing.

## Rejected

- **`dprof` on `stamp`**: a seventh argument, and a `noqa` in `src` would be the first.
- **Replacing `wprof` with `Along` on `stamp`**: one entry point instead of two, but it
  breaks every caller that tapers a stroke, for no gain to them.
- **One number a pixel, the mean place along a blend**: where a stroke's first pigment
  crosses its last, the mean is a pigment neither of them laid.
- **Stamping the stroke twice with complementary densities**: loaded ink saturates, so both
  layers are near full strength through most of the blend, and the tip is stamped twice.

## Consequences

- A blend needs no cutting: the spirograph can be one stroke.
- A mix costs one more deposit and one more accumulator per pigment.
- The map painter's ink pad takes no density and no mix; no line class asks for one.
