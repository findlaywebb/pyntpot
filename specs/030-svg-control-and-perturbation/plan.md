# 030: plan

Revision 2, after the plan review ("Review findings" below). `ink` only, but for one option on the `maps` command. ADR 0113.

## What the prototype showed

In scratch, on `fell.svg` and an 84-path butterfly at 1320 by 920:

- One displacement field, a pure function of place and seed, serves sway, tremor and warp. It
  keeps a ring closed with no special case, and costs 23 ms for 40,000 points.
- Redrawing the fill and the stroke of one shape by *different* settings is what makes colour
  miss its line. No code for missing is needed.
- Neighbours redrawn alone leave slivers of paper and double lines. Cutting rings where they meet
  and redrawing each stretch once removes both.
- `vary` suits things that stand apart. On cells that touch, it lets one slide over the next: those
  want `warp` and `share_edges`. The docs must say so.
- Shared edges hold exactly. On a five by five mosaic with an island the redrawn masks sum to 1 at every
  pixel inside; redrawn apart they sum to anything from 0 to 3.
- A mask traced to rings and filled again differs by 4 levels of 255 on its edge pixels when simplified
  to 0.1 pixels, and by 13 at 0.25. A trace of 1200 by 1000 takes 0.1 s.
- `paint_drawing` washes the whole sheet for each shape: 10 s for the butterfly. Washing each
  shape in its own window and merging layers by pigment takes 4 s, with more pigments.
- The thinnest stroke of the brush sheet is about 2.5 pixels wide, too heavy for hatching. That is
  `Pen`'s to mend (spec 029); the recipe's hatching takes it when it lands.

## Slices, in order, each landing green

A redrawing; B `placed`, `select`, `Shape.from_points`; C the Python recipe. These three are merged
together, for the picture agents. Then D the reader, F `from_mask` and `write_svg`, E TOML, the
command, the example and its page. 029's `lines` waits on A. Nothing here waits on 029: until its
`stipple`, `dashes` and `Pen` land, `"stipple"` is not a kind of fill, a dashed line is read and
refused by the painters, and `Handling.brush` takes no `Pen`. Each is added when it lands, and none is
written here.

## Review findings

1. Copies are things of their own: `placed` renumbers the groups its shapes are in, and `group=` puts
   ungrouped shapes in one. Criterion 6 is tested through `paint_by_recipe`.
2. `write_svg` quotes every attribute. It refuses a character XML forbids, a class with a space in it
   and a point that is not finite. The round trip is tried with `"`, `<` and `&`.
3. A gradient's `href` that comes back to itself is refused. A gradient holds at most 64 stops (each is
   a field the size of the canvas) and a file's style sheets 10,000 rules. `read_recipe` turns
   `tomllib`'s `RecursionError` into a `ValueError`.
4. No slice waits on 029: above.
5. `Handling.brush` is `str | Brush`, and `| Pen` once that lands.
6. A window's sheet has a seed of its own, from the sheet's and the window's corner, so that two leaves
   of one size do not get one grain. Everything else about the sheet is carried over by copying it.
7. A fill and a stroke draw from seeds salted `"fill"` and `"stroke"`. A `Looseness` of None leaves
   that part of the shape as it was.
8. The rings of one fill share one field and one shift, so a hole keeps its place in its outline.
   With `share_edges` every fill shares one field.
9. Ruled for every slice: handed a sheet, positions and arrays are render pixels, lengths are
   full-size, and the function multiplies them by `sheet.scale`. With no sheet, work at full size and
   multiply the points by the scale afterwards. So there is no `Looseness.scaled` and no
   `Recipe.scaled`. `drawing_layers` divides the shapes by the scale, redraws them, and multiplies
   back, so a proof draws the same strokes; a stroke layer is given its width at full size; a window
   keeps the sheet's scale and damp; `paint_by_recipe` takes `scale=1.0`.
10. A shape with neither fill nor stroke is painted when its handling names a pigment.
11. `loose_colour` is for outlines, 029's `misfit` for a bare mask; both docstrings say so. `mark_px` is
    gone: hatching is inked with the part's own brush.
12. `over` and `order` are cut. Hatching over a wash is two recipes on the same shapes and seed, their
    layers laid one after the other: the geometry is the same both times.

## Names and signatures

All in `pyntpot.ink`, all records frozen and keyword-only, lengths in render pixels.

```python
# line_redrawing.py
class Looseness:
    sway_px: float = 0.0          # slow stray to either side, root mean square
    sway_cell_px: float = 90.0
    tremor_px: float = 0.0        # quick
    tremor_cell_px: float = 9.0
    simplify_px: float = 0.0      # drop what is nearer than this, and curve through the rest
    corner_px: float = 0.0        # corners rounded over about this length
    shift_px: float = 0.0         # the whole line set down off its place
    ends_px: float = 0.0          # each end short or long by up to this
    pull_px: float = 0.0          # about how long one pull of the pen is
    pull_gap_px: float = 2.0      # how far two pulls miss or overlap
    again: float = 0.0            # share of the strokes gone over twice, 0 to 1
    again_px: float = 1.2         # how far the second strays from the first

def redraw_line(line: npt.ArrayLike, how: Looseness, *, seed: int = 0) -> list[np.ndarray]

# shape_redrawing.py
class Variation:
    shift_px: float = 0.0; turn_deg: float = 0.0; scale: float = 0.0; stretch: float = 0.0
    bend_deg: float = 0.0; form: float = 0.0       # each a standard deviation, held to 2.2 of them

def redraw(shapes: Sequence[Shape], *, line: Looseness | LineChange | None = None,
           colour: Looseness | None = None, seed: int = 0, share_edges: bool = False) -> list[Shape]
# overloaded, for shapes, for arrays and for both: what goes in comes out
def vary(things: Sequence[Shape | np.ndarray], how: Variation, *, seed: int = 0) -> list[...]
def warp(things: Sequence[Shape | np.ndarray], *, by_px: float, cell_px: float, seed: int = 0) -> list[...]
LineChange = Callable[[Sequence[np.ndarray], int], list[np.ndarray]]      # lines, seed

# placing.py
Selector = str | Callable[[Shape], bool]
def select(shapes: Sequence[Shape], selector: Selector) -> list[list[Shape]]
def placed(shapes: Sequence[Shape], *, to: Point | None = None, about: Point = (0.0, 0.0),
           turn_deg: float = 0.0, scale: float | tuple[float, float] = 1.0,
           group: str = "") -> list[Shape]

# svg.py: Shape gains, all with defaults that mean what it means today
    gradient: Gradient | None = None
    fill_opacity: float = 1.0; stroke_opacity: float = 1.0
    dashes: tuple[float, ...] = (); dash_start: float = 0.0
    cap: str = "butt"             # or "round", "square"
    groups: tuple[Group, ...] = ()
    @classmethod
    def from_points(cls, lines: Sequence[npt.ArrayLike], *, closed: bool = False, fill: Colour | None = None,
                    stroke: Colour | None = None, stroke_width: float = 0.0, classes: tuple[str, ...] = ()) -> Shape
    @classmethod
    def from_mask(cls, mask: np.ndarray, *, tolerance: float = 0.1, fill=None, stroke=None, stroke_width=0.0, classes=()) -> Shape
class Group: name: str = ""; classes: tuple[str, ...] = (); number: int = 0

# gradient.py
class Gradient:
    stops: tuple[tuple[float, Colour, float], ...]          # offset, colour, opacity
    to_unit: tuple[float, float, float, float, float, float]  # canvas pixels to the gradient's own
    radial: bool = False
    def shares(self, *, w: int, h: int) -> list[tuple[Colour, np.ndarray]]

# svg_writing.py
def write_svg(shapes: Sequence[Shape], path: Path, *, w: int, h: int, tolerance: float = 0.02) -> None

# handling.py
Grade = float | tuple[float, float]                         # one strength, or from one to another
LayFill = Callable[[np.ndarray, Mapping[str, np.ndarray], Sheet, int], Mapping[str, np.ndarray]]
                                             # cover, the strength of each pigment, sheet, seed
LayStroke = Callable[[Sequence[np.ndarray], float, Sheet, int], np.ndarray]  # lines, width, sheet, seed
class Handling:                                             # None: as an earlier entry says
    pigment: str | Mapping[str, Grade] | None
    fill: str | LayFill | None                              # "wash", "hatch", "stipple", "none"
    body: Grade | None; pool: float | None; grain: float | None; gap_px: float | None
    line_gap_px: float | None; open_width: float | None
    toward_deg: float | None                                # the way a Grade runs: 0 right, 90 down
    spacing_px: tuple[float, float] | None; length_px: float | None      # hatching, stipple
    angle_deg: float | np.ndarray | None; follow: str | None             # the way hatching runs
    ink: str | None; brush: str | Brush | None; width: float | None
    stroke: str | LayStroke | None                          # "ink", "none"
    outline_px: float | None                                # a pen line round a part with no stroke
    leave_out: bool | None
    loose_line: Looseness | LineChange | None; loose_colour: Looseness | None
    vary: Variation | None
class Recipe:
    parts: Mapping[Selector, Handling]                      # empty when not given
    warp_px: float = 0.0; warp_cell_px: float = 300.0; share_edges: bool = False

# recipe_file.py, recipe_painting.py
def read_recipe(path: Path) -> Recipe
def drawing_layers(shapes, recipe: Recipe, sheet: Sheet, *, seed: int = 0) -> list[PigmentLayer]
def paint_by_recipe(shapes, recipe: Recipe, *, w: int, h: int, seed: int = 0,
                    scale: float = 1.0) -> np.ndarray
```

Private: `displacement.py` (the field), `shared_edges.py`, `mask_tracing.py` (mask to rings),
`part_laying.py` (one part's densities), `svg_tree.py`, `svg_style_sheet.py`, `svg_gradient.py`.

## Prescribed decisions

**The field.** Cubic B-splines over a lattice of values from `uniform_at`, scaled to a root mean
square of 1 on each axis, in cells of `cell_px`. It depends on place and seed alone, never on the
points asked for. Lattice values are at most `px / 0.2768`, and a spline's slope at most twice
that a cell, so `x + d(x)` cannot fold while `px < cell_px / 14.5`. `warp` refuses more than
`cell_px / 15` (measured there: no area falls under 0.65 of itself). `Variation.form` is a share of
the thing's diagonal in cells of 0.75 of it, so over 0.05 is refused; so is a bend over 60 degrees.

**`redraw_line`.**
- Order: shift, simplify and curve, round corners, sway and tremor, second pass, ends, pulls.
- The generator is `keyed_rng(seed, *line_key(line, 1.0))`, and the field's seed is drawn from it, so
  two parallel lines do not waver together.
- With every amount 0 it returns `[line]`, points untouched and not resampled.
- Closed means the first point equals the last. An open line's sway eases to 0 over the last half
  cell at each end, or a third of its length if that is less.
- A corner is a turn over 40 degrees between the 4 pixels before a point and after it. Curves are
  `spline` between corners, so a corner stays one until `corner_px` rounds it.
- A closed line starts at a corner, picked by its generator, or anywhere if it has none; so its
  ends, where they miss, do not all miss at the vector's first point.
- `ends_px`, `pull_px` and `again` turn one line into strokes that are open.

**`redraw`.**
- A shape with a fill and a stroke comes back as two: the fill, then the stroke, both with its name,
  classes and groups. The fill's rings go by `colour`, the stroke's lines by `line`.
- `colour` with `ends_px`, `pull_px` or `again` set is a `ValueError`: a fill's edge is one closed line.
- `share_edges` cuts every line where more than two different neighbours meet a point, and at the ends
  of every open line, points being the same when equal to 0.01 pixels. Each stretch is redrawn once,
  the way round that sorts first, in one field that all the fills share, its ends straying with it, and put back in each ring it came from. A ring
  with no such point (an island, and the hole it fills) is turned to begin at its lowest point first,
  so that both are the same line. A stretch two strokes share stays with the first. `shift_px`
  then sets all the colour down off its place as one sheet. (Built so: joints that were held stood
  still while all between them moved, and read as pins.)
- A `LineChange` takes a shape's lines and a seed, so 029's `ruled`, which overshoots corners, fits by a
  lambda. This spec draws no overshoot of its own.

**`vary`** treats all it is given as one thing: a leaf and its veins turn together. Its draws are
keyed by the longest line and the middle, so copies in different places differ. The bend follows the
longest line's main axis.

**`select`** takes `".class"`, `"#id"`, `"*"`, or several with commas. It gives a list for each thing
matched: a shape alone, or, when a `g` or `use` it stands in matches, everything in the outermost
such group. In a recipe, `vary` acts on these things. No combinators.

**Copies.** `placed` sends `about` to `to`, scaling and turning about it; no `to` leaves it there. A
stroke's width goes by the mean scale, as SVG has it, and a gradient goes with its shape.
`from_points` and `from_mask` take a fill, a stroke and its width, and classes.
- Every call of `placed` is a thing of its own: each group its shapes are in gets a new number, from the
  old one and where the shapes now are, and `group="leaf"` puts them all in a new outermost group of
  that class. No counter is kept, so the same call gives the same groups.

**A recipe is a cascade.** An entry applies to a shape when its selector matches the shape or a group
it is in, and a later entry wins field by field. `loose_line` and the other records replace whole. The base
is `paint_drawing`'s look: body 0.85, pool 0.35, the nearest pigments, `MAJ6-e`. An empty recipe
gives that look, not the same pixels.

**Painting.**
- Geometry first: `leave_out`, `outline_px`, `warp`, `vary`, `redraw`. Then fills, then strokes.
- A fill is painted round the shapes in front of it, less `gap_px`. One with opacity under 1 is glazed
  over and reserves nothing.
- A stroke is inked whole, then taken away where a later opaque shape is: within the outline that shape's
  stroke was redrawn as, unbroken, or its fill where it has none; less or more by `line_gap_px`. A line no
  deeper in than half its width is left, so a shared border keeps its width. Strokes that stop at
  different things in one place are inked in different batches.
- A wash is laid by `crisp_washing.lay_crisp`: a distance from the edge, moved by the sheet's own noise,
  less than a pixel from paint to none, then softened by `Handling.damp`, 0 until it is set.
- `open_width` is a further width for lines that end, unless they are the edge of a fill.
- Hatching runs along `follow`, a selector: the direction of the drawing's own lines that it picks, the
  nearest counting most, so a wing's strokes run with its veins. Without it, along `angle_deg`, a number
  or an `(h, w)` array; without either, along `toward_deg`.
- A brush given as an id is made half as wide as the shape's stroke (1 pixel for hatching), as
  `paint_drawing` makes it; one given as a `Brush` is taken as it is. `width` multiplies either.
- Dashes are cut when a stroke is inked, after it is redrawn, so each pull begins the pattern again.
  The cutting is 029's `dashes`, with `vary=0`.
- A stipple is 029's `stipple(tone, spacing_px=, seed=)`, a list of `(1, 2)` arrays, inked as `hatch`'s
  strokes are: `ink_lines(dots, pen, sheet)` with a `Pen`, for which a line of no length is a full dot.
- Each fill is worked in a window 40 pixels wider than its cover, on a sheet cut from the caller's.
  `Sheet` gains a private `_window(rows, columns)`. A `LayFill` gets this window. A wash is the same to
  the last bit from 20 pixels up; the rest is room for a caller's fill to run in.
- `pool` is a share of the local body, so a wash that fades takes its edge with it.
- Densities of one pigment merge, fills apart from strokes, by their maximum into one layer.
- A mix lays one density for each pigment. A part with no pigment named and a gradient lays
  one for each of the gradient's stops.
- A part's seed is keyed by its first line, so leaving one out changes no other.
- `paint_drawing` washes each shape in a window too, 40 pixels wider than its mask. The bits are the
  same (tried at 20, 40 and 80 pixels, 1320 and 3000 wide); a test pins it to the full-sheet wash.

**A gradient.** A stop's share rises to 1 at its offset and falls to 0 at the next, times its opacity.
A stop with all three channels at 0.9 or over is bare paper and lays nothing. `Shape.fill` is the
mean of the stops, so code that reads only `fill` still has a colour. `paint_drawing` and
the recipe both paint from `shares`.

**The reader reads twice.** A `use` may point forward and a `style` may come last, so `svg_tree.py`
keeps the elements, each with its line, and `svg_reader.py` walks them on its own stack. The DOCTYPE,
entity and size rules stay as they are. Errors name the line of the element, as now.
- The walk visits at most 100,000 elements through a `use`. A file's own elements have no limit, as now.
- `use`: `href` or `xlink:href` to an `#id` in the file; `x`, `y` and `transform`; a `symbol` is fitted to
  its `viewBox` and not cut off at it. The `use` is a `Group`. One that reaches itself is refused.
- `style`: comma lists of `tag`, `*`, `.class`, `#id` and these run together. Specificity, then order.
  An at-rule, a combinator, a pseudo-class, an attribute selector or `!important` is refused.
- A `url(#id)` keeps its case: `own_properties` lowers everything else, and must not lower that.
- Gradients: both kinds, both units, `gradientTransform`, `href` for stops and attributes. Refused: a
  `spreadMethod` but `pad`, a focus off the centre, and a gradient on a stroke.
- Opacities multiply down the tree. A group's is given to each shape in it, so where two of
  them overlap the under one shows; the docstring says so.
- Dashes are scaled as the stroke's width is. `pathLength` with dashes is refused.
- A cap matters where a dash is 0 long: `butt` draws nothing, the others a dot. A square or round cap
  carries each dash on by half the width. A `Brush` stamps nothing along a path under 2.5 pixels, so a
  dash that comes out shorter is laid as a dab 2.5 pixels long about its middle; a test holds
  `paint_drawing` to a dotted line that shows.

**`write_svg`** writes `g` for groups and one `path` a shape. An id used again gets `-2`, `-3`.
Coordinates have two decimals, after `simplify(line, tolerance)`.

**TOML** needs no dependency (`tomllib`), and `ink` may use it. Top-level keys are `Recipe`'s, the rest is
`[part.".petal"]` with `Handling`'s own field names; `loose_line`, `loose_colour` and `vary` are tables.
Functions and predicates are Python's alone. Unknown keys and wrong types are `ValueError`s that name the
file and the key, with `did_you_mean`.

## Files to touch

- New in `src/pyntpot/ink/`: the modules above.
- `svg.py`, `svg_reader.py`, `svg_look.py`, `drawing.py` (the newly read features only), `sheet.py`
  (`_window`), `__init__.py`; `src/pyntpot/maps/cli_drawing.py` (`--recipe FILE`, refused beside
  `--brush`).
- Tests, one file a module: `tests/unit/ink/test_displacement.py`, `test_line_redrawing.py`,
  `test_shape_redrawing.py`, `test_shared_edges.py`, `test_placing.py`, `test_mask_tracing.py`,
  `test_svg_writing.py`, `test_handling.py`, `test_recipe_file.py`, `test_recipe_painting.py`,
  `test_svg_use.py`, `test_svg_style_sheet.py`, `test_svg_gradient.py`;
  `tests/property/test_redrawing.py`, `test_svg_round_trip.py`. Cases in `test_svg_refusals.py`,
  `test_drawing.py`, `test_cli_pictures.py`, `test_public_api.py`, `public_surface.txt`.
- `examples/how_to_drawing_recipe.py`, `examples/drawings/tortoiseshell.svg`, `dog-rose.svg` and a `.toml` for each,
  `examples/README.md`, `tests/examples/test_how_to_drawing_recipe.py`.
- `docs/how-to/redraw-and-paint-a-drawing.md` with its index and nav rows and one figure of three
  crops at full size (and its pinned image); `docs/how-to/paint-an-svg-drawing.md` (what is still
  refused, and `--recipe`), `docs/reference/ink.md`, `docs/reference/cli.md`, `GLOSSARY.md` (recipe, handling,
  looseness, sway, tremor, pull, variation, warp), ADR 0113 and its row, amending 0087 and 0101.

## Files to leave alone

`washing.py`, `stamping.py`, `pad.py`, `hatching.py`, `line_inking.py`, `raster.py`, `svg_outline.py`,
`svg_grammar.py`, `flatten.py`; `maps/contours.py`, whose pure-Python marching squares is
pinned by goldens; `letters/`; `tests/golden/`; `docs/images/`; `examples/svg_drawing.py`,
`examples/how_to_svg_drawing.py`, `examples/drawings/fell.svg`; anything of 027 and 029.

## Test plan

- **Field:** root mean square near 1; the same at a subset of the points; no fold at the limit, over
  random seeds (property).
- **`redraw_line`:** each field alone, held to its unit (sway stays under 3.7 of itself); criteria 1 to 3;
  pinned points for one line with everything set.
- **Shared edges:** a five by five mosaic's masks sum to the whole's, and do not without the option.
- **`vary`:** copies differ; a rib stays inside its blade; an array and a shape move alike.
- **Recipe:** each handling field by what it does to the picture on a 120-pixel sheet; the
  cascade; a predicate; a callable's arguments; removing a far shape leaves the rest's pixels equal;
  a pinned digest of one small recipe.
- **Reader:** a `use` equals its element written out; specificity one step at a time; gradient
  shares at pinned points; each refusal by its message; a cycle and a doubling chain.
- **Round trip:** random shapes (property). TOML against Python: equal bytes.
- Then mutation testing of the new functions.

## Delegation

None. The plan reviewer first, then slices A to E here.
