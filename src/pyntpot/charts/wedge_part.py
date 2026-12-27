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
_FULL, _LEAST = 0.92, {"area": 0.6, "angle": 0.95}
#: For a name outside, in type sizes: how long its line is, the gap at either end of that, how far its feet are under
#: its middle, and how far apart two are.
_LEAD, _OFF, _FEET, _ROWS_APART = 1.3, 0.25, 0.33, 1.15
#: How far a wedge runs on under a smaller one on it, in pixels.
_LAP_PX = 5.0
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
        words, leaders = self._named(manner)
        lines = [*self._lines(), Inked(leaders, "fine")]
        return Drawn(colours=colours, lines=lines, words=words)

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
                # The larger runs on a little under the smaller, or paper shows between two edges that both miss.
                hidden = [self._drawn_in(n, place) for n in inner]
                # Each by itself, so that a stone that tires tires within a wedge: from one to the next it would be
                # read as a number.
                shown = [self.wedge(cause, place)]
                pot = pots[cause % len(pots)]
                out.append(Coloured(shown, pot, hidden, brushed=self.on.centre))
        return out

    def _drawn_in(self, cause: int, place: int) -> np.ndarray:
        """One wedge's outline with its arc some pixels nearer the centre."""
        off = self.wedge(cause, place) - self.on.centre
        far = np.hypot(*off.T)[:, None]
        return self.on.centre + off * np.clip(1 - _LAP_PX / np.maximum(far, 1e-9), 0, 1)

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

    def _named(self, manner: Manner) -> tuple[list[Setting], list[np.ndarray]]:
        """Each name round its wedge's arc, or level outside it with a short line where the arc is too short for it."""
        if not self.names:
            return [], []
        table = np.nan_to_num(self._table())
        reach = table.max(axis=0) if self.by == "area" else np.full(table.shape[1], self.on.most)
        size = manner.type_size(_NAME)
        round_it, apart = [], []
        for name, amount, (first, last) in zip(self.names, reach, self.turns(), strict=True):
            if not name or last <= first:
                continue
            word = Setting(
                name, size, path=[(0, 0), (1, 0)], align="middle", face=manner.faces.words
            )
            wide, tall = measure_setting(word)
            rim = float(self.on.radius_of(amount))
            away = max(rim, _RING * self.on.radius) + _AWAY * size
            angle = float(np.radians(self.on.start_deg + (first + last) / 2 * self.on.sweep_deg))
            share = _FULL * np.radians((last - first) * self.on.sweep_deg) * away / wide
            if share < _LEAST[self.by]:
                apart.append((replace(word, path=None, anchor=(0, 0)), angle, rim))
            else:
                round_it.append(self._round(word, (wide, tall), away, angle, min(share, 1.0)))
        words, leaders = self._apart(apart, manner)
        return round_it + words, leaders

    def _round(
        self, word: Setting, box: tuple[float, float], away: float, angle: float, share: float
    ) -> Setting:
        """A name along an arc, feet to the centre at the top of the dial and heads to it at the foot."""
        wide, tall = box
        below = np.sin(angle) > 0.02  # noqa: PLR2004 - level with the centre still reads as over it
        # Under the dial the words run the other way round, so that none is upside down.
        foot = away + (share * tall if below else 0.0)
        half = 0.75 * share * wide / foot
        turned = angle + np.linspace(half, -half, 41) * (1 if below else -1)
        path = np.stack([np.cos(turned), np.sin(turned)], axis=1) * foot + self.on.centre
        return replace(word, size=share * word.size, path=path)

    def _apart(
        self, names: Sequence[tuple[Setting, float, float]], manner: Manner
    ) -> tuple[list[Setting], list[np.ndarray]]:
        """Names level and beside the dial, down either side and none on another, each with its line from the rim."""
        words, leaders = [], []
        for side in (1, -1):
            here = [each for each in names if (np.cos(each[1]) >= 0) == (side > 0)]
            here.sort(key=lambda each: np.sin(each[1]) * each[2])
            if not here:
                continue
            size = here[0][0].size
            ways = np.array([(np.cos(angle), np.sin(angle)) for _, angle, _ in here])
            rims = np.array([rim for _, _, rim in here])[:, None]
            ends = self.on.centre + ways * (rims + _LEAD * size)
            ends[:, 1] = _spread(ends[:, 1], _ROWS_APART * size)
            for (word, _, _), begins, end in zip(
                here, self.on.centre + ways * (rims + _OFF * size), ends, strict=True
            ):
                leaders.append(np.array([begins, end]))
                place = (float(end[0] + side * _OFF * size), float(end[1] + _FEET * size))
                words.append(replace(word, anchor=place, align="start" if side > 0 else "end"))
        return words, leaders


def _spread(levels: np.ndarray, apart: float) -> np.ndarray:
    """Levels in order moved as little as it takes for each to be so far from the next."""
    steps = apart * np.arange(len(levels))
    down = np.maximum.accumulate(levels - steps) + steps
    up = np.minimum.accumulate((levels - steps)[::-1])[::-1] + steps
    return (down + up) / 2
