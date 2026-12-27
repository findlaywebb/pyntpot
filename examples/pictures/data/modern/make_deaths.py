"""Rebuild `deaths-by-month.json`: deaths in England and Wales, March 2020 to February 2022.

It fetches nothing. Give it a folder holding `monthlymortalityanalysisdec2022.xlsx`, a workbook,
which needs openpyxl:
`uv run --with openpyxl python examples/pictures/data/modern/make_deaths.py FOLDER`.
"""

import argparse
import json
from calendar import month_name, monthrange
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import openpyxl  # ty: ignore[import-not-found]

#: The first month drawn, and how many, as Florence Nightingale drew 24.
FIRST, MONTHS = (2020, 3), 24
#: The last year whose average is of 2015 to 2019. A later month takes that year's average.
USUAL = 2021
#: The sheets that give each day's deaths in England and in Wales, and the row they begin at.
SHEETS, TOP = ("16a", "16b"), 6


def by_month(book: Path) -> dict[tuple[int, int], list[float]]:
    """The usual deaths, all deaths, and deaths due to COVID-19 of each month, day by day."""
    sheets = openpyxl.load_workbook(book, read_only=True, data_only=True)
    out: defaultdict[tuple[int, int], list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0])
    for name in SHEETS:
        for row in sheets[name].iter_rows(min_row=TOP, max_col=6, values_only=True):
            day, usual, _, _, every, covid = row
            if isinstance(day, datetime):
                total = out[day.year, day.month]
                for i, value in enumerate((usual, every, covid)):
                    total[i] += float(value)
    return dict(out)


def main() -> None:
    """Write `deaths-by-month.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    found = by_month(given.sources / "monthlymortalityanalysisdec2022.xlsx")
    first = FIRST[0] * 12 + FIRST[1] - 1
    rows = []
    for year, month in ((m // 12, m % 12 + 1) for m in range(first, first + MONTHS)):
        _, every, covid = found[year, month]
        usual = found[min(year, USUAL), month][0]
        days = monthrange(year, month)[1]
        rows.append((month_name[month], year, days, int(covid), int(every - covid), int(usual)))
    keys = ("month", "year", "days", "covid", "other", "usual")
    data = dict(zip(keys, (list(column) for column in zip(*rows, strict=True)), strict=True))
    text = json.dumps(data, separators=(",", ":"))
    (given.out / "deaths-by-month.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
