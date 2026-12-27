"""Lines, and the space between two."""

import numpy as np
import pytest

from pyntpot.charts import COPPER_ENGRAVING, Between, Curve, Linear, Panel

PANEL = Panel((0, 0, 100, 200), across=Linear(0, 10), up=Linear(0, 20))


def test_a_line_goes_through_its_values() -> None:
    """Its points are the values' own pixels."""
    assert Curve(PANEL, [0, 5, 10], [0, 10, 5]).runs()[0].tolist() == [
        [0, 200],
        [50, 100],
        [100, 150],
    ]


def test_a_missing_value_breaks_the_line() -> None:
    """None is a gap and not a nought, and a value alone between two gaps is in none of the pieces."""
    runs = Curve(PANEL, [0, 1, 2, 3, 4, 5, 6], [1, 2, None, 3, float("nan"), 4, 5]).runs()
    assert [run[:, 0].tolist() for run in runs] == [[0, 10], [50, 60]]


def test_a_line_has_no_level_where_it_is_not() -> None:
    """Between its values it is straight, and past its end or in a gap it is nowhere."""
    level = Curve(PANEL, [0, 2, 4, 6, 8], [0, 10, None, 10, 20]).level_at(
        np.array([10, 30, 70, 90])
    )
    assert level[[0, 2]].tolist() == [150, 50]
    assert np.isnan(level[[1, 3]]).all()


@pytest.mark.parametrize(("colour", "clear"), [(None, 9), ("", 0)], ids=["striped", "bare"])
def test_a_name_is_over_its_line_and_so_far_along(colour, clear) -> None:
    """Its middle is a quarter of the way along, and its feet are clear of the line and of the stripe on it."""
    wide = Panel((0, 0, 1000, 200), across=Linear(0, 10), up=Linear(0, 20))
    part = Curve(wide, [0, 10], [10, 10], name="Imports", name_at=0.25, colour=colour)
    (word,) = part.drawn(COPPER_ENGRAVING).words
    path = np.asarray(word.path)
    assert (word.text, word.size) == ("Imports", COPPER_ENGRAVING.type_size(1.1))
    assert path[:, 0].mean() == pytest.approx(250, abs=1)
    assert 0.2 * word.size < 100 - clear - path[:, 1].max() < word.size


class TestAlone:
    """A value with nothing beside it to draw a line to."""

    @pytest.mark.parametrize(
        ("across", "up", "place"),
        [
            ([0, 1, 2, 3, 4], [1, 2, None, 3, None], (30, 170)),
            ([4], [10], (40, 100)),
            ([1, 2, 3], [5, None, None], (10, 150)),
        ],
        ids=["between-gaps", "one-row", "at-an-end"],
    )
    def test_it_is_a_ring_in_the_line_s_colour(self, across, up, place) -> None:
        """No line goes through it, so a small round mark stands at its value, inked and filled."""
        drawn = Curve(PANEL, across, up, "#112233").drawn(COPPER_ENGRAVING)
        (dot,) = drawn.colours
        (ring,) = dot.shapes
        assert dot.colour == "#112233"
        assert ring.mean(axis=0) == pytest.approx(place)
        assert np.hypot(*(ring - place).T) == pytest.approx(np.hypot(*(ring[0] - place)))
        assert np.ptp(ring[:, 0]) / 2 == pytest.approx(0.3 * COPPER_ENGRAVING.type_size())
        inked = drawn.lines[-1].lines[-1]
        assert inked.mean(axis=0) == pytest.approx(place, abs=0.5)
        assert (inked[0] == inked[-1]).all()

    def test_a_line_with_no_stripe_has_a_bare_ring(self) -> None:
        """Where the line has no colour the mark has none, and is drawn all the same."""
        drawn = Curve(PANEL, [4], [10], "").drawn(COPPER_ENGRAVING)
        assert not drawn.colours
        assert len(drawn.lines[-1].lines) == 1

    @pytest.mark.parametrize(("at", "align"), [(2, "start"), (8, "end")], ids=["left", "right"])
    def test_its_name_stands_beside_it(self, at, align) -> None:
        """With no line to run along, the name is level, on the side where the panel has more room."""
        (word,) = Curve(PANEL, [at], [10], name="Tea").drawn(COPPER_ENGRAVING).words
        assert (word.text, word.align) == ("Tea", align)
        assert word.anchor is not None
        assert 5 < abs(word.anchor[0] - 10 * at) < 30


@pytest.mark.parametrize(
    ("across", "up", "message"),
    [
        ([0, None, 2], [1, 2, 3], "row 1 of across is missing"),
        ([None], [1], "row 0 of across is missing"),
        ([0, 1, 1, 2], [1, 2, 3, 4], "row 2 of across is 1, the same as the row before"),
        ([0, 1, 2], [None, None, None], "no row of up has a value"),
        ([], [], "no row of up has a value"),
    ],
    ids=["no-place", "one-with-no-place", "a-place-twice", "nothing-known", "no-rows"],
)
def test_a_table_that_is_no_line_is_refused(across, up, message) -> None:
    """The message names the part and the row, and what is wrong with it."""
    with pytest.raises(ValueError, match=f"^Curve: {message}"):
        Curve(PANEL, across, up)


def test_a_line_that_turns_back_is_refused() -> None:
    """A line runs one way across, and the message says what takes others."""
    with pytest.raises(ValueError, match="Lines takes lines that turn back"):
        Curve(PANEL, [0, 2, 1], [0, 1, 2])


def test_a_value_off_the_panel_is_named() -> None:
    """The message has the row, the value and the panel's ends."""
    with pytest.raises(
        ValueError, match=r"row 1 of up is 30\.0, and the panel runs from 0\.0 to 20\.0"
    ):
        Curve(PANEL, [0, 1], [0, 30])


class TestBetween:
    """The space between two lines."""

    def test_the_colour_changes_where_they_cross(self) -> None:
        """Two lines that cross at the middle leave a triangle each, which meet at the crossing."""
        over, under = Between(
            Curve(PANEL, [0, 10], [20, 0]), Curve(PANEL, [0, 10], [0, 20])
        ).spaces()
        assert (len(over), len(under)) == (1, 1)
        assert (over[0][:, 0].min(), over[0][:, 0].max()) == (0, 50)
        assert (under[0][:, 0].min(), under[0][:, 0].max()) == (50, 100)

    def test_the_colours_meet_at_the_level_they_cross_at(self) -> None:
        """One falls from 15 to 5 as the other climbs from 5 to 15, so each colour has a corner at 10, halfway."""
        years = [0, 2, 8, 10]
        falls, climbs = Curve(PANEL, years, [15, 15, 5, 5]), Curve(PANEL, years, [5, 5, 15, 15])
        for (shape,) in Between(falls, climbs).spaces():
            assert [50, 100] in shape.tolist()

    def test_a_value_is_a_level_line(self) -> None:
        """The space down to 5 stops there."""
        over, under = Between(Curve(PANEL, [0, 10], [10, 10]), 5).spaces()
        assert not under
        assert (over[0][:, 1].min(), over[0][:, 1].max()) == (100, 150)

    def test_there_is_no_space_past_a_line_s_end(self) -> None:
        """Where one of the two has stopped there is nothing between them."""
        over, _ = Between(Curve(PANEL, [0, 4], [10, 10]), Curve(PANEL, [2, 10], [5, 5])).spaces()
        assert (over[0][:, 0].min(), over[0][:, 0].max()) == (20, 40)

    def test_the_sheet_decides_which_is_on_top(self) -> None:
        """Two panels that share a box may measure different things: the higher on the page is on top."""
        pounds = Panel(PANEL.box, across=PANEL.across, up=Linear(0, 2000))
        over, under = Between(
            Curve(PANEL, [0, 10], [15, 15]), Curve(pounds, [0, 10], [500, 500])
        ).spaces()
        assert len(over) == 1
        assert not under

    @pytest.mark.parametrize("gap_in", ["one", "other"])
    def test_a_gap_in_either_line_is_bare(self, gap_in) -> None:
        """Where a value is missing there is no line, and so nothing between it and the other."""
        gapped, whole = (
            Curve(PANEL, [0, 1, 2, 3, 4], [5, 6, None, 6, 5]),
            Curve(PANEL, [0, 4], [2, 2]),
        )
        pair = (gapped, whole) if gap_in == "one" else (whole, gapped)
        shapes = [ring for side in Between(*pair).spaces() for ring in side]
        assert sorted((ring[:, 0].min(), ring[:, 0].max()) for ring in shapes) == [
            (0, 10),
            (30, 40),
        ]

    def test_a_value_that_is_missing_is_refused(self) -> None:
        """With nothing to go down to there would be no colour, and nobody told."""
        part = Between(Curve(PANEL, [0, 10], [10, 10]), float("nan"))
        with pytest.raises(ValueError, match="Between: other is missing"):
            part.drawn(COPPER_ENGRAVING)

    def test_a_gap_over_a_value_is_bare(self) -> None:
        """The space down to a level is broken where the line is, even where the line would have crossed it."""
        over, under = Between(Curve(PANEL, [0, 1, 2, 3, 4], [5, 6, None, 1, 1]), 2.0).spaces()
        assert [(ring[:, 0].min(), ring[:, 0].max()) for ring in over] == [(0, 10)]
        assert [(ring[:, 0].min(), ring[:, 0].max()) for ring in under] == [(30, 40)]

    def test_each_side_has_its_colour(self) -> None:
        """Bare paper is asked for with an empty colour."""
        part = Between(Curve(PANEL, [0, 10], [20, 0]), 10, "#112233", "")
        assert [each.colour for each in part.drawn(COPPER_ENGRAVING).colours] == ["#112233"]
