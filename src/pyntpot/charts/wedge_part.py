"""Wedges: amounts round a dial, by their area as Florence Nightingale drew them, or by their angle.

Key type: `Wedges`.

It works in full-size pixels and draws nothing.

Invariants: by area, a wedge measured from the centre has the share of the dial's circle that its amount has of `most`; by
angle, its turn is its share of the whole. Where causes share a wedge each shows only past the next smaller one, or past
the one before it where they are stacked, so no two colours lie on one another. Wedges of one cause are of one tone, whatever their size.
"""

import logging
from collections.abc import Sequence, Sized
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import Literal

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column, read_names
from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Dial
from pyntpot.charts.table_checks import as_long_as
from pyntpot.ink import pigment, rgb
from pyntpot.letters import Setting, measure_setting

log = logging.getLogger(__name__)

#: A name's size, in figures' sizes, and the paper between it and the widest wedge under it, in its own size.
_NAME, _AWAY = 1.2, 0.42
#: The least a name's ring is, as a share of the dial's radius, so that names over small wedges are clear of one another.
_RING = 0.30
#: How full of its wedge's arc a name may be, and the least share of its size it is shrunk to.
_FULL, _LEAST = 0.92, {"area": 0.6, "angle": 0.95}
#: For a name outside, in type sizes: how long its line is, the gap at either end of that, how far its feet are under
#: its middle, and how far apart two are.
_LEAD, _OFF, _FEET, _ROWS_APART = 1.3, 0.25, 0.33, 1.15
#: How far a wedge runs on under the one it meets, in pixels, where that is less than a third of what shows there.
_LAP_PX = 5.0
#: How far apart two amounts' radii are before there is a line between them, in pixels.
_APART_PX = 1.0


@dataclass(frozen=True, eq=False)
class Wedges:
    """Amounts round a dial, a wedge each.

    Attributes:
        on: The dial.
        amounts: The amounts in order round the dial; or a row of them for each cause, all measured from the
            centre. None or NaN is no wedge. Of two causes with one amount in a wedge only the later is seen, as on
            Nightingale's own diagram, and the log has a warning: say so in a note, or have them `stacked`.
        colours: A colour for each cause, or for each wedge when `by` is `"angle"`; None is the manner's pots.
        names: What each wedge is called, lettered round its arc; empty for none. By angle an amount that is 0
            or missing has no wedge, so its name is not lettered, and the log has a warning.
        by: `"area"`: every wedge has the same angle and its area is its amount. `"angle"`: every wedge reaches the
            dial's radius and its angle is its share of the whole.
        hole: The share of the dial's radius left bare in the middle, when `by` is `"angle"`.
        stacked: Whether the causes of one wedge lie end to end, the first at the centre, so that what shows of each is
            its amount and the whole wedge is their sum. Otherwise each is measured from the centre, as Florence
            Nightingale's are, and what shows of it is what it has over the next smaller one.

    Raises:
        ValueError: When there are no amounts, the rows are not of one length, an amount is under 0 or not finite, or a
            wedge goes over the dial's `most`; when several causes, `stacked` or amounts that come to 0 are given by
            angle; or when `hole` is not from 0 to under 1, or is given by area.
    """

    on: Dial
    amounts: npt.ArrayLike | Sequence[Sequence[float | None]]
    colours: Sequence[str] | None = None
    names: Sequence[str] = ()
    by: Literal["angle", "area"] = "area"
    hole: float = 0.0
    stacked: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that no wedges can stand for."""
        if isinstance(self.amounts, Sequence):
            rows = [row for row in self.amounts if isinstance(row, Sized)]
            as_long_as("Wedges", **{f"row {n}": row for n, row in enumerate(rows)})
        table = self._table()
        if not table.size:
            raise ValueError("Wedges: there are no amounts")
        if names := read_names(self.names):
            as_long_as("Wedges", amounts=table[0], names=names)
        most = self.on.most if self.by == "area" else np.inf
        wrong = np.argwhere((table < 0) | (table > most * (1 + 1e-9)) | np.isinf(table))
        if len(wrong):
            row, place = wrong[0]
            raise ValueError(
                f"Wedges: amount {place} of row {row} is {table[row, place]}, and "
                + (
                    f"the dial runs from 0 to {most}"
                    if self.by == "area"
                    else "a share is of 0 or more"
                )
            )
        self._refuse_shares(table)
        high = self._reaches().max(axis=0)
        past = np.flatnonzero(high > most * (1 + 1e-9))
        if len(past):
            raise ValueError(
                f"Wedges: the amounts of wedge {past[0]} come to {high[past[0]]}, "
                f"and the dial runs from 0 to {most}"
            )
        if self.colours is not None:
            wanted = len(table) if self.by == "area" else table.shape[1]
            as_long_as("Wedges", colours=self.colours, wanted=range(wanted))

    def _refuse_shares(self, table: np.ndarray) -> None:
        """Refuse what no wedge can be by angle, and a hole where there is none."""
        if not 0 <= self.hole < 1 or (self.hole and self.by == "area"):
            raise ValueError(
                f"Wedges: hole is {self.hole}, and by angle it is from 0 to under 1; by area there is none"
            )
        if self.by == "angle":
            if len(table) > 1 or self.stacked:
                raise ValueError(
                    "Wedges: by angle there is one row of amounts, and more are given, or it is stacked"
                )
            if not np.nansum(table):
                raise ValueError("Wedges: by angle the amounts come to 0, and none has a share")

    def _table(self) -> np.ndarray:
        """The amounts, a row for each cause."""
        table = np.atleast_2d(read_column(self.amounts, np.float64))
        if table.ndim != 2:  # noqa: PLR2004 - rows and columns
            raise ValueError("Wedges: amounts are a row, or a row for each cause")
        return table

    def _reaches(self) -> np.ndarray:
        """The amount each cause's wedge goes out to, a row for each: its own, or where they are stacked the sum so far."""
        table = np.nan_to_num(self._table())
        # A cause with nothing there has no edge, or it would be taken for the one it stands on.
        return np.where(table > 0, np.cumsum(table, axis=0), 0.0) if self.stacked else table

    def turns(self) -> np.ndarray:
        """Where each wedge begins and ends, `(n, 2)` turns of the dial."""
        table = self._table()
        if self.by == "area":
            ends = np.linspace(0, 1, table.shape[1] + 1)
        else:
            whole = np.nan_to_num(table[0])
            ends = np.concatenate([[0.0], np.cumsum(whole) / whole.sum()])
        return np.stack([ends[:-1], ends[1:]], axis=1)

    def wedge(self, cause: int, place: int) -> np.ndarray:
        """One wedge's outline from the centre, in full-size pixels; where they are stacked, with those it stands on."""
        first, last = self.turns()[place]
        amount = self._reaches()[cause, place] if self.by == "area" else self.on.most
        inner = self.hole**2 * self.on.most if self.by == "angle" else 0.0
        return np.concatenate(
            [self.on.arc(first, last, amount), self.on.arc(last, first, inner)]
            if inner
            else [self.on.arc(first, last, amount), [self.on.centre]]
        )

    def drawn(self, manner: Manner) -> Drawn:
        """The wedges' colours, the lines round them, and their names."""
        pots = manner.pots if self.colours is None else tuple(self.colours)
        colours = (
            self._by_area(pots, covers=manner.colouring.kind == "gouache")
            if self.by == "area"
            else self._by_angle(pots)
        )
        words, leaders = self._named(manner)
        lines = [*self._lines(), Inked(leaders, "fine")]
        return Drawn(colours=colours, lines=lines, words=words)

    def _by_area(self, pots: Sequence[str], *, covers: bool) -> list[Coloured]:
        """Each cause's wedges less every smaller one there; where two are the same the later shows.

        Where two meet the one that shows through the other runs on a little under it, or paper would show between
        two edges that both miss. The edge that is read is then where the amount puts it: the darker's, or in paint
        that covers the later's.
        """
        pot_of = [pots[cause % len(pots)] for cause in range(len(self._table()))]
        light = [0.0 if covers else float(rgb(pigment(pot).colour).mean()) for pot in pot_of]
        out: dict[tuple[int, int], Coloured] = {}
        for place in range(self._table().shape[1]):
            shown = self._shown(place)
            for cause in np.flatnonzero(self._reaches()[:, place] > 0).tolist():
                if cause not in shown:
                    msg = "Wedges: cause %d is not seen in wedge %d, where a later one is %g too"
                    log.warning(msg, cause, place, self._table()[cause, place])
            radii = [float(self.on.radius_of(self._reaches()[cause, place])) for cause in shown]
            laps = [min(_LAP_PX, (a - b) / 3) for a, b in pairwise(radii)]
            under = [(light[a], -a) > (light[b], -b) for a, b in pairwise(shown)]
            for n, cause in enumerate(shown):
                grown = 0.0 if n == 0 or under[n - 1] else laps[n - 1]
                hidden = [
                    self._moved(inner, place, -laps[n] if under[n] else 0.0)
                    for inner in shown[n + 1 : n + 2]
                ]
                # Each by itself, so that a stone that tires tires within a wedge: from one to the next it would be
                # read as a number.
                shape = self._moved(cause, place, grown)
                out[cause, place] = Coloured([shape], pot_of[cause], hidden, brushed=self.on.centre)
        return [out[key] for key in sorted(out)]

    def _shown(self, place: int) -> list[int]:
        """The causes that are seen at a place, from the largest amount to the smallest."""
        amounts = self._reaches()[:, place]
        last = {float(amount): cause for cause, amount in enumerate(amounts) if amount > 0}
        return [last[amount] for amount in sorted(last, reverse=True)]

    def _moved(self, cause: int, place: int, out_px: float) -> np.ndarray:
        """One wedge's outline with its arc some pixels further from the centre, or nearer."""
        off = self.wedge(cause, place) - self.on.centre
        far = np.maximum(np.hypot(*off.T)[:, None], 1e-9)
        return self.on.centre + off * np.where(far > 1, np.maximum(1 + out_px / far, 0), 1)

    def _by_angle(self, pots: Sequence[str]) -> list[Coloured]:
        """Each wedge in its own colour."""
        amounts = np.nan_to_num(self._table()[0])
        return [
            Coloured([self.wedge(0, place)], pots[place % len(pots)], brushed=self.on.centre)
            for place in np.flatnonzero(amounts).tolist()
        ]

    def _lines(self) -> list[Inked]:
        """The line round each cause, the steps between two wedges, and a hair from the centre between them."""
        table = self._reaches()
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
        names = read_names(self.names)
        if not names:
            return [], []
        table = self._reaches()
        reach = table.max(axis=0) if self.by == "area" else np.full(table.shape[1], self.on.most)
        size = manner.type_size(_NAME)
        round_it, apart = [], []
        for place, (name, amount, (first, last)) in enumerate(
            zip(names, reach, self.turns(), strict=True)
        ):
            if not name:
                continue
            if last <= first:
                msg = "Wedges: %r is not lettered: its amount is %g, and by angle that is no wedge"
                log.warning(msg, name, self._table()[0, place])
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
