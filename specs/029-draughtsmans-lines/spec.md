# 029: A draughtsman's lines

Decision record: ADR 0112. Issues: #283 (axes and scale bars), #284 (the cost of short strokes).

## Problem

A picture of data made with pyntpot looks plotted. Every line has one weight and round ends, a fill
meets its outline to the pixel, a flat colour is even, and there are no axes, so each script draws
its own. In the sheets of Playfair (1786), Nightingale (1858) and Minard (1869) a hand shows in
every mark. Read off scans 1280 pixels wide, this is what they do and we do not:

- A ruled hairline is about 1 px wide and breaks into specks, in clusters, not at a beat.
- A border is a line of about 5 px, solid with a ragged edge, a gap of 4 px, and a line of 1 px.
- Playfair's £100,000 line is three rules laid side by side that do not quite keep apart.
- His data line is a hairline with a stripe of colour about 8 px wide, which strays up to 4 px off it.
- Nightingale's blue is crayon grain 1 to 2 px across, with no outline; her pink misses its wedge.

And `ink_lines` takes 1.2 to 1.7 ms a stroke however short it is, so 20,000 strokes take half a minute.

## Acceptance criteria

- [x] `ink_lines` takes a `Pen` where it takes a `Brush`. A pointed pen is wider on the pull than on
      the push, starts with a blob, thins where the hand runs, tapers where it lifts, skips on the
      tooth and is dipped again. A ruling pen keeps its width. Pencil and crayon catch the tooth, and
      a second pass over them is darker; a second pass in ink is not.
- [x] `ruled` gives a line against a straightedge: nearly straight, and over or short of its corner.
      `dashes` gives a dotted or a broken line, to a repeating pattern.
- [x] A long data line is drawn in pulls that nearly join, each with its own set-down and lift. The pulls
      are `redraw_line`'s, from spec 030; here a `Pen` inks them.
- [x] `stipple` gives dots, as many as the tone is dark. `tint` gives a tone as crayon grain, stipple,
      ruled lines or mezzotint, covering more where it is darker. Neither shows a lattice.
- [x] `misfit` gives a mask as a colourist fills it: off its outline by a few pixels, more here and
      less there. `hand_colour` washes it, darker at the end the colour ran to.
- [x] `grid_lines`, `box_lines`, `brace` and `arrow` give plain lines for `ruled` and `redraw_line`;
      `engraved_border` inks the heavy and the fine line of a border.
- [x] `axis`, `scale_bar` and `leader` give lines to ink and settings to write. They choose no face,
      no pen and no ink. Labels sit level with their ticks on a line or round an arc, or between them. The label places that
      `dark_hours`, `prelude`, `hachures` and `star_chart` worked out by hand come out within two pixels.
- [x] 20,000 pen strokes of 6 px on a sheet 2000 px a side take under 2 s, and 600,000 px of long line under 4 s,
      on the machine the plan was measured on.
- [x] `ink_lines` with a brush is faster for short strokes, and every pixel is the same to the bit. The target
      is a fifth of today's time for 2000 strokes of 6 px. If it is missed, #284 stays open with the new numbers.
- [x] A line of no length is a dot of the pen's width, with every pen.
- [ ] The same picture on a sheet of another `scale` is the same strokes, dots and grain, larger or smaller. The strokes, dots and rules
      are: at twice the scale and brought down, a stipple goes with the full-size one at a correlation of 0.88 and ruled lines at 0.91. The
      grain of a crayon or a mezzotint is not. It is as coarse and as dark but falls elsewhere (0.08 and 0.00), because it is noise
      drawn a pixel of the sheet at a time.
- [x] No golden, docs image or pinned hash moves.
- [x] A chart drawn with these, beside a crop of Playfair's at 1:1, and what is still wrong with it said.

## Out of scope

- The freehand version of a line, and the warp of a whole drawing: spec 030.
- Lettering faces (spec 028), and the choice of where an axis or a label goes.
- Repainting the four showpieces: their docs images stay as they are here.
- White lines as a function: `resist(density, ink_lines(...), sheet)` is one already. The how-to says so.
- Plate tone, plate marks and foul biting. Pen lettering through `Pen`.
