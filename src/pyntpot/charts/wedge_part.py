"""Wedges: amounts round a dial, by their area as Florence Nightingale drew them, or by their angle.

Key type: `Wedges`.

It works in full-size pixels and draws nothing.

Invariants: by area, a wedge measured from the centre has the share of the dial's circle that its amount has of `most`; by
angle, its turn is its share of the whole. Where causes share a wedge each shows only past the next smaller one, so no
two colours lie on one another. Wedges of one cause are of one tone, whatever their size.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Literal

import numpy as np
import numpy.typing as npt

from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Dial
from pyntpot.charts.table_checks import as_long_as
from pyntpot.letters import Setting, measure_setting

#: A name's size, in figures' sizes, and the paper between it and the widest wedge under it, in its own size.
_NAME, _AWAY = 1.2, 0.42
#: The least a name's ring is, as a share of the dial's radius, so that names over small wedges are clear of one another.
_RING = 0.30
#: How full of its wedge's arc a name may be, and the least share of its size it is shrunk to.
_FULL, _LEAST = 0.92, 0.6
#: The size of a name set outwards beside the others', and how far its feet are from its middle, in type sizes.
_OUTWARDS, _FEET = 0.85, 0.33
#: How far apart two amounts' radii are before there is a line between them, in pixels.
_APART_PX = 1.0


@dataclass(frozen=True, eq=False)
class Wedges:
    """Amounts round a dial, a wedge each.

    Attributes:
        on: The dial.
        amounts: The amounts in order round the dial; or a row of them for each cause, all measured from the
            centre. None or NaN is no wedge.
        colours: A colour for each cause, or for each wedge when `by` is `"angle"`; None is the manner's pots.
        names: What each wedge is called, lettered round its arc; empty for none.
        by: `"area"`: every wedge has the same angle and its area is its amount. `"angle"`: every wedge reaches the
            dial's radius and its angle is its share of the whole.
        hole: The share of the dial's radius left bare in the middle, when `by` is `"angle"`.

    Raises:
        ValueError: When the rows are not of one length, an amount is under 0 or over the dial's `most`, or several
            causes are given by angle.
    """

    on: Dial
    amounts: npt.ArrayLike | Sequence[Sequence[float | None]]
    colours: Sequence[str] | None = None
    names: Sequence[str] = ()
    by: Literal["angle", "area"] = "area"
    hole: float = 0.0

    def __post_init__(self) -> None:
        """Refuse a table that no wedges can stand for."""
        table = self._table()
        if self.names:
            as_long_as("Wedges", amounts=table[0], names=self.names)
        most = self.on.most if self.by == "area" else np.inf
        wrong = np.argwhere((table < 0) | (table > most * (1 + 1e-9)))
        if len(wrong):
            row, place = wrong[0]
            raise ValueError(
                f"Wedges: amount {place} of row {row} is {table[row, place]}, and the dial runs from 0 to {most}"
            )
        if self.by == "angle" and len(table) > 1:
            raise ValueError("Wedges: by angle there is one row of amounts, and more are given")
        if self.colours is not None:
            wanted = len(table) if self.by == "area" else table.shape[1]
            as_long_as("Wedges", colours=self.colours, wanted=range(wanted))

    def _table(self) -> np.ndarray:
        """The amounts, a row for each cause."""
        table = np.atleast_2d(np.asarray(self.amounts, np.float64))
        if table.ndim != 2:  # noqa: PLR2004 - rows and columns
            raise ValueError("Wedges: amounts are a row, or a row for each cause")
        return table

    def turns(self) -> np.ndarray:
        """Where each wedge begins and ends, `(n, 2)` turns of the dial."""
        table = self._table()
        if self.by == "area":
            ends = np.linspace(0, 1, table.shape[1] + 1)
        else:
            whole = np.nan_to_num(table[0])
            ends = np.concatenate([[0.0], np.cumsum(whole) / max(whole.sum(), 1e-12)])
        return np.stack([ends[:-1], ends[1:]], axis=1)

    def wedge(self, cause: int, place: int) -> np.ndarray:
        """One wedge's outline from the centre, in full-size pixels."""
        first, last = self.turns()[place]
        amount = self._table()[cause, place] if self.by == "area" else self.on.most
        inner = self.hole**2 * self.on.most if self.by == "angle" else 0.0
        return np.concatenate(
            [self.on.arc(first, last, amount), self.on.arc(last, first, inner)]
            if inner
            else [self.on.arc(first, last, amount), [self.on.centre]]
        )

    def drawn(self, manner: Manner) -> Drawn:
        """The wedges' colours, the lines round them, and their names."""
        pots = manner.pots if self.colours is None else tuple(self.colours)
        colours = self._by_area(pots) if self.by == "area" else self._by_angle(pots)
        return Drawn(colours=colours, lines=self._lines(), words=self._words(manner))

    def _by_area(self, pots: Sequence[str]) -> list[Coloured]:
        """Each cause's wedges less every smaller one there; where two are the same the later shows."""
        table = np.nan_to_num(self._table())
        out = []
        for cause, row in enumerate(table):
            for place in range(table.shape[1]):
                rank = table[:, place]
                if row[place] == 0 or (rank[cause + 1 :] == row[place]).any():
                    continue
                smaller = rank[(rank < row[place]) & (rank > 0)]
                inner = np.flatnonzero(rank == smaller.max())[:1].tolist() if len(smaller) else []
                hidden = [self.wedge(n, place) for n in inner]
                # Each by itself, so that a stone that tires tires within a wedge: from one to the next it would be
                # read as a number.
                shown = [self.wedge(cause, place)]
                pot = pots[cause % len(pots)]
                out.append(Coloured(shown, pot, hidden, brushed=self.on.centre))
        return out

    def _by_angle(self, pots: Sequence[str]) -> list[Coloured]:
        """Each wedge in its own colour."""
        amounts = np.nan_to_num(self._table()[0])
        return [
            Coloured([self.wedge(0, place)], pots[place % len(pots)], brushed=self.on.centre)
            for place in np.flatnonzero(amounts).tolist()
        ]

    def _lines(self) -> list[Inked]:
        """The line round each cause, the steps between two wedges, and a hair from the centre between them."""
        table = np.nan_to_num(self._table())
        turns = self.turns()
        if self.by == "angle":
            table = np.where(table > 0, self.on.most, 0.0)
        inner = self.hole**2 * self.on.most if self.by == "angle" else 0.0
        arcs, steps = [], []
        for row in table:
            radii = self.on.radius_of(row)
            before = np.roll(radii, 1) if self.on.sweep_deg == 360 else np.append(0, radii[:-1])  # noqa: PLR2004 - a whole turn
            for place, (first, last) in enumerate(turns):
                if radii[place] > _APART_PX and last > first:
                    arcs.append(self.on.arc(first, last, row[place]))
                if abs(radii[place] - before[place]) > _APART_PX:
                    other = self.on.most * (before[place] / self.on.radius) ** 2
                    amounts = sorted(max(amount, inner) for amount in (row[place], other))
                    steps.append(self.on.at(first, amounts))
        far = table.max(axis=0)
        beside = np.maximum(far, np.roll(far, 1) if self.on.sweep_deg == 360 else 0)  # noqa: PLR2004 - a whole turn
        spokes = [
            self.on.at(first, [inner, amount])
            for (first, _), amount in zip(turns, beside, strict=True)
            if amount > inner
        ]
        if self.on.sweep_deg < 360 and far[-1] > inner:  # noqa: PLR2004 - a fan has a last side
            spokes.append(self.on.at(1.0, [inner, far[-1]]))
        lines = [
            Inked(spokes, "fine" if self.by == "angle" else "hair"),
            Inked(steps, "fine"),
            Inked(arcs, "fine", "exact"),
        ]
        if inner:
            lines.append(Inked([self.on.arc(0, 1, inner)], "fine", "exact"))
        return lines

    def _words(self, manner: Manner) -> list[Setting]:
        """Each name round its arc, feet to the centre at the top of the dial and heads to it at the foot."""
        if not self.names:
            return []
        table = np.nan_to_num(self._table())
        reach = table.max(axis=0) if self.by == "area" else np.full(table.shape[1], self.on.most)
        size = manner.type_size(_NAME)
        words = []
        for name, amount, (first, last) in zip(self.names, reach, self.turns(), strict=True):
            if not name or last <= first:
                continue
            radius = max(float(self.on.radius_of(amount)), _RING * self.on.radius)
            words.append(self._round(name, (first, last), radius, size, manner))
        return words

    def _round(
        self, name: str, turns: tuple[float, float], radius: float, size: float, manner: Manner
    ) -> Setting:
        """One name along an arc outside its wedge, shrunk to the wedge's width where it is longer."""
        first, last = turns
        middle = (first + last) / 2
        word = Setting(name, size, path=[(0, 0), (1, 0)], align="middle", face=manner.faces.words)
        wide, tall = measure_setting(word)
        away = radius + _AWAY * size
        room = _FULL * np.radians((last - first) * self.on.sweep_deg) * away
        share = float(np.clip(room / wide, _LEAST, 1.0))
        angle = np.radians(self.on.start_deg + middle * self.on.sweep_deg)
        if room < _LEAST * wide:
            return self._outwards(word, away, wide, float(angle))
        below = np.sin(angle) > 0.02  # noqa: PLR2004 - level with the centre still reads as over it
        # Under the dial the words run the other way round, so that none is upside down.
        foot = away + (share * tall if below else 0.0)
        half = 0.75 * share * wide / foot
        round_it = angle + np.linspace(half, -half, 41) * (1 if below else -1)
        path = np.stack([np.cos(round_it), np.sin(round_it)], axis=1) * foot + self.on.centre
        return replace(word, size=share * size, path=path)

    def _outwards(self, word: Setting, away: float, wide: float, angle: float) -> Setting:
        """A name too long for its wedge's arc: on the line out from the centre, reading from left to right."""
        size = _OUTWARDS * word.size
        way = np.array([np.cos(angle), np.sin(angle)])
        reads = way if way[0] >= 0 else -way
        foot = _FEET * size * np.array([-reads[1], reads[0]])
        ends = np.array([[0.0], [2.0 * wide]]) * way + self.on.centre + away * way + foot
        if way[0] >= 0:
            return replace(word, size=size, path=ends, align="start")
        return replace(word, size=size, path=ends[::-1], align="end")
