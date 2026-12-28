"""What goes from one place to another as a band as wide as its amount: Charles Joseph Minard's emigrants of 1858.

Key type: `Flows`.

It works in full-size pixels and draws nothing. It bends no band round what is in its way: a way of the caller's own is a
`charts.FlowBand` along `MapPanel.lines`.

Invariants: every band has one scale and is never widened to be seen; it follows the shortest way over the Earth and is cut where that leaves
the map; those between the same two places lie side by side, and what goes one way is on the other side of what comes back.
"""

import math
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np
import numpy.typing as npt

from pyntpot.atlas.map_panel import Area, MapPanel
from pyntpot.atlas.standing import Standing, standing_places
from pyntpot.atlas.step_colours import whole_strength, written
from pyntpot.atlas.table_rows import on_the_map
from pyntpot.charts import Drawn, FlowBand, Inked, Manner
from pyntpot.charts.table_checks import as_long_as, numbers
from pyntpot.ink import pigment, rgb
from pyntpot.letters import Setting

#: How wide a band is that needs no line down it to be seen where the colour is thin, in pixels.
_THIN_PX = 6.0
#: How near two places are that are one, and two points of a way that are, in pixels.
_ONE_PX, _SAME_PX = 0.5, 1e-6


@dataclass(frozen=True, eq=False)
class Flows:
    """Bands from place to place, each as wide as what goes along it, the widest undermost.

    A band under six pixels wide has a line down it in its colour, which shows where it goes and stands for no amount.

    Attributes:
        on: The map.
        starts: Where each comes from: names or codes, whose bands begin well inside the country; or `(n, 2)` longitudes and
            latitudes.
        ends: Where each goes to, in the same way; one may be by name and the other by place.
        amounts: How much goes, one for each row. One of 0 has no band.
        px_each: How many full-size pixels wide a band is for each one of the amount.
        colours: One for all, or one for each; None is the manner's first pot.
        among: What the names are looked up in: a continent, some countries, or regions of the caller's own.
        figures: Whether each band has its amount lettered on it, or how an amount is written, as `charts.FlowBand` has it.
        may_leave_out: Whether rows with an end that is not on this map are left out, and are then in `left_out`. Otherwise they
            are refused.

    Raises:
        ValueError: When a name finds nothing, an end is not on the map, both ends are one place or are opposite on the Earth, an amount is
            missing or under 0, or a column is not as long as the others.
    """

    on: MapPanel
    starts: Sequence[str] | npt.ArrayLike
    ends: Sequence[str] | npt.ArrayLike
    amounts: npt.ArrayLike
    px_each: float
    colours: str | Sequence[str] | None = None
    among: Area | None = None
    figures: bool | Callable[[float], str] = False
    may_leave_out: bool = False

    def __post_init__(self) -> None:
        """Refuse a table that no bands stand for."""
        if not 0 < self.px_each < math.inf:
            raise ValueError("Flows: px_each is over 0 and finite")
        (starts, ends), amounts = self._stood, numbers(self.amounts)
        as_long_as("Flows", starts=starts.names, ends=ends.names, amounts=amounts)
        if not (self.colours is None or isinstance(self.colours, str)):
            as_long_as("Flows", starts=starts.names, colours=self.colours)
        wrong = np.flatnonzero(~(np.isfinite(amounts) & (amounts >= 0)))
        if len(wrong):
            row = int(wrong[0])
            told = "no amount" if np.isnan(amounts[row]) else f"{amounts[row]:g}"
            raise ValueError(
                f"Flows: row {row}, {self._called[row]}, has {told}: a band is of 0 or more"
            )
        near = np.hypot(*(starts.points - ends.points).T) < _ONE_PX
        if near.any():
            row = int(near.argmax())
            raise ValueError(f"Flows: row {row}, {self._called[row]}, begins and ends in one place")
        self._ways  # noqa: B018 - refuses rows off the map, and places with no one way between them

    @cached_property
    def _stood(self) -> tuple[Standing, Standing]:
        """The places that the bands begin at, and those they end at."""
        first, last = (
            standing_places("Flows", self.on, which, self.among, often=True)
            for which in (self.starts, self.ends)
        )
        return first, last

    @cached_property
    def _called(self) -> list[str]:
        """What each row is called."""
        starts, ends = self._stood
        return [f"{first} to {last}" for first, last in zip(starts.names, ends.names, strict=False)]

    @cached_property
    def _there(self) -> np.ndarray:
        """Which rows have both their ends on the map."""
        starts, ends = self._stood
        shown = (starts.shown & ends.shown).tolist()
        return on_the_map("Flows", self._called, shown, may_leave_out=self.may_leave_out)

    @property
    def left_out(self) -> tuple[str, ...]:
        """The rows with an end that is not on this map, such as `"Syria to Canada"`."""
        return tuple(
            name for name, there in zip(self._called, self._there, strict=True) if not there
        )

    @cached_property
    def _ways(self) -> dict[int, list[np.ndarray]]:
        """The pieces of each row's way that the map shows, in full-size pixels, of those that something goes along."""
        starts, ends = self._stood
        ways: dict[int, list[np.ndarray]] = {}
        for row in np.flatnonzero(self._there & (numbers(self.amounts) > 0)).tolist():
            try:
                pieces = self.on.lines(np.stack([starts.places[row], ends.places[row]]))
            except ValueError as exc:
                raise ValueError(
                    f"Flows: row {row}, {self._called[row]}, has its ends on opposite sides of the Earth, and every way between "
                    "them is as short: draw the way it goes, with charts.FlowBand along MapPanel.lines"
                ) from exc
            ways[row] = [way for way in map(_apart, pieces) if len(way) > 1]
        return ways

    @property
    def bands(self) -> list[FlowBand]:
        """The bands, the widest first; a way that the map cuts has one for each piece of it."""
        return [band for pieces in self._by_row for band in pieces]

    @cached_property
    def _by_row(self) -> list[list[FlowBand]]:
        """The bands of each row, those of the widest row first."""
        amounts, own = numbers(self.amounts), self.colours
        sides = self._asides(amounts)
        return [
            [
                FlowBand(
                    self.on.page,
                    way,
                    float(amounts[row]),
                    self.px_each,
                    colour=own if own is None or isinstance(own, str) else own[row],
                    side="right",
                    aside_px=sides[row],
                )
                for way in self._ways[row]
            ]
            for row in sorted(self._ways, key=lambda row: (-amounts[row], row))
        ]

    def _asides(self, amounts: np.ndarray) -> dict[int, float]:
        """How far to the right of its way each band begins, so that those between two places lie side by side.

        What goes and what comes back are each on the right of their own way, and so on either side of it. Where nothing comes back the
        bands lie evenly about the way.
        """
        starts, ends = self._stood
        together: dict[tuple[bytes, bytes], list[int]] = defaultdict(list)
        for row in self._ways:
            key = starts.points[row].round(1).tobytes(), ends.points[row].round(1).tobytes()
            together[key].append(row)
        asides: dict[int, float] = {}
        for (first, last), rows in together.items():
            wide = [float(amounts[row]) * self.px_each for row in rows]
            begins = 0.0 if (last, first) in together else -sum(wide) / 2
            asides.update(zip(rows, (begins + np.cumsum([0.0, *wide[:-1]])).tolist(), strict=True))
        return asides

    def drawn(self, manner: Manner) -> Drawn:
        """The bands, a narrower one over a wider and hiding it where they cross."""
        strength = whole_strength(manner.colouring)
        colours, lines = [], []
        for band in self.bands:
            own = band.colour or manner.pots[0]
            drawn = replace(band, colour=own).drawn(manner)
            colours += [replace(each, strength=strength) for each in drawn.colours]
            if band.width_px(1) * float(np.ravel(band.amounts)[0]) < _THIN_PX:
                left, right = (np.concatenate(edge) for edge in zip(*band.edges(), strict=True))
                inked = written(rgb(pigment(own).colour))
                lines.append(Inked([_apart((left + right) / 2)], "hair", "exact", colour=inked))
        words = [word for pieces in self._by_row for word in self._figure(pieces, manner)]
        return Drawn(colours=colours, lines=lines, words=words)

    def _figure(self, pieces: Sequence[FlowBand], manner: Manner) -> Sequence[Setting]:
        """The amount of a row, once, halfway along the longest piece of its way."""
        if not self.figures or not pieces:
            return ()
        ways = [np.asarray(band.path) for band in pieces]
        gone = [np.append(0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))) for way in ways]
        n = int(np.argmax([each[-1] for each in gone]))
        half = gone[n][-1] / 2
        middle, after = (
            np.array([np.interp(at, gone[n], ways[n][:, k]) for k in (0, 1)])
            for at in (half, half + 1)
        )
        # A band letters a straight stretch of itself, and its way over the Earth is all short ones.
        straight = middle + np.array([[-half], [half]]) * (after - middle)
        return replace(pieces[n], path=straight, figures=self.figures).drawn(manner).words


def _apart(way: np.ndarray) -> np.ndarray:
    """A way without a point that is where the one before it is."""
    kept = np.append(True, np.hypot(*np.diff(way, axis=0).T) > _SAME_PX)
    return way[kept]
