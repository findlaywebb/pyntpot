"""Hand lettering: the face, the trace, the hand and the nib.

Public names: `Hand`, which sets a text along a line or beside an anchor in the
face its style names (the vendored one by default), as strokes for a nib or filled, as a
coverage mask for `ink.wash`; `Setting`, one setting of text, and `Align`, which part of the text
sits on its anchor or at that part of its path; `Mark`, the marks the hand
writes; `FaceStyle`, `HandStyle` and `NibStyle`, its style groups, with
`NibGroups`, the groups the nib reads; `NibSurface`, `nib_rgba` and `nib_plate`, which
stroke marks onto one RGBA plate and return it as arrays or write it; and `letter_over`,
which letters marks over an image and returns the result. `write_over` writes settings with
one hand and letters them over an image; `label_grid`, in a `LabelStyle`, letters the names round
a grid of cells.

Period lettering fills a face's outlines rather than running a nib along them: `inscribe` lays
settings on a picture in the faces they name, `lettering_density` gives the ink alone, `InkingStyle` is
what the hand and the ink do, with `ENGRAVED`, `PENNED`, `PENCILLED` and `CRAYONED` made ready, `face_names` lists
the faces the package carries, and `measure_setting` is how wide and tall a setting is. `paragraph`
wraps a text to a width, and `mixed_line` sets pieces in several faces and sizes as one line.

For a chart: `axis`, `scale_bar` and
`leader` give `LabelledLines`, strokes for a pen and settings for the hand, with ticks and labels set as a
`TickStyle` and `Turned` say. Whole pictures: `paint_word`, a text on paper cut to fit it, and the reference
sheets `paint_pigment_sheet` and `paint_brush_sheet`, every pigment and every brush named.
It does not choose or place names: that is the caller's job.
"""

from pyntpot.letters.faces import face_names
from pyntpot.letters.glyph_run import measure_setting
from pyntpot.letters.grid_labels import LabelStyle, label_grid, write_over
from pyntpot.letters.hand import Hand
from pyntpot.letters.image_lettering import letter_over
from pyntpot.letters.inking import CRAYONED, ENGRAVED, PENCILLED, PENNED, InkingStyle
from pyntpot.letters.inscription import inscribe, lettering_density
from pyntpot.letters.labelled_lines import LabelledLines, TickStyle, Turned, axis, leader, scale_bar
from pyntpot.letters.nib import NibSurface, nib_plate, nib_rgba
from pyntpot.letters.reference_sheets import paint_brush_sheet, paint_pigment_sheet
from pyntpot.letters.setting import Align, Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle, NibGroups, NibStyle
from pyntpot.letters.typesetting import mixed_line, paragraph
from pyntpot.letters.word import paint_word

__all__: list[str] = [
    "CRAYONED",
    "ENGRAVED",
    "PENCILLED",
    "PENNED",
    "Align",
    "FaceStyle",
    "Hand",
    "HandStyle",
    "InkingStyle",
    "LabelStyle",
    "LabelledLines",
    "Mark",
    "NibGroups",
    "NibStyle",
    "NibSurface",
    "Setting",
    "TickStyle",
    "Turned",
    "axis",
    "face_names",
    "inscribe",
    "label_grid",
    "leader",
    "letter_over",
    "lettering_density",
    "measure_setting",
    "mixed_line",
    "nib_plate",
    "nib_rgba",
    "paint_brush_sheet",
    "paint_pigment_sheet",
    "paint_word",
    "paragraph",
    "scale_bar",
    "write_over",
]
