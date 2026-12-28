"""Charts engraved, ruled and coloured by hand, from a table of figures.

A `Chart` is a size, its parts, and the manner it is made in; `paint_chart` paints it and returns
an RGB array, and `chart_layers` gives `ChartLayers`, the same paint, ink and words before they are put
together, to add to. A chart is a value: nothing is drawn until it is painted, and one part goes on another
because of what it is made of (colour, then ink, then words) and not because of the order they are in.

A `Panel` is a box of the page with a measure across it and another up it, and a `Dial` is a centre and a radius for
what goes round. Both are `PanelLike`: they say where two values fall, which is all that a note asks. A measure is `Linear`, `Log`, `Categories` or `Dates`, or anything with the methods of a `Measure`.
`Panel.at` and `Panel.read` go from values to places and back, so whatever a part does not do can be drawn
in the same measures.

Each part takes the panel or the dial it is on first. Ruled: `Grid`, `Axis`, `Frame` and `Spans`. Amounts:
`Bars`, `Curve`, `Between`, `FlowBand`, `Tallies`, `Wedges` and `Coil`. What runs any way over a panel, as trains on a
graph or a coast under a map: `Lines`, `Shapes` and a `ScaleBar`. Words: `Title`, `Note`, `Paragraph`, and a `Key`.

A manner is what a plate is made with. `COPPER_ENGRAVING`, `LITHOGRAPH` and `GOUACHE` are ready made; a `Manner` is
its paper, `Pens`, `Colouring`, `Faces` and pots of colour, and `dataclasses.replace` changes any of them.

Under a part: a `ChartPart` is anything that gives `Drawn`, which is `Coloured` shapes (as strong all over, or as a `Tone` says), `Striped` lines, `Inked` lines
with a `PenName` or a pen of their own, and settings for the hand. `Drawn` is a part itself, so what only one picture
needs is drawn in place.

What it promises: a line passes within 3 full-size pixels of its values; a bar's end, a band's width and
a coil's length are its amount's; and a part refuses a table it cannot show and says which row. What it does not do: read
a file, sum or bin a table, choose a measure's ends, or move words that meet. It knows nothing of a route map:
`Panel.of_map` takes a box in degrees, and coastlines are arrays.
"""

from pyntpot.charts.band_part import FlowBand
from pyntpot.charts.bar_parts import Bars
from pyntpot.charts.coil_part import Coil
from pyntpot.charts.dates import Dates
from pyntpot.charts.drawn import ChartPart, Coloured, Drawn, Inked, PenName, Striped, Tone
from pyntpot.charts.key_part import Key
from pyntpot.charts.line_parts import Between, Curve
from pyntpot.charts.lines_and_shapes import Lines, ScaleBar, Shapes
from pyntpot.charts.manner import Colouring, Faces, Manner, Pens
from pyntpot.charts.measures import Categories, Linear, Log, Measure
from pyntpot.charts.painting import Chart, ChartLayers, chart_layers, paint_chart
from pyntpot.charts.places import Dial, Panel, PanelLike
from pyntpot.charts.ready_manners import COPPER_ENGRAVING, GOUACHE, LITHOGRAPH
from pyntpot.charts.ruled_parts import Axis, Frame, Grid
from pyntpot.charts.span_part import Spans
from pyntpot.charts.tally_part import Tallies
from pyntpot.charts.wedge_part import Wedges
from pyntpot.charts.word_parts import Note, Paragraph, Title

__all__: list[str] = [
    "COPPER_ENGRAVING",
    "GOUACHE",
    "LITHOGRAPH",
    "Axis",
    "Bars",
    "Between",
    "Categories",
    "Chart",
    "ChartLayers",
    "ChartPart",
    "Coil",
    "Coloured",
    "Colouring",
    "Curve",
    "Dates",
    "Dial",
    "Drawn",
    "Faces",
    "FlowBand",
    "Frame",
    "Grid",
    "Inked",
    "Key",
    "Linear",
    "Lines",
    "Log",
    "Manner",
    "Measure",
    "Note",
    "Panel",
    "PanelLike",
    "Paragraph",
    "PenName",
    "Pens",
    "ScaleBar",
    "Shapes",
    "Spans",
    "Striped",
    "Tallies",
    "Title",
    "Tone",
    "Wedges",
    "chart_layers",
    "paint_chart",
]
