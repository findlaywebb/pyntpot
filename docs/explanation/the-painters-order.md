# The painter's order: paper, wash, brush, pigment, pen and hand

A watercolour is made in an order, and the order is not a matter of taste. The paper comes
first because everything else soaks into it. The washes come before the lines because a
line laid on wet colour would run. The lettering comes last because it has to stay legible
over whatever is underneath. pyntpot keeps that order in its code. You stretch paper and lay
washes with `ink`. You letter with `letters`, which is built on `ink`. The map work comes
last, in `maps`, which is built on both.

This page goes through the layers in that order and says, for each, what a painter does at
the bench and how the engine models it. The [Paint a watercolour](../tutorials/paint-a-watercolour/index.md)
tutorial paints each of them, one page for each section here.

Here is one small picture as each layer goes down:

![One small picture six times, two across and three down, with one more layer each time. Bare cream paper. Then a blue oval lake. Then a brown brush stroke under it. Then an ochre hill that turns olive where it crosses the lake. Then a black pen line along the top of the hill. Then the name Keswick, with the paint lifted to a paler patch behind the letters.](../images/explanation/painting-stages.webp)

*Painted by `examples/painting_stages.py` (seed 7). The cells are named for the layers: paper, wash, brush, pigments, pen and hand.*

## Paper

A painter starts with paper, stretched flat so that it dries tight. Its tooth holds the
pigment, and its edge shows where the paper has been handled.

The engine models the paper in two parts, because they answer two questions. A `Sheet` holds
the paper's noise fields: the grain that pigment settles into. A `Canvas` is the pixel grid
you paint on. The grain belongs to the piece of paper and the grid to the picture, so one
sheet can serve every wash and every stroke of a painting, and each of them meets the same
tooth in the same place. `paper_plate` paints the cream paper from the two, with its narrow
edge and its foxing, as a `PaperStyle` asks. The paper is plain on purpose: every later
layer is painted onto it, and its grain shows through the paint.

![Six pieces of paper in two rows of three. The top row has a grey shadow round its edge and the bottom row a narrow warm brown edge. The grain grows stronger from the left column to the right.](../images/tutorials/grid-paper.webp)

*Painted by `examples/tutorial_grids.py` (figure paper). The labels read 0.04, 0.085 and 0.16 across, and classic and warm down. The values are `PaperStyle`'s `paper_tooth` and `paper_edge`.*

## Wash

A painter lays a wash by wetting an area, loading a brush with pigment and flooding the
water with it. As the water dries it carries pigment to the edge, where it gathers. The
rest of the pigment settles into the hollows of the paper.

The engine follows the same order. `wash` takes a coverage mask, which says where the water
is, and returns a density: how much pigment lies at each pixel, from 0 to 1. The density is
not a colour yet. Keeping the two apart is what lets one wash be laid in any pigment, and
lets several washes be stacked before any of them becomes a colour. `composite` does that
last step, laying each density over the paper in its pigment's colour. The darker band
just inside a wash's edge, which painters call edge darkening, and the mottle of its body
both come from the density, so a flat fill has neither.

![A soft blue disc on cream paper, its edge a little darker than its middle and its body lightly mottled](../images/tutorials/wash.webp)

*Painted by `examples/wash.py` (seed 11).*

[How the wash works](how-the-wash-works.md) builds a wash one behaviour at a time.

## Brush

A painter chooses a brush for what it does. A loaded round brush makes a wet, even line. A
drier, stiffer one skips over the tooth of the paper. The hand sets how wide the mark is,
and the brush sets how it breaks up.

The engine keeps a catalogue of brushes, the brush sheet, and a brush is one cell of it:
how many bristles it has, how wet they are and how soon they run short of paint. The width
is not part of the brush, which is why one brush can be pulled at any width and still break
up in its own way. `stamp` lays the bristles down along a path into an accumulator, and
`ink_density` turns what has gathered there into density on the paper's tooth. From there a
stroke is a density like a wash, and goes over the paper the same way.

![Two strokes on cream paper: a steady, wet blue stroke above a drier olive stroke that breaks into flecks towards its end](../images/tutorials/brush-stroke.webp)

*Painted by `examples/brush_stroke.py` (seed 11).*

[Brushes](../reference/brushes.md) lists every brush on the sheet.

## Pigments

Where one wash crosses another, the paint underneath matters. A painter mixes two pigments
on the paper by glazing one over the other. A transparent stain lets the layer under it
through. A covering colour hides it.

The engine holds that as a number. Each pigment has a transparency: what it shows over
black, as a share of what it shows over white. A pigment near 0 is a transparent glaze. One
near 1 covers what lies beneath it. Multiplying two layers ignores that number, and glazing
them by Kubelka-Munk reads it, which is why the same two discs overlap in a duller green
one way and a clearer green the other. Nothing recolours the overlap. It is what happens
when the two pigments meet.

![Two panels, each with a blue disc overlapping a yellow-ochre one. The overlap is a dull grey-green in the left panel and a clearer green in the right.](../images/tutorials/pigments.webp)

*Painted by `examples/pigments.py` (seed 11). Multiplied on the left, glazed on the right.*

The engine keeps two sets of pigments. The map's own, `PIGMENTS` and `TRANSPARENCY`, are
pale on purpose, so that a map's washes sit quietly under its lettering. A painter's tubes,
`PAINTERS_PIGMENTS` and `PAINTERS_TRANSPARENCY`, are stronger, and are the ones to reach for
in a picture that is not a map. [Pigments](../reference/pigments.md) lists both.

## Pen

A painter's pen is a nib, and a nib is not round. Held at an angle, it draws its full width
across itself and almost nothing along itself. A pen line swells and thins with the
direction of the stroke.

The engine's nib is a brush too: one row of the brush sheet is a pen, and a pen line is
stamped, turned into density and composited exactly as a brush stroke is. The pen is the
same machinery with a different tip. What the nib adds is its angle and how much a stroke
along it thins. With no thinning the pen is a plotter's, one width all the way round. A
spiral turns through every direction, so the nib's angle makes little visible difference to
it. A name has strokes in known directions, so turning the nib changes which of them thin:
the rising ones, the level ones or the upright ones.

![The word Skye written twelve times in three rows of four. In the top row every stroke is one width. In the bottom row some strokes are hairlines: the rising arm of the k in the first column, the top of the S in the second and the upright of the k in the last.](../images/explanation/nib-angles.webp)

*Painted by `examples/nib_stages.py` (seed 7, `figure="angles"`). The name is Skye. The labels read -38, 0, 38 and 90 across, the nib's angle in degrees, and 0, 0.52 and 0.85 down, how much a stroke along the nib thins.*

## Hand

A letterer does not stamp letters. They write them, and no two come out the same. The slant
drifts, the baseline wanders and the pen is never held at quite the same angle twice.

The engine splits handwriting into two jobs. A `Hand` decides where the pen goes: it writes
a `Setting`, a text at a size set along a line, as a list of `Mark`, the strokes the nib
will run along. The nib decides what the pen leaves behind, and strokes those marks onto a
plate. Every wobble follows from one generator, so one seed writes a name one way
and another seed writes it afresh. The plate carries its own transparency and is laid over
the paper by its alpha, not multiplied into it, so the letters are plain dark ink sitting
on the paper.

![The name Keswick written nine times in three rows of three. Every copy is the same word and no two are quite alike: the letters differ slightly in lean, height and size.](../images/tutorials/grid-lettering.webp)

*Painted by `examples/tutorial_grids.py` (figure lettering). The name is Keswick; the nine copies are nine hand seeds, 1 to 9.*

[The hand and the nib](the-hand-and-the-nib.md) follows one name through both jobs.

## Composition

A finished painting adds nothing new. It puts the layers together, in the order a painter
works. The paper goes first. The washes and the brush strokes go over it. The lettering
goes last, on top of the paint, which is why a name stays crisp where it crosses a wash.

Where the paint is dark enough to hide a name, a painter first lifts a patch of colour with
a damp brush, so the name has a pale place to sit. The engine calls that patch the backing
wash: a soft, paper-coloured patch the nib lifts under a name where the ground is dark
enough to need it. The nib reads how dark the ground is from the `ground` it is given, so a
nib given no ground never lifts a patch.

The last cell of the picture at the top of this page has one, behind Keswick.

A route map is this composition at a larger size. Its rivers and roads are brushed on with the
washes, the pen draws only the route, and the lettering is laid over them last.
[First map](../tutorials/first-map.md) paints one.

![One route map of Ambleside at four stages. First bare cream paper. Then the washes with blue rivers and rust roads. Then the same with the crimson route. Then with the names, their leaders and the map credit.](../images/explanation/map-stages.webp)

*Painted by `examples/map_stages.py` (figure stages).*

Each of those is kept as a plate, a file of its own:

![The four plates of that map alone: cream paper; the washes, rivers and roads on white; the route as one dark line on a plain tint; and the names with their leaders on a plain tint.](../images/explanation/map-plates.webp)

*Painted by `examples/map_stages.py` (figure plates). The pen plate is white on nothing; it is shown here as dark ink.*
