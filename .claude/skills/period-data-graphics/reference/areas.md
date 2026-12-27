# Amounts as areas

From `examples/pictures/deaths_by_month.py`, 24 wedges on a `Dial` in the `LITHOGRAPH` manner. Pixels are at 3,480 wide.

## The form

- **Causes that add up go end to end.** `Wedges` measures every row from the centre, as Nightingale did. Laid over one another, 975 deaths a day would have hidden more than half of 1,793 and passed for a part of them. Say `Wedges(dial, [other, deaths], ..., stacked=True)`, the first at the centre, and give the amounts as they are: the sums are done for you, and the dial's `most` has to hold the largest. `deaths_by_month.py` was painted before there was a `stacked`, and gives sums.
- Put at the centre the cause that a reference line is about, so that both are measured from there.
- What stands outside is then a band and not a wedge, and is harder to judge. Set a `Key` wedge of a round amount beside it.
- Two years as one turn of 24 months put each month opposite itself a year later, and break no winter in two.

## Tone and lines

**On an area chart tone reads as number.** One tint laid over the whole dial tired across it, and 29,256 and 30,584 came out dark and pale. `Wedges` lays each by itself, all at one strength.

| What | How |
| --- | --- |
| The cause that is the subject | Each wedge its own tint, `#50627a` |
| The large quiet part | One tint for all of it, near the paper: `#bfb9a8` at a `strength` of 0.62. A tint a month cut it into slices of pie |
| Where two tints meet | The paler runs 5 px under the darker, a third of the rim at most. `Wedges` does it |
| A rim whose width is the number | `miss_px` 2 |
| A rim of 3 px | Lost without a line: rule the outer edge, and only that, in the tint's own colour |
| The reference line | It leads: 4 px, `dash_px=(17, 9)`, and bare paper, `#f4ecdc`, where it crosses the dark tint |
| Divisions | 1.3 px, grey. They stop short of the centre, every other one sooner, or 24 lines knot there |

The one tint, the outer edge, the reference line and the short divisions are the script's own, as `Coloured` and `Inked` in a `Drawn`. A stepped line round a dial is `dial.arc` for each step.

## Reading it back

Measure along rays, edge to edge: here 200 a wedge, on the blue less the red, after a blur of 5 px. Counting pixels by darkness gave 310 for 987, because a tint is uneven. Report every wedge and the worst, and which rims are too thin to measure: under 10 px here.

## A subject people grieve over

A plain title, no red, no ornament. Say what happened, without a why. Say on the plate how to read it, a paragraph a thing: what a wedge is, what its area is, what each tint is, what the line is.
