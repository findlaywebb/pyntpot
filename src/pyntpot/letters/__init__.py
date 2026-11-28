"""Hand lettering: the face, the trace, the hand and the nib.

Public names: `Hand`, which sets a text along a line or beside an anchor in the
face its style names (the vendored one by default); `Setting`, one setting of text,
and `Align`, which end of the line its anchor point is; `Mark`, the marks the hand
writes; `FaceStyle`, `HandStyle` and `NibStyle`, its style groups, with
`NibGroups`, the groups the nib reads; `NibSurface`, `nib_rgba` and `nib_plate`, which
stroke marks onto one RGBA plate and return it as arrays or write it; and `letter_over`,
which letters marks over an image and returns the result.
It does not choose or place names: that is the caller's job.
"""

from pyntpot.letters.hand import Hand
from pyntpot.letters.image_lettering import letter_over
from pyntpot.letters.nib import NibSurface, nib_plate, nib_rgba
from pyntpot.letters.setting import Align, Mark, Setting
from pyntpot.letters.style import FaceStyle, HandStyle, NibGroups, NibStyle

__all__: list[str] = [
    "Align",
    "FaceStyle",
    "Hand",
    "HandStyle",
    "Mark",
    "NibGroups",
    "NibStyle",
    "NibSurface",
    "Setting",
    "letter_over",
    "nib_plate",
    "nib_rgba",
]
