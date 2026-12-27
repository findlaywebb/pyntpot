# 0117 — Charts by hand

Status: accepted

Follows spec 038. Amends 0010, 0026 and 0068.

## Context

The gallery's historical charts were each painted by a script of its own over a kit of drawing functions, 250 to 370 lines a picture.
The scripts agree on more than they differ in: values go to places through a small class each wrote for itself, colour is laid before ink and ink
before words, a grid stops at a bar and round a word, one colour is kept off another, a leader stops short of what it points at. Somebody with
a table of figures had to learn all of that before the first line was drawn.

## Decision

- **A package beside `maps`, `pyntpot.charts`.** The layering is `maps | charts -> letters -> ink`. A chart needs no provider, cache or
  projection and a route map needs no axis, so neither imports the other. It adds no dependency.
- **A chart is a value.** `Chart(size, parts, title, note, credit, manner)` is a frozen record, and `paint_chart` and `chart_layers` are the only two functions. The
  order of the parts says nothing about what goes over what: colour goes under ink and ink under words, whatever they belong to.
- **A part takes its panel first.** `Bars(panel, years, prices)` and not `panel.bars(...)`, so that a part from outside the package is used just as
  one from inside it. There is no figure, no current axes and no state.
- **There is one seam.** A part has one method, `drawn(manner)`, which returns `Drawn`: shapes with a colour, lines with a pen, settings, and ground to be left clear. Only
  `painting.py` and what it calls lay paint. Eighteen parts have that method, so `ChartPart` is a protocol. `Drawn` is a part itself, so a picture's own drawing goes in the
  list with the rest, and the same rules (the grid gives way, colour keeps off colour) hold for it.
- **A manner is data.** Paper, four pens, how colour goes on, faces and pots, in one frozen record; three are ready made, `COPPER_ENGRAVING`, `LITHOGRAPH` and `GOUACHE`,
  and `dataclasses.replace` makes a fourth. A chart moves from one to another by one word.
- **Colours have an order, so a chart needs none named.** A part with no colour takes the manner's first pot that no part before it used.
- **A part refuses what it cannot show.** It says which row is wrong and what would do: a value that is missing, an amount past the dial, a coil that does not fit, with the
  largest `px_each` that does. A bar's end, a band's width and a coil's length are exact; the hand strays along them, by under 3 full-size pixels.
- **No row is dropped without a word.** What says where a row stands may not be missing, and a bar too narrow to be drawn, half a pixel or less, is refused
  and not left out. A missing amount is a gap. Three things look like faults in a table and are not, so they are drawn or told of: a value of a `Curve` that
  stands alone is a small ring, a span with no end still runs and is open at the panel's edge, and the figure in the last row of `Bars` with no `wide`, which only
  closes the bar before it as in Playfair's own table, is named in a warning in the log. What lies wholly off the page is named there too, and so are
  `Lines` and `Shapes` that are all off their panel, since a coast is often larger than its map. A place in `Tallies` off the panel is refused, as a value of any
  other table is. A name by angle whose amount is 0 has nowhere to stand, and is in the log. An empty table is refused. A `ScaleBar` is for a `Linear` measure only,
  and no longer than its panel.
- **`Dates` takes no numbers.** A column of years held as numbers would be counted in days from 1970, and drawn in 1975 without complaint. A year is `"1910"`.
- **The parts are named for what is on the page**, and by what a stranger would guess. `FlowBand`, because beside `Bars` a `Band` was read as a bar and
  elsewhere it is a margin of error. `Curve` and not a line, since
  `pyntpot.maps` has a `Line`, and a public name is one thing in the whole package. `Lines` is many of them, running any way, as trains
  do on a graph, and `Shapes` any outlines filled, since an area is a kind of chart. `measure` and not scale, because `scale` is
  how large a proof is.
- **A chart's script may import the package whole**, `from pyntpot import charts`, and say `charts.Panel`. A chart uses a dozen of the names, and the first script that listed
  them was 14 lines longer for it. The examples' import test allows it for this package, unrenamed, and checks each name said that way against `__all__`.
- **What one picture needs stays with the picture.** The crayon laid along Minard's march, a coastline's hachures and a torn board are in the kits. What any chart needs is here.

- **What two painters wrote by hand became an option of the part, and changes nothing when it is left out.** `Wedges(stacked=True)` lays causes end to end, so that
  each tint's own area is its number, where Nightingale's measures every one from the centre. `Tallies` takes `names`, a line to a pile that stands off (`led`) and bars with
  `square_ends`. `Shapes(lined=8)` has water-lines. A new part would have been a second way to say the same thing.

## What was found on the way

- Two washes of colour over one another go to mud, so where two parts' colours meet, the second is cut to the first's edge, and a stripe's place is kept for it before the shapes are laid.
- A crayon tires as it goes. On wedges laid as one tint two equal wedges came out dark and pale, which reads as two numbers. Each is laid by itself.
- Small capitals ruled in the width of the small letters they replace run together. They are made lower first, to 0.86 of their height, and then let run a little wide.
- A plate mark is drawn as a shaded line and not with `emboss`, which needs a relief for the whole sheet.

- A bar over about 5 pixels thick drawn as one stroke has round ends, and a row of them looks like beads. Three pulls of a narrow pen, each stopped half its own width short, make a
  bar as long as it was asked to be, with square ends.
- A key's wedge was kept to a quarter turn, which made it three quarters of its size beside a dial of three. It has the dial's own angle now, however wide. By
  angle no one size stands for an amount, so there `Key` refuses.
- What is dropped is dropped aloud. A gap in a coast, a place with no longitude or a row that is short is refused by its number, a remainder of any size has its bar, and where two
  causes in a wedge are equal the log names the one that is not seen.
- A lake cut off by the edge of a map has no shore there, so the distance that water-lines follow is taken from the whole lake and cut afterwards.

## Alternatives

- **A figure with methods**, `chart.bars(...)`. Shorter by a word a line, and closed: a part of one's own would be called another way.
- **A grammar of graphics**, a table and mappings from columns. It sums and bins on its own, and a picture that is to be read has to be told exactly what to show. A caller passes
  columns; where they come from is not asked.
- **A renderer for an existing plotting library.** It would hand over paths with the reason for them gone, and what gives way to what is most of what makes a plate look drawn.

## Consequences

- No golden, pinned hash or docs image moves, and the gallery's own scripts are as they were. Five docs images are new, `chart-from-a-table-*.webp`, for the how-to.
- 42 names are public, and each is pinned.
- Words that meet are not moved. A chart with crowded names is set by hand, with `off` on a note and `Drawn`.
