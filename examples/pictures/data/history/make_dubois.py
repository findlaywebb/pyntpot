"""Rebuild `dubois.json`: the figures printed on eight of Du Bois's Georgia plates of 1900.

It fetches nothing. Give it a folder holding the tables of the #DuBoisChallenge of 2021 that
`README.md` beside it lists. Where a table and its plate disagree the plate is followed, and
each such figure is named in `CORRECTIONS`. Plate 14 has no table: its five figures were read
off the plate.

The titles and the names of people are in today's words, not the plates'. A plate is found by its number.
"""

import argparse
import csv
import json
from pathlib import Path
from typing import Any

#: Figures the transcriptions have wrong: file, the row's first cells, column, the plate's figure.
CORRECTIONS = (
    ("conjugal.csv", ("Germany", "60 and over"), "Divorced and Widowed", "29.6"),
    ("occupation.csv", ("Whites", "Manufacturing and Mechanical Industries"), "Percentage", "13.5"),
    ("freed_slaves.csv", ("1800",), "Slave", "89"),
    ("income.csv", ("$100-200",), "Tax", ""),
    ("income.csv", ("$100-200",), "Other", "9.9"),
)
#: Plate number, what it shows, and the table that transcribes it.
PLATES = (
    (7, "Comparative increase of the Black and the white population of Georgia", "georgia_pop.csv"),
    (10, "Conjugal condition", "conjugal.csv"),
    (11, "City and rural population, 1890", "city_rural.csv"),
    (25, "Assessed value of household and kitchen furniture", "furniture.csv"),
    (27, "Occupations of Black and white workers in Georgia", "occupation.csv"),
    (31, "Income and expenditure of 150 Black families in Atlanta", "income.csv"),
    (51, "Proportion of free and enslaved people among Black Americans", "freed_slaves.csv"),
)
#: The columns whose names are ours.
COLUMNS = {
    "georgia_pop.csv": ["Year", "Black", "White"],
    "freed_slaves.csv": ["Year", "Enslaved", "Free"],
}
#: The tables that have a group of people first in each row, and the groups that are not Black Americans, in our words.
GROUPED = ("conjugal.csv", "occupation.csv")
GROUPS = {"Germany": "Germany", "Whites": "White"}
ILLITERACY = {
    "plate": 14,
    "title": "Illiteracy",
    "columns": ["Year", "Percent of illiteracy"],
    "rows": [[1860, 99], [1870, 92.1], [1880, 81.6], [1890, 67.27], [1900, 50]],
    "note": "The plate prints 1900 as a question: (1900?) and (50%?).",
}


def _value(cell: str) -> str | int | float | None:
    """A cell as a number where it is one, None where the plate prints nothing."""
    if not cell:
        return None
    try:
        number = float(cell)
    except ValueError:
        return cell
    return int(number) if number.is_integer() else number


def table(path: Path) -> dict[str, Any]:
    """One transcription, set right against its plate."""
    with path.open(encoding="utf-8", newline="") as f:
        columns, *rows = [r for r in csv.reader(f) if r]
    rows = [r + [""] * (len(columns) - len(r)) for r in rows]
    for name, key, column, figure in CORRECTIONS:
        if name != path.name:
            continue
        hit = [r for r in rows if tuple(r[: len(key)]) == key]
        if len(hit) != 1:
            raise ValueError(f"{name} has {len(hit)} rows for {key}")
        hit[0][columns.index(column)] = figure
    if path.name in GROUPED:
        rows = [[GROUPS.get(group, "Black"), *rest] for group, *rest in rows]
    columns = COLUMNS.get(path.name, columns)
    return {"columns": columns, "rows": [[_value(c) for c in r] for r in rows]}


def main() -> None:
    """Write `dubois.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded tables")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    plates = [{"plate": n, "title": t, **table(given.sources / f)} for n, t, f in PLATES]
    plates.append(ILLITERACY)
    text = json.dumps(sorted(plates, key=lambda p: p["plate"]), separators=(",", ":"))
    (given.out / "dubois.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
