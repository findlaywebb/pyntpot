"""The ink engine: paper, washes, brushes and pigment.

Public names: `Sheet` and `Canvas` (the paper and what is painted on it), `Point` and
`Box` (a point and an axis-aligned box, in whatever units hold them), `Brush` and
`stamp` (a nib's marks), `stamp_along` and `Along` (a mark whose width, density or pigments
change along it), `hatch` (a tone as pen strokes), `hatch_rows` (a hill as hachures, `HatchedRows` under
a `Light`) and `ink_lines` (many strokes as one density), `wash` and `composite` (pigment laid and combined). A wash
takes its settings as `WashOptions`, whose flow rim is a `Flow` and whose backruns are
`Blooms`; `charge` lets drops of a second pigment run through a wet wash, and `wash_cells`
paints shapes that touch, each with its own edge; `separated` turns one wash into the one or two pigments it is mixed from, and
`fluid_modulate` changes a whole stack of washes by one coarse shallow-water pass.
To break a wash: `salt` (pale stars), `resist` (masking fluid or wax) and `spatter` (flicked
drops, as a mask for `wash`).
To work a wash while it is wet: a `Sheet` of a `kind` and a `WetWash` on it, which is laid, left,
dropped into, tilted, lifted and let dry into layers for `composite`; `BEHAVIOURS` says how each
pigment behaves in it, a `Behaviour` each, and `fill_paths` gives the strokes that fill an area.
To draw in chalk on a toned paper: `pastel` (powder caught by the tooth, and rubbed with a finger).
To make the masks and fields these take: `filled` (a mask from outlines), `blurred`, `ramp` and
`resized` (one field from another), `edge_distance` (how far inside a mask), `line_distances`
(how far along a line and to which side, as `LineDistances`) and `rise_angle` (which way a field
rises, for `hatch`).
To draw as a draughtsman does: `Pen` (a nib, a ruling pen, a pencil or a crayon for `ink_lines`), `ruled` and
`dashes` (lines against a straightedge, and broken ones), `stipple` (a tone as dots), and
`grid_lines`, `box_lines`, `brace`, `arrow` and `engraved_border` (a chart's furniture). To colour as an old print is
coloured: `tint` (a tone as crayon grain, dots, rules or mezzotint, by `TintKind`), `misfit` (a mask
that misses its outline) and `hand_colour` (one laid as a wash).
To paint in ink as Chinese and Japanese painters do: `Tuft` (a soft round brush), `Dip` (what it holds), `BrushStroke`
(one stroke of it, pressed, leaned and lifted), `lay_strokes` (many as one density), `brush_mark` (the ink and
the water one leaves, as a `BrushMark`) and `INK_TONES` (ink's five tones).
To print from a block of wood: `cut_block` (a drawn mark as a knife leaves it), `print_block` (one block's colour,
as an `Impression` says), `wood_grain` and `bokashi` (the plank's lines, and a grade wiped by hand) and `emboss`
(paper pressed with no colour).
To build a mark and read it back: `BrushStyle` and `brush_from_id` (a brush from a
brush sheet cell), `brush_ids` (every id the sheet has), `ink_aux` (the extra accumulators a brush or a mix of pigments needs),
`ink_density` (a stamped accumulator as density) and `pigment_densities` (that density split
among the pigments a stroke was mixed from). To colour
and lay pigment: `Colour` (a `#rrggbb` that is also a `str`), `Pigment` (a colour with its
transparency and Colour Index code), `PigmentRegistry` and `PIGMENT_REGISTRY` (the shipped
pigments, read-only), `pigment` (the one lookup, by `Pigment`, name or hex; the registry's
`nearest` matches any colour to a pigment), the tables
`PIGMENTS`, `TRANSPARENCY`, `PAINTERS_PIGMENTS` and `PAINTERS_TRANSPARENCY` built from the
registry, `rgb`, `PigmentLayer`, and the style groups `PaperStyle`, which `composite` reads,
and `WashStyle`, which `separated` and `fluid_modulate` read. To make and keep an image: `paper_plate` (the paper, cream unless its style
is one of `PAPERS`, the toned and dark ones) and `save_image` (a painted array written to a file).
To lay an effect round a line: `casing`, `glow` and `shadow` (a ring of colour, a lift
toward the paper and a multiplying darken, set by `Casing`, `Glow` and `Shadow`) and
`pen_casing` (a reserve between two ink edge lines, set by `PenCasing`) and `reserve` (the
paper laid back in a ring, with an optional pool, set by `Reserve`).
To paint a drawing made elsewhere: `read_svg` (an SVG file's shapes, fitted to a canvas) and
`Shape` (one of them: its lines for `stamp`, its mask for `wash`, and its colours, which may be a
`Gradient`), and `paint_drawing`, which paints the shapes whole, fills as washes and strokes as ink.
To make a drawing from points or a mask: `Shape.from_points` and `Shape.from_mask`; to keep one,
`write_svg`; `placed` puts shapes
elsewhere, and `select` finds them again by a `Selector`, whole things of a `Group` at a time.
To draw one again as a hand would: `redraw_line` and `redraw`, as loosely as a `Looseness` says or by
a `LineChange` of the caller's; `vary`, one thing a `Variation` apart from the next; and `warp`,
everything moved by one smooth field.
To say how each kind of part is painted: a `Recipe` holds a `Handling` for each selector, whose
strengths are a `Grade` each and whose fills and strokes may be a `LayFill` or a `LayStroke` of the
caller's; `read_recipe` has one from a TOML file; `paint_by_recipe` paints the picture and
`drawing_layers` gives its layers.

It does not letter, read geographic data or touch the network.
"""

from pyntpot.ink.area_filling import fill_paths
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
from pyntpot.ink.field_distances import LineDistances, edge_distance, line_distances, rise_angle
from pyntpot.ink.field_shaping import blurred, filled, ramp, resized
from pyntpot.ink.frame_lines import arrow, box_lines, brace, engraved_border, grid_lines
from pyntpot.ink.gradient import Gradient
from pyntpot.ink.hand_colouring import hand_colour, misfit
from pyntpot.ink.handling import Grade, Handling, LayFill, LayStroke, Recipe
from pyntpot.ink.hatching import hatch
from pyntpot.ink.ink_tones import INK_TONES
from pyntpot.ink.io import save_image
from pyntpot.ink.line_inking import ink_lines
from pyntpot.ink.line_redrawing import Looseness, redraw_line
from pyntpot.ink.pad import ink_density
from pyntpot.ink.paper import paper_plate
from pyntpot.ink.pastel_marks import pastel
from pyntpot.ink.pen import Pen
from pyntpot.ink.pigment_behaviour import BEHAVIOURS, Behaviour
from pyntpot.ink.pigment_registry import PIGMENT_REGISTRY, PigmentRegistry, pigment
from pyntpot.ink.pigment_table import (
    PAINTERS_PIGMENTS,
    PAINTERS_TRANSPARENCY,
    PIGMENTS,
    TRANSPARENCY,
    Pigment,
)
from pyntpot.ink.placing import placed
from pyntpot.ink.polyline import Box, Point
from pyntpot.ink.profiles import Along, pigment_densities
from pyntpot.ink.recipe_file import read_recipe
from pyntpot.ink.recipe_painting import drawing_layers, paint_by_recipe
from pyntpot.ink.row_hatching import HatchedRows, Light, hatch_rows
from pyntpot.ink.selecting import Selector, select
from pyntpot.ink.shape_moving import Variation, vary, warp
from pyntpot.ink.shape_redrawing import LineChange, redraw
from pyntpot.ink.shapes import Group, Shape
from pyntpot.ink.sheet import Canvas, Sheet, rgb
from pyntpot.ink.stamping import stamp, stamp_along
from pyntpot.ink.stippling import stipple
from pyntpot.ink.style import PaperStyle, WashStyle
from pyntpot.ink.svg import read_svg
from pyntpot.ink.svg_writing import write_svg
from pyntpot.ink.textures import resist, salt, spatter
from pyntpot.ink.tinting import TintKind, tint
from pyntpot.ink.toned_papers import PAPERS
from pyntpot.ink.tuft import BrushMark, BrushStroke, Dip, Tuft
from pyntpot.ink.tuft_marking import brush_mark, lay_strokes
from pyntpot.ink.washing import Flow, WashOptions, fluid_modulate, separated, wash
from pyntpot.ink.wet_wash import WetWash
from pyntpot.ink.wood_fields import bokashi, wood_grain
from pyntpot.ink.woodblock import Impression, cut_block, emboss, print_block

__all__: list[str] = [
    "BEHAVIOURS",
    "INK_TONES",
    "PAINTERS_PIGMENTS",
    "PAINTERS_TRANSPARENCY",
    "PAPERS",
    "PIGMENTS",
    "PIGMENT_REGISTRY",
    "TRANSPARENCY",
    "Along",
    "Behaviour",
    "Blooms",
    "Box",
    "Brush",
    "BrushMark",
    "BrushStroke",
    "BrushStyle",
    "Canvas",
    "Casing",
    "Colour",
    "Dip",
    "Flow",
    "Glow",
    "Grade",
    "Gradient",
    "Group",
    "Handling",
    "HatchedRows",
    "Impression",
    "LayFill",
    "LayStroke",
    "Light",
    "LineChange",
    "LineDistances",
    "Looseness",
    "PaperStyle",
    "Pen",
    "PenCasing",
    "Pigment",
    "PigmentLayer",
    "PigmentRegistry",
    "Point",
    "Recipe",
    "Reserve",
    "Selector",
    "Shadow",
    "Shape",
    "Sheet",
    "TintKind",
    "Tuft",
    "Variation",
    "WashOptions",
    "WashStyle",
    "WetWash",
    "arrow",
    "blurred",
    "bokashi",
    "box_lines",
    "brace",
    "brush_from_id",
    "brush_ids",
    "brush_mark",
    "casing",
    "charge",
    "composite",
    "cut_block",
    "dashes",
    "drawing_layers",
    "edge_distance",
    "emboss",
    "engraved_border",
    "fill_paths",
    "filled",
    "fluid_modulate",
    "glow",
    "grid_lines",
    "hand_colour",
    "hatch",
    "hatch_rows",
    "ink_aux",
    "ink_density",
    "ink_lines",
    "lay_strokes",
    "line_distances",
    "misfit",
    "paint_by_recipe",
    "paint_drawing",
    "paper_plate",
    "pastel",
    "pen_casing",
    "pigment",
    "pigment_densities",
    "placed",
    "print_block",
    "ramp",
    "read_recipe",
    "read_svg",
    "redraw",
    "redraw_line",
    "reserve",
    "resist",
    "resized",
    "rgb",
    "rise_angle",
    "ruled",
    "salt",
    "save_image",
    "select",
    "separated",
    "shadow",
    "spatter",
    "stamp",
    "stamp_along",
    "stipple",
    "tint",
    "vary",
    "warp",
    "wash",
    "wash_cells",
    "wood_grain",
    "write_svg",
]
