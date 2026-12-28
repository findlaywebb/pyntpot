# charts

::: pyntpot.charts
    options:
      show_root_heading: false
      members: false

## The chart

::: pyntpot.charts.Chart

::: pyntpot.charts.paint_chart

::: pyntpot.charts.chart_layers

::: pyntpot.charts.ChartLayers

## Where a value goes

::: pyntpot.charts.Panel

::: pyntpot.charts.Dial

::: pyntpot.charts.PanelLike

::: pyntpot.charts.Linear

::: pyntpot.charts.Log

::: pyntpot.charts.Categories

::: pyntpot.charts.Dates

::: pyntpot.charts.Measure

## Ruled parts

::: pyntpot.charts.Grid

::: pyntpot.charts.Axis

::: pyntpot.charts.Frame

::: pyntpot.charts.Spans

## Amounts

::: pyntpot.charts.Bars

::: pyntpot.charts.Curve

::: pyntpot.charts.Between

::: pyntpot.charts.FlowBand

::: pyntpot.charts.Tallies

::: pyntpot.charts.Wedges

::: pyntpot.charts.Coil

## Lines and shapes

::: pyntpot.charts.Lines

::: pyntpot.charts.Shapes

::: pyntpot.charts.ScaleBar

## Words

::: pyntpot.charts.Title

::: pyntpot.charts.Note

::: pyntpot.charts.Paragraph

::: pyntpot.charts.Key

## Manners

::: pyntpot.charts.COPPER_ENGRAVING

::: pyntpot.charts.LITHOGRAPH

::: pyntpot.charts.GOUACHE

::: pyntpot.charts.Manner

::: pyntpot.charts.Pens

::: pyntpot.charts.Colouring

::: pyntpot.charts.Faces

## What no part does

Draw it yourself in a `Drawn`, and put that in the list of parts with the others. Find its places with `Panel.at`, `Dial.at` or
`Dial.arc`, which give full-size pixels.

| To have | Give |
| --- | --- |
| One thing about a part changed | `part.drawn(manner)`, with `dataclasses.replace` on what comes back. Keep its `clear`, or a grid no longer stops at it |
| A plain rule for a border, and not an engraved one | `lines`: an `Inked` of the box's four sides, with a pen of your own |
| A broken line round a dial, such as the usual amount for each month | `lines`: an `Inked` of `Dial.arc`s, with `dash_px` |
| Strokes along a band, or a name on it | `lines` or `words`, between the two sides that `FlowBand.edges` gives for each stretch |
| A stripe in a stronger colour | `colours`: a `Coloured` of the stripe's outline, with a `strength` |
| A colour that is stronger in one place than another, such as the shade on a hill | `colours`: a `Coloured` with a `Tone` as its `strength` |
| A line that thickens as it goes | `lines`: an `Inked` with `widths`, by `hand="exact"` |
| A name spread along a river or a lake | `words`: a `Setting` for each letter, each with a short `path` of its own |
| Two paragraphs, one under the other | `Paragraph.drawn(manner).words[-1]` is the last row of the first; begin the second under its `anchor` |
| Folds, stains and age | `chart_layers` in place of `paint_chart`, and work on what `composited` gives |

## Under a part

::: pyntpot.charts.ChartPart

::: pyntpot.charts.Drawn

::: pyntpot.charts.Coloured

::: pyntpot.charts.Tone

::: pyntpot.charts.Striped

::: pyntpot.charts.Inked

::: pyntpot.charts.PenName
