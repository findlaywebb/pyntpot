"""Rebuild `electricity.npz`, `refugees.npz` and `people-by-country.npz`: a figure or more for every country.

It fetches nothing. Give it a folder with Ember's `release_generation_yearly_global.csv`, UNHCR's answers `p1.json` and
`p2.json`, and the UN's `WPP2024_TotalPopulationBySex.csv.gz`.
"""

import argparse
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from pyntpot import atlas

#: Ember's ways of making electricity, in the order they are kept, cleanest last.
WAYS = {
    **{"Coal": "coal", "Gas": "gas", "Other fossil": "other fossil", "Nuclear": "nuclear"},
    **{"Hydro": "hydro", "Wind": "wind", "Solar": "solar", "Bioenergy": "bioenergy"},
    "Other renewables": "other renewables",
}
FIRST_POWER, FIRST_PEOPLE = 2000, 1950
#: The last year kept of the people: what follows is a forecast.
LAST = 2025
#: The years kept of the refugees, and the fewest people from one country in another.
YEARS, LEAST = (2024, 2025), 100
#: The kinds of people in UNHCR's table that live in one country and fled another.
PROTECTED = {"refugees": "refugees", "asylum_seekers": "asylum_seekers", "oip": "others"}


def electricity(path: Path) -> dict[str, np.ndarray]:
    """What each country made in each year by each way, in terawatt-hours: NaN where not known."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["Area type"].startswith("Country") and int(r["Year"]) >= FIRST_POWER
        ]
    names = {r["ISO 3 code"]: r["Area"] for r in rows}
    codes = sorted(names)
    years = range(FIRST_POWER, max(int(r["Year"]) for r in rows) + 1)
    shape = (len(codes), len(years))
    made, more = np.full((*shape, len(WAYS)), np.nan, np.float32), {}
    wanted = {"Total generation": "total", "Net imports": "net_imports"}
    for kept in (*wanted.values(), "grams"):
        more[kept] = np.full(shape, np.nan, np.float32)
    ways = list(WAYS)
    for r in rows:
        at = codes.index(r["ISO 3 code"]), int(r["Year"]) - FIRST_POWER
        source, amount = r["Electricity source"], r["Generation (TWh)"]
        if source in WAYS and amount:
            made[(*at, ways.index(source))] = float(amount)
        elif source in wanted and amount:
            more[wanted[source]][at] = float(amount)
        if source == "Total generation" and r["Emissions intensity (gCO2e/kWh)"]:
            more["grams"][at] = float(r["Emissions intensity (gCO2e/kWh)"])
    known = np.isfinite(more["total"])
    latest = np.array([years[np.flatnonzero(k)[-1]] if k.any() else 0 for k in known], np.int16)
    return {
        "iso3": np.array(codes),
        "name": np.array([names[c] for c in codes]),
        "year": np.array(years, np.int16),
        "way": np.array(list(WAYS.values())),
        "made": made,
        **more,
        "latest": latest,
    }


def people(path: Path) -> dict[str, np.ndarray]:
    """How many people lived in each country in the middle of each year."""
    counted: dict[str, dict[int, float]] = {}
    names = {}
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            year = int(r["Time"])
            estimate = r["Variant"] == "Medium" and FIRST_PEOPLE <= year <= LAST
            if r["ISO3_code"] and r["LocTypeName"] == "Country/Area" and estimate:
                names[r["ISO3_code"]] = r["Location"]
                counted.setdefault(r["ISO3_code"], {})[year] = float(r["PopTotal"]) * 1000
    codes, years = sorted(names), range(FIRST_PEOPLE, LAST + 1)
    table = [[counted[c][y] for y in years] for c in codes]
    return {
        "iso3": np.array(codes),
        "name": np.array([names[c] for c in codes]),
        "year": np.array(years, np.int16),
        "people": np.array(table).round().astype(np.int64),
    }


def _count(value: str | int) -> int:
    """A number of people, where the source writes a dash for none."""
    return int(value) if str(value).isdigit() else 0


def refugees(folder: Path, known: set[str]) -> dict[str, np.ndarray]:
    """People UNHCR counts at the end of each year, by the country they left and the one they are in.

    `known` is the letters of every country: people of an unknown one, or of none, are in `world` only.
    """
    pairs: dict[tuple[str, str], np.ndarray] = {}
    totals = np.zeros((len(YEARS), len(PROTECTED)), int)
    for name in ("p1.json", "p2.json"):
        for row in json.loads((folder / name).read_text(encoding="utf-8"))["items"]:
            year = YEARS.index(row["year"])
            people = [_count(row[kind]) for kind in PROTECTED]
            totals[year] += people
            pair = (row["coo_iso"], row["coa_iso"])
            if pair[0] == pair[1] or not known.issuperset(pair):
                continue
            pairs.setdefault(pair, np.zeros(totals.shape, int))[year] += people
    kept = [(k, v) for k, v in pairs.items() if v[-1].sum() >= LEAST]
    kept.sort(key=lambda kv: -kv[1][-1].sum())
    return {
        "from_iso3": np.array([k[0] for k, _ in kept]),
        "to_iso3": np.array([k[1] for k, _ in kept]),
        "year": np.array(YEARS),
        "kind": np.array(list(PROTECTED.values())),
        "people": np.array([v for _, v in kept], np.int32),
        "world": totals,
    }


def main() -> None:
    """Write the three tables from the folder named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded tables")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    known = {region.code for region in atlas.countries()}
    tables = {
        "electricity": electricity(given.sources / "release_generation_yearly_global.csv"),
        "refugees": refugees(given.sources, known),
        "people-by-country": people(given.sources / "WPP2024_TotalPopulationBySex.csv.gz"),
    }
    for name, table in tables.items():
        np.savez_compressed(given.out / f"{name}.npz", allow_pickle=False, **table)


if __name__ == "__main__":
    main()
