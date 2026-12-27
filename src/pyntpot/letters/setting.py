"""What the hand is asked to write, and the marks it writes.

Key types: `Setting`, one request to the hand: a text at a size, set either
along a line or beside an anchor, with its slant, tracking, ink and whether the
backing wash is lifted under it; `Mark`, one stroke for the nib to run along, in
display pixels. `DEFAULT_LINE_PX` is the type size a mark belongs to when nothing
says otherwise.

It writes nothing and chooses nothing. A setting is the outcome of placement,
not an input to it: which line a name follows, which way along it the name
reads, how far it is lifted off the feature, which ink a class of feature takes
and how far it leans are all decided by whoever builds the setting. The random
draws that make one instance differ from the next are not part of a setting;
they come from the generator the writer is handed alongside it.

Invariants: a setting is frozen and hashable, and exactly one of `anchor` and
`path` is given; a path may be given as an array, and is kept as a tuple of float pairs; a setting
along a path writes one line, so it carries no `lines`. The module
imports nothing from `pyntpot` but `ink`.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np

from pyntpot.ink.polyline import Point

#: The type size of a line of lettering, in display pixels, when nothing else
#: says what it is.
DEFAULT_LINE_PX = 20.0

Align = Literal["start", "middle", "end"]
"""Which part of a line of text sits on its anchor, or at that part of its path: `"start"`, `"middle"`
or `"end"`."""

#: The fewest points a path can be written along: a line needs two ends.
_PATH_ENDS = 2
#: The numbers in one point of a path.
_PAIR = 2


@dataclass(frozen=True)
class Setting:
    """One text for the hand to write, and how it is set.

    A setting with a `path` is written along it, each glyph on its own tangent,
    from the path's first point, about its middle or up to its last by `align`; the path is the line the letters sit on, so a
    caller that wants the name lifted off a feature or read the other way passes
    the lifted, reoriented line. A setting with an `anchor` is written flat
    from it, one row per entry of `lines` (or the `text` alone), each row
    aligned on the widest by `align`.

    Attributes:
        text: What is written; the whole name, even when `lines` wraps it.
        size: The type size, in display pixels.
        anchor: Where a flat block is set from: its baseline and its `align` edge.
        path: The line a name is written along, at least two points: `(x, y)` pairs or an
            `(n, 2)` array. It is copied, and is always a tuple of float pairs once the
            setting is built.
        align: Which edge of a flat block sits on `anchor`, or which part of a path the text is
            set at. A text longer than its path starts at the path's start whichever it is.
        slant: How far the letters lean, as a shear of x by y.
        tracking: Extra letter spacing, in em units.
        ink: The ink token or colour the marks are written in.
        lines: The rows of a wrapped flat block; empty writes `text` as one row.
        backing_wash: Whether the backing wash is lifted under the marks.
        face: The face it is filled in: a name `face_names` lists, or the path of a font file. Empty is
            the print hand. Read by `inscribe`, which paints a period face; a `Hand` writes in the
            face it was opened with, and refuses a setting that asks for another.
        small_caps: Whether small letters are set as capitals of a smaller size, read by `inscribe`.
        rise: How far the text is lifted off its line, in em units, as the "st" of "1st" is. Read by
            `inscribe`.
        word_space: Extra space at each space in the text, in em units; under 0 draws the words
            together. A joined face wants some, since a word's last stroke runs on into the space:
            0.15 to 0.2 holds the words of `notebook-cursive` and `quick-cursive` apart. Read by `inscribe`.

    Raises:
        ValueError: When both or neither of `anchor` and `path` is given, when a
            path has fewer than two points or is not `(x, y)` pairs, or when a setting along a path
            carries `lines`.
    """

    text: str
    size: float
    anchor: Point | None = None
    path: Sequence[Point] | np.ndarray | None = None
    align: Align = "start"
    slant: float = 0.0
    tracking: float = 0.0
    ink: str = "label"
    lines: tuple[str, ...] = ()
    backing_wash: bool = True
    face: str = ""
    small_caps: bool = False
    rise: float = 0.0
    word_space: float = 0.0

    def __post_init__(self) -> None:
        """Refuse a setting that does not say plainly how it is set."""
        if (self.anchor is None) == (self.path is None):
            msg = "a setting is set from an anchor or along a path, exactly one"
            raise ValueError(msg)
        if self.path is None:
            return
        if len(self.path) < _PATH_ENDS:
            msg = "a path to write along needs at least two points"
            raise ValueError(msg)
        if self.lines:
            msg = "a setting along a path writes one line"
            raise ValueError(msg)
        object.__setattr__(self, "path", _pairs(self.path))


def _pairs(path: Sequence[Point] | np.ndarray) -> tuple[Point, ...]:
    """The path's points as a tuple of float pairs, which hashes and which no caller can change.

    Raises:
        ValueError: When the points are not `(x, y)` pairs.
    """
    if any(len(np.atleast_1d(point)) != _PAIR for point in path):
        msg = "a path to write along is (x, y) points or an (n, 2) array"
        raise ValueError(msg)
    return tuple((float(x), float(y)) for x, y in path)


@dataclass
class Mark:
    """One stroke for the nib to run along, in display pixels.

    Attributes:
        pts: The points the stroke runs through, in display pixels.
        role: Sets the weight and whether the pen's angle modulates it.
        ink: The ink token or a `#rrggbb` colour.
        size: The type size the mark belongs to.
        pen: The per-instance wobble on the nib's angle, so no two words are
            written with the hand held at exactly the same tilt.
        line_angle: The angle, in radians from the page's horizontal with y
            down, of the line the stroke was written along: its glyph's
            tangent for a name set along a path, 0 for a flat block and for
            every mark that is not a glyph. The nib reads it only when its
            style says the nib follows the line.
        backing_wash: Whether the backing wash is lifted under this mark. A name written
            on its own water does not want one: the wash is there to make a name
            readable on ground it was not meant to be on, and a pale blob on a
            river reads as a hole in the water rather than as paint lifted off
            the paper.
    """

    pts: list[Point]
    role: str = "glyph"
    ink: str = "label"
    size: float = DEFAULT_LINE_PX
    pen: float = 0.0
    line_angle: float = 0.0
    backing_wash: bool = True
