"""The ink engine: paper, washes, brushes and pigment.

Public names: `Sheet` and `Canvas` (the paper and what is painted on it), `Point` and
`Box` (a point and an axis-aligned box, in whatever units hold them), `Brush` and
`stamp` (a nib's marks), `stamp_along` and `Along` (a mark whose width, density or pigments
change along it), `hatch` and `ink_lines` (a tone as pen strokes, and many strokes as one
density), `wash` and `composite` (pigment laid and combined). A wash
takes its settings as `WashOptions`, whose flow rim is a `Flow` and whose backruns are
`Blooms`; `charge` lets drops of a second pigment run through a wet wash, and `wash_cells`
paints shapes that touch, each with its own edge; `separated` turns one wash into the one or two pigments it is mixed from, and
`fluid_modulate` changes a whole stack of washes by one coarse shallow-water pass.
To break a wash: `salt` (pale stars), `resist` (masking fluid or wax) and `spatter` (flicked
drops, as a mask for `wash`).
To draw as a draughtsman does: `Pen` (a nib, a ruling pen, a pencil or a crayon for `ink_lines`), `ruled` and
`dashes` (lines against a straightedge, and broken ones), `stipple` (a tone as dots), and
`grid_lines`, `box_lines`, `brace`, `arrow` and `engraved_border` (a chart's furniture). To colour as an old print is
coloured: `tint` (a tone as crayon grain, dots, rules or mezzotint, by `TintKind`), `misfit` (a mask
that misses its outline) and `hand_colour` (one laid as a wash).
To build a mark and read it back: `BrushStyle` and `brush_from_id` (a brush from a
brush sheet cell), `brush_ids` (every id the sheet has), `ink_aux` (the extra accumulators a brush or a mix of pigments needs),
`ink_density` (a stamped accumulator as density) and `pigment_densities` (that density split
among the pigments a stroke was mixed from). To colour
and lay pigment: `Colour` (a `#rrggbb` that is also a `str`), `Pigment` (a colour with its
transparency and Colour Index code), `PigmentRegistry` and `PIGMENT_REGISTRY` (the 25 shipped
pigments, read-only), `pigment` (the one lookup, by `Pigment`, name or hex; the registry's
`nearest` matches any colour to a pigment), the tables
`PIGMENTS`, `TRANSPARENCY`, `PAINTERS_PIGMENTS` and `PAINTERS_TRANSPARENCY` built from the
registry, `rgb`, `PigmentLayer`, and the style groups `PaperStyle`, which `composite` reads,
and `WashStyle`, which `separated` and `fluid_modulate` read. To make and keep an image: `paper_plate` (the cream paper) and `save_image`
(a painted array written to a file).
To lay an effect round a line: `casing`, `glow` and `shadow` (a ring of colour, a lift
toward the paper and a multiplying darken, set by `Casing`, `Glow` and `Shadow`) and
`pen_casing` (a reserve between two ink edge lines, set by `PenCasing`) and `reserve` (the
paper laid back in a ring, with an optional pool, set by `Reserve`).
To paint a drawing made elsewhere: `read_svg` (an SVG file's shapes, fitted to a canvas) and
`Shape` (one of them: its lines for `stamp`, its mask for `wash`, and its colours), and
`paint_drawing`, which paints the shapes whole, fills as washes and strokes as ink.

It does not letter, read geographic data or touch the network.
"""

from pyntpot.ink.bloom import Blooms
from pyntpot.ink.brush import Brush, brush_from_id, brush_ids, ink_aux
from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.cell_washing import wash_cells
from pyntpot.ink.charging import charge
from pyntpot.ink.colour import Colour
from pyntpot.ink.compositing import PigmentLayer, composite
from pyntpot.ink.drawing import paint_drawing
from pyntpot.ink.drawn_lines import dashes, ruled
from pyntpot.ink.effect_casing import casing
from pyntpot.ink.effect_glow import glow
from pyntpot.ink.effect_pen_casing import pen_casing
from pyntpot.ink.effect_reserve import reserve
from pyntpot.ink.effect_shadow import shadow
from pyntpot.ink.effect_types import Casing, Glow, PenCasing, Reserve, Shadow
from pyntpot.ink.frame_lines import arrow, box_lines, brace, engraved_border, grid_lines
from pyntpot.ink.hand_colouring import hand_colour, misfit
from pyntpot.ink.hatching import hatch
from pyntpot.ink.io import save_image
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.pad import ink_density
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.pen import Pen
from pyntpot.ink.pigment_registry import PIGMENT_REGISTRY, PigmentRegistry, pigment
from pyntpot.ink.pigment_table import (
    PAINTERS_PIGMENTS,
    PAINTERS_TRANSPARENCY,
    PIGMENTS,
    TRANSPARENCY,
    Pigment,
)
from pyntpot.ink.polyline import Box, Point
from pyntpot.ink.profiles import Along, pigment_densities
from pyntpot.ink.sheet import Canvas, Sheet, rgb
from pyntpot.ink.stamping import stamp, stamp_along
from pyntpot.ink.stippling import stipple
from pyntpot.ink.style import PaperStyle, WashStyle
from pyntpot.ink.svg import Shape, read_svg
from pyntpot.ink.textures import resist, salt, spatter
from pyntpot.ink.tinting import TintKind, tint
from pyntpot.ink.washing import Flow, WashOptions, fluid_modulate, separated, wash

__all__: list[str] = [
    "PAINTERS_PIGMENTS",
    "PAINTERS_TRANSPARENCY",
    "PIGMENTS",
    "PIGMENT_REGISTRY",
    "TRANSPARENCY",
    "Along",
    "Blooms",
    "Box",
    "Brush",
    "BrushStyle",
    "Canvas",
    "Casing",
    "Colour",
    "Flow",
    "Glow",
    "PaperStyle",
    "Pen",
    "PenCasing",
    "Pigment",
    "PigmentLayer",
    "PigmentRegistry",
    "Point",
    "Reserve",
    "Shadow",
    "Shape",
    "Sheet",
    "TintKind",
    "WashOptions",
    "WashStyle",
    "arrow",
    "box_lines",
    "brace",
    "brush_from_id",
    "brush_ids",
    "casing",
    "charge",
    "composite",
    "dashes",
    "engraved_border",
    "fluid_modulate",
    "glow",
    "grid_lines",
    "hand_colour",
    "hatch",
    "ink_aux",
    "ink_density",
    "ink_lines",
    "misfit",
    "paint_drawing",
    "paper_plate",
    "pen_casing",
    "pigment",
    "pigment_densities",
    "read_svg",
    "reserve",
    "resist",
    "rgb",
    "ruled",
    "salt",
    "save_image",
    "separated",
    "shadow",
    "spatter",
    "stamp",
    "stamp_along",
    "stipple",
    "tint",
    "wash",
    "wash_cells",
]
