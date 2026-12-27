# 0112 — Lines, tints and borders as a draughtsman drew them

Status: accepted

Issue: #283. Follows spec 029. Amends 0068, 0107 and 0114.

## Context

pyntpot's charts looked drawn by a machine. A brush lays bristles, which a nib has none of; a line of one
width, a flat wash cut exactly at its outline and an even grid are what a plotter makes. The references are
Playfair's chart of 1786, Nightingale's of 1858 and Minard's of 1869, looked at one pixel to one.

Four of the showpieces also placed their ticks and labels by hand, each with offsets of its own (#283).

## Decision

- **`ink_lines` takes a `Pen` where it takes a `Brush`.** A pen is a frozen record of how a point behaves: its swell on the
  pull, its blob and its taper, how it strays, skips and runs dry. `dry` makes it a pencil or a crayon, which marks the
  tooth's high places and is darker for a second pass. Ink that crosses ink is not.
- **All strokes are laid in one pass**, as short segments with a radius at each end. Their noise is a lattice read through a
  key of the stroke, so a stroke needs no generator, and depends on the seed and its own points alone. The pen's load does not:
  it runs on from stroke to stroke, as a pen's does, and `dip_px=0` turns that off.
- **The hand is apart from the pen.** `ruled` and `dashes` take lines and give lines, and so does everything that draws furniture. One pen rules a
  grid and draws a curve.
- **A line of one point is a dot**, which is what `dashes` and `stipple` give for one. A brush still lays nothing under 2.5 pixels.
- **`tint` holds a tone against grain, dots, rules or a rocked ground.** The crayon was set against a scan of Nightingale's plate: the spread
  of its density over its darkness is 0.42 at single pixels, 0.08 at 1 to 3 and 0.03 at 3 to 8, where the scan has
  0.47, 0.07 and 0.03. Its grain is white noise through a small Gaussian, because lattice noise shows its squares at 2 pixels.
- **A stipple's dot takes its size from the tone about it, not from the pixel it lies on.** Read at one pixel, a speck of 0.9 in a tone of 0.08
  made a dot of 40 pixels of ink where its neighbours have 8, and a tone of 0.5 with grain in it was laid as 0.67. The tone is averaged over a Gaussian of
  0.6 of the pitch, about the widest dot's own spread, and over the shape alone, so an edge does not pale. Where a dot lies is still
  asked of its pixel: averaged there too, dots would stray over an edge inside the shape. Three pictures had smoothed their tones by hand for this.
- **A rule reads the tone at every pixel along it, and its taper is no more than a fifth of its length.** Read once in
  three pixels, a small or thin shape got half its tone or none. A tone few spacings across has its rules shared out
  evenly over it. The swatch that pins the ruled tint moved with this, from 59% of the tone asked for to 80%.
- **`misfit` moves a mask off its outline**, so any wash or tint can be a colourist's; `hand_colour` is the usual case.
- **`axis`, `scale_bar` and `leader` give strokes and settings, and paint neither.** The type is a size or a `Setting` used as a
  pattern, so whatever a setting comes to hold is carried. They measure nothing in a face: a level label is set by the way its tick points.
- **They follow the rule for lengths of 0114.** `ink_lines` reads `Sheet.scale` for a pen and for a brush. What is handed no sheet works
  at full size, and `LabelledLines.scaled` multiplies the whole.

## Alternatives

- **A second function for pens.** A caller tries one tool and then the other; the lines, the seed and the widths are the same.
- **Pens as brushes of two or three bristles.** No setting gives a clean edge that swells, and a stroke costs 1.6 ms.
- **A disc at each step.** Lines of 300 pixels cost five times as much.
- **Dots of one size for every tint.** Dark stipple would then need a pitch under the dot. In `tint` they grow, and their number is corrected so
  that the tint stays in proportion to the tone.

## Consequences

- No golden, docs image or pinned hash moves. At a scale of 1 a brush's lines are what they were to the bit,
  save one with an end or its middle within a millionth of halfway between two pixels, which may be drawn with other bristles: its place is
  rounded to that millionth before it names a generator, so that a proof and the print name it alike.
- Reading a dot's size from the tone about it moves four finished pictures, `radiolaria`, `oak_slice`, `shells_by_number` and `werner_colours`, by less
  than was seen in windows side by side at 1:1. Every dot is where it was. In the worst of them 6% of 16-pixel blocks changed by over a level of 255.
- On a sheet 2000 pixels a side, 20,000 pen strokes of 6 pixels take 0.8 s and 2000 of 300 pixels 1.6 s.
- `ink_lines` with a brush works short strokes out together. 2000 of 6 pixels take a tenth of the time they did with a pen from the brush
  sheet, and a sixth with its widest brush; at 60 pixels it is a third and three fifths. Every pixel is the same to the bit.
- Taking a stroke out of a pen's lines changes how full the pen is for the later ones.
- On a proof the lines, dots and rules are where they are on the print. A pointed pen's ink is as dark within 6%. Down to half size a
  brush, a pencil or a crayon is within a quarter, because grain, pressure and the blur of an edge do not average. Below that it is
  not, and a brush under about 2 render pixels wide comes out darker. The ink that 14 strokes lay on a proof, against the print:

  | Drawn with | at a half | at a third | at a quarter |
  |---|---|---|---|
  | `MAJ6-e`, 2 pixels | 1.08 | 1.50 | 1.94 |
  | `MAJ6-e`, 4 pixels | 1.04 | 1.34 | 1.68 |
  | pencil, 1 pixel | 0.75 | 0.67 | 0.61 |
  | crayon, 4 pixels | 1.19 | 1.38 | 1.47 |

  So judge the weight of a line at half size or over. A crayon's or a mezzotint's grain falls elsewhere, and is as smooth as the print's brought down.
- The four showpieces keep their own label places, because using `axis` would move their images by up to two pixels.
  A test holds `axis` to those places.
