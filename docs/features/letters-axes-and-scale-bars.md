# Draw axes, ticks and scale bars

GitHub issue: [#283](https://github.com/findlaywebb/pyntpot/issues/283)

**What exists today.** `ink_lines` draws strokes and `write_over` writes settings. Nothing puts the
two together for a chart: a ruled line with ticks on it, and a label at each tick.

**What was found.** Four of the showpieces of spec 026 plot data, and each works its furniture out
by hand: months along the top and hours down the side (`dark_hours.py`), bar numbers
(`prelude.py`), a kilometre bar (`hachures.py`), and months round a disc (`star_chart.py`). The
sums are the same each time: where a value falls, how far its tick reaches, how far off its label
sits, and how it is aligned. The offsets that make a label sit level with its tick depend on the
type size, and each script found its own by eye.

**What the feature would add.** A hand-drawn axis from a list of positions and labels, straight or
along any path.

**Possible shape.** In `letters`, since it needs both layers: `axis(ticks, along, size=, side=)`,
where `ticks` holds pairs of a distance along the path and a label. It returns the strokes for
`ink_lines` and the settings for `write_over`, and paints nothing itself, so the caller picks the
nib and the ink. A scale bar is an axis with two ticks and one label between them. Done when the
four scripts use it and their labels stay within two pixels of where they are.
