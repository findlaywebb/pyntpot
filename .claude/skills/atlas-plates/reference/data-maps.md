# A figure for every country

From `carbon_in_electricity.py` (steps, after Walker), `where_refugees_live.py` (bands, after Minard) and `people_in_circles.py` (circles, after Playfair). The helpers are `statistical_map_kit.py` and `branching_bands_kit.py`. All are in `examples/pictures/`. A map of a town or a lake, and bands along one journey, are in `period-data-graphics/reference/maps.md`.

## Countries in steps

- **Make the steps differ in pattern as well as tone**: a flat tint, then rules one way, then both ways. Two reds side by side are hard to match to a key; two patterns are not.
- **Lay the key's boxes in the same call as the countries**, or they are another print. `atlas.StepsKey` does.
- **Test for one tone from west to east.** A crayon's tint pales across its shape, and when the shape is the whole page a country reads a step off. `atlas.Shaded` is laid evenly; a tint of your own has to have the drift divided out, as `ruled_tint` does.
- **Read it back against the key**: the mean colour of each country, off its edges and off all ink and lettering, and the nearest box. There: 100 of 100. With ink left in the samples, true countries read as wrong.
- **Letter the figure** where a reader will want it. `roomiest` finds the place. Scrape the tint away round the letters.

## Bands that share a trunk

- `atlas.Flows` draws each pair by itself. For bands that leave together and part, use `BandTree` in `branching_bands_kit.py`: a trunk as wide as all that go by it, and ways chosen by hand.
- **Every band must end clear of its neighbours.** Poland's 977,000 had the right width and could not be seen: it ended beside Germany's band, as a step of about 7 px where 20 was due. Fork earlier, or turn the end away.
- **Read a width near the band's own end**, outline to outline. Inside a join one side has no line.
- **When a reading is off, paint once without the lettering** before you blame it. Britain's then came right. Poland's was still a fault of the band.

## Circles

- `atlas.Discs` with `apart=True` moves them until none touches. A second date goes inside as a darker core: say in the note which figure belongs to which.
- **A name goes in its circle, else beside it, else on bare paper with a hairline to it**, up to about 110 px at 2,800 wide. No line crosses a circle, a name or another line. Leave the crowd unnamed and say how many: 62 of 174 there.
- A title's box keeps names off paper that it does not use. Give its wide rows one box and its narrow ones another.

## A name belongs to its nearest mark

- **Measure from each name to its own band and to the nearest other.** Five of eighteen were nearer to another country's band, and looking had found one of them. Ask for 6 px more at the least, and twice the distance where there is room.
- When no place will do, move the band's end, put its figure on the other side, or break the name into more rows. Then measure again.

## An inset

- Draw it with the same functions on a second `MapPanel`, and cut the first map's lines at its box: `cut_out` in `statistical_map_kit.py`. Say the scale: "at three times the scale".
- Mask the first map's countries under the inset before you read colours back.

## Whom and what it leaves out

- On the plate, if a reader would be misled without it: who is not counted, what a band is not (a journey, a road), the share that is drawn, the year a series ends.
- Look in the source's own lists for how it divides disputed ground, so that each figure lies on the land it counts. What you could not confirm goes to whoever asked for the map, not on the sheet.
- Work out every sentence from the table. "Nearly two in three" is 63 to 66 per cent, by how people of unknown origin are counted.
