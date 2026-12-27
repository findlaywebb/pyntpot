"""A key: one sample of a part that has no axis, with what it stands for.

Key type: `Key`, for a band's width, a wedge's area or a tally's bar.

It works in full-size pixels and draws nothing.

Invariants: the sample is drawn at the part's own scale, so a reader may measure the one with the other.
"""

import math
from dataclasses import dataclass, replace

import numpy as np

from pyntpot.charts.band_part import FlowBand
from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.tally_part import Tallies, inked_bars
from pyntpot.charts.wedge_part import Wedges
from pyntpot.ink import Point, brace
from pyntpot.letters import Setting

#: How long the sample of a band is, and the paper between a sample and its words, in figures' sizes.
_LONG, _AWAY = 5.0, 0.5
#: How deep the brace beside a band's sample is, in figures' sizes, and the least width that has one.
_BRACE, _BRACED = 0.45, 0.6
#: How far a letter's feet are from the middle of its height, in type sizes.
_FEET = 0.33


@dataclass(frozen=True, eq=False)
class Key:
    """One sample of a part, and what it stands for.

    Attributes:
        part: The band, the wedges or the tallies it is a sample of. Wedges by angle have no key: the size of each is
            its share of the whole, and no one size stands for an amount.
        amount: How much the sample stands for, over 0.
        text: What is lettered beside it, such as "100,000 men".
        at: The sample's left end, halfway down, in full-size pixels.
        colour: The sample's colour; None is the part's own, or the manner's next pot when it has none. A key that
            leaves both to the pots takes the next one, which is not its part's: name the colour on the part.

    Raises:
        ValueError: When the amount is not over 0, or the part is `Wedges` by angle.
    """

    part: FlowBand | Wedges | Tallies
    amount: float
    text: str
    at: Point
    colour: str | None = None

    def __post_init__(self) -> None:
        """Refuse a sample that has no size."""
        if not (self.amount > 0 and math.isfinite(self.amount)):
            raise ValueError(f"Key: amount is {self.amount}, and a sample is of an amount over 0")
        if isinstance(self.part, Wedges) and self.part.by == "angle":
            raise ValueError(
                "Key: by angle a wedge's size is its share of the whole, so no sample has a scale; "
                "say the amounts in the wedges' names"
            )

    def drawn(self, manner: Manner) -> Drawn:
        """The sample and its words."""
        match self.part:
            case FlowBand():
                sample, right = self._stretch(self.part, manner)
            case Wedges():
                sample, right = self._wedge(self.part, manner)
            case Tallies():
                sample, right = self._pile(self.part, manner)
        size = manner.type_size()
        foot = (right + _AWAY * size, self.at[1] + _FEET * size)
        return replace(
            sample, words=[Setting(self.text, size, anchor=foot, face=manner.faces.words)]
        )

    def _stretch(self, band: FlowBand, manner: Manner) -> tuple[Drawn, float]:
        """A stretch of the band as it draws itself, and a brace across its width."""
        size, (x, y) = manner.type_size(), self.at
        wide, right = band.width_px(self.amount), x + _LONG * size
        panel = replace(band.on, box=(x, y - 1, right, y + 1))
        (left, last), (foot, _) = panel.read([(x, y), (right, y)])
        sample = replace(
            band,
            on=panel,
            path=[(left, foot), (last, foot)],
            amounts=[self.amount],
            colour=self.colour or band.colour,
            side="middle",
            aside_px=0.0,
            figures=False,
        ).drawn(manner)
        if wide < _BRACED * size:
            return sample, right
        beside = right + 0.3 * size
        arms = brace((beside, y - wide / 2), (beside, y + wide / 2), -_BRACE * size)
        lines = [*sample.lines, Inked(arms, "fine", "exact")]
        return replace(sample, lines=lines), beside + _BRACE * size

    def _wedge(self, wedges: Wedges, manner: Manner) -> tuple[Drawn, float]:
        """One wedge on its side, its point to the left, of the angle it has on the dial, so that its area is its amount's."""
        dial = wedges.on
        sweep = dial.sweep_deg / len(wedges.turns())
        own = replace(dial, centre=self.at, start_deg=-sweep / 2, sweep_deg=sweep)
        ring = np.concatenate([[self.at], own.arc(0, 1, self.amount)])
        if sweep > 180:  # noqa: PLR2004 - over half a turn goes to the left of its own point
            ring[:, 0] += self.at[0] - ring[:, 0].min()
        colour = self.colour or (manner.pots if wedges.colours is None else wedges.colours)[0]
        edge = Inked([np.concatenate([ring, ring[:1]])], "fine", "exact")
        return Drawn(colours=[Coloured([ring], colour)], lines=[edge]), float(ring[:, 0].max())

    def _pile(self, tallies: Tallies, manner: Manner) -> tuple[Drawn, float]:
        """One pile, or a single bar, with its middle at the key's own."""
        panel = replace(tallies.on, box=(0, 0, 1, 1))
        off, slide = tallies.off_px, tallies.slide_px
        place = [float(np.ravel(axis)[0]) for axis in panel.read([(0, 0)])]
        colour = tallies.colour if self.colour is None else self.colour
        pile = replace(
            tallies,
            on=panel,
            at=[place],
            counts=[self.amount],
            away=-90.0,
            off_px=None if off is None or np.ndim(off) else off,
            slide_px=0.0 if np.ndim(slide) else slide,
            colour=colour,
            names=(),
        )
        bars = pile.piles()[0]
        every = np.concatenate(bars)
        low, high = every.min(axis=0), every.max(axis=0)
        shift = np.array([self.at[0] - low[0], self.at[1] - (low[1] + high[1]) / 2])
        inked = inked_bars(pile, [[bar + shift for bar in bars]])
        return Drawn(lines=[inked]), float((high + shift)[0])
