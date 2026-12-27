# Paint light on dark paper

Draw a picture whose lights are the paint and whose dark is the paper: the Moon, a comet, a lamp in a
window, or white heightening on a brown sheet.

**Before you start:** work through [Paint a watercolour](../tutorials/paint-a-watercolour/index.md).
This guide shows what changes when the paper is dark; it does not teach `Sheet`, `wash` or
`composite` again.

## Which paint to use

A watercolour stains the paper and can only darken it. Two things show on a dark sheet:

| You want | Use | What it gives |
| --- | --- | --- |
| A soft or broken light: a glow, a cloud, a lit surface | `pastel` | Powder caught by the paper's tooth, with the dark left between the grains |
| A clean pale shape: a star, a line, a letter | `wash`, with a pigment that covers | Gouache, even and opaque |

Both want a body colour. `chinese_white`, `lead_white`, `titanium_white`, `naples_yellow`,
`blue_verditer` and `potters_pink` cover what is under them; [Pigments](../reference/pigments.md)
lists every pigment's transparency.

## Steps

1. Choose a paper from `PAPERS` and paint it. The same style goes to `composite` at the end:

    <!-- from examples/how_to_dark_paper.py -->
    ```python
        night = PAPERS["night"]
        sheet = Sheet(w=W, h=H, gran_px=4.0, seed=SEED, damp=0.0)
        paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), night)
    ```

    `buff`, `brown` and `blue_grey` are drawing papers, for chalk and white heightening. `night` and
    `black` are for the sky, and `cyanotype` is a blueprint's blue, for white alone. `damp=0.0` keeps
    every edge crisp, as opaque paint dries.

    ![Six squares of paper, each with a small chalk Moon over six strokes of pastel and six washes of gouache. The papers are buff, brown and grey blue above, and dark blue, black and bright blue below. The white is faint on the buff paper and strong on the dark ones.](../images/how-to/dark-paper-papers.webp)

    *Painted by `examples/how_to_dark_paper.py` (figure papers). The name of each paper is lettered under it.*

2. Work out how bright each pixel is, from 0 to 1, and give that to `pastel` as its pressure. Lay a soft
    ground first, rubbed with a finger, and then the lights over it, hardly rubbed:

    <!-- from examples/how_to_dark_paper.py -->
    ```python
        disc, light = moonlight(sheet, 0.56 * W, 0.47 * H, 0.31 * H)
        ground = pastel(disc, sheet, pressure=0.65 * light, rub=0.9, rub_angle=1.2, seed=1)
        lights = pastel(disc, sheet, pressure=np.clip(1.15 * light - 0.35, 0, 1), rub=0.2, seed=2)
    ```

    A light fades by coming apart into grains, so its shape belongs in `pressure`. A pressure of 0.15
    hides about a tenth of the paper, 0.3 over a third and 0.5 two thirds. Give each colour a `seed`
    of its own, or the thick places of one fall on those of the other.

3. Rub a glow in one direction. `rub_angle` is the way the finger went, in radians, with y down:

    <!-- from examples/how_to_dark_paper.py -->
    ```python
        everywhere = np.ones((H, W), np.float32)
        glow = np.clip(0.9 * blurred(disc * light, 0.12 * H), 0, 1)
        haze = pastel(everywhere, sheet, pressure=glow, rub=0.9, rub_angle=1.2, seed=3)
    ```

    One mark is rubbed one way. A fan, such as a comet's tail, takes a few marks with an angle each.

4. Add what is sharp last, as gouache:

    <!-- from examples/how_to_dark_paper.py -->
    ```python
        drops = spatter(w=W, h=H, count=150, size_px=(1.2, 3.6), seed=SEED) * (1 - disc)
        stars = wash(drops, sheet, body=0.85, pool=0.1, options=WashOptions(wobble=0.5, dry=1.0))
    ```

    For a thinner white, lower the density a long way. A body colour hides most of the paper by a
    density of 0.4.

5. Lay them on the paper. A finger carries powder over an edge, so multiply by the mask where a
    paper stencil would have been held:

    <!-- from examples/how_to_dark_paper.py -->
    ```python
        return composite(
            [
                laid(haze * (1 - disc), "blue_verditer"),
                laid(ground * disc, "lead_white"),
                laid(lights * disc, "chinese_white"),
                laid(stars, "titanium_white"),
            ],
            paper,
            night,
        )
    ```

    `laid` pairs a density with its pigment's colour and transparency. Leave the transparency out
    and the paint does not cover.

6. Run the whole script:

    ```bash
    uv run python examples/how_to_dark_paper.py out/
    ```

    It writes `out/dark-paper-moon.png`.

## Result

![A half Moon in white chalk on dark blue paper, lit from the right. Its right edge is clean and nearly white, and its left side comes apart into grains with the paper showing between them. A thin blue haze is smeared beside it, and a few white stars are scattered round.](../images/how-to/dark-paper-moon.webp)

*Painted by `examples/how_to_dark_paper.py` (figure moon), seed 9.* The Moon is a lit ball with a few soft dark
patches. It is not a map of the real one.

## When it goes wrong

- The white is grey and thin: the layer has no transparency, or the pigment is not a body colour.
  Pass `pigment(name).transparency` as the layer's third value.
- The light looks airbrushed: its shape is in the density and not in the pressure. Give the whole
  sheet as the cover and the light as `pressure`.
- It looks like flaking paint: one layer of chalk is doing all the work. Rub a ground in under it.
- `ValueError: pressure has a value over 1`: clip it with `np.clip(light, 0, 1)`.
- The paper is grey between the grains: `titanium_white` hides far more than the others at the same
  pressure. Use it for the brightest points only.
