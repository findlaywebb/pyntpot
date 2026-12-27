"""Rebuild `house-and-wages.json`: a house's price and a year's wages, 1968 to 2025.

It fetches nothing. Give it a folder holding the seven sources `README.md` beside it lists. Three are
workbooks, which need openpyxl:
`uv run --with openpyxl python examples/pictures/data/modern/make_house_and_wages.py FOLDER`.
"""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import openpyxl  # ty: ignore[import-not-found]

#: The last year with twelve months of prices.
LAST = 2025
#: Weeks in the year that a weekly wage is multiplied by.
WEEKS = 52
#: The year in which the index of consumer prices begins, and the estimates for before it end.
JOIN = 1988
#: The first year of the monthly survey of earnings: an earlier wage is the Bank's, scaled to it.
SURVEY = 2000
#: Names as the government's list of past prime ministers gives them, less titles, where Wikidata's
#: answer has no English label.
NAMES = {"Q272201": "Elizabeth Truss", "Q20055561": "Rishi Sunak"}


def prices(path: Path) -> dict[int, float]:
    """The mean of each year's monthly average prices in England, in pounds."""
    months = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["Region_Name"] == "England":
                months[int(row["Date"][:4])].append(float(row["Average_Price"]))
    return {year: sum(m) / len(m) for year, m in sorted(months.items()) if year <= LAST}


def bank_wages(path: Path) -> dict[int, float]:
    """The Bank of England's composite average weekly earnings, in pounds."""
    sheet = openpyxl.load_workbook(path, read_only=True, data_only=True)["A47. Wages and prices"]
    rows = sheet.iter_rows(min_row=7, max_col=2, values_only=True)
    return {y: float(w) for y, w in rows if isinstance(y, int) and isinstance(w, float | int)}


def yearly(path: Path) -> dict[int, float]:
    """The figure for each year in a series saved from the Office for National Statistics."""
    with path.open(encoding="utf-8", newline="") as f:
        return {int(r[0]): float(r[1]) for r in csv.reader(f) if len(r) > 1 and r[0].isdigit()}


def price_level(index: Path, estimates: Path) -> dict[int, float]:
    """Consumer prices with the last year as 1: the index, and estimates of it before it began."""
    level = yearly(index)
    months = defaultdict(list)
    sheet = openpyxl.load_workbook(estimates, read_only=True, data_only=True)["Table 6"]
    for month, value in sheet.iter_rows(min_row=6, max_col=2, values_only=True):
        if isinstance(value, int | float):
            months[int(str(month)[-4:])].append(float(value))
    early = {y: sum(m) / len(m) for y, m in months.items()}
    scale = level[JOIN] / early[JOIN]
    joined = {y: v * scale for y, v in early.items() if y < JOIN} | level
    return {y: v / level[LAST] for y, v in joined.items()}


def median(path: Path) -> dict[str, list[Any]]:
    """The median house, the median year's pay and their ratio in England, from 1997."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out: dict[str, list[Any]] = {}
    for sheet, name in (("1a", "price"), ("1b", "pay"), ("1c", "ratio")):
        rows = list(book[sheet].iter_rows(min_row=2, values_only=True))
        years = [str(c)[-4:] for c in rows[0][2:]]
        england = next(r for r in rows if r[1] == "England")[2:]
        held = [(int(y), v) for y, v in zip(years, england, strict=True) if y.isdigit()]
        out["year"], out[name] = [y for y, _ in held], [v for _, v in held]
    return out


def ministers(path: Path) -> list[dict[str, Any]]:
    """Each term of a prime minister that touches the years drawn, first to last."""
    out: list[dict[str, Any]] = []
    for row in json.loads(path.read_text(encoding="utf-8"))["results"]["bindings"]:
        item = row["p"]["value"].rsplit("/", 1)[1]
        name = NAMES.get(item, row["pLabel"]["value"])
        start, end = row["s"]["value"][:10], row["e"]["value"][:10] if "e" in row else None
        if " " not in name or start > f"{LAST}-12-31" or (end and end < "1968"):
            continue  # a name of one word is a character in a film
        out.append({"name": name, "start": start, "end": end})
    return out


def main() -> None:
    """Write `house-and-wages.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder = given.sources
    price = prices(folder / "Average-prices-2026-10.csv")
    bank = bank_wages(folder / "a-millennium-of-macroeconomic-data-for-the-uk.xlsx")
    survey = yearly(folder / "kab9.csv")
    scale = survey[SURVEY] / bank[SURVEY]
    week = {y: survey[y] if y >= SURVEY else bank[y] * scale for y in price}
    level = price_level(folder / "d7bt.csv", folder / "publicationtablesdataset.xlsx")
    data: dict[str, Any] = {
        "year": list(price),
        "price": [round(p) for p in price.values()],
        "wage_week": [round(w, 2) for w in week.values()],
        "wage_year": [round(w * WEEKS) for w in week.values()],
        "years_of_wages": [round(p / (week[y] * WEEKS), 2) for y, p in price.items()],
        "prices": [round(level[y], 4) for y in price],
        "median": median(folder / "aff1ratioofhousepricetoworkplacebasedearnings.xlsx"),
        "prime_ministers": ministers(folder / "prime-ministers.json"),
    }
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    (given.out / "house-and-wages.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
