# Find out why a name sits where it does, and move it

See what each place on the map would have cost a name, then change a price in your theme so
that the name goes somewhere better.

**Before you start:** you need a map you can paint from the command line, as in
[Map from the command line](map-from-the-command-line.md), with a cache that already holds its
data, and a theme file of your own, as in [Write a theme](write-a-theme.md).

## Steps

1. Paint the map with its placement report:

   ```bash
   uv run pyntpot map route.gpx -o before.png --cache cache/ --contact you@example.org --style mine.yaml --offline --placement-report
   ```

   It writes two files beside the map. `before.placement.png` draws the seat each name took in
   blue and the next best three in orange, with what each cost. `before.placement.json` gives
   the cost term by term.

2. Find the name in the JSON file and read its `seat` and its `runners_up`. The largest numbers
   in `costs` are what decided it: a `road` of 90 says a road runs under the name, a `route`
   that the route passes close, a `wrap` that the name is broken over two lines.

3. Change the price behind that term in your theme. For fewer names broken over two lines, make
   a break dearer:

   ```yaml
   extends: default
   lettering:
     placement:
       wrap_cost: 60.0
   ```

   [Style fields](../reference/style-fields.md) lists every price and its default.

4. Paint it again as `after.png`, and compare the two:

   ```bash
   uv run pyntpot placement compare before.png after.png -o moved.png
   ```

## Result

The command lists each name that moved and the map's metrics before and after, and `moved.png`
shows each of them on both maps, side by side. The plates are not repainted: only the lettering
runs again.

## When it goes wrong

- A name lies across many roads and stays there: a name across six or more is tried further out by
  itself, and `chosen_by` says `spread` when it moved. It stays when no seat in reach is across
  fewer than half as many roads with a leader as clear as the one it has. Raise
  `leader_far_rail_px` to let it look further.
- Another name moved as well: names are seated one at a time and each keeps clear of those
  before it, so one that moves makes room or takes it. Read that name's report too.
- `no name moved`: the change was too small to make another seat the cheapest. Compare the cost
  of the seat with the first of its `runners_up` to see how much it takes.
- `error: the cards differ in size`: the two maps were painted at different widths. Paint both
  with the same `--size`.
