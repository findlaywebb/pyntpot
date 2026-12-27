"""The measures: where a value falls along a side, the way back, and the round values between."""

from datetime import date, datetime, timedelta, timezone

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

    @pytest.mark.parametrize(
        ("value", "text"),
        [
            (0.1 + 0.2, "0.3"),
            (1e6, "1,000,000"),
            (12345.678, "12,345.678"),
            (-0.25, "-0.25"),
            (-12345.678, "-12,345.678"),
            (1854.0, "1854"),
            (1 / 3, "0.333333"),
            (0.001, "0.001"),
            (0.0123456789, "0.012346"),
            (0.7 - 0.6 - 0.1, "0"),
        ],
        ids=[
            "tenths",
            "million",
            "thousandths",
            "under-nought",
            "long-under-nought",
            "whole",
            "third",
            "thousandth",
            "seventh-place",
            "rounding-error",
        ],
    )
    def test_an_ordinary_figure_has_six_places_at_the_most(self, value, text) -> None:
        """On a side a unit long a rounding error is nought, and no number has more than six places."""
        assert Linear(-1, 1).text(value) == text

    @pytest.mark.parametrize(
        ("ends", "texts"),
        [
            ((0, 4e-6), ["0", "0.0000005", "0.000001", "0.0000015", "0.000002"]),
            ((1, 1.000004), ["1", "1.0000005", "1.000001", "1.0000015", "1.000002"]),
            (
                (0, 4e-13),
                [f"0.{'0' * 12}{n}".rstrip("0").rstrip(".") for n in ("", "05", 1, 15, 2)],
            ),
        ],
        ids=["millionths", "beside-one", "under-a-billionth"],
    )
    def test_the_ticks_of_a_short_side_are_told_apart(self, ends, texts) -> None:
        """However short a side is, each tick is lettered with the figures it has."""
        side = Linear(*ends)
        assert [side.text(tick) for tick in side.ticks()][:5] == texts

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

    def test_a_small_power_is_lettered_whole(self) -> None:
        """No power of ten is lettered as nought, and none is left out, however small it is."""
        side = Log(1e-8, 1e-4)
        assert [side.text(tick) for tick in side.ticks()] == [
            "0.00000001",
            "0.0000001",
            "0.000001",
            "0.00001",
            "0.0001",
        ]
        assert Log(1e-15, 1e-10).ticks() == pytest.approx(
            [1e-15, 1e-14, 1e-13, 1e-12, 1e-11, 1e-10]
        )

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
        "years",
        [[1910, 1950], np.array([1910.0, 1950.0]), 1910, [date(1950, 1, 1), 1910]],
        ids=["whole", "floats", "one", "among-dates"],
    )
    def test_a_number_is_no_date(self, years) -> None:
        """A year given as a number would be read as days since 1970, so it is refused and shown as it is written."""
        with pytest.raises(ValueError, match=r"1910(\.0)? is a number.*write a year as '1910'"):
            Dates("1900", "2000").share(years)

    def test_a_year_is_its_first_day(self) -> None:
        """Years written as text stand where their first of January does."""
        measure = Dates("1900", "2000")
        assert (
            measure.share(["1910", "1950"]).tolist()
            == measure.share([date(1910, 1, 1), date(1950, 1, 1)]).tolist()
        )

    def test_an_end_is_no_number_either(self) -> None:
        """A side from 1900 to 2000 given as numbers would run for a hundred days of 1975."""
        with pytest.raises(ValueError, match="1900 is a number"):
            Dates(1900, 2000)  # ty: ignore[invalid-argument-type]

    @pytest.mark.parametrize(
        "moment",
        [
            datetime(2025, 7, 1, 0, 30, tzinfo=timezone(timedelta(hours=1))),
            "2025-07-01T00:30+01:00",
            "2025-07-01 00:30:00Z",
        ],
        ids=["datetime", "text", "universal"],
    )
    def test_a_moment_is_on_its_own_day(self, moment) -> None:
        """Half past midnight in a British summer is that day and not the one before it in universal time."""
        measure = Dates("2025-06-01", "2025-08-01")
        assert measure.value(measure.share([moment])).tolist() == [date(2025, 7, 1)]
        assert measure.text(moment) == "July"

    def test_a_missing_date_is_a_gap(self) -> None:
        """None, not-a-time and an empty cell have no share, and nothing is asked of an empty column."""
        measure = Dates("2025-01-01", "2025-12-31")
        gaps = np.isnan(measure.share([None, float("nan"), date(2025, 2, 1)]))
        assert gaps.tolist() == [True, True, False]
        assert np.isnan(measure.share(["", "NaT", "2025-02-01"])).tolist() == [True, True, False]
        assert measure.share([]).tolist() == []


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
