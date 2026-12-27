# Say in a chart what its pictures still draw by hand

GitHub issue: [#291](https://github.com/findlaywebb/pyntpot/issues/291)

**What exists today.** `pyntpot.charts` paints a chart from a list of parts. Where a part cannot say something, a
picture hands the painter a `Drawn` of its own: lines, shapes and settings made in its script.

**What the gallery's charts made for themselves.** Each line is something at least one finished picture wrote in
its own script, with the script to read.

- *Lines and names on a map* (`electricity_by_cable.py`, `windermere_overflows.py`). A coast that stops at a band and at
  a name, each with a margin of its own: `gives_way` has one margin, 0.55 of the type size, which is 34 pixels beside a
  country's name. A name or a figure at a place along a band, or beside it. A size and a nudge for one name of many. A name
  spread along a lake. The box a setting fills, with what hangs below its line: `measure_setting` gives no box.
- *Names that meet.* Nothing moves a name off another name, a pile or a band, and nothing says that they meet.
- *One part of a map enlarged.*
- *Wedges* (`deaths_by_month.py`): a stepped line round a dial, month lines that stop short of the middle, one
  crayon tint across every wedge of a cause, a key edged as its wedges are.
- *Tints*: strokes of the crayon along a band, and the strength of a `Striped`.
- *Words*: a ruled table of figures, a title of two sizes on one line, a column of paragraphs, the unit after a scale
  bar's last figure.
- *The sheet*: folds and age in a manner, and a frame that is not engraved. The pens of `LITHOGRAPH` skip a little more often
  than the lines on a print by Minard.

**Possible shape.** The first group is worth the most, because every map wants it. A margin on `gives_way`, and a
`Label(panel, text, along=, at=, side=)` that takes a band or a line, would have replaced the longest functions in both
scripts. The rule of three holds for the rest: add one when a third picture writes it.
