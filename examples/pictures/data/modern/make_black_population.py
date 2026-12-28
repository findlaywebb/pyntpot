"""Rebuild `black-population.json`: how many of the people in the United States are Black, 1989 to 2026.

It fetches nothing. Give it a folder holding the Census Bureau's population estimates of five decades, as they were
downloaded: `e8990rqi.zip`, `stch-icen1990.txt` to `stch-icen1999.txt`, `us-est00int-alldata.csv`,
`sc-est2020int-alldata6.csv` and `nc-est2025-alldata-r-file01.csv` to `-file14.csv`.

Each place is `(everybody, Black, Black and not Hispanic)`. From April 2000 on, Black is of that race alone.
"""

import argparse
import csv
import json
import zipfile
from collections.abc import Iterator
from pathlib import Path

type Counts = tuple[int, int, int]

#: The month of the Bureau's yearly estimates, and the months and years taken besides.
JULY, BESIDES = 7, ((4, 2000), (10, 2026))
#: The first year that another file has better: this one's was made before the census of 2020.
NEXT = 2010


def main() -> None:
    """Write `black-population.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    rows = [
        *_october_1989(given.sources),
        *_nineties(given.sources),
        *_from_2000(given.sources),
        *_from_2010(given.sources),
        *_from_2020(given.sources),
    ]
    dates, counts = zip(*rows, strict=True)
    everybody, black, not_hispanic = zip(*counts, strict=True)
    data = {"date": dates, "people": everybody, "black": black, "black_not_hispanic": not_hispanic}
    out = json.dumps(data, separators=(",", ":"))
    (given.out / "black-population.json").write_text(out + "\n", encoding="utf-8")


def _october_1989(sources: Path) -> Iterator[tuple[float, Counts]]:
    """The first of October 1989, from a file of columns of fixed width: month, year, age, then the counts."""
    with zipfile.ZipFile(sources / "e8990rqi.zip") as z:
        lines = z.read("E8990RQI.TXT").decode("ascii").splitlines()
    line = next(line for line in lines if line[2:9] == "1089999")
    count = [int(line[start : start + 10]) for start in range(10, 220, 10)]
    yield 1989.75, (count[0], count[5] + count[6], count[15] + count[16])


def _nineties(sources: Path) -> Iterator[tuple[float, Counts]]:
    """The first of July of 1990 to 1999: the counties added up. Races 3 and 4 are Black men and women."""
    for year in range(1990, 2000):
        everybody = black = not_hispanic = 0
        with (sources / f"stch-icen{year}.txt").open(encoding="ascii") as lines:
            for line in lines:
                _, _, _, race, origin, people = line.split()
                everybody += int(people)
                if race in ("3", "4"):
                    black += int(people)
                    not_hispanic += int(people) if origin == "1" else 0
        yield year + 0.5, (everybody, black, not_hispanic)


def _from_2000(sources: Path) -> Iterator[tuple[float, Counts]]:
    """The first of April 2000, the census, and of July of 2000 to 2009."""
    for row in _rows(sources / "us-est00int-alldata.csv"):
        if _wanted(row) and int(row["YEAR"]) < NEXT:
            yield _national(row)


def _from_2010(sources: Path) -> Iterator[tuple[float, Counts]]:
    """The first of July of 2010 to 2019: the states added up. Race 2 is Black, and origin 1 not Hispanic."""
    rows = [r for r in _rows(sources / "sc-est2020int-alldata6.csv") if r["SEX"] == "0"]
    whole = [row for row in rows if row["ORIGIN"] == "0"]
    black = [row for row in whole if row["RACE"] == "2"]
    not_hispanic = [row for row in rows if (row["ORIGIN"], row["RACE"]) == ("1", "2")]
    for year in range(2010, 2020):
        column = f"POPESTIMATE{year}"
        everybody, some, fewer = (
            sum(int(row[column]) for row in part) for part in (whole, black, not_hispanic)
        )
        yield year + 0.5, (everybody, some, fewer)


def _from_2020(sources: Path) -> Iterator[tuple[float, Counts]]:
    """The first of July of 2020 to 2026, and of October 2026."""
    for number in range(1, 15):
        for row in _rows(sources / f"nc-est2025-alldata-r-file{number:02d}.csv"):
            if _wanted(row):
                yield _national(row)


def _wanted(row: dict[str, str]) -> bool:
    """Whether a row of a national file is of every age, on a date that is taken. A month like 4.1 is a census's own."""
    if row["AGE"] != "999" or not row["MONTH"].isdigit():
        return False
    month = int(row["MONTH"])
    return month == JULY or (month, int(row["YEAR"])) in BESIDES


def _national(row: dict[str, str]) -> tuple[float, Counts]:
    """The date and the counts of a row of one of the Bureau's national files."""
    counts = (
        int(row["TOT_POP"]),
        int(row["BA_MALE"]) + int(row["BA_FEMALE"]),
        int(row["NHBA_MALE"]) + int(row["NHBA_FEMALE"]),
    )
    return int(row["YEAR"]) + (int(row["MONTH"]) - 1) / 12, counts


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="latin-1", newline="") as file:
        return list(csv.DictReader(file))


if __name__ == "__main__":
    main()
