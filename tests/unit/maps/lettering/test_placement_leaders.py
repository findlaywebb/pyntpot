"""Uncrossing leaders: the swaps that are made and the ones that are refused."""

from pyntpot.ink.polyline import meet
from pyntpot.letters.setting import DEFAULT_LINE_PX
from pyntpot.maps.lettering.drafts import LabelDraft
from pyntpot.maps.lettering.label import TIER_LANDMARK, TIER_SETTLEMENT
from pyntpot.maps.lettering.placement_costs import Backdrop
from pyntpot.maps.lettering.placement_leaders import reseat, uncross_leaders

from support.lettering import map_card


def _leadered(name, x, y):
    """One landmark waiting to be placed."""
    return LabelDraft(
        name=name,
        kind="monument",
        why="",
        px=float(x),
        py=float(y),
        tier=TIER_LANDMARK,
        size=DEFAULT_LINE_PX,
    )


def _dark():
    return {"w": 2, "h": 2, "v": [[0.1, 0.1], [0.1, 0.1]]}


def _seat(label, cx, cy, width):
    """Sit one placed name's block on a point, as the placer would have."""
    label.box = (cx - width / 2, cy - 10, cx + width / 2, cy + 10)
    label.flat = True
    label.leader = ((label.px, label.py), (cx, cy))
    reseat(label, cx, cy)


def test_two_leaders_that_cross_are_swapped_over():
    """The placer is greedy, so two names can reach past each other."""
    # A reader meeting a crossing follows the wrong line to the wrong pin, and
    # swapping the two names over is what shortens both leaders at once.
    a, b = _leadered("Alpha", 100.0, 100.0), _leadered("Beta", 100.0, 200.0)
    # Seated deliberately the wrong way round: each name is off past the other.
    _seat(a, 300.0, 200.0, 60.0)
    _seat(b, 300.0, 100.0, 60.0)
    assert meet(a.leader[0], a.leader[1], b.leader[0], b.leader[1]) is not None
    uncross_leaders([a, b], Backdrop(map_card(), [(0.0, 10.0), (400.0, 10.0)], _dark(), []))
    assert meet(a.leader[0], a.leader[1], b.leader[0], b.leader[1]) is None
    assert a.leader[1][1] < b.leader[1][1], "each name is still past the other"


def test_a_swap_that_reads_worse_is_refused():
    """The swap is offered, not imposed: a name is never pushed off the map."""
    # A wide name and a narrow one can cross, and the wide one does not fit where
    # the narrow one is sitting. A shorter pair of leaders is not worth a name in
    # the torn margin.
    a, b = _leadered("Alpha", 100.0, 100.0), _leadered("Beta", 340.0, 100.0)
    _seat(a, 365.0, 200.0, 40.0)
    _seat(b, 110.0, 200.0, 160.0)
    assert meet(a.leader[0], a.leader[1], b.leader[0], b.leader[1]) is not None
    seats = (a.box, b.box)
    uncross_leaders([a, b], Backdrop(map_card(), [(0.0, 10.0), (400.0, 10.0)], _dark(), []))
    assert (a.box, b.box) == seats, "a name was swapped off the paper"


def test_a_swap_that_runs_a_leader_through_a_placed_label_is_refused():
    """The swap pass prices a leader across a placed label, so it cannot put one back."""
    a, b = _leadered("Alpha", 100.0, 100.0), _leadered("Beta", 100.0, 200.0)
    _seat(a, 300.0, 200.0, 60.0)
    _seat(b, 300.0, 100.0, 60.0)
    between = LabelDraft(
        name="Gamma", kind="monument", px=0.0, py=0.0, tier=TIER_LANDMARK, size=14.0
    )
    between.box, between.flat = (190.0, 90.0, 210.0, 110.0), True
    seats = (a.box, b.box)
    uncross_leaders(
        [a, b, between], Backdrop(map_card(), [(0.0, 10.0), (400.0, 10.0)], _dark(), [])
    )
    assert (a.box, b.box) == seats, "a swap put a leader through Gamma"


def test_a_name_on_its_own_mark_is_never_swapped():
    """A settlement is its place: it has no leader and cannot be moved."""
    a = _leadered("Alpha", 150.0, 150.0)
    a.box, a.flat, a.leader = (270.0, 140.0, 330.0, 160.0), True, ((150.0, 150.0), (300.0, 150.0))
    town = LabelDraft(
        name="Elm",
        kind="settlement",
        px=250.0,
        py=150.0,
        tier=TIER_SETTLEMENT,
        size=DEFAULT_LINE_PX,
    )
    town.box, town.flat, town.leader = (70.0, 140.0, 130.0, 160.0), True, None
    seat = town.box
    uncross_leaders([a, town], Backdrop(map_card(), [(0.0, 10.0), (400.0, 10.0)], _dark(), []))
    assert town.box == seat
