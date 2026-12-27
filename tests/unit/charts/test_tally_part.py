"""Tallies: a bar for every one of a count, in a pile that rises off its place."""

from dataclasses import replace

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Chart, Key, Linear, Panel, Tallies, paint_chart
from pyntpot.letters import Setting, measure_setting

PANEL = Panel((0, 0, 1000, 1000), across=Linear(0, 100), up=Linear(0, 100))


def _place(word: Setting) -> tuple[float, float]:
    """Where a word is set."""
    assert word.anchor is not None
    return word.anchor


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


@pytest.mark.parametrize(
    ("count", "shares"),
    [(1, [0.01]), (4, [0.04]), (5, [0.05]), (104, [1, 0.04]), (300, [1, 1, 1]), (0, [])],
    ids=["one", "four", "five", "a-bar-and-four", "three-bars", "none"],
)
def test_the_least_that_is_left_over_has_its_bar(count, shares) -> None:
    """At a hundred to a bar, one is a hundredth of a bar and is not dropped."""
    (pile,) = Tallies(PANEL, [(10, 50)], [count], each=100, long_px=20).piles()
    assert [float(np.ptp(bar[:, 0])) / 20 for bar in pile] == pytest.approx(shares)


def test_a_sum_that_is_a_rounding_error_over_a_whole_has_no_bar_for_it() -> None:
    """Three tenths taken a tenth at a time are three bars."""
    (pile,) = Tallies(PANEL, [(10, 50)], [0.1 + 0.2], each=0.1).piles()
    assert len(pile) == 3


@pytest.mark.parametrize("square_ends", [False, True], ids=["one-stroke", "blacked-in"])
def test_the_shortest_bar_can_be_seen(square_ends) -> None:
    """One of a hundred is a dot of ink on the paper, about as wide as the pen."""
    part = Tallies(PANEL, [(5, 95)], [1], each=100, thick_px=5, square_ends=square_ends)
    plain = replace(COPPER_ENGRAVING, plate_mark=False)
    bare, dotted = (
        paint_chart(Chart((100, 100), parts, manner=plain))[30:60, 25:60].mean(axis=2)
        for parts in ([], [part])
    )
    assert (bare - dotted).max() > 0.4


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


def test_bars_with_square_ends_are_blacked_in_by_a_narrow_pen() -> None:
    """Three pulls of a 3.9 pixel pen fill a bar 34 by 8.2 from side to side, and its nib from end to end."""
    part = Tallies(PANEL, [(50, 50)], [40], long_px=34, thick_px=8.2, square_ends=True)
    (inked,) = part.drawn(COPPER_ENGRAVING).lines
    assert getattr(inked.pen, "width_px", None) == 3.9
    assert len(inked.lines) == 3 * 40
    pulls = np.array(inked.lines)
    ends = np.sort(pulls[..., 0], axis=1).mean(axis=0)
    assert ends == pytest.approx([483 + 1.95, 517 - 1.95], abs=0.4)
    levels = pulls[..., 1].mean(axis=1).reshape(40, 3)
    across = (levels - levels.mean(axis=1, keepdims=True)).mean(axis=0)
    assert across == pytest.approx([-2.15, 0, 2.15], abs=0.15)


def test_each_pile_may_be_its_own_way_off() -> None:
    """One for each is measured from its own place, as one for all is."""
    near, far = Tallies(
        PANEL, [(10, 50), (30, 50)], [1, 1], off_px=[10, 200], long_px=20, thick_px=6
    ).piles()
    assert (near[0][0, 1], far[0][0, 1]) == (487, 297)


class TestNamedPiles:
    """Which place a pile is of, and the line that leads to one that stands off."""

    @pytest.mark.parametrize(
        ("away", "align", "beyond"),
        [
            (0, "start", (1, 0)),
            (180, "end", (-1, 0)),
            (-90, "middle", (0, -1)),
            (90, "middle", (0, 1)),
        ],
        ids=["to-the-right", "to-the-left", "up", "down"],
    )
    def test_a_name_is_past_the_far_end(self, away, align, beyond) -> None:
        """Whichever way a pile goes both rows are clear of its last bar, and no more than their own size from it."""
        part = Tallies(PANEL, [(50, 50)], [4], away=away, names=["Hawkshead\n115 days"])
        drawn = part.drawn(COPPER_ENGRAVING)
        (word,), (ground,) = drawn.words, drawn.clear
        assert (word.align, word.lines) == (align, ("Hawkshead", "115 days"))
        assert word.anchor is not None
        x, y = word.anchor
        capital = measure_setting(replace(word, text="H", lines=()))[1]
        box = np.array([(x, y - capital), (x, y + 1.06 * word.size)])
        off = (box @ beyond).min() - (ground @ beyond).max()
        assert 0 < off < word.size
        across = np.abs(beyond[::-1])
        assert (box @ across).mean() == pytest.approx(500, abs=0.1)

    def test_a_line_leads_to_a_pile_that_stands_well_off(self) -> None:
        """It leaves the paper round the place bare and ends at the near side; a pile at its place has none."""
        part = Tallies(
            PANEL, [(10, 50), (30, 50)], [3, 3], away=0, off_px=[5, 200], long_px=20, led=True
        )
        _, leaders = part.drawn(COPPER_ENGRAVING).lines
        (line,) = leaders.lines
        assert line == pytest.approx(np.array([(312, 500), (496, 500)]))

    def test_a_place_with_none_is_named_and_not_led_to(self) -> None:
        """There is a name beside it and no line."""
        part = Tallies(PANEL, [(10, 50)], [0], off_px=300, names=["Ambleside"], led=True, away=0)
        drawn = part.drawn(COPPER_ENGRAVING)
        assert [word.text for word in drawn.words] == ["Ambleside"]
        assert _place(drawn.words[0])[0] < 150
        assert len(drawn.lines) == 1

    def test_a_key_to_named_piles_is_one_pile(self) -> None:
        """What belongs to each place, its name and how far off it is, is not in the key."""
        part = Tallies(
            PANEL, [(1, 1), (2, 2)], [3, 4], names=["a", "b"], off_px=[1, 2], slide_px=[3, 4]
        )
        key = Key(part, 2, "2 days", (100, 100)).drawn(COPPER_ENGRAVING)
        assert [word.text for word in key.words] == ["2 days"]
        assert len(key.lines[0].lines) == 2


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"counts": [1]}, "at has 2, counts has 1"),
        ({"counts": [1, -3]}, "count 1 is -3.0"),
        ({"counts": [1, None]}, "count 1 is nan"),
        ({"counts": [1, np.inf]}, "count 1 is inf"),
        ({"at": [(1, 1), (2, None)]}, "row 1 of at"),
        ({"at": [1, 2]}, "at is a value across and one up"),
        ({"at": [(1, 1), (101, 2)]}, r"row 1 of at, across, is 101\.0, and the panel runs"),
        ({"at": [(1, -1), (3, 2)]}, r"row 0 of at, up, is -1\.0, and the panel runs"),
        ({"at": [], "counts": []}, "Tallies: at is empty"),
        ({"away": [0, 90, 180]}, "at has 2, away has 3"),
        ({"away": [0, None]}, "row 1 of away"),
        ({"away": [(0, 0), (np.nan, 5), (9, 9)]}, "row 1 of away"),
        ({"off_px": [1, 2, 3]}, "at has 2, off_px has 3"),
        ({"slide_px": [np.nan, 2]}, "row 0 of slide_px"),
        ({"each": 0}, "are over 0"),
        ({"long_px": 0}, "are over 0"),
        ({"thick_px": 0}, "are over 0"),
        ({"row": 0}, "are over 0"),
    ],
    ids=[
        "lengths",
        "under-nought",
        "missing",
        "without-end",
        "no-place",
        "one-value-a-place",
        "past-the-side",
        "under-the-foot",
        "no-places",
        "three-ways",
        "no-way",
        "a-gap-in-the-street",
        "three-gaps",
        "no-slide",
        "each-of-nothing",
        "no-length",
        "no-thickness",
        "no-row",
    ],
)
def test_a_table_that_is_no_count_is_refused(given, message) -> None:
    """The message says which row, and of which column."""
    with pytest.raises(ValueError, match=message):
        Tallies(**({"on": PANEL, "at": [(1, 1), (2, 2)], "counts": [5, 5]} | given))
