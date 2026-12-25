"""The pin a theme chooses: which icon a leader ends in, which way it faces, and its size."""

import dataclasses
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from pyntpot.ink.polyline import Point
from pyntpot.letters.hand import Hand
from pyntpot.letters.setting import Mark
from pyntpot.maps import LetteringStyle, Style, ThemeError
from pyntpot.maps.lettering.label import Label
from pyntpot.maps.lettering_marks import label_marks
from pyntpot.maps.lettering_pins import PinPens, pinned

from support.theme_files import write_theme

#: Christ Church's pin, in display pixels on a card.
CHURCH = (300.0, 300.0)

#: The pin ring's radius at the shipped type size, 0.14 of 20 px.
RADIUS = 2.8

#: The shipped pens at that size.
PENS = PinPens(icon=1.275, leader=0.612)

#: A straight leader leaving the pin to the right, down, left and up.
SIDES = {"right": 0.0, "down": math.pi / 2, "left": math.pi, "up": -math.pi / 2}


@pytest.fixture(scope="module")
def hand() -> Hand:
    """The default style's hand, opened once: it is never changed."""
    return Hand(Style().face, Style().hand)


def _label(turn: float = 0.0) -> Label:
    """Christ Church's label, its leader running 40 px from the pin in direction `turn`."""
    return Label(
        name="Christ Church",
        px=CHURCH[0],
        py=CHURCH[1],
        size=20.0,
        leader=(CHURCH, _at(turn, 40.0)),
    )


def _at(turn: float, run: float) -> Point:
    """The point `run` px from the pin in direction `turn`, y down."""
    return CHURCH[0] + run * math.cos(turn), CHURCH[1] + run * math.sin(turn)


def _draw(hand: Hand, turn: float = 0.0, **fields: Any) -> tuple[list[list[Point]], list[Point]]:
    """The icon's strokes and the leader for a straight leader, in a style with `fields` set."""
    line = [_at(turn, float(run)) for run in range(41)]
    style = LetteringStyle(**fields)
    return pinned(hand, _label(turn), line, PENS, style, np.random.default_rng(0))


def _out(point: Point) -> float:
    """How far a point lies from the pin."""
    return math.dist(point, CHURCH)


def _bearing(points: list[Point]) -> float:
    """The direction of the mean of some points from the pin, in radians."""
    x = sum(p[0] for p in points) / len(points) - CHURCH[0]
    y = sum(p[1] for p in points) / len(points) - CHURCH[1]
    return math.atan2(y, x)


def _apart(a: float, b: float) -> float:
    """The smallest angle between two directions, in radians."""
    return abs(math.remainder(a - b, math.tau))


class TestEachIcon:
    """What each icon draws, and where the leader meets it."""

    def test_the_default_is_the_open_ring_with_the_leader_in_its_middle(self, hand: Hand) -> None:
        """The default draws one arc of the ring's radius and runs the leader to its centre."""
        icon, line = _draw(hand)
        assert len(icon) == 1
        assert _out(icon[0][0]) == pytest.approx(RADIUS)
        assert math.dist(icon[0][0], icon[0][-1]) == pytest.approx(4.262)
        assert line[0] == CHURCH

    def test_a_closed_ring_overlaps_itself_and_stops_the_leader(self, hand: Hand) -> None:
        """The ring runs one of its fourteen sides past its start, where the leader stops."""
        icon, line = _draw(hand, pin_icon="closed_ring")
        assert len(icon) == 1
        assert icon[0][0] == pytest.approx((CHURCH[0] + RADIUS, CHURCH[1]))
        assert icon[0][-1] == pytest.approx(_at(math.tau / 14, RADIUS))
        assert line[0] == pytest.approx((CHURCH[0] + RADIUS, CHURCH[1]))
        assert line[-1] == (CHURCH[0] + 40.0, CHURCH[1])

    def test_a_dot_is_solid_and_the_leader_runs_into_it(self, hand: Hand) -> None:
        """The dot's stroke passes within half a pen of every point inside it."""
        icon, line = _draw(hand, pin_icon="dot")
        assert len(icon) == 1
        stroke = np.array(icon[0])
        outer = max(_out(p) for p in icon[0])
        assert outer == pytest.approx(0.6 * RADIUS, abs=0.3)
        for run in np.linspace(0.0, 1.4, 8):
            for turn in np.linspace(0.0, math.tau, 24):
                near = np.hypot(*(stroke - _at(float(turn), float(run))).T).min()
                assert near <= PENS.icon / 2
        assert line[0] == CHURCH

    def test_a_cross_is_two_strokes_and_the_leader_stops_short(self, hand: Hand) -> None:
        """Two strokes cross at the pin, and the leader starts an arm's length out."""
        icon, line = _draw(hand, pin_icon="cross")
        assert len(icon) == 2
        ends = [_out(p) for stroke in icon for p in (stroke[0], stroke[-1])]
        assert ends == pytest.approx([4.2] * 4)
        assert line[0] == pytest.approx((CHURCH[0] + 4.2, CHURCH[1]))

    def test_a_flag_stands_on_the_place(self, hand: Hand) -> None:
        """The flag is one stroke from the pin straight up, and the leader meets its foot."""
        icon, line = _draw(hand, pin_icon="flag")
        assert len(icon) == 1
        assert icon[0][0] == CHURCH
        assert min(y for _, y in icon[0]) == pytest.approx(CHURCH[1] - 3.4 * RADIUS, abs=0.3)
        assert line[0] == CHURCH

    def test_no_icon_leaves_the_leader_alone(self, hand: Hand) -> None:
        """With `none` there is no stroke and the leader still reaches the place."""
        icon, line = _draw(hand, pin_icon="none")
        assert icon == []
        assert (line[0], len(line)) == (CHURCH, 41)


class TestFacing:
    """An icon turns to its leader, or faces the style's angle."""

    @pytest.mark.parametrize("turn", SIDES.values(), ids=SIDES)
    def test_a_cross_opens_to_its_leader(self, hand: Hand, turn: float) -> None:
        """Every arm of the cross is an eighth of a turn or more from the leader."""
        icon, _ = _draw(hand, turn, pin_icon="cross")
        for stroke in icon:
            for end in (stroke[0], stroke[-1]):
                assert _apart(_bearing([end]), turn) >= math.pi / 4 - 1e-6

    @pytest.mark.parametrize(
        ("turn", "side"), [(0.3, -1), (math.pi - 0.3, 1)], ids=["leader-right", "leader-left"]
    )
    def test_a_flag_flies_away_from_its_leader(self, hand: Hand, turn: float, side: int) -> None:
        """The cloth lies on the side the leader does not leave by, and the staff stays upright."""
        icon, _ = _draw(hand, turn, pin_icon="flag")
        reach = max((p[0] - CHURCH[0] for p in icon[0]), key=abs)
        assert reach * side == pytest.approx(2.4 * RADIUS, abs=0.3)

    @pytest.mark.parametrize("turn", SIDES.values(), ids=SIDES)
    def test_a_fixed_ring_opens_the_same_way_for_every_leader(
        self, hand: Hand, turn: float
    ) -> None:
        """With turning off the gap is at the style's angle whichever way the leader runs."""
        icon, _ = _draw(hand, turn, pin_turns=False, pin_angle_deg=-90.0)
        assert _apart(_bearing([icon[0][0], icon[0][-1]]), -math.pi / 2) < 1e-6

    def test_a_leader_enters_a_fixed_ring_only_through_its_gap(self, hand: Hand) -> None:
        """A leader up through the gap reaches the centre; one from the side stops at the ring."""
        up = {"pin_turns": False, "pin_angle_deg": -90.0}
        assert _draw(hand, SIDES["up"], **up)[1][0] == CHURCH
        assert _out(_draw(hand, SIDES["right"], **up)[1][0]) == pytest.approx(RADIUS)

    def test_the_angle_is_ignored_while_the_icon_turns(self, hand: Hand) -> None:
        """An angle set with turning left on changes nothing."""
        assert _draw(hand, 1.0, pin_angle_deg=90.0) == _draw(hand, 1.0)


class TestSizeAndGap:
    """The two multipliers."""

    def test_the_size_scales_the_ring_and_leaves_its_gap(self, hand: Hand) -> None:
        """At twice the size the ring's radius doubles and the gap stays the pens' own."""
        icon, _ = _draw(hand, pin_size_mult=2.0)
        assert _out(icon[0][0]) == pytest.approx(2 * RADIUS)
        assert math.dist(icon[0][0], icon[0][-1]) == pytest.approx(4.262)

    def test_the_gap_widens(self, hand: Hand) -> None:
        """At 1.2 the gap is a fifth wider."""
        icon, _ = _draw(hand, pin_gap_mult=1.2)
        assert math.dist(icon[0][0], icon[0][-1]) == pytest.approx(4.262 * 1.2)

    def test_no_gap_is_the_closed_ring(self, hand: Hand) -> None:
        """An open ring with its gap at 0 is drawn and met as the closed ring is."""
        assert _draw(hand, pin_gap_mult=0.0) == _draw(hand, pin_icon="closed_ring")

    def test_a_gap_too_narrow_for_the_leader_stops_it_at_the_ring(self, hand: Hand) -> None:
        """A gap the two pens would fill lets no leader in, though it faces it."""
        assert _out(_draw(hand, pin_gap_mult=0.3)[1][0]) == pytest.approx(RADIUS)

    def test_a_leader_shorter_than_the_icon_is_not_drawn(self, hand: Hand) -> None:
        """A leader that never leaves a large closed ring comes back empty."""
        assert _draw(hand, pin_icon="closed_ring", pin_size_mult=20.0)[1] == []


class TestTheMarks:
    """`label_marks` strokes the style's icon."""

    def _marks(self, hand: Hand, **fields: Any) -> list[Mark]:
        """The marks of Christ Church's label that are not letters."""
        style = LetteringStyle(**fields)
        found = label_marks(hand, _label(0.4), Style().nib, lettering=style)
        return [m for m in found if m.role != "glyph"]

    @pytest.mark.parametrize(
        ("icon", "roles"),
        [
            ("open_ring", ["pin", "leader"]),
            ("cross", ["pin", "pin", "leader"]),
            ("none", ["leader"]),
        ],
        ids=["open-ring", "cross", "none"],
    )
    def test_the_icon_is_stroked_with_the_pin_pen(
        self, hand: Hand, icon: str, roles: list[str]
    ) -> None:
        """Each stroke of the icon is a `pin` mark, laid before the leader."""
        assert [m.role for m in self._marks(hand, pin_icon=icon)] == roles

    def test_an_icon_that_swallows_its_leader_leaves_no_leader_mark(self, hand: Hand) -> None:
        """A leader cut to nothing makes no mark."""
        marks = self._marks(hand, pin_icon="closed_ring", pin_size_mult=20.0)
        assert [m.role for m in marks] == ["pin"]

    def test_the_leader_bends_the_same_under_every_icon(self, hand: Hand) -> None:
        """Changing the icon redraws neither the leader nor the letters."""
        flag = self._marks(hand, pin_icon="flag")[-1]
        assert flag == self._marks(hand)[-1]


class TestTheTheme:
    """The fields load from a theme, and a bad value is refused where it is written."""

    def test_a_theme_sets_only_the_pin(self, tmp_path: Path) -> None:
        """The five fields load, and a child changes one and keeps the rest."""
        parent = (
            "lettering:\n  pin_icon: cross\n  pin_turns: false\n  pin_angle_deg: 45\n"
            "  pin_size_mult: 1.5\n  pin_gap_mult: 1.2\n"
        )
        write_theme(tmp_path, "parent.yaml", parent)
        child = write_theme(
            tmp_path, "child.yaml", "extends: parent.yaml\nlettering:\n  pin_icon: none\n"
        )
        assert Style.from_yaml(child).lettering == LetteringStyle(
            pin_icon="none",
            pin_turns=False,
            pin_angle_deg=45.0,
            pin_size_mult=1.5,
            pin_gap_mult=1.2,
        )

    @pytest.mark.parametrize(
        ("field", "value", "message"),
        [
            (
                "pin_icon",
                "star",
                "'star' is not one of 'open_ring', 'closed_ring', 'dot', 'cross', 'flag', 'none'",
            ),
            ("pin_turns", "1", "1 is not a boolean (true or false)"),
            ("pin_angle_deg", "400", "400.0 is not from -360 to 360"),
            ("pin_size_mult", "0", "0.0 is not more than 0"),
            ("pin_gap_mult", "-1", "-1.0 is not 0 or more"),
        ],
        ids=["icon", "turns", "angle", "size", "gap"],
    )
    def test_a_bad_value_is_refused_at_its_line(
        self, tmp_path: Path, field: str, value: str, message: str
    ) -> None:
        """Each field's bad value names the file, the key and the line."""
        path = write_theme(
            tmp_path, "bad.yaml", f"extends: sepia\nlettering:\n  {field}: {value}\n"
        )
        with pytest.raises(ThemeError) as caught:
            Style.from_yaml(path)
        found = [(p.path, p.key, p.line, p.message) for p in caught.value.problems]
        assert found == [(path, f"lettering.{field}", 3, message)]

    def test_a_new_pin_moves_the_lettering_and_no_base_plate(self) -> None:
        """Another icon moves `digest` and `lettering_digest`, and leaves `base_digest`."""
        base = Style()
        pin = dataclasses.replace(base.lettering, pin_icon="dot")
        moved = base.model_copy(update={"lettering": pin})
        assert moved.digest() != base.digest()
        assert moved.lettering_digest() != base.lettering_digest()
        assert moved.base_digest() == base.base_digest()
