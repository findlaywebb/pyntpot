# Lines and tints: the numbers

Read off scans of the plates and off our own at about **1,100 px wide**. Multiply by your width over 1,100. Letter sizes are not here: they are in `paint-a-picture`.

## Lines

| What | Width in px |
| --- | --- |
| Grid | 1.15 |
| Outline of a shape | 1.6 |
| Divisions inside it | about 0.7 |
| Border, heavy and fine | 4.6 and 1.3, with 3 to 4 of paper between; `engraved_border`'s own widths suit a plate 1,280 wide |
| Stripe of colour along a data line | about 4, anywhere from 2 to 6 within one line, straying about 2.5 from its hairline |

A graph with a dense grid, at 3,200 px wide, wants three strengths, or the grid drowns the data. Each is a `Pen.ruling` with its `ink` set:

| Line | Width in px | `ink` |
| --- | --- | --- |
| Finest, one for every ten minutes | 1.1 | 0.34 |
| Main, the hours and the stations | 1.6 | 0.66 |
| The data | 2.6 to 3.1 | 0.95 |

How whole a thin line is, read the same way off scans 1,280 px wide and off our own pen: the ink summed across the line, a pixel at a time along it. A gap is under half the line's mean ink, and bare is under a fifth.

| | Varies by | Gaps in 1,000 px | Longest | Bare in 1,000 px |
| --- | --- | --- | --- | --- |
| Playfair's grid, engraved | 0.18 | 15 | 11 | 1.5 |
| `Pen.ruling(1.15)` | 0.23 | 19 | 5 | 0 |
| The same with `skip=0.2` | 0.19 | 0 | | 0 |
| The same with `skip=0.1` | 0.16 | 0 | | 0 |

Pale gaps in `Pen.pencil`, each 1 to 8 px long, in 1,000 px of a level line: 1 at 1.4 px wide and a strength of 0.34, 0.1 at 2 px, none at a strength of 0.5.

Two cautions. The white of the Playfair scan has been clipped, which makes a pale place look barer than it is on the plate. And Minard's scale lines, lithographed, are whole on the only 800 px that could be read: three faint places in all.

## Colour

| What | Number |
| --- | --- |
| How far a fill misses its line | up to 5 px |
| Grain of a crayon tint | 1.1 to 1.3 px |
| Clouds in Nightingale's tint | 15 to 40 px across, of dots a pixel wide, thinning to one side |
| `tone` for her blue in `#6fa3b8` | 0.33 |

That last tint was measured against a 96 px square of her blue, at 1,280 px wide. The columns are what `tune-the-paint/scripts/measure_tone.py` prints:

| | Mean | 1 px | 2 px | 4 px | 8 px | 16 px | Even |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Nightingale | 191 | 16.7 | 2.1 | 1.3 | 0.9 | 0.9 | 0.11 |
| `tint` at 0.33 | 197 | 18.4 | 2.6 | 1.2 | 1.0 | 1.1 | 0.08 |
