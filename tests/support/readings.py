"""What can be read off a picture: the number behind a mark, and where the mark is on the sheet.

A picture has readings only when it draws a number and does not letter it, and when both the number and
its place come from the data and the scales its own script draws with. Three have: the price of wheat, the
price of a house and the temperature of each year.

Key types: `Mark`, one number at its place; `Readings`, a picture's marks and the table they fill.
`readings` gives a picture's by its script. It does not write a page, it does not paint, and it measures nothing from
the paint: `tests/docs/test_readings.py` looks whether the marks are where it says.
"""

import itertools
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, NamedTuple

import numpy as np

from pyntpot import charts

from support.examples import load_script
from support.pictures import PICTURES_DIR


class Mark(NamedTuple):
    """One mark on a sheet that stands for a number.

    Attributes:
        box: Its left, top, right and bottom, in shares of the sheet's width and height.
        says: What it stands for, in words, with the number.
        row: Its row of the table, a cell for each of the table's headings.
    """

    box: tuple[float, float, float, float]
    says: str
    row: tuple[str, ...]


@dataclass(frozen=True)
class Readings:
    """A picture's marks, in the order a slider goes through them and the table lists them.

    Attributes:
        name: What a mark is, for the slider's name: "Year".
        near: Whether the pointer reads the mark nearest to it, as among dabs. If not, it reads the one it
            is over or under, as among bars side by side.
        head: The table's headings.
        marks: The marks.
    """

    name: str
    near: bool
    head: tuple[str, ...]
    marks: tuple[Mark, ...]

    def __post_init__(self) -> None:
        """Refuse a mark with a row that does not fit the table, or a box that is not on the sheet."""
        for mark in self.marks:
            left, top, right, bottom = mark.box
            if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
                raise ValueError(f"{mark.says!r} has a box that is not on the sheet: {mark.box}")
            if len(mark.row) != len(self.head):
                raise ValueError(f"{mark.says!r} has a row of {len(mark.row)} for {self.head}")


type _Drawn = dict[str, Any]

#: The panel of `house_and_wages.py`, which is inside its `main`: its box, and thousands of pounds from its foot to its head.
_HOUSE_BOX = (200, 400, 2860, 1690)
_HOUSE_POUNDS = (0, 360)


def _shares(corners: np.ndarray, sheet: tuple[int, int]) -> tuple[float, float, float, float]:
    """A box from two corners in pixels, left top and right bottom, to shares of the sheet."""
    left, top, right, bottom = (float(value) for value in (corners / sheet).ravel())
    return left, top, right, bottom


def _wheat(drawn: _Drawn) -> Readings:
    """Playfair's bars. The last price he gives, for 1821, has no bar: the one before it ends there."""
    figures, at, sheet = drawn["Figures"].read(), drawn["at"], (drawn["SIZE"], drawn["HIGH"])
    spans = itertools.pairwise(figures.years.tolist())
    marks = []
    for (year, until), wheat, wages in zip(spans, figures.wheat, figures.wages, strict=False):
        paid = "" if np.isnan(wages) else f"{wages:g}"
        week = f"a mechanic's week, {paid}" if paid else "no wages given"
        says = f"{year}: a quarter of wheat, {wheat:g} shillings; {week}"
        box = _shares(np.array([at(year, wheat), at(until, 0)]), sheet)
        marks.append(Mark(box, says, (str(year), f"{wheat:g}", paid)))
    head = ("Year", "Wheat, shillings a quarter", "Wages, shillings a week")
    return Readings("Year", near=False, head=head, marks=tuple(marks))


def _house(drawn: _Drawn) -> Readings:
    """The house's bars, in the money of 2025, which is what they are drawn in."""
    held = json.loads(drawn["DATA"].read_text(encoding="utf-8"))
    across = charts.Linear(drawn["FIRST"], drawn["LAST"])
    panel = charts.Panel(_HOUSE_BOX, across=across, up=charts.Linear(*_HOUSE_POUNDS))
    columns = (held[key] for key in ("year", "price", "wage_year", "prices"))
    marks = []
    for year, price, wages, level in zip(*columns, strict=True):
        cost, ratio = f"{price / level:,.0f}", f"{price / wages:.1f}"
        corners = panel.at([year, year + 1], [price / level / 1000, 0])
        says = f"{year}: a house, £{cost}, or {ratio} years' wages"
        row = (str(year), cost, f"{wages / level:,.0f}", ratio)
        marks.append(Mark(_shares(corners, (drawn["SIZE"], drawn["HIGH"])), says, row))
    head = ("Year", "A house, £ of 2025", "A year's wages, £ of 2025", "Years' wages to a house")
    return Readings("Year", near=False, head=head, marks=tuple(marks))


def _colour(drawn: _Drawn) -> Readings:
    """The dabs, each in the cell that the sheet's pencil guides are ruled for."""
    with np.load(drawn["DATA"]) as held:
        given = zip(held["year"].tolist(), held["annual"].tolist(), strict=True)
        means = {year: mean for year, mean in given if not np.isnan(mean)}
    told = {
        min(means, key=means.__getitem__): ", the coldest of them all",
        max(means, key=means.__getitem__): ", the warmest of them all",
    }
    half, sheet = drawn["PITCH"] / 2, (drawn["SIZE"], drawn["HIGH"])
    marks = []
    for year, mean in means.items():
        middle = drawn["place"](year)
        says = f"{year}: a mean of {mean:.2f} degrees{told.get(year, '')}"
        box = _shares(np.array([middle - half, middle + half]), sheet)
        marks.append(Mark(box, says, (str(year), f"{mean:.2f}")))
    head = ("Year", "Mean temperature, degrees Celsius")
    return Readings("Year", near=True, head=head, marks=tuple(marks))


#: How each picture that has readings is read, from what its script defines.
_READ: dict[str, Callable[[_Drawn], Readings]] = {
    "colour_for_every_year": _colour,
    "house_and_wages": _house,
    "wheat_and_wages": _wheat,
}


def readings(script: str) -> Readings | None:
    """Return what can be read off a picture, by its script, or None when nothing can.

    The script is loaded for its data and its scales, and not painted.
    """
    read = _READ.get(script)
    return read(load_script(PICTURES_DIR / f"{script}.py", script)) if read else None
