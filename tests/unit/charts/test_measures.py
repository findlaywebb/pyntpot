"""The measures: where a value falls along a side, the way back, and the round values between."""

import numpy as np
import pytest

from pyntpot.charts import Categories, Dates, Linear, Log


class TestLinear:
    """Equal steps for equal amounts."""

    def test_a_value_falls_at_its_share(self) -> None:
        """A quarter of the way from the first value to the last is a share of a quarter."""
        assert Linear(1565, 1825).share([1565, 1630, 1825]).tolist() == [0.0, 0.25, 1.0]

    def test_a_side_may_count_down(self) -> None:
        """With the larger value first, the smaller lies at the end."""
        assert Linear(100, 0).share([100, 75, 0]).tolist() == [0.0, 0.25, 1.0]

    def test_a_value_past_an_end_is_not_clipped(self) -> None:
        """What is off the side is off it by as much as it is over."""
        assert Linear(0, 10).share([-5, 15]).tolist() == [-0.5, 1.5]

    @pytest.mark.parametrize(
        ("ends", "ticks"),
        [
            ((0, 100), (0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100)),
            ((0, 0.8), (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)),
            ((1803, 1821), (1804, 1806, 1808, 1810, 1812, 1814, 1816, 1818, 1820)),
            ((30, -10), (-10, -5, 0, 5, 10, 15, 20, 25, 30)),
        ],
        ids=["hundreds", "tenths", "years", "counting-down"],
    )
    def test_ticks_are_round_and_within_the_ends(self, ends, ticks) -> None:
        """The values to rule are round ones, exact, and none is past an end."""
        assert Linear(*ends).ticks() == ticks

    def test_every_is_each_multiple_on_the_side(self) -> None:
        """Every 50 years is the years that 50 divides, not 50 on from the first."""
        assert Linear(1565, 1825).every(50) == (1600, 1650, 1700, 1750, 1800)

    @pytest.mark.parametrize(
        ("value", "text"),
        [(1565, "1565"), (10_000, "10,000"), (0.3, "0.3"), (-20.0, "-20"), (0.0, "0"), (-0.0, "0")],
        ids=["year", "commas", "tenth", "under-nought", "nought", "minus-nought"],
    )
    def test_a_figure_is_lettered_plainly(self, value, text) -> None:
        """A year has no comma, ten thousand has one, and nothing trails."""
        assert Linear(0, 1).text(value) == text

    def test_a_side_with_no_length_is_refused(self) -> None:
        """Two ends that are the same are not a measure."""
        with pytest.raises(ValueError, match="two different numbers"):
            Linear(3, 3)

    def test_a_step_of_nought_is_refused(self) -> None:
        """No step at all would be ticks without end."""
        with pytest.raises(ValueError, match="over 0"):
            Linear(0, 1).every(0)


class TestLog:
    """Equal steps for equal ratios."""

    def test_ten_is_halfway_from_one_to_a_hundred(self) -> None:
        """A power of ten is as wide as the next."""
        assert Log(1, 100).share([1, 10, 100]) == pytest.approx([0, 0.5, 1])

    def test_ticks_are_ones_twos_and_fives(self) -> None:
        """Over two powers of ten each has three ticks."""
        assert Log(1, 100).ticks() == (1, 2, 5, 10, 20, 50, 100)

    def test_three_powers_still_have_twos_and_fives(self) -> None:
        """Four powers of ten are the most, at about eight ticks, that are not ruled alone."""
        assert Log(1, 1000).ticks() == (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)

    def test_many_powers_have_a_tick_each(self) -> None:
        """Over six powers, only the powers are ruled."""
        assert Log(1, 1e6).ticks() == (1, 10, 100, 1e3, 1e4, 1e5, 1e6)

    def test_nought_has_no_place(self) -> None:
        """Nought is refused as an end and as a value."""
        with pytest.raises(ValueError, match="over 0"):
            Log(0, 10)
        with pytest.raises(ValueError, match="no place for 0"):
            Log(1, 10).share([0])


class TestCategories:
    """A place for each name."""

    def test_a_name_is_at_the_middle_of_its_place(self) -> None:
        """Four names have places a quarter wide."""
        assert Categories(["a", "b", "c", "d"]).share(["a", "d"]).tolist() == [0.125, 0.875]

    def test_a_name_is_read_back_from_anywhere_in_its_place(self) -> None:
        """Both ends of a place, and past the last, are the name's."""
        assert Categories(["a", "b"]).value([0.01, 0.49, 0.51, 1.0]).tolist() == list("aabb")

    def test_a_strange_name_is_refused(self) -> None:
        """A name that is not there is named in the message."""
        with pytest.raises(ValueError, match="'e' is not one of the names"):
            Categories(["a", "b"]).share(["e"])

    def test_a_name_twice_is_refused(self) -> None:
        """Two places with one name could not be told apart."""
        with pytest.raises(ValueError, match="each once"):
            Categories(["a", "a"])


class TestDates:
    """Days along a side."""

    def test_a_day_falls_at_its_share_of_the_days(self) -> None:
        """The hundredth day of four hundred is a quarter of the way."""
        assert Dates("1854-01-01", "1855-02-05").share(["1854-04-11"]).tolist() == [0.25]

    @pytest.mark.parametrize(
        ("last", "ticks"),
        [
            ("1854-04-06", tuple(f"1854-04-0{n}" for n in range(1, 7))),
            (
                "1854-05-10",
                (
                    "1854-04-03",
                    "1854-04-10",
                    "1854-04-17",
                    "1854-04-24",
                    "1854-05-01",
                    "1854-05-08",
                ),
            ),
            ("1854-08-31", tuple(f"1854-0{n}-01" for n in range(4, 9))),
        ],
        ids=["days", "mondays", "months"],
    )
    def test_ticks_suit_the_length(self, last, ticks) -> None:
        """Six days are ruled each, six weeks on their Mondays and five months on their firsts."""
        assert Dates("1854-04-01", last).ticks() == ticks

    @pytest.mark.parametrize(
        ("day", "text"),
        [("1855-01-01", "1855"), ("1855-06-01", "June"), ("1855-06-18", "18 June")],
        ids=["new-year", "month", "day"],
    )
    def test_a_day_is_lettered_as_what_it_begins(self, day, text) -> None:
        """New Year's Day is the year, a first is its month, and another day is itself."""
        assert Dates("1854-04-01", "1856-03-31").text(day) == text


@pytest.mark.parametrize(
    ("measure", "values"),
    [
        (Linear(3, -7), [3, 0.5, -7]),
        (Log(2, 5000), [2, 70, 5000]),
        (Categories(["x", "y", "z"]), ["z", "x"]),
        (
            Dates("1854-04-01", "1856-03-31"),
            np.array(["1854-04-01", "1855-01-19"], "datetime64[D]"),
        ),
    ],
    ids=["linear", "log", "categories", "dates"],
)
def test_a_value_comes_back_from_its_share(measure, values) -> None:
    """Every measure's `value` undoes its `share`."""
    back = measure.value(measure.share(values))
    if back.dtype.kind == "f":
        assert back == pytest.approx(values)
    else:
        assert back.tolist() == np.asarray(values).tolist()


def test_january_is_a_month_within_one_year() -> None:
    """Over a year the first of January is lettered as a month, and over ten as the year."""
    assert Dates("2025-01-01", "2025-12-31").text("2025-01-01") == "Jan."
    assert Dates("2015-01-01", "2025-12-31").text("2025-01-01") == "2025"
