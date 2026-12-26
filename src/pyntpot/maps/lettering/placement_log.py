"""Keeping every seat a name is tried in, and writing the kept seats up as a report.

Key types: `SeatLog`, one card's names as they are placed, which `Backdrop.log` carries to
the placer; `NameLog`, one name's entry in it: its draft, the seats priced for it, the seat
it took and how that was settled. `name_reports` writes the entries up.

It prices nothing and moves nothing: with a log the placer works out every seat's cost to the
end instead of giving a dear one up early, and takes the same seat.

Invariants: the entries are in the order the names were seated; a runner-up is clear of the
seat taken and of the runners-up before it.
"""

import math
from dataclasses import dataclass, field

from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.placement_report import ChosenBy, NameReport, SeatReport

#: How many of the next best seats a report gives for a name.
RUNNERS_UP = 3

#: How far apart two seats' middles are before they read as two places, in the name's size.
#: Neighbouring windows of one line are a few pixels apart and would otherwise fill the list.
_APART_SIZES = 1.0


@dataclass
class NameLog:
    """One name while it is placed: what was tried and what was taken.

    Attributes:
        draft: The name's own record, which the placer writes its seat into.
        tried: Every seat priced for it.
        seat: The seat it took, or None while it has none or once it is dropped.
        chosen_by: How that seat was settled.
    """

    draft: LabelDraft
    tried: list[SeatReport] = field(default_factory=list)
    seat: SeatReport | None = None
    chosen_by: ChosenBy = "cheapest"

    def take(self, chosen_by: ChosenBy) -> None:
        """Note that the draft now holds one of the seats tried, and how that was settled."""
        lb = self.draft
        self.chosen_by = chosen_by
        self.seat = next(
            seat for seat in self.tried if seat.box == lb.box and seat.along == bool(lb.window)
        )

    def moved(self, seat: SeatReport, chosen_by: ChosenBy) -> None:
        """Note that the draft was moved to `seat` after it was first seated."""
        self.seat = seat
        self.chosen_by = chosen_by


@dataclass
class SeatLog:
    """One card's names as they are placed.

    Attributes:
        names: One entry a name, in the order they were seated.
        card_cost: What the flat names cost together on the finished card.
    """

    names: list[NameLog] = field(default_factory=list)
    card_cost: float = 0.0

    def open(self, draft: LabelDraft) -> NameLog:
        """Start a name's entry."""
        self.names.append(NameLog(draft))
        return self.names[-1]

    def of(self, draft: LabelDraft) -> NameLog:
        """The entry of a name already started."""
        return next(entry for entry in self.names if entry.draft is draft)


def name_reports(log: SeatLog) -> tuple[NameReport, ...]:
    """Every entry of a log as a report, in order."""
    return tuple(
        NameReport(
            name=entry.draft.name,
            kind=entry.draft.kind,
            anchor=(entry.draft.px, entry.draft.py),
            seat=entry.seat,
            chosen_by=entry.chosen_by,
            runners_up=_runners_up(entry),
            seats_tried=len(entry.tried),
        )
        for entry in log.names
    )


def _runners_up(entry: NameLog) -> tuple[SeatReport, ...]:
    """The cheapest seats tried that are clear of the one taken and of each other."""
    apart = entry.draft.size * _APART_SIZES
    kept = [] if entry.seat is None else [entry.seat]
    skip = len(kept)
    for seat in sorted(entry.tried, key=lambda s: s.cost + s.bend):
        if len(kept) == skip + RUNNERS_UP:
            break
        if all(
            math.dist(_middle(seat), _middle(other)) > apart or seat.lines != other.lines
            for other in kept
        ):
            kept.append(seat)
    return tuple(kept[skip:])


def _middle(seat: SeatReport) -> tuple[float, float]:
    """The middle of a seat's box."""
    x0, y0, x1, y1 = seat.box
    return ((x0 + x1) / 2, (y0 + y1) / 2)
