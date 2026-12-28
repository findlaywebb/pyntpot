"""Columns of a table as arrays: what a masked array leaves out is a gap, in every part that takes a column."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import numpy as np
import numpy.typing as npt
import pytest

from pyntpot.charts import (
    COPPER_ENGRAVING,
    Bars,
    Categories,
    Coil,
    Curve,
    Dates,
    Dial,
    FlowBand,
    Linear,
    Lines,
    Log,
    Panel,
    Shapes,
    Spans,
    Tallies,
    Wedges,
)
from pyntpot.charts.columns import read_column, read_names
from pyntpot.charts.drawn import ChartPart

from support.table_columns import TableColumn

PANEL = Panel((40, 40, 360, 240), across=Linear(0, 10), up=Linear(0, 20))
YEARS = Panel((40, 40, 360, 240), across=Dates("1900", "1910"))
DIAL = Dial((200.0, 200.0), 100.0, most=10.0)
PLAIN = replace(COPPER_ENGRAVING, plate_mark=False)
#: What a file has where it has no number.
FILL = -9999


def _masked(values: Sequence[Any]) -> np.ma.MaskedArray:
    """A column whose third row is masked."""
    return np.ma.array(values, mask=np.arange(len(values)) == 2)


@pytest.mark.parametrize(
    ("values", "wanted"),
    [
        ([1.5, 2.5, FILL], [1.5, 2.5, np.nan]),
        ([1, 2, FILL], [1.0, 2.0, np.nan]),
        (np.array(["1900", "1901", "1902"], "datetime64[D]"), ["1900-01-01", "1901-01-01", "NaT"]),
        (["Kent", "Fife", "?"], ["Kent", "Fife", ""]),
        (np.array(["Kent", 3, "?"], object), ["Kent", 3, None]),
    ],
    ids=["numbers", "whole numbers", "days", "names", "things"],
)
def test_what_is_masked_is_a_gap(values: Any, wanted: list[Any]) -> None:
    """It is NaN among numbers, no date among days, None among things and empty among names, and its fill is not read."""
    given = _masked(values)
    for each in (given, TableColumn(given)):
        assert [str(value) for value in read_column(each)] == [str(value) for value in wanted]
    assert given.mask.tolist() == [False, False, True]


def test_a_mask_with_nothing_masked_leaves_a_column_as_it_is() -> None:
    """Whole numbers are still whole."""
    assert read_column(np.ma.array([1, 2], mask=False)).dtype.kind == "i"


def _outcome(make: Callable[[npt.ArrayLike], ChartPart], values: npt.ArrayLike) -> str:
    """What a part draws of a column, to the pixel, or why it refuses it."""
    try:
        drawn = make(values).drawn(PLAIN)
    except ValueError as exc:
        return str(exc)
    shapes = [ring for each in drawn.colours for ring in each.shapes]
    return repr([np.round(ring, 3).tolist() for ring in shapes]) + repr(
        [np.round(line, 3).tolist() for each in drawn.lines for line in each.lines]
    )


SQUARE = [(1.0, 1.0), (9.0, 1.0), (9.0, 9.0), (1.0, 9.0)]
WAY = [(1.0, 1.0), (4.0, 2.0), (9.0, 9.0), (9.5, 9.5)]


@pytest.mark.parametrize(
    ("make", "values", "gap"),
    [
        (lambda up: Curve(PANEL, range(5), up), [1.0, 2, 3, 4, 5], np.nan),
        (lambda at: Curve(PANEL, at, range(4)), [1.0, 2, 3, 4], np.nan),
        (lambda high: Bars(PANEL, range(4), high, wide=1), [1.0, 2, 3, 4], np.nan),
        (lambda at: Bars(PANEL, at, [1, 2, 3, 4], wide=1), [1.0, 2, 3, 4], np.nan),
        (lambda feet: Bars(PANEL, range(4), [5, 6, 7, 8], wide=1, foot=feet), [1.0] * 4, np.nan),
        (lambda way: FlowBand(PANEL, way, 3, px_each=1), WAY, (np.nan, np.nan)),
        (lambda each: FlowBand(PANEL, WAY, each, px_each=1), [1.0, 2, 3, 4], np.nan),
        (lambda line: Lines(PANEL, [line]), WAY, (np.nan, np.nan)),
        (lambda ring: Shapes(PANEL, [ring]), SQUARE, (np.nan, np.nan)),
        (lambda each: Wedges(DIAL, each), [1.0, 2, 3, 4], np.nan),
        (lambda each: Wedges(DIAL, [[1.0] * 4, each]), [1.0, 2, 3, 4], np.nan),
        (lambda each: Coil((200, 200), 100, each, px_each=9), [1.0, 2, 3, 4], np.nan),
        (lambda at: Tallies(PANEL, at, [1, 2, 3, 4]), WAY, (np.nan, np.nan)),
        (lambda each: Tallies(PANEL, WAY, each), [1.0, 2, 3, 4], np.nan),
        (lambda off: Tallies(PANEL, WAY, [1, 2, 3, 4], off_px=off), [1.0, 2, 3, 4], np.nan),
        (
            lambda ends: Spans(YEARS, "abcd", ("1901", "1903", "1905", "1907"), ends, levels=4),
            ["1902", "1904", "1906", "1908"],
            "",
        ),
    ],
    ids=[
        "a curve's values",
        "a curve's places",
        "bars' amounts",
        "bars' places",
        "bars' feet",
        "a band's way",
        "a band's amounts",
        "a line",
        "a shape",
        "wedges",
        "one cause of the wedges",
        "a coil",
        "tallies' places",
        "tallies' counts",
        "tallies' room",
        "spans' ends",
    ],
)
def test_a_part_takes_a_masked_row_as_a_missing_one(
    make: Callable[[npt.ArrayLike], ChartPart], values: list[Any], gap: Any
) -> None:
    """Whatever a part does of a row with a gap it does of one that is masked, and not of the number under the mask."""
    whole = np.array(values)
    masked = np.ma.array(whole)
    masked[2] = np.ma.masked
    missing = whole.copy()
    missing[2] = gap
    assert _outcome(make, masked) == _outcome(make, missing) != _outcome(make, whole)


@pytest.mark.parametrize(
    ("measure", "values"),
    [
        (Linear(0, 10), [1.0, 2.0, 3.0]),
        (Log(1, 10), [1.0, 2.0, FILL]),
        (Dates("1900", "1910"), ["1901", "1902", "1903"]),
    ],
    ids=["linear", "log", "dates"],
)
def test_a_masked_value_has_no_place_on_a_measure(measure: Any, values: list[Any]) -> None:
    """Its share is NaN and the others have theirs."""
    assert np.isnan(measure.share(_masked(values))).tolist() == [False, False, True]


def test_a_masked_name_is_none_of_the_names() -> None:
    """It is refused on a measure of names, though the word under the mask is one of them."""
    with pytest.raises(ValueError, match="'' is not one of the names"):
        Categories(("Kent", "Fife")).share(_masked(["Kent", "Kent", "Fife"]))


def test_a_masked_amount_reaches_nowhere_on_a_dial() -> None:
    """Its radius is NaN, and a number under 0 beneath the mask is not refused."""
    assert np.isnan(DIAL.radius_of(_masked([1.0, 2.0, FILL]))).tolist() == [False, False, True]


@pytest.mark.parametrize(
    "make",
    [
        lambda names: Tallies(PANEL, WAY, [1, 2, 3, 4], names=names),
        lambda names: Wedges(DIAL, [1, 2, 3, 4], names=names),
        lambda names: Coil(
            (200, 200), 100, [1, 2, 3, 4], px_each=9, thick_px=8, side_by_side=True, names=names
        ),
        lambda names: Lines(PANEL, [WAY, SQUARE, WAY, SQUARE], names=names),
    ],
    ids=["tallies", "wedges", "a coil", "lines"],
)
def test_a_column_of_names_is_a_list_of_them(make: Callable[[Any], ChartPart]) -> None:
    """Names in an array or in a dataframe's column are lettered as those in a list are, and one that is masked is left blank."""
    names = ["Kent", "Fife", "Down", "Gwent"]
    listed = [word.text for word in make(names).drawn(PLAIN).words]
    assert listed == names
    for given in (np.array(names), np.array(names, object), TableColumn(names)):
        assert [word.text for word in make(given).drawn(PLAIN).words] == names
    assert [word.text for word in make(_masked(names)).drawn(PLAIN).words] == [
        "Kent",
        "Fife",
        "Gwent",
    ]
    assert not make(np.array([], str)).drawn(PLAIN).words
    with pytest.raises(ValueError, match="names has 2"):
        make(np.array(["Kent", "Fife"]))


def test_a_mappings_keys_and_values_are_columns() -> None:
    """A table held as names and their amounts gives two columns, in its own order."""
    table = {"Kent": 3.0, "Fife": 4.5}
    assert read_names(table.keys()) == ["Kent", "Fife"]
    assert read_column(table.values(), np.float64).tolist() == [3.0, 4.5]


def test_names_with_gaps() -> None:
    """What is missing is an empty name, and a word is not taken apart in a column of one."""
    assert read_names(np.array(["Kent", None], object)) == ["Kent", ""]
    assert read_names(("Kent", "Fife")) == ["Kent", "Fife"]
    assert read_names(np.array("Kent")) == ["Kent"]
