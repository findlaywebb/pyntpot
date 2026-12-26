"""Why each name went where it did: the seats it was tried in, their costs, and the card's score.

Key types: `PlacementReport`, one card's names and its metrics, which writes itself as JSON
and reads itself back; `NameReport`, one name with the seat it took, how that seat was
chosen and the next best ones; `SeatReport`, one seat with every term of its cost;
`PlacementMetrics`, what the card scores as a whole.

It holds results and works none out: `placement_log` collects the seats while the names are
placed and `placement_metrics` measures the card. It draws nothing.

Invariants: a seat's `costs` add up to its `cost`; every length and position is in display
pixels of the card the report's `width` and `height` give; reading back what `to_json` wrote
gives an equal report.
"""

import functools
import operator
from dataclasses import dataclass
from typing import Literal

import pydantic

from pyntpot.ink.polyline import Box, Point

#: How a name's seat was settled, as `NameReport.chosen_by` gives it.
type ChosenBy = Literal["cheapest", "own water", "on paper", "swap", "repair", "spread", "fixed"]


def total(costs: dict[str, float]) -> float:
    """What a seat's terms come to, added one at a time in the order they are held."""
    return functools.reduce(operator.add, costs.values(), 0.0)


@dataclass(frozen=True, kw_only=True)
class SeatReport:
    """One seat a name was tried in, and what every term of it cost.

    Attributes:
        box: The box the name takes there; for a name set along a line, the box round all
            of it.
        costs: The cost of each term, by name; `separation` and `along` are rewards, so they
            are negative. A term that does not apply to the name is 0 or left out.
        lines: The lines the name is broken over; one when it is not.
        leader: The leader's two ends, pin first, or None for a name that draws none.
        along: Whether the name is set along its own line.
        bend: What the window's turn, tilt and bow add when windows of one line are compared.
            Not part of `cost`, which is what the window is compared with a flat seat by.
    """

    box: Box
    costs: dict[str, float]
    lines: tuple[str, ...] = ()
    leader: tuple[Point, Point] | None = None
    along: bool = False
    bend: float = 0.0

    @property
    def cost(self) -> float:
        """What the seat costs in all."""
        return total(self.costs)


@dataclass(frozen=True, kw_only=True)
class NameReport:
    """One name: the seat it took, how that was settled, and the next best seats.

    Attributes:
        name: The name as it is written.
        kind: What the name is about, as `Label.kind`.
        anchor: The point the name is about.
        seat: The seat it took, or None for a name that was dropped for want of one.
        chosen_by: How the seat was settled. `cheapest`: it cost least. `own water`: a river
            takes the best window on its water whatever a flat seat costs. `on paper`: its line
            had a window and no flat seat was on the paper. `swap`: it changed places with a
            name whose leader crossed its own. `repair`: the repair pass moved it. `spread`: it
            lay across many roads and was moved off most of them. `fixed`: it is seated by rule
            and was never priced.
        runners_up: The next best seats, cheapest first, each clear of the ones before it.
        seats_tried: How many seats were priced.
    """

    name: str
    kind: str
    anchor: Point
    seat: SeatReport | None
    chosen_by: Literal["cheapest", "own water", "on paper", "swap", "repair", "spread", "fixed"] = (
        "cheapest"
    )
    runners_up: tuple[SeatReport, ...] = ()
    seats_tried: int = 0


@dataclass(frozen=True, kw_only=True)
class PlacementMetrics:
    """What a card's lettering scores as a whole; lower is better for all but `names`.

    Attributes:
        names: How many names are on the card.
        dropped: How many had no seat worth taking and were left off.
        wrapped: How many are broken over two lines or more.
        on_lakes: How many flat names have a lake under them.
        leaders: How many names draw a leader.
        crossed_leaders: How many pairs of leaders cross.
        leaders_over_route: How many leaders cross the route past their own pin.
        leader_water_px: How much of the leaders, in all, runs over water.
        mean_leader_px: How long the leaders are on average.
        longest_leader_px: How long the longest is.
        cost: What the names set flat cost together, each priced against every other name on
            the finished card. A seat's own `cost` is what it was when the name took it, with
            only the names before it on the card.
    """

    names: int
    dropped: int
    wrapped: int
    on_lakes: int
    leaders: int
    crossed_leaders: int
    leaders_over_route: int
    leader_water_px: float
    mean_leader_px: float
    longest_leader_px: float
    cost: float


@dataclass(frozen=True, kw_only=True)
class PlacementReport:
    """Where every name on one card went and why, and what the card scores.

    Attributes:
        width: The card's width in display pixels.
        height: The card's height in display pixels.
        names: Every name, in the order it was seated; the dropped ones among them.
        metrics: What the card scores as a whole.
    """

    width: int
    height: int
    names: tuple[NameReport, ...]
    metrics: PlacementMetrics

    def to_json(self) -> str:
        """The report as JSON text, one field a line."""
        return _ADAPTER.dump_json(self, indent=1).decode()

    @classmethod
    def from_json(cls, text: str) -> "PlacementReport":
        """Read back what `to_json` wrote.

        Args:
            text: The JSON text.

        Returns:
            The report.

        Raises:
            ValueError: The text is not a placement report.
        """
        return _ADAPTER.validate_json(text)


_ADAPTER = pydantic.TypeAdapter(PlacementReport)
