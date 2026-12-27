"""A coil: amounts laid end to end as one ribbon that winds inwards, as W. E. B. Du Bois drew what was too long for his page.

Key type: `Coil`.

It works in full-size pixels and draws nothing. An amount is a length along the ribbon and not an area or an angle, so
a coil has a centre and a size of its own and stands on no panel and no dial.

Invariants: along the middle of the ribbon each amount is `px_each` pixels long for each one of it; the ribbon is as wide
all along, and never touches the turn outside it.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.table_checks import as_long_as, numbers
from pyntpot.ink import Point

#: How finely the ribbon's way is followed: the angle between two points of it, in degrees.
_STEP_DEG = 1.0


@dataclass(frozen=True, eq=False)
class Coil:
    """Amounts as lengths of one ribbon, wound from the outside in.

    Attributes:
        centre: The middle of the coil, in full-size pixels.
        radius: How far from it the middle of the ribbon begins.
        amounts: The amounts in order along the ribbon.
        px_each: How many pixels long the ribbon is for each one of an amount.
        thick_px: How wide the ribbon is.
        gap_px: The paper between one turn and the next.
        colours: A colour for each amount; None is the manner's pots in turn.
        lead_px: How far the ribbon runs straight before it begins to wind, coming in from the left at the top.
        start_deg: Where it begins to wind, clockwise from the right; -90 is the top.

    Raises:
        ValueError: When an amount is under 0 or missing, a size is not over 0, there is not one colour for each
            amount, or the ribbon is too long to wind in: the message says the longest that fits.
    """

    centre: Point
    radius: float
    amounts: npt.ArrayLike
    px_each: float
    thick_px: float = 26.0
    gap_px: float = 8.0
    colours: Sequence[str] | None = None
    lead_px: float = 0.0
    start_deg: float = -90.0

    def __post_init__(self) -> None:
        """Refuse a table that no coil can stand for."""
        amounts = numbers(self.amounts)
        wrong = np.flatnonzero(~(amounts >= 0))
        if len(wrong):
            raise ValueError(
                f"Coil: amount {wrong[0]} is {amounts[wrong[0]]}, and a length is 0 or more"
            )
        sizes = (self.radius, self.px_each, self.thick_px)
        if min(sizes) <= 0 or min(self.gap_px, self.lead_px) < 0:
            raise ValueError(
                "Coil: radius, px_each and thick_px are over 0, and gap_px and lead_px 0 or more"
            )
        if self.colours is not None:
            as_long_as("Coil", amounts=amounts, colours=self.colours)
        long, most = float(amounts.sum()) * self.px_each, self.longest_px()
        if long > most:
            raise ValueError(
                f"Coil: the ribbon is {long:.0f} pixels long, and {most:.0f} wind in from a radius of {self.radius}: "
                f"px_each may be up to {most / float(amounts.sum()):.4g}"
            )

    def longest_px(self) -> float:
        """The longest ribbon that winds in, in pixels, with its lead."""
        return self.lead_px + float(self._turned()[1][-1])

    def _turned(self) -> tuple[np.ndarray, np.ndarray]:
        """The angles the ribbon is followed at, in radians from its start, and how long it is to each."""
        pitch = (self.thick_px + self.gap_px) / (2 * math.pi)
        # The innermost turn keeps a bare middle as wide as the ribbon, or its own inner edge would cross itself.
        last = max(self.radius - self.thick_px, 0.0) / pitch
        turn = np.linspace(0, last, max(math.ceil(math.degrees(last) / _STEP_DEG), 1) + 1)
        reach = self.radius - pitch * turn
        middle = (turn[1:] + turn[:-1]) / 2
        steps = np.hypot(self.radius - pitch * middle, pitch) * np.diff(turn)
        return turn, np.append(0, np.cumsum(steps)) if len(reach) > 1 else np.zeros(1)

    def at(self, along_px: npt.ArrayLike) -> tuple[np.ndarray, np.ndarray]:
        """Places on the middle of the ribbon, so many pixels along it, and the step out from the centre at each.

        Args:
            along_px: Distances from the ribbon's start, `(n,)`.

        Returns:
            The places, `(n, 2)` full-size pixels, and the unit steps to the ribbon's outer side, `(n, 2)`.
        """
        far = np.atleast_1d(np.asarray(along_px, np.float64)) - self.lead_px
        turn, long = self._turned()
        pitch = (self.thick_px + self.gap_px) / (2 * math.pi)
        turned = np.interp(far, long, turn)
        reach = self.radius - pitch * turned
        angle = np.radians(self.start_deg) + turned
        out = np.stack([np.cos(angle), np.sin(angle)], axis=1)
        round_it = np.stack([-out[:, 1], out[:, 0]], axis=1)
        places = self.centre + reach[:, None] * out + np.minimum(far, 0)[:, None] * round_it
        # Square to the ribbon, which leans in a little as it winds.
        way = np.where(far[:, None] < 0, round_it, reach[:, None] * round_it - pitch * out)
        way /= np.hypot(*way.T)[:, None]
        return places, np.stack([way[:, 1], -way[:, 0]], axis=1)

    def pieces(self) -> list[np.ndarray]:
        """Each amount's stretch of the ribbon as a shape, in full-size pixels."""
        ends = np.append(0, np.cumsum(numbers(self.amounts))) * self.px_each
        turned = self._turned()[1] + self.lead_px
        out = []
        for first, last in itertools.pairwise(ends):
            within = turned[(turned > first) & (turned < last)]
            places, off = self.at(np.concatenate([[first], within, [last]]))
            half = off * self.thick_px / 2
            out.append(np.concatenate([places + half, (places - half)[::-1]]))
        return out

    def drawn(self, manner: Manner) -> Drawn:
        """Each stretch in its colour, and the line round it."""
        pots = manner.pots if self.colours is None else tuple(self.colours)
        there = [
            (piece, pots[n % len(pots)])
            for n, (piece, amount) in enumerate(
                zip(self.pieces(), numbers(self.amounts), strict=True)
            )
            if amount > 0
        ]
        edges = [np.concatenate([piece, piece[:1]]) for piece, _ in there]
        return Drawn(
            colours=[Coloured([piece], colour, solid=True) for piece, colour in there],
            lines=[Inked(edges, "fine", "exact")],
        )
