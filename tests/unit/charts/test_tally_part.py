"""Tallies: a bar for every one of a count, in a pile that rises off its place."""

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Linear, Panel, Tallies

PANEL = Panel((0, 0, 1000, 1000), across=Linear(0, 100), up=Linear(0, 100))


def test_there_is_a_bar_for_every_one() -> None:
    """Three deaths and none and five are three bars, none and five."""
    piles = Tallies(PANEL, [(10, 50), (20, 50), (30, 50)], [3, 0, 5]).piles()
    assert [len(pile) for pile in piles] == [3, 0, 5]


def test_a_pile_rises_by_a_bar_and_a_gap() -> None:
    """Up the page from the place, each bar level and 20 long, its middle 10 pixels over the last."""
    (pile,) = Tallies(PANEL, [(10, 50)], [3], long_px=20, thick_px=6, gap_px=4).piles()
    assert [bar.tolist() for bar in pile] == [
        [[pytest.approx(90), pytest.approx(y)], [pytest.approx(110), pytest.approx(y)]]
        for y in (493, 483, 473)
    ]


def test_what_is_left_over_is_a_shorter_bar() -> None:
    """At ten to a bar, 25 are two bars and half of one."""
    (pile,) = Tallies(PANEL, [(10, 50)], [25], each=10, long_px=20).piles()
    assert [float(np.ptp(bar[:, 0])) for bar in pile] == pytest.approx([20, 20, 10])


def test_rows_go_on_away_from_the_place() -> None:
    """Seven in rows of five are a row of five and one of two begun at the same end, a bar and a gap further off."""
    (pile,) = Tallies(PANEL, [(50, 50)], [7], row=5, long_px=20, gap_px=2, thick_px=6).piles()
    assert [float(bar[:, 0].mean()) for bar in pile[:5]] == pytest.approx([454, 477, 500, 523, 546])
    assert [float(bar[:, 0].mean()) for bar in pile[5:]] == pytest.approx([454, 477])
    assert [float(bar[0, 1]) for bar in pile[4:6]] == pytest.approx([495, 487])


def test_a_pile_may_stand_off_its_place_and_to_one_side() -> None:
    """The first bar begins so far off, and each pile is moved along its row by its own amount, to its right."""
    piles = Tallies(
        PANEL, [(10, 50), (50, 50)], [1, 1], off_px=20, slide_px=[0, 30], thick_px=6
    ).piles()
    assert [float(pile[0][:, 0].mean()) for pile in piles] == pytest.approx([100, 530])
    assert piles[0][0][0, 1] == pytest.approx(477)


def test_no_bar_leans_so_far_that_it_reads_as_another_mark() -> None:
    """Of three thousand level bars none is more than 2 degrees off level, either way, and some come near it."""
    part = Tallies(PANEL, [(50, 50)], [3000], row=60, long_px=20)
    bars = np.array(part.drawn(COPPER_ENGRAVING).lines[0].lines)
    way = bars[:, 1] - bars[:, 0]
    leans = np.degrees(np.arctan(way[:, 1] / way[:, 0]))
    assert leans.min() > -2
    assert leans.max() < 2
    assert np.ptp(leans) > 3


def test_a_hand_lays_the_bars_unevenly_and_loses_none() -> None:
    """There are as many as were counted, none is just where a ruler has it, and none is further off than 3 pixels."""
    tallies = Tallies(PANEL, [(50, 90)], [43], row=5, away=90)
    laid, ruled = (
        np.array(tallies.drawn(COPPER_ENGRAVING).lines[0].lines),
        np.array(tallies.piles()[0]),
    )
    assert len(laid) == 43
    order = np.lexsort((ruled[:, 0, 1], -ruled[:, 0, 0]))
    strays = np.hypot(*(laid - ruled[order]).mean(axis=1).T)
    assert strays.min() > 0
    assert strays.max() < 3


def test_the_ground_is_cleared_round_a_pile() -> None:
    """The clearing is 4 pixels larger than the bars on every side, and an empty place has none."""
    tallies = Tallies(PANEL, [(10, 50), (30, 50)], [3, 0], long_px=20, thick_px=6, gap_px=4)
    (clear,) = tallies.drawn(COPPER_ENGRAVING).clear
    assert (clear[:, 0].min(), clear[:, 0].max()) == pytest.approx((86, 114))
    assert (clear[:, 1].min(), clear[:, 1].max()) == pytest.approx((466, 500))


def test_piles_stand_off_a_street_on_their_own_side() -> None:
    """Of two places by a level street the one over it rises and the one under it falls."""
    piles = Tallies(PANEL, [(50, 55), (50, 45)], [2, 2], away=[(0, 50), (100, 50)]).piles()
    over, under = (pile[1][:, 1].mean() - pile[0][:, 1].mean() for pile in piles)
    assert over < 0 < under


@pytest.mark.parametrize("turn", [1, -1], ids=["one-way-round", "the-other"])
def test_piles_on_a_shore_stand_on_the_land(turn) -> None:
    """A place on a closed line has its pile outside it, whichever way round the line was drawn."""
    lake = [(40, 40), (60, 40), (60, 60), (40, 60), (40, 40)][::turn]
    west, north = Tallies(PANEL, [(40, 50), (50, 60)], [1, 1], away=lake).piles()
    assert west[0][:, 0].max() < 400
    assert north[0][:, 1].max() < 400


def test_a_bar_is_as_thick_as_it_is_told_to_be() -> None:
    """One pen draws them all, and its width is the bars'."""
    drawn = Tallies(PANEL, [(10, 50)], [3], thick_px=7).drawn(COPPER_ENGRAVING)
    assert getattr(drawn.lines[0].pen, "width_px", None) == 7


@pytest.mark.parametrize(
    ("counts", "message"),
    [([1], "at has 2, counts has 1"), ([1, -3], "count 1 is -3.0"), ([1, None], "count 1 is nan")],
    ids=["lengths", "under-nought", "missing"],
)
def test_a_table_that_is_no_count_is_refused(counts, message) -> None:
    """The message says which count."""
    with pytest.raises(ValueError, match=message):
        Tallies(PANEL, [(1, 1), (2, 2)], counts)
