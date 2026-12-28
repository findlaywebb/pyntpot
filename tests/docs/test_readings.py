"""What can be read off a picture: the data file's own numbers, each at the mark its script draws for it.

The tests marked `picture` paint a script small and look for each mark inside its box and not outside it.
"""

import ast
import json
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import pytest
from PIL import Image

from support.examples import run_script
from support.pictures import PICTURES_DIR, families
from support.readings import Mark, Readings, readings

READ = ("colour_for_every_year", "house_and_wages", "wheat_and_wages")

_BAR = Mark((0.1, 0.2, 0.3, 0.9), "1565: 41 shillings", ("1565", "41"))


def _held(script: str) -> Readings:
    """The readings of a script that has them."""
    held = readings(script)
    assert held is not None
    return held


def _history(name: str) -> dict[str, Any]:
    """A data file of the pictures', read here and not by the code under test."""
    return json.loads((PICTURES_DIR / "data" / name).read_text())


def test_only_three_pictures_have_readings() -> None:
    """Every other picture letters its numbers or has none, and gives None."""
    scripts = [picture.script for family in families() for picture in family.pictures]
    assert sorted(script for script in scripts if readings(script)) == list(READ)


@pytest.mark.parametrize(
    ("mark", "says"),
    [
        (_BAR._replace(row=("1565",)), "row"),
        (_BAR._replace(box=(0.3, 0.2, 0.1, 0.9)), "box"),
        (_BAR._replace(box=(0.1, 0.2, 0.3, 1.1)), "box"),
    ],
    ids=["a-row-short-of-the-head", "a-box-inside-out", "a-box-off-the-sheet"],
)
def test_a_mark_out_of_its_place_is_refused(mark: Mark, says: str) -> None:
    """A row that does not fit the table, or a box that is not on the sheet, is an error that names the mark."""
    assert Readings("Year", near=False, head=("Year", "Wheat"), marks=(_BAR,)).marks == (_BAR,)
    with pytest.raises(ValueError, match=f"1565.*{says}"):
        Readings("Year", near=False, head=("Year", "Wheat"), marks=(_BAR, mark))


class TestWheat:
    """Playfair's bars: the price of a quarter of wheat, and the week's wages under it."""

    def test_each_bar_has_the_plates_figures(self) -> None:
        """The table is the data file's, but for 1821, for which the plate has no bar."""
        table = _history("history/playfair.json")["wheat"]
        given = list(zip(table["Year"], table["Wheat"], table["Wages"], strict=True))
        assert given[-1] == (1821, 54, None)
        assert [mark.row for mark in _held("wheat_and_wages").marks] == [
            (str(year), f"{wheat:g}", "" if wages is None else f"{wages:g}")
            for year, wheat, wages in given[:-1]
        ]

    def test_it_says_the_number_and_what_is_missing(self) -> None:
        """A bar is told in shillings, and one from after the last wages says that he gives none."""
        marks = _held("wheat_and_wages").marks
        assert marks[0].says == "1565: a quarter of wheat, 41 shillings; a mechanic's week, 5"
        assert marks[-1].says == "1820: a quarter of wheat, 54 shillings; no wages given"


class TestHouse:
    """The house's bars: a price and a year's wages, both in the money of 2025."""

    def test_each_bar_has_the_data_files_figures(self) -> None:
        """A price and a wage are the file's, brought to 2025 by its own index, and the ratio is of the two."""
        held = _history("modern/house-and-wages.json")
        columns = (held[key] for key in ("year", "price", "wage_year", "prices"))
        assert [mark.row for mark in _held("house_and_wages").marks] == [
            (
                str(year),
                f"{price / level:,.0f}",
                f"{wages / level:,.0f}",
                f"{price / wages:.1f}",
            )
            for year, price, wages, level in zip(*columns, strict=True)
        ]

    def test_it_agrees_with_the_years_the_plate_letters(self) -> None:
        """Over five bars the plate has the number of years' wages, and the readings have the same."""
        told = {mark.row[0]: mark.row[3] for mark in _held("house_and_wages").marks}
        lettered = {"1973": "5.6", "1989": "5.8", "2007": "8.2", "2022": "8.8", "2025": "7.6"}
        assert {year: told[year] for year in lettered} == lettered

    def test_its_panel_is_the_scripts(self) -> None:
        """The box and the scale that are written again beside the readings are those in the script's `main`."""
        tree = ast.parse((PICTURES_DIR / "house_and_wages.py").read_text(encoding="utf-8"))
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        named = [
            (ast.unparse(call.func), [ast.unparse(arg) for arg in call.args]) for call in calls
        ]
        assert ("charts.Panel", ["(200, 400, 2860, 1690)"]) in named
        assert ("charts.Linear", ["0", "360"]) in named
        first, last = (_held("house_and_wages").marks[n] for n in (0, -1))
        # 1968 starts at the panel's left side, 200 of 3,200, and every bar stands on its foot, 1,690 of 2,080.
        assert first.box[0] == pytest.approx(0.0625)
        assert (first.box[3], last.box[3]) == pytest.approx((0.8125, 0.8125))
        assert last.box[1] == pytest.approx((1690 - 1290 * 288.791 / 360) / 2080)


class TestColour:
    """The dabs: the mean temperature of central England, a year to each."""

    def test_each_dab_has_the_records_figure(self) -> None:
        """A year's mean is the record's, to the hundredth it is given in, and a year without one has no dab."""
        with np.load(PICTURES_DIR / "data" / "history" / "cet.npz") as held:
            given = zip(held["year"].tolist(), held["annual"].tolist(), strict=True)
            rows = [(str(year), f"{mean:.2f}") for year, mean in given if not np.isnan(mean)]
        marks = _held("colour_for_every_year").marks
        assert [mark.row for mark in marks] == rows
        assert (rows[0], rows[-1], len(rows)) == (("1659", "8.87"), ("2025", "11.23"), 367)

    def test_it_says_which_is_coldest_and_which_warmest(self) -> None:
        """The two years that the sheet rings in pencil are told apart in words, and no other is."""
        said = [mark.says for mark in _held("colour_for_every_year").marks]
        assert said[0] == "1659: a mean of 8.87 degrees"
        assert [text.partition(":")[0] for text in said if "coldest" in text] == ["1740"]
        assert [text.partition(":")[0] for text in said if "warmest" in text] == ["2025"]


class _Bar(NamedTuple):
    """A bar's box in pixels of a small paint."""

    left: int
    top: int
    right: int
    foot: int


def _painted(script: str, out: Path, size: int) -> np.ndarray:
    """A script painted small, from 0 to 1."""
    with Image.open(run_script(PICTURES_DIR / f"{script}.py", out, size=size)) as opened:
        return np.asarray(opened.convert("RGB"), np.float64) / 255


def _steps(bars: list[_Bar]) -> list[tuple[int, int, int, int]]:
    """Each stretch of a side that stands clear of the next bar: its x, which way is out, its head and foot."""
    ground = bars[0].foot
    tops = [ground, *(bar.top for bar in bars), ground]
    out = []
    for bar, before, after in zip(bars, tops[:-2], tops[2:], strict=True):
        for x, way, beside in ((bar.left, -1, before), (bar.right, 1, after)):
            if beside - bar.top > 24:
                out.append((x, way, bar.top + 8, beside - 8))
    return out


def _strip(rows: np.ndarray, x: int, way: int) -> float:
    """The mean of the columns from 4 to 8 pixels to one side of an edge."""
    near, far = sorted((x + 4 * way, x + 8 * way))
    return float(rows[:, near : far + 1].mean())


@pytest.mark.picture
@pytest.mark.parametrize("script", ["wheat_and_wages", "house_and_wages"])
def test_each_bar_fills_its_box(script: str, tmp_path: Path) -> None:
    """Colour lies just inside a bar's head and its clear sides, and paper just outside them."""
    sheet = _painted(script, tmp_path, 1600)[..., 2]
    high, wide = sheet.shape
    shares = np.array([mark.box for mark in _held(script).marks])
    bars = [_Bar(*box) for box in np.rint(shares * (wide, high, wide, high)).astype(int).tolist()]
    for bar in bars:
        middle = np.s_[bar.left + 1 : bar.right - 1]
        above, under = np.s_[bar.top - 12 : bar.top - 4], np.s_[bar.top + 4 : bar.top + 12]
        assert sheet[above, middle].mean() - sheet[under, middle].mean() > 0.1, bar
    sides = _steps(bars)
    assert len(sides) > 10
    for x, way, head, foot in sides:
        outside, inside = (_strip(sheet[head:foot], x, turn) for turn in (way, -way))
        assert outside - inside > 0.1, (x, way)


@pytest.mark.picture
def test_each_dab_lies_in_its_box(tmp_path: Path) -> None:
    """A dab is in the middle of its box with paper round it, and the warmer its year the redder it is."""
    sheet = _painted("colour_for_every_year", tmp_path, 500)
    high, wide = sheet.shape[:2]
    marks = _held("colour_for_every_year").marks
    warmth = []
    for mark in marks:
        left, top, right, foot = np.rint(np.array(mark.box) * (wide, high, wide, high)).astype(int)
        cell = sheet[top:foot, left:right]
        inner = np.zeros(cell.shape[:2], bool)
        inner[1:-1, 1:-1] = True
        third, across = cell.shape[0] // 3, cell.shape[1] // 3
        dab = cell[third:-third, across:-across].mean((0, 1))
        assert np.linalg.norm(cell[~inner].mean(0) - dab) > 0.05, mark.says
        warmth.append(dab[0] - dab[2])
    given = [float(mark.row[1]) for mark in marks]
    assert np.corrcoef(warmth, given)[0, 1] > 0.9
