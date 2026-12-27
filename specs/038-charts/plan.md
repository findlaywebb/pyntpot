# 038: plan

## Shape

`pyntpot.charts`, beside `maps`: `maps | charts -> letters -> ink`. One seam: a part knows its data and its geometry and nothing of paint; a manner
knows how things are laid and nothing of data; `painting` puts them together on a sheet.

```python
class Measure(Protocol):                     # Linear, Log, Dates, Categories
    def share(self, values) -> np.ndarray: ...   # 0 at the first, 1 at the last
    def value(self, shares) -> np.ndarray: ...
    def ticks(self, about: int = 8) -> tuple: ...
    def text(self, value) -> str: ...

@dataclass(frozen=True)
class Panel:  box; across: Measure; up: Measure = Linear(0, 1)
    def at(self, across, up) -> np.ndarray       # (n, 2) full-size pixels
    def read(self, points) -> tuple[np.ndarray, np.ndarray]

@dataclass(frozen=True)
class Dial:   centre; radius; most = 1.0; start_deg = -90; sweep_deg = 360
    def at(self, turn, amount), read(points), radius_of(amount)   # the area is the amount

class ChartPart(Protocol):
    def drawn(self, manner: Manner) -> Drawn: ...

@dataclass(frozen=True)
class Drawn:  tints: tuple[Tint, ...]; lines: tuple[Inked, ...]; words: tuple[Setting, ...]; borders
    # a Tint is outlines and a colour; an Inked is lines and which of the manner's pens;
    # a Drawn is itself a part, so a caller adds shapes, lines or words of their own as one.

@dataclass(frozen=True, kw_only=True)
class Manner: paper, black, pens: Pens(hair, fine, outline, heavy), colouring: Colouring(kind, body, miss_px),
    faces: Faces(title, words, figures), type_px, hand: Looseness, slack_px, inking, damp, plate_mark, stray_px (derived)

@dataclass(frozen=True)
class Chart:  size, parts, title = "", note = "", manner = COPPER_ENGRAVING

def paint_chart(chart, *, scale=1.0, seed=0) -> np.ndarray
def chart_layers(chart, *, scale=1.0, seed=0) -> ChartLayers      # sheet, paper, colour, ink, words; .composited()
```

The second set of parts, and what each number is, by the names they have now. `tests/architecture/public_surface.txt` has every signature whole:

```python
Between(one: Curve, other: Curve | float, colour=None, other_colour=None)    # compared in pixels, so two panels may share a box
Wedges(on: Dial, amounts, colours=None, names=(), by="area" | "angle")       # one row of amounts a cause; each cause shows only past the next smaller
FlowBand(on: Panel, path, amounts, px_each, colour=None, figures=False)      # n - 1 amounts, one a stretch, or n, the last not read
Tallies(on: Panel, at, counts, away=-90, each=1, long_px=22, thick_px=5)      # one bar for each of a count, stacked away from the shore or the street
Coil(centre, radius, amounts, px_each, thick_px=26, gap_px=8, colours=None)  # a length and not an area, so it has a centre of its own and no Dial
Dabs(on: Panel, across, up, amounts, colours)                                # not built: one dab a cell, its colour between the first and the last
Key(part, amount, text, at)                                                  # one sample at the part's own scale, for what has no axis
Dial.at(turn, amount)                                                        # a turn is a share of the sweep, 0 to 1, clockwise from start_deg
Bars(on, at, amounts, wide=None, foot=None, colour=None)                     # wide=None runs to the next row, and the last row only closes
Note(on, text, to=(across, up), off=(dx, dy))                                # `to` is data and `off` is pixels; Title alone is placed in the page's pixels
```

`Linear.every(50)` is the multiples of 50 on the side. None or NaN is a gap in a line and no bar; a missing foot is the panel's. A value off a panel, a
column of another length and bars that overlap are errors that name the part, the row, the value and the limit.

Decisions that differ from the brief, with the reason:

- **A chart is a value and two functions read it**, where one function would take eight arguments (the gate allows six). `replace(chart, manner=LITHOGRAPH)` is the same chart on stone.
- **A part takes its panel first**, so that a list of parts has one type, a part on the wrong kind of place is a type error, and a chart of two panels is one list.
- **`Drawn` is itself a part.** It is the way under the interface before paint, as `ChartLayers` is after it.
- **The grid gives way.** Every hairline is cut where a solid shape stands and round every word, by the painter, so no part has to know of another.

## Files

As planned. As built there is no `round_parts.py` and no `dab_part.py`: the wedges, the coil, the spans and the key have a file each (`wedge_part.py`,
`coil_part.py`, `span_part.py`, `key_part.py`), and there are also `lines_and_shapes.py`, `page_words.py`, `ruled_letters.py`, `shading.py`, `brushing.py`,
`clipping.py`, `unevenness.py` and `table_checks.py`. The short example is `examples/how_to_chart_from_a_table.py`.

New: `src/pyntpot/charts/`: `__init__.py`, `measures.py`, `dates.py`, `places.py`, `drawn.py`, `manner.py`, `ready_manners.py`, `ruled_parts.py` (Grid, Axis, Frame),
`line_parts.py` (Curve, Between), `bar_parts.py` (Bars, Spans), `word_parts.py` (Note, Title), `round_parts.py` (Wedges, Coil), `band_part.py`, `tally_part.py`,
`dab_part.py`, `colour_laying.py`, `giving_way.py`, `plate_mark.py`, `painting.py`. Tests: `tests/unit/charts/`, one file a module. `examples/how_to_chart_in_thirty_lines.py`, `examples/wheat_from_a_table.py`.

Touched: `pyproject.toml` (the layers contract, the forbidden one), `BOUNDARIES.md`, `tests/architecture/` (the package lists), `tests/unit/test_public_api.py`,
`public_surface.txt`, `docs/architecture.md`, `docs/reference/`, `GLOSSARY.md`, `docs/how-to/draw-a-chart-by-hand.md`, `mkdocs.yml`, the skill `period-data-graphics`.

Left alone: `ink`, `letters`, `maps`, `examples/pictures/`, every golden, pin and docs image.

## Tests

Exact and small: a value's pixel; the inverse; ticks; a bar's four corners; a wedge's area; a band's width; a coil's length; a tally's count; which colour lies between
two lines; the order of the layers; a grid line that stops at a bar; a value read back off a painted line within `stray_px`; a proof against the print brought down;
one pinned small plate a manner.

## Order

1. Measures, places. 2. Drawn, manner, Grid, Axis, Frame, Curve, Between, Bars, Spans, Note, Title, the painter, two manners: the first version. 3. Dial, Wedges, FlowBand, Tallies,
Coil, Dabs, one commit each, and the other manners. 4. ADR, docs, glossary, the port. 5. Mutation test.
