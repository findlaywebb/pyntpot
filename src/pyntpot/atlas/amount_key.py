"""The key to a map of discs, of bands or of dots: one of them, of a round amount, and what it stands for.

Key type: `AmountKey`.

It works in full-size pixels and draws nothing.

Invariants: the sample is at the scale of the map's own discs or bands and as strong in colour, so that one can be measured with the other;
a sample of dots is as many as the amount is of them.
"""

import math
from dataclasses import dataclass, replace

import numpy as np

from pyntpot.atlas.discs_part import Discs, round_edge
from pyntpot.atlas.dots_part import Dots, touched
from pyntpot.atlas.flows_part import Flows
from pyntpot.atlas.step_colours import whole_strength
from pyntpot.charts import Coloured, Drawn, FlowBand, Inked, Key, Manner
from pyntpot.ink import Point
from pyntpot.letters import Setting

#: The paper between a disc and its words, and how far a letter's feet are under its middle, in type sizes.
_AWAY, _FEET = 0.5, 0.33
#: How far apart two dots are, in dots, and the most there are in a row.
_DOTS_APART, _MOST_DOTS = 1.6, 10


@dataclass(frozen=True, eq=False)
class AmountKey:
    """A disc or a stretch of a band as large as an amount, or the dots that come to it, and what it stands for.

    Attributes:
        part: The discs, the bands or the dots of the map.
        amount: How much the sample stands for, over 0; of dots, what one stands for or so many times that.
        text: What is lettered beside it, such as "a million people"; one row.
        at: The sample's left end, halfway down, in full-size pixels.
        colour: Its colour. None is the one that they all have, named or from the manner's pots; when they have several a disc or
            a band is the paper's, with an edge, and a dot black.

    Raises:
        ValueError: When the amount is not over 0, or is no whole number of dots up to ten.
    """

    part: Discs | Flows | Dots
    amount: float
    text: str
    at: Point
    colour: str | None = None

    def __post_init__(self) -> None:
        """Refuse a sample that has no size."""
        if not (self.amount > 0 and math.isfinite(self.amount)):
            raise ValueError(
                f"AmountKey: amount is {self.amount}, and a sample is of an amount over 0"
            )
        if isinstance(self.part, Dots):
            count = self.amount / self.part.each
            if not (abs(count - round(count)) < 1e-6 and 1 <= round(count) <= _MOST_DOTS):  # noqa: PLR2004 - a rounding error
                raise ValueError(
                    f"AmountKey: a dot is {self.part.each:g}, so {self.amount:g} is {count:g} dots: a sample is of one to "
                    f"{_MOST_DOTS}, and whole"
                )

    @property
    def pots_of(self) -> Discs | Flows | Dots:
        """The part whose pots it is drawn with."""
        return self.part

    def drawn(self, manner: Manner) -> Drawn:
        """The sample and its words."""
        own = manner.pots[0] if self.part.colours is None else self.part.colours
        match self.part:
            case Discs() as discs:
                drawn = self._disc(discs, manner)
                own = own if discs.causes == 1 else None
            case Flows() as flows:
                drawn = self._band(flows, manner)
            case Dots() as dots:
                return self._row(dots, manner)
        colour = self.colour or (own if isinstance(own, str) else None)
        shapes = [ring for each in drawn.colours for ring in each.shapes]
        if colour is None:
            closed = [np.concatenate([ring, ring[:1]]) for ring in shapes]
            return replace(drawn, colours=[], lines=[*drawn.lines, Inked(closed, "fine", "exact")])
        strength = whole_strength(manner.colouring)
        return replace(drawn, colours=[Coloured(shapes, colour, strength=strength, solid=True)])

    def _disc(self, discs: Discs, manner: Manner) -> Drawn:
        """One disc on its side, and its words to the right."""
        size, (x, y) = manner.type_size(), self.at
        radius = discs.radius_of(self.amount)
        ring = round_edge(np.array([x + radius, y]), radius)
        anchor = (x + 2 * radius + _AWAY * size, y + _FEET * size)
        word = Setting(self.text, size, anchor=anchor, face=manner.faces.words)
        return Drawn(
            colours=[Coloured([ring], manner.pots[0])],
            lines=[Inked([ring], "fine", "exact")],
            words=[word],
        )

    def _row(self, dots: Dots, manner: Manner) -> Drawn:
        """The dots in a row, and their words."""
        size, (x, y) = manner.type_size(), self.at
        count = round(self.amount / dots.each)
        across = x + dots.size_px * (0.5 + _DOTS_APART * np.arange(count))
        own = dots.colours if isinstance(dots.colours, str) else ""
        row = touched(np.stack([across, np.full(count, y)], 1), dots.size_px, self.colour or own)
        anchor = (float(across[-1]) + dots.size_px / 2 + _AWAY * size, y + _FEET * size)
        word = Setting(self.text, size, anchor=anchor, face=manner.faces.words)
        return Drawn(lines=[row], words=[word])

    def _band(self, flows: Flows, manner: Manner) -> Drawn:
        """A stretch of a band, a brace across it and its words."""
        page = flows.on.page
        left, top, right, _ = page.box
        way = [(left, top), (right, top)]
        band = FlowBand(page, way, 1.0, flows.px_each, colour=manner.pots[0])
        return Key(band, self.amount, self.text, self.at).drawn(manner)
