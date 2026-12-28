"""What a part of a chart wants drawn, before there is any paper.

Key types: `Drawn`, a part's shapes, stripes, lines and words; `Coloured`, shapes to colour, with a `Tone` when the colour is not
as strong all over them; `Striped`, lines to follow with a broad brush; `Inked`, lines and the pen that draws them; `ChartPart`, what every part can do.

Everything is in full-size pixels and nothing has a density: how colour goes on and how wide a pen is are
the `Manner`'s, and the painter puts the two together. A `Drawn` is itself a part, so shapes, lines and settings of a
caller's own go into a chart as one.

Invariants: these are frozen, and hold the caller's own arrays, which nothing writes into.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol, Self

import numpy as np

from pyntpot.ink import Box, Pen, Point
from pyntpot.letters import LabelledLines, Setting

if TYPE_CHECKING:
    from pyntpot.charts.manner import Manner

PenName = Literal["hair", "fine", "outline", "heavy"]
"""One of a manner's four pens, from a grid's to a border's."""


@dataclass(frozen=True, eq=False)
class Tone:
    """How strong a colour is from place to place, as the shade on a hill is.

    In gouache it is blended: next to nothing shows of the brush's strokes, which would run straight across the hills.

    Attributes:
        values: The strengths, `(rows, columns)`, each 0 or more and the top row first; between the middles of its cells a tone goes evenly from
            one to the next.
        box: What of the page they are spread over: its left, top, right and bottom, in full-size pixels. Past it the colour is not laid.

    Raises:
        ValueError: When a strength is under 0 or missing, or the box has no size.
    """

    values: np.ndarray
    box: Box

    def __post_init__(self) -> None:
        """Refuse strengths that no colour has."""
        if np.ndim(self.values) != 2 or not (np.asarray(self.values) >= 0).all():  # noqa: PLR2004 - rows and columns
            raise ValueError("Tone: values are rows and columns of strengths, each 0 or more")
        left, top, right, foot = self.box
        if not (left < right and top < foot):
            raise ValueError(f"Tone: a box is left, top, right and bottom, got {self.box}")


@dataclass(frozen=True, eq=False)
class Coloured:
    """Shapes filled with one colour.

    Attributes:
        shapes: Each shape's outline, `(n, 2)` full-size pixels.
        colour: A `#rrggbb`, or a pigment's name.
        holes: Shapes the colour is kept out of.
        strength: How strong the colour is beside the manner's own: one for all, one for each shape, or a `Tone` that lies over
            them.
        solid: Whether the shapes stand in front: hairlines stop at them, as a grid does at a bar, and no other
            colour is laid where they are.
        brushed: Which way body colour is brushed on: out from a point, `(x, y)`; along a line, `(n, 2)`; or None
            along the shape's longest side. Only gouache shows it.
        even: Whether the colour is laid evenly, because how dark it is stands for a number and is matched with a key: a wash without
            its pools, a crayon that does not tire, and a brush that is never fuller. Each keeps its grain, and is as dark in a small
            shape as in a large one. Otherwise it is thick in one place and thin in another, as a hand leaves it.
    """

    shapes: Sequence[np.ndarray]
    colour: str
    holes: Sequence[np.ndarray] = ()
    strength: float | Sequence[float] | Tone = 1.0
    solid: bool = False
    brushed: Point | np.ndarray | None = None
    even: bool = False


@dataclass(frozen=True)
class Striped:
    """Lines followed with a loaded brush, as Playfair's colourist followed the engraver's.

    Attributes:
        lines: The lines, `(n, 2)` full-size pixels each: the middle of the stripe.
        colour: A `#rrggbb`, or a pigment's name.
        width_px: How wide the brush is.
    """

    lines: Sequence[np.ndarray]
    colour: str
    width_px: float = 9.0


@dataclass(frozen=True)
class Inked:
    """Lines and what they are drawn with.

    Attributes:
        lines: The lines, `(n, 2)` full-size pixels each.
        pen: One of the manner's pens, by name, or a pen of the caller's.
        hand: `"ruled"` against a straightedge, a stroke for each straight run; `"free"`, as loosely as the
            manner's hand; or `"exact"`, through the points as they are.
        gives_way: Whether the lines stop where a solid shape or a word stands.
        dash_px: The lengths of a dash and of the gap after it; empty for a whole line.
        colour: A `#rrggbb`, or empty for the manner's black.
        widths: How wide each line is along it, as so many times the pen, sampled evenly from its first point to its last. Such lines
            are drawn `"exact"` and whole. None is as wide as the pen all along.

    Raises:
        ValueError: When there are widths and not one array for each line, or the lines are not exact and whole.
    """

    lines: Sequence[np.ndarray]
    pen: PenName | Pen = "outline"
    hand: Literal["ruled", "free", "exact"] = "ruled"
    gives_way: bool = False
    dash_px: tuple[float, ...] = ()
    colour: str = ""
    widths: Sequence[np.ndarray] | None = None

    def __post_init__(self) -> None:
        """Refuse widths that would be lost."""
        if self.widths is None:
            return
        if len(self.widths) != len(self.lines):
            raise ValueError(f"Inked: {len(self.lines)} lines and widths for {len(self.widths)}")
        if self.hand != "exact" or self.dash_px:
            raise ValueError(
                'Inked: lines with widths of their own are drawn whole and by hand="exact"'
            )


@dataclass(frozen=True)
class Drawn:
    """What a part wants drawn: colour that goes under, ink that goes over, and words that go last.

    Attributes:
        colours: Shapes to fill.
        stripes: Lines to follow with a broad brush, over the shapes.
        lines: Lines to ink.
        borders: Boxes to rule an engraved border round.
        words: Settings to letter. One with an `ink` of `"label"` is in the manner's black, and one with no `face`
            in the manner's face for words. One that was measured, by `paragraph` or `measure_setting`, is given
            its face before, or it is measured in another than it is lettered in; `Paragraph` sees to that.
        clear: Shapes of bare paper that hairlines stop at, besides those round each word.
    """

    colours: Sequence[Coloured] = ()
    stripes: Sequence[Striped] = ()
    lines: Sequence[Inked] = ()
    borders: Sequence[Box] = ()
    words: Sequence[Setting] = ()
    clear: Sequence[np.ndarray] = ()

    @classmethod
    def of(cls, labelled: LabelledLines, pen: PenName | Pen = "fine") -> Self:
        """The strokes and words of an `axis`, a `scale_bar` or a `leader` from `pyntpot.letters`."""
        return cls(lines=(Inked(labelled.lines, pen),), words=tuple(labelled.words))

    def drawn(self, manner: "Manner") -> "Drawn":
        """Itself: what is drawn already is a part of a chart as it stands."""
        return self


class ChartPart(Protocol):
    """A thing a chart shows: its grid, its bars, a note. Anything with this method is one.

    One that is a key to another part may say so in an attribute `pots_of`, that part itself. It is then handed the pots
    that the part was, wherever the two stand in the chart.
    """

    def drawn(self, manner: "Manner") -> Drawn:
        """What it wants drawn, in full-size pixels, in a manner whose type size and pots it reads."""
        ...
