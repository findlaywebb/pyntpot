# Change the card's size or resolution

Make the map larger for a print, or smaller and quicker for a draft. Two fields of the
style's `card` group set the size: `display_px`, the card's display width in pixels, and
`supersample`, the multiple of that width the card is painted at. The saved image is their
product wide: 900 times 2, so 1800 pixels, by default.

**Before you start:** you need a track that `pyntpot map` already paints
([Map from the command line](map-from-the-command-line.md)).

## Steps

1. To change the display width alone, give `--size` the width in pixels. The saved image is
    twice that wide, because `supersample` stays at 2:

    ```bash
    pyntpot map route.gpx -o out/route.png --cache cache/ --contact you@example.org --size 1350
    ```

    `--size` sets `display_px` and takes precedence over a theme's. For the other field, or to
    keep the size with a look, write a theme.

2. Write a theme file that names the two fields. A theme overrides the fields it
    names and leaves the rest of the look alone. Save this as `large.yaml`:

    ```yaml
    card:
      display_px: 1350
      supersample: 2
    ```

    This card is 2700 pixels wide. For a quick draft use `display_px: 450` and
    `supersample: 1`, which is 450 pixels wide.

3. Pass the file to `--style`:

    ```bash
    pyntpot map route.gpx -o out/route.png --cache cache/ --contact you@example.org --style large.yaml
    ```

4. Wait for the plates to repaint. The card's size is part of what `paint` draws, so a new
    size paints new plates. Nothing is fetched again.

To change the size of a theme you already use, add the `card` group to that theme, or
write a theme that `extends` it ([Write a theme](write-a-theme.md)).

## In a script

Copy the style with the new size and pass the copy to every stage.
`examples/place_card.py` does it for its `--size` option:

<!-- from examples/place_card.py -->
```python
    style = base.with_fields(card={"display_px": size})
```

`Style` is frozen, so the stages need the copy `with_fields` returns. It takes any
fields of any groups, each group a table of its fields. Each value is held as you give it, so a
field that is itself a record takes the record: `lettering={"placement": PlacementStyle(wrap_cost=60.0)}`.

## Result

The saved image is `display_px` times `supersample` pixels wide. Line widths and type sizes are set in
display pixels. `supersample` therefore changes how many pixels a line or a letter gets and not how large it is
on the card, while a larger
`display_px` leaves the lines and the names the same size on a larger card, so they look
finer against it. A larger card costs time and memory roughly in step with its painted
pixels: [Time and memory](../reference/time-and-memory.md#by-card-size) has measurements
for six sizes.

![The east of the Ambleside map three times at one width, painted at display_px 450, 900 and 1350. At 450 the route and rivers are thick and the names are large and crowd each other. At 900 and 1350 the lines are finer and the names smaller each time, with more of the woods to be seen between them.](../images/how-to/card-sizes.webp)

*Painted by `examples/map_comparisons.py` (figure card-sizes). Each card is brought to one width here, and `supersample` is 1 in all three. Names take new seats as the room round them grows.*

Choose which field to change by what you want:

- More pixels for a print, the same look: raise `supersample`.
- A larger card with finer lines and smaller names against it: raise `display_px`.
- A fast draft: `supersample: 1`, the quickest way to check names and colours.

## When it goes wrong

- `pyntpot map: /home/you/maps/large.yaml:2: card.display_px: 0 is not 1 or more`: the
  value must be a whole number of 1 or more. The command prints the file, the line and
  the field, and exits with status 2 before it fetches anything.
- The run is killed or the machine runs out of memory: the card is too large for it. The
  default size peaks near 1 GB, and a card 3600 pixels wide near 3.4 GB. Lower
  `supersample` first.
- The map repainted everything although only the size changed: that is expected. Plates
  are painted for one size.
