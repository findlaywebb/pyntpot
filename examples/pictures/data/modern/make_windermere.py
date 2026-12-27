"""Rebuild `windermere.npz`: the storm overflows of Windermere, when each ran, and the water they run to.

It fetches nothing. Give it a folder holding the sources `README.md` beside it lists. They are
workbooks, shapefiles and a geopackage, so:
`uv run --with openpyxl --with pyshp --with shapely python examples/pictures/data/modern/make_windermere.py FOLDER`.
Places are in kilometres east and north on the National Grid.
"""

import argparse
import csv
import io
import re
import zipfile
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl  # ty: ignore[import-not-found]
import windermere_water as water

#: The overflows whose water reaches Windermere: permit, number in the returns, a short name.
SITES = {
    "017370027": ("UUP00829", "Grasmere"),
    "01LAK0025": ("UUP00702", "Elterwater"),
    "017370024": ("UUP00114", "Ambleside"),
    "017380284": ("UUP00919", "Hawkshead"),
    "017370148": ("UUP00804", "Glebe Road, Bowness"),
    "017370030": ("UUP01370", "Near Sawrey"),
}
YEARS = range(2021, 2026)
#: The years whose starts and stops are published.
TIMED = (2024, 2025)
#: The first return that gives the share of the year monitored in hundredths.
PERCENT = 2023
#: Names lettered on a map: the kind of thing each is in OS Open Names, and its name there.
PLACES = {
    "Town": ("Ambleside", "Bowness-on-Windermere", "Windermere"),
    "Village": (
        *("Grasmere", "Rydal", "Elterwater", "Chapel Stile", "Hawkshead", "Near Sawrey"),
        *("Far Sawrey", "Troutbeck", "Newby Bridge", "Lakeside", "Storrs", "Little Langdale"),
    ),
    "Hamlet": ("Fell Foot", "Cunsey", "Skelwith Bridge", "Outgate", "High Wray"),
    "Suburban Area": ("Waterhead", "Troutbeck Bridge"),
    "Island": ("Belle Isle",),
}

#: The kind of thing a lake or a tarn is in OS Open Names, and the length in metres of one named.
WATER, LONG = "Inland Water", 250


def column(head: list[str], words: str) -> int:
    """Where the first heading holding some words is."""
    return next(i for i, h in enumerate(head) if words in h)


def hours(value: object) -> float:
    """A duration in hours, however the year's return wrote it."""
    if isinstance(value, timedelta):
        return value.total_seconds() / 3600
    return float(value) if isinstance(value, int | float) else np.nan


def returns(archive: Path, year: int) -> dict[str, dict[str, Any]]:
    """What one year's annual return says of each site, by permit."""
    with zipfile.ZipFile(archive) as z:
        book = next(n for n in z.namelist() if "all water" in n and n.endswith(".xlsx"))
        sheets = openpyxl.load_workbook(io.BytesIO(z.read(book)), read_only=True, data_only=True)
    sheet = next(s for s in sheets if "United" in s.title)
    head: list[str] = []
    found = {}
    for row in sheet.iter_rows(values_only=True):
        cells = [re.sub(r"\s+", " ", str(c or "")) for c in row]
        if not head:
            head = cells if any("NGR" in c for c in cells) else []
            continue
        permit = cells[column(head, "EA Permit Reference")]
        permit = next((p for p in SITES if p.endswith(permit) and permit), "")
        if not permit:
            continue
        spills = row[column(head, "Counted spills")]
        share = row[column(head, "% of reporting")]
        found[permit] = {
            "grid": cells[column(head, "NGR")].replace(" ", ""),
            "kind": cells[column(head, "Storm Discharge Asset Type")],
            "water": cells[column(head, "Receiving Water")].title(),
            "hours": hours(row[column(head, "Total Duration")]),
            "spills": float(spills) if isinstance(spills, int | float) else np.nan,
            "share": float(share) * (1 if year >= PERCENT else 100),
        }
    return found


def easting_northing(grid: str) -> tuple[float, float]:
    """A National Grid reference in the two squares the lake lies in, as kilometres."""
    letters, figures = grid[:2], grid[2:]
    half = len(figures) // 2
    metres = [int(f.ljust(5, "0")) for f in (figures[:half], figures[half:])]
    return 300 + metres[0] / 1000, {"SD": 400, "NY": 500}[letters] + metres[1] / 1000


def daily(archive: Path, year: int) -> tuple[np.ndarray, np.ndarray]:
    """The hours each site ran on each day of a year, and how many times it started."""
    with zipfile.ZipFile(archive) as z:
        name = next(n for n in z.namelist() if n.startswith("United"))
        text = z.read(name).decode("utf-8-sig")
    runs = defaultdict(list)
    for row in csv.reader(io.StringIO(text)):
        runs[row[0]].append(row[2:4])
    first = datetime(year, 1, 1, tzinfo=UTC)
    days = (date(year + 1, 1, 1) - first.date()).days
    out = np.zeros((len(SITES), days), np.float32)
    for i, (number, _) in enumerate(SITES.values()):
        for pair in runs[number]:
            start, stop = (datetime.fromisoformat(t.replace("/", "-")) for t in pair)
            while start < stop:
                day = (start - first).days
                midnight = first + timedelta(days=day + 1)
                if day < days:
                    out[i, day] += (min(stop, midnight) - start).total_seconds() / 3600
                start = midnight
    return out, np.array([len(runs[number]) for number, _ in SITES.values()], np.int32)


def bathing(page: Path) -> tuple[list[str], list[str]]:
    """The four bathing waters of the lake and the class each was given for the year."""
    text = re.sub(r"<[^>]+>", "|", page.read_text(encoding="utf-8"))
    found = dict(re.findall(r"\|Windermere, ([^|]+)\|\s*\|(\w+)\|", text))
    return list(found), list(found.values())


def longest(row: list[str]) -> float:
    """The longer side of the box round a named thing, in metres, nought where none is given."""
    west, south, east, north = (float(c or 0) for c in row[12:16])
    return max(east - west, north - south)


def places(archive: Path) -> dict[tuple[str, str], tuple[float, ...]]:
    """Where each place of `PLACES` near the lake is, and after them every water with a name.

    Each is east and north in kilometres, and how long it is in metres.
    """
    west, south, east, north = water.BOX
    found = {}
    with zipfile.ZipFile(archive) as z:
        for square in ("SD28", "SD48", "NY20", "NY40"):
            text = io.TextIOWrapper(z.open(f"Data/{square}.csv"), "utf-8-sig")
            for row in csv.reader(text):
                e, n = float(row[8]), float(row[9])
                inside = west < e < east and south < n < north
                lake = row[7] == WATER and longest(row) > LONG
                if inside and (lake or row[2] in PLACES.get(row[7], ())):
                    found[row[7], row[2]] = (e / 1000, n / 1000, longest(row))
    first = {(k, n): found[k, n] for k, names in PLACES.items() for n in names}
    return first | {key: at for key, at in found.items() if key[0] == WATER}


def main() -> None:
    """Write `windermere.npz` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder = given.sources
    by_year = [returns(folder / f"EDM_{y}_Storm_Overflow_Annual_Return.zip", y) for y in YEARS]
    last = [by_year[-1][p] for p in SITES]
    data: dict[str, Any] = {
        "site": [name for _, name in SITES.values()],
        "site_permit": list(SITES),
        "site_at": np.array([easting_northing(r["grid"]) for r in last], np.float32),
        "site_kind": [r["kind"] for r in last],
        "site_water": [r["water"] for r in last],
        "year": np.array(YEARS, np.int16),
    }
    for key in ("spills", "hours", "share"):
        data[key] = np.array([[r[p][key] for p in SITES] for r in by_year], np.float32)
    for year in TIMED:
        archive = folder / f"{year} Detailed EDM Start-Stop Data.zip"
        data[f"day_hours_{year}"], data[f"starts_{year}"] = daily(archive, year)
    data["bathing"], data["bathing_class"] = bathing(
        folder / "bathing-water-classifications-2025.html"
    )
    named = places(folder / "opname_csv_gb.zip")
    towns = {key: at for key, at in named.items() if key[0] != WATER}
    waters = {name: at for (kind, name), at in named.items() if kind == WATER}
    data["place"], data["place_kind"] = [n for _, n in towns], [k for k, _ in towns]
    data["place_at"] = np.array([at[:2] for at in towns.values()], np.float32)
    data |= water.rivers(folder / "oprvrs_gpkg_gb.zip")
    maps = [folder / f"opmplc_essh_{square}.zip" for square in ("sd", "ny")]
    data |= water.lakes(maps, data["river"], waters)
    np.savez_compressed(given.out / "windermere.npz", allow_pickle=False, **data)


if __name__ == "__main__":
    main()
