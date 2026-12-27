"""Wedges: an area or an angle that is its number, and causes that never lie on one another."""

import math

import numpy as np
import pytest

from pyntpot.charts import GOUACHE, LITHOGRAPH, Coloured, Dial, Wedges

DIAL = Dial((200, 200), radius=150, most=900)


def _area(ring: np.ndarray) -> float:
    """The area inside a ring of points."""
    x, y = np.asarray(ring).T
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2


def _reach(part: Coloured) -> tuple[float, float]:
    """How far out a wedge's colour goes, and from how far."""
    far, near = (
        max((np.hypot(*(ring - 200).T).max() for ring in rings), default=0.0)
        for rings in (part.shapes, part.holes)
    )
    return float(far), float(near)


def test_a_wedge_s_area_is_its_amount() -> None:
    """A quarter of the way round, the dial's most is a quarter of its circle, and half of it half that."""
    wedges = Wedges(DIAL, [900, 450, 100, 0])
    quarter = math.pi * 150**2 / 4
    assert _area(wedges.wedge(0, 0)) == pytest.approx(quarter, rel=1e-3)
    assert _area(wedges.wedge(0, 1)) == pytest.approx(quarter / 2, rel=1e-3)
    assert _area(wedges.wedge(0, 2)) == pytest.approx(quarter / 9, rel=1e-3)


def test_by_angle_a_wedge_s_turn_is_its_share() -> None:
    """Three quarters of the whole goes three quarters of the way round, all as far out."""
    wedges = Wedges(DIAL, [30, 10], by="angle")
    assert wedges.turns().tolist() == [[0, 0.75], [0.75, 1]]
    assert _area(wedges.wedge(0, 1)) == pytest.approx(math.pi * 150**2 / 4, rel=1e-3)


@pytest.mark.parametrize(
    ("colours", "manner", "dark"),
    [
        (["#112233", "#ddccbb"], LITHOGRAPH, (150, 100)),
        (["#ddccbb", "#112233"], LITHOGRAPH, (100, 0)),
        (["#112233", "#ddccbb"], GOUACHE, (150, 95)),
    ],
    ids=["dark-outside", "dark-inside", "paint-that-covers"],
)
def test_the_edge_that_is_read_is_where_the_amount_is(colours, manner, dark) -> None:
    """Of two causes 150 and 100 pixels out the paler runs 5 under the darker, or the first laid under one that covers it."""
    drawn = Wedges(DIAL, [[900], [400]], colours).drawn(manner)
    reach = {each.colour: _reach(each) for each in drawn.colours}
    assert reach["#112233"] == pytest.approx(dark, abs=0.1)
    pale = (150, 95) if dark == (100, 0) else (105, 0) if manner is LITHOGRAPH else (100, 0)
    assert reach["#ddccbb"] == pytest.approx(pale, abs=0.1)


def test_a_thin_rim_is_not_covered() -> None:
    """Of a rim 3 pixels wide the paler takes one."""
    amounts = [[900], [900 * (147 / 150) ** 2]]
    inner = Wedges(DIAL, amounts, ["#112233", "#ddccbb"]).drawn(LITHOGRAPH).colours[1]
    assert _reach(inner)[0] == pytest.approx(148, abs=0.1)


def test_of_two_causes_that_are_the_same_the_later_shows() -> None:
    """The first is not painted under it."""
    drawn = Wedges(DIAL, [[400], [400]], ["#112233", "#445566"]).drawn(LITHOGRAPH)
    assert [each.colour for each in drawn.colours] == ["#445566"]


def test_no_amount_is_no_wedge() -> None:
    """None and nought leave a gap in the ring, and the others stay where they are."""
    drawn = Wedges(DIAL, [100, None, 100, 0]).drawn(LITHOGRAPH)
    assert sum(len(each.shapes) for each in drawn.colours) == 2


def test_a_name_reads_the_right_way_up_all_round() -> None:
    """Every name runs from left to right, over the dial and under it, and is outside its wedge."""
    words = (
        Wedges(DIAL, [900] * 4, names=["January", "April", "July", "October"])
        .drawn(LITHOGRAPH)
        .words
    )
    for word in words:
        path = np.asarray(word.path)
        assert path[-1, 0] > path[0, 0]
        assert np.hypot(*(path - 200).T).min() > 150


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ({"amounts": [10, 1000]}, "amount 1 of row 0 is 1000.0, and the dial runs from 0 to 900"),
        ({"amounts": [10, -1]}, "amount 1 of row 0 is -1.0"),
        ({"amounts": [1, 2], "names": ["one"]}, "amounts has 2, names has 1"),
        ({"amounts": [[1], [2]], "by": "angle"}, "one row"),
        ({"amounts": [[1], [2]], "colours": ["#112233"]}, "colours has 1, wanted has 2"),
    ],
    ids=["over", "under", "names", "causes-by-angle", "colours"],
)
def test_a_table_that_is_no_chart_is_refused(table, message) -> None:
    """The message says which amount, and what the dial holds."""
    with pytest.raises(ValueError, match=message):
        Wedges(DIAL, **table)


def test_a_ring_has_a_bare_middle() -> None:
    """By angle with a hole of a third, no line and no colour comes nearer the centre than that."""
    drawn = Wedges(Dial((200, 200), 150, sweep_deg=180), [2, 1], by="angle", hole=1 / 3).drawn(
        LITHOGRAPH
    )
    points = [line for each in drawn.lines for line in each.lines]
    points += [ring for each in drawn.colours for ring in each.shapes]
    assert min(np.hypot(*(line - 200).T).min() for line in points) == pytest.approx(50)


def test_names_too_long_for_their_wedges_are_outside_with_a_line() -> None:
    """Beside two narrow wedges the names are level, clear of the dial and of one another, each at its line's end."""
    fan = Dial((200, 200), 150, start_deg=0, sweep_deg=90)
    names = ["Farming", "Professions", "Business"]
    drawn = Wedges(fan, [96, 2, 2], names=names, by="angle").drawn(LITHOGRAPH)
    outside, leaders = drawn.words[1:], drawn.lines[-1].lines
    assert [word.path for word in outside] == [None, None]
    places = np.array([word.anchor for word in outside])
    assert np.hypot(*(places - 200).T).min() > 150
    assert abs(places[0, 1] - places[1, 1]) >= outside[0].size
    assert [
        float(np.hypot(*(line[1] - place))) < outside[0].size
        for line, place in zip(leaders, places, strict=True)
    ] == [
        True,
        True,
    ]


def test_wedges_of_one_amount_are_laid_as_one_tone() -> None:
    """Each is laid by itself and at one strength, since a darker wedge would be read as a larger number."""
    colours = Wedges(DIAL, [500, 500, 500]).drawn(LITHOGRAPH).colours
    assert [(len(each.shapes), each.strength) for each in colours] == [(1, 1.0)] * 3
