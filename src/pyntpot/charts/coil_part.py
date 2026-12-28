"""A coil: amounts laid end to end as one ribbon that winds inwards, as W. E. B. Du Bois drew what was too long for his page.

Key type: `Coil`.

It works in full-size pixels and draws nothing. An amount is a length along the ribbon and not an area or an angle, so
a coil has a centre and a size of its own and stands on no panel and no dial.

Invariants: along the middle of the ribbon each amount is `px_each` pixels long for each one of it; the ribbon is as wide
all along, and never touches the turn outside it. Ribbons side by side touch one another and begin at one line.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_names
from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.table_checks import as_long_as, not_empty, numbers
from pyntpot.ink import Point
from pyntpot.letters import Setting

#: How finely the ribbon's way is followed: the angle between two points of it, in degrees.
_STEP_DEG = 1.0
#: The most of a ribbon's width its name is high, as a type size; the paper between them, and the room a letter is
#: allowed, in type sizes.
_FULL, _AWAY, _ROOM = 1.0, 0.6, 1.0
#: How far a letter's feet are from the middle of its height, in type sizes.
_FEET = 0.33


@dataclass(frozen=True, eq=False)
class Coil:
    """Amounts as lengths of ribbon, wound from the outside in: end to end in one, or each in its own, side by side.

    Attributes:
        centre: The middle of the coil, in full-size pixels.
        radius: How far from it the middle of the ribbon begins.
        amounts: The amounts in order along the ribbon, or from the outermost ribbon in.
        px_each: How many pixels long the ribbon is for each one of an amount.
        thick_px: How wide the ribbon is.
        gap_px: The paper between one turn and the next.
        colours: A colour for each amount; None is the manner's pots in turn.
        side_by_side: Whether each amount has a ribbon of its own. They begin at one line and wind in together, so
            that their lengths compare, and `thick_px` is each one's.
        names: What is lettered before the start of each ribbon, when they are side by side; empty for none.
        lead_px: How far the ribbon runs straight before it begins to wind, coming in from the left at the top.
        start_deg: Where it begins to wind, clockwise from the right; -90 is the top.

    Raises:
        ValueError: When there are no amounts, one is under 0 or missing, a size is not over 0, there is not one colour for each
            amount, or the ribbon is too long to wind in: the message says the longest that fits.
    """

    centre: Point
    radius: float
    amounts: npt.ArrayLike
    px_each: float
    thick_px: float = 26.0
    gap_px: float = 8.0
    colours: Sequence[str] | None = None
    side_by_side: bool = False
    names: Sequence[str] = ()
    lead_px: float = 0.0
    start_deg: float = -90.0

    def __post_init__(self) -> None:
        """Refuse a table that no coil can stand for."""
        amounts = numbers(self.amounts)
        not_empty("Coil", "amounts", amounts)
        wrong = np.flatnonzero(~((amounts >= 0) & np.isfinite(amounts)))
        if len(wrong):
            raise ValueError(
                f"Coil: amount {wrong[0]} is {amounts[wrong[0]]}, and a length is 0 or more"
            )
        sizes, rooms = (self.radius, self.px_each, self.thick_px), (self.gap_px, self.lead_px)
        if not (all(size > 0 for size in sizes) and all(room >= 0 for room in rooms)):
            raise ValueError(
                "Coil: radius, px_each and thick_px are over 0, and gap_px and lead_px 0 or more"
            )
        if self.colours is not None:
            as_long_as("Coil", amounts=amounts, colours=self.colours)
        if names := read_names(self.names):
            as_long_as("Coil", amounts=amounts, names=names)
            if not self.side_by_side:
                raise ValueError(
                    "Coil: names are for ribbons side by side; put a word by a stretch with a Paragraph"
                )
        lengths = amounts if self.side_by_side else np.array([amounts.sum()])
        most = np.array([self.longest_px(n) for n in range(len(lengths))])
        fits = most / np.maximum(lengths, 1e-12)
        if self.px_each > fits.min():
            n = int(fits.argmin())
            raise ValueError(
                f"Coil: ribbon {n} is {lengths[n] * self.px_each:.0f} pixels long, and {most[n]:.0f} wind in from "
                f"where it begins: px_each may be up to {fits[n]:.4g}"
            )

    def longest_px(self, ribbon: int = 0) -> float:
        """The longest ribbon that winds in, in pixels, with its lead."""
        return self.lead_px + float(self._turned(ribbon)[1][-1])

    @property
    def _pitch(self) -> float:
        """How much nearer the centre a ribbon is for each radian of its way."""
        ribbons = numbers(self.amounts).size if self.side_by_side else 1
        return (ribbons * self.thick_px + self.gap_px) / (2 * math.pi)

    def _start(self, ribbon: int) -> float:
        """How far from the centre the middle of a ribbon begins."""
        return self.radius - ribbon * self.thick_px

    def _turned(self, ribbon: int = 0) -> tuple[np.ndarray, np.ndarray]:
        """The angles a ribbon is followed at, in radians from its start, and how long it is to each."""
        pitch, start = self._pitch, self._start(ribbon)
        # The innermost turn keeps a bare middle as wide as the ribbon, or its own inner edge would cross itself.
        last = max(start - self.thick_px, 0.0) / pitch
        turn = np.linspace(0, last, max(math.ceil(math.degrees(last) / _STEP_DEG), 1) + 1)
        middle = (turn[1:] + turn[:-1]) / 2
        steps = np.hypot(start - pitch * middle, pitch) * np.diff(turn)
        return turn, np.append(0, np.cumsum(steps))

    def at(self, along_px: npt.ArrayLike, ribbon: int = 0) -> tuple[np.ndarray, np.ndarray]:
        """Places on the middle of a ribbon, so many pixels along it, and the step out from the centre at each.

        Args:
            along_px: Distances from the ribbon's start, `(n,)`.
            ribbon: Which one, from the outermost, when they are side by side.

        Returns:
            The places, `(n, 2)` full-size pixels, and the unit steps to the ribbon's outer side, `(n, 2)`.
        """
        far = np.atleast_1d(np.asarray(along_px, np.float64)) - self.lead_px
        turn, long = self._turned(ribbon)
        pitch = self._pitch
        turned = np.interp(far, long, turn)
        reach = self._start(ribbon) - pitch * turned
        angle = np.radians(self.start_deg) + turned
        out = np.stack([np.cos(angle), np.sin(angle)], axis=1)
        round_it = np.stack([-out[:, 1], out[:, 0]], axis=1)
        places = self.centre + reach[:, None] * out + np.minimum(far, 0)[:, None] * round_it
        # Square to the ribbon, which leans in a little as it winds.
        way = np.where(far[:, None] <= 0, round_it, reach[:, None] * round_it - pitch * out)
        way /= np.hypot(*way.T)[:, None]
        return places, np.stack([way[:, 1], -way[:, 0]], axis=1)

    def pieces(self) -> list[np.ndarray]:
        """Each amount's stretch of ribbon as a shape, in full-size pixels: down its outer edge and back up its inner."""
        out = []
        for places, off in self._stretches():
            half = off * self.thick_px / 2
            out.append(np.concatenate([places + half, (places - half)[::-1]]))
        return out

    def _stretches(self) -> list[tuple[np.ndarray, np.ndarray]]:
        """The middle of each amount's stretch, and the steps out from it."""
        amounts = numbers(self.amounts) * self.px_each
        if self.side_by_side:
            ends = [(n, 0.0, long) for n, long in enumerate(amounts.tolist())]
        else:
            stops = np.append(0, np.cumsum(amounts)).tolist()
            ends = [(0, first, last) for first, last in itertools.pairwise(stops)]
        out = []
        for ribbon, first, last in ends:
            turned = self._turned(ribbon)[1] + self.lead_px
            within = turned[(turned > first) & (turned < last)]
            out.append(self.at(np.concatenate([[first], within, [last]]), ribbon))
        return out

    def drawn(self, manner: Manner) -> Drawn:
        """Each stretch in its colour, the line round it, and its name."""
        pots = manner.pots if self.colours is None else tuple(self.colours)
        pieces, amounts = self.pieces(), numbers(self.amounts)
        colours, edges = [], []
        for n in np.flatnonzero(amounts > 0).tolist():
            middle = self._stretches()[n][0]
            colours.append(Coloured([pieces[n]], pots[n % len(pots)], solid=True, brushed=middle))
            edges.append(np.concatenate([pieces[n], pieces[n][:1]]))
        return Drawn(
            colours=colours, lines=[Inked(edges, "fine", "exact")], words=self._words(manner)
        )

    def _words(self, manner: Manner) -> list[Setting]:
        """Each ribbon's name before its start, on the line it runs along there."""
        size = min(manner.type_size(), _FULL * self.thick_px)
        words = []
        for n, name in enumerate(read_names(self.names)):
            if not name:
                continue
            (start,), (out,) = self.at([0.0], n)
            way = np.array([-out[1], out[0]])
            foot = start - _FEET * size * out
            path = np.stack([foot - way * _ROOM * len(name) * size, foot - way * _AWAY * size])
            words.append(Setting(name, size, path=path, align="end", face=manner.faces.words))
        return words
