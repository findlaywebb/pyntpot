"""Seating flat names again once every name is on the card, worst first.

Key names: `repair_seats`, the pass; `card_cost`, what the flat names cost together; `REPAIR_PASSES`, how many times it goes round;
`REPAIR_GAIN`, the least a move has to save.

The placer seats names one at a time, so a name seated early never sees the ones that came
after it, and a change to one tier's names moves every later one. This pass prices each flat
name against all the others and moves it when the card as a whole costs less for it.

It does not move a name set along its line, a journal note or a name seated by rule, does not
drop a name or bring one back, and draws nothing.

Invariants: what the flat names cost together never rises, so the pass ends, and at the latest
after `REPAIR_PASSES` rounds; no move makes one more pair of leaders cross.
"""

import itertools
from typing import Any

from pyntpot.ink.polyline import Box, meet
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import NO_LEADER
from pyntpot.maps.lettering.label_sizing import MeasureTracked, kind_measure
from pyntpot.maps.lettering.placement_costs import Backdrop, terms_for
from pyntpot.maps.lettering.placement_flat import best_flat, seat_held

#: How many times the pass goes over the names. Most cards settle in one round.
REPAIR_PASSES = 3

#: The least a move has to take off the card's cost to be kept: below it a name would shift
#: for a difference no reader sees.
REPAIR_GAIN = 1.0


def repair_seats(
    placed: list[LabelDraft],
    ground: Backdrop,
    fixed: list[Box],
    *,
    measure_tracked: MeasureTracked,
) -> None:
    """Move each flat name that leaves the card cheaper, the dearest name first.

    Args:
        placed: The placed names, moved in place.
        ground: What every name on the card is priced against.
        fixed: The boxes of everything that does not move: the caller's places and notes,
            and the names set along their lines.
        measure_tracked: How wide and tall a name is, tracking included.
    """
    names = movable(placed)
    for _round in range(REPAIR_PASSES):
        dearest = sorted(names, key=lambda lb: -_cost(lb, names, ground, fixed))
        moved = [_moved(lb, names, ground, fixed, measure_tracked) for lb in dearest]
        if not any(moved):
            return


def _moved(
    lb: LabelDraft,
    names: list[LabelDraft],
    ground: Backdrop,
    fixed: list[Box],
    measure_tracked: MeasureTracked,
) -> bool:
    """Seat one name afresh among the others, and put it back unless the card is better for it."""
    was = _state(lb)
    before, crossed = card_cost(names, ground, fixed), _crossed(names)
    terms = terms_for(lb, ground, boxes_but(lb, names, fixed))
    best_flat(lb, terms, kind_measure(measure_tracked, lb.kind))
    if card_cost(names, ground, fixed) > before - REPAIR_GAIN or _crossed(names) > crossed:
        lb.box, lb.tx, lb.ty, lb.anchor, lb.leader, lb.lines = was
        return False
    if ground.log is not None:
        ground.log.of(lb).moved(seat_held(lb, terms), "repair")
    return True


def _state(lb: LabelDraft) -> tuple[Any, ...]:
    """Everything seating a flat name afresh writes, so that it can be put back."""
    return (lb.box, lb.tx, lb.ty, lb.anchor, lb.leader, lb.lines)


def boxes_but(lb: LabelDraft, names: list[LabelDraft], fixed: list[Box]) -> list[Box]:
    """Every box on the card but the name's own."""
    return fixed + [other.box for other in names if other is not lb and other.box is not None]


def _cost(lb: LabelDraft, names: list[LabelDraft], ground: Backdrop, fixed: list[Box]) -> float:
    """What one name costs where it sits, against every other name on the card."""
    return seat_held(lb, terms_for(lb, ground, boxes_but(lb, names, fixed))).cost


def movable(placed: list[LabelDraft]) -> list[LabelDraft]:
    """The names set flat beside a pin or a mark, which are the ones that may move."""
    return [lb for lb in placed if lb.flat and lb.leader is not None]


def card_cost(placed: list[LabelDraft], ground: Backdrop, fixed: list[Box]) -> float:
    """What the flat names cost together, each against everything else on the finished card."""
    names = movable(placed)
    return sum(_cost(lb, names, ground, fixed) for lb in names)


def _crossed(names: list[LabelDraft]) -> int:
    """How many pairs of drawn leaders cross."""
    drawn = [lb.leader for lb in names if lb.leader is not None and lb.kind not in NO_LEADER]
    return sum(meet(*a, *b) is not None for a, b in itertools.combinations(drawn, 2))
