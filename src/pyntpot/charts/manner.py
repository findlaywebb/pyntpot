"""A manner: how a chart's plate is made, apart from what it shows.

Key types: `Manner`, the paper, the pens, the colour, the faces and the hand; `Pens`, `Colouring` and `Faces`, three of
its groups.

It holds settings and draws nothing. `COPPER_ENGRAVING` and the other ready ones are made in `ready_manners`;
`dataclasses.replace` makes another from one of them.

Invariants: a manner is frozen and says nothing of any data. No line drawn for a value strays from it by more than
`stray_px`.
"""

import math
from dataclasses import dataclass
from typing import Literal

from pyntpot.ink import Colour, Looseness, PaperStyle, Pen
from pyntpot.letters import ENGRAVED, InkingStyle

#: The type size of a figure when none is said, which suits a picture about 3200 pixels wide.
_FIGURE_PX = 30.0
#: The furthest `redraw_line` strays, as a multiple of a sway or a tremor.
_FURTHEST = 3.7
#: The furthest `ruled` strays: its ends by three of its slacks, and this much along the way.
_SLACKS, _ALONG_PX = 3.0, 0.5


@dataclass(frozen=True, kw_only=True)
class Pens:
    """The four pens of a plate, from the lightest line to the heaviest.

    Attributes:
        hair: A grid, and the lines that shade a bar.
        fine: Ticks, leaders, and the lit sides of a box.
        outline: The line of a figure, and round a shape.
        heavy: The shaded sides of a box.
    """

    hair: Pen
    fine: Pen
    outline: Pen
    heavy: Pen


@dataclass(frozen=True, kw_only=True)
class Colouring:
    """How colour goes on.

    Attributes:
        kind: `"wash"`, thin colour brushed on by hand, pooled here and thin there; `"crayon"`, a tint printed
            from a grained stone; or `"gouache"`, flat body colour with the brush's streaks in it.
        body: How strong it is, 0 to 1.
        miss_px: The most the colour misses its outline by, in full-size pixels.
        grain_px: The size of a crayon's grain, in full-size pixels; None is a fourteenth of the figures' size,
            so that a small print has a finer stone and not a coarser tint.
    """

    kind: Literal["crayon", "gouache", "wash"] = "wash"
    body: float = 0.25
    miss_px: float = 5.0
    grain_px: float | None = None


@dataclass(frozen=True, kw_only=True)
class Faces:
    """The faces a plate is lettered in, each a carried face's name or the path of a font.

    Attributes:
        title: The first row of a title and every other after it, in small capitals.
        between: The rows of the title between those.
        words: Notes and names.
        figures: The figures along an axis.
    """

    title: str = "engraver-roman"
    between: str = "copperplate"
    words: str = "engraver-italic"
    figures: str = "engraver-roman"


@dataclass(frozen=True, kw_only=True)
class Manner:
    """How a plate is made.

    Attributes:
        paper: The paper.
        black: The colour of the ink and of the letters.
        pots: The colours to hand, in the order that parts with no colour of their own take them.
        pens: The four pens.
        colouring: How colour goes on.
        faces: The faces.
        inking: How the letters are inked. Its own colour is not read: `black` is.
        type_px: The type size of a figure on an axis, to which every other size is in proportion. None is a
            hundredth of the picture's width, and 17 at the least.
        hand: How loosely a curve is drawn.
        slack_px: How far a ruled line's end lies to one side, about.
        shading_px: How far apart the lines are that shade a bar; 0 leaves a bar's colour bare.
        ruled_capitals: Whether words are lettered in capitals ruled with a pen and a set square, each as wide as it
            is in its face, and a title broad between two pencil lines.
        plate_mark: Whether the paper has the dent of a copper plate round the picture.
        damp: How wet the paper is when it is coloured.
    """

    paper: PaperStyle
    black: Colour
    pots: tuple[str, ...]
    pens: Pens
    colouring: Colouring
    faces: Faces = Faces()
    inking: InkingStyle = ENGRAVED
    type_px: float | None = None
    hand: Looseness = Looseness(sway_px=0.3, sway_cell_px=90)  # noqa: RUF009 - frozen
    slack_px: float = 0.4
    shading_px: float = 0.0
    ruled_capitals: bool = False
    plate_mark: bool = False
    damp: float = 0.2

    def __post_init__(self) -> None:
        """Refuse a manner with no colour to hand, or a type size of nothing."""
        if not self.pots:
            raise ValueError("a manner has at least one pot of colour")
        if self.type_px is not None and not 0 < self.type_px < math.inf:
            raise ValueError(f"type_px is over 0, got {self.type_px}")

    @property
    def stray_px(self) -> float:
        """The furthest a line drawn for a value lies from it, in full-size pixels."""
        free = _FURTHEST * (self.hand.sway_px + self.hand.tremor_px)
        return max(free, _SLACKS * self.slack_px + _ALONG_PX)

    def type_size(self, times: float = 1.0) -> float:
        """A type size in full-size pixels, so many times a figure's."""
        return times * (_FIGURE_PX if self.type_px is None else self.type_px)
