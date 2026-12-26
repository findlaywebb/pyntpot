# Get another variation through the seeds

Paint the same route again and get a different map: the paper's grain falls in other places,
the washes settle another way and the names are written with a different hand. Every random
choice in a map comes from a seed in the style, so one style paints one map every time, and
a new seed is the way to a new one.

**Before you start:** you need a track you can already map, with
[`pyntpot map`](map-from-the-command-line.md) or a script that calls `fetch`, `paint`,
`letter` and `compose`.

## Which seed

Eight seed fields shape a map. This table says what moving each one redraws. It was found by
painting the theme preview's map twice, because it has a sea, with one seed moved by one each time, and comparing the
plates.

| Field | Default | Redraws |
| --- | --- | --- |
| `paper.sheet_seed` | 11 | The paper's grain, and with it the paper plate, the wash plate and the route's pen plate. The washes settle into the grain, so they change too. |
| `wash.bloom_seed` | 57 | The blooms in the washes: the wash plate only. |
| `wash.silhouette_deform_seed` | 73 | The wobble of the land cover's outlines: the wash plate only. |
| `wash.sea_variation_seed` | 73 | The paler and deeper patches of the sea: the wash plate only. A map with no sea does not change. |
| `wash.fluid_seed` | 41 | The pass that varies how the washes dry: the wash plate only, and the smallest change of the eight. |
| `brush.ink_seed` | 91 | The brush's ink: the wash plate and the route's pen plate. |
| `cover.dither_seed` | 23 | The wood dabs and the dither: the wash plate only. |
| `hand.label_seed` | 17 | How each name is written. The lettering only. |

The seeds do not change what the map holds: the route, the water, the roads and the woods are
where they were, painted another way. A seed that repaints a plate can move a
name, though, because the placer reads how dark the painting is under each seat it tries.
`hand.label_seed` repaints no plate, and moves nothing.

For a clearly different map move `paper.sheet_seed` and `hand.label_seed` together. To keep the
painting and have new handwriting, move `hand.label_seed` alone: it is a seed that only the
lettering reads, so the plates already in the cache are kept and
only the lettering is written again.

## Steps

1. Write a theme file that sets the seeds. Save this as `seed-12.yaml`:

    ```yaml
    paper:
      sheet_seed: 12
    hand:
      label_seed: 12
    ```

    Any whole number of 0 or more is a seed.

2. Pass the file to `--style`:

    ```bash
    pyntpot map route.gpx -o out/seed-12.png --cache cache/ --contact you@example.org --style seed-12.yaml
    ```

    Nothing is fetched again. The plates are painted for the new paper seed and written over
    the old ones for that track.

3. In a script, copy the style with the two groups changed and pass the copy to every stage:

    <!-- from examples/how_to_seeds.py -->
    ```python
    def with_seeds(style: Style, seed: int) -> Style:
        """Return the style with the paper's noise and the hand's writing drawn from `seed`."""
        return style.model_copy(
            update={
                "paper": replace(style.paper, sheet_seed=seed),
                "hand": replace(style.hand, label_seed=seed),
            }
        )
    ```

## Result

Run `examples/how_to_seeds.py` with your track, a cache directory, an output directory and a
contact:

```bash
uv run python examples/how_to_seeds.py route.gpx cache/ out/ you@example.org
```

It paints the map with seeds 1, 2 and 3 and writes `out/seed-1.png`, `out/seed-2.png` and
`out/seed-3.png`. Each is the same route on a differently grained sheet, lettered again. A name
can move from one to the next.

![The same stretch of the Ambleside map three times, with Rydal Water, Rydal and Pelter Bridge. The ragged edge of the land runs differently each time, the letters are shaped a little differently, the leader from Pelter Bridge is straight or curved, and with seed 3 Rydal sits lower, beside the river.](../images/how-to/seeds.webp)

*Painted by `examples/map_comparisons.py` (figure seeds), on a card 780 pixels wide. Look at the edge of the land, the washes and the leader, and at Rydal in the last.*

## When it goes wrong

- Two seeds give the same map: the field you moved is one that nothing in your map reads. A
  map with no sea ignores `wash.sea_variation_seed`.
- The change is hard to see: `wash.fluid_seed` is a faint one. Move `paper.sheet_seed` for a
  change you can see at a glance.
- A negative seed is refused with the field's name and `0 or more`: the seeds are not signed.
