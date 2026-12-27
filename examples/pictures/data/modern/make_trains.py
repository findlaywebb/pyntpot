"""Rebuild `paris-lyon-trains.json`: every train between Paris and Lyon on one weekday of 2027.

It fetches nothing. Give it a folder holding the timetable and the two lists of stations that
`README.md` beside it lists.
"""

import argparse
import csv
import io
import json
import zipfile
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any

#: A Tuesday in term.
DAY = "20270112"
#: The stations ruled across the graph, from Paris, each with its codes in the timetable. Where a
#: town has two they share a line, and the first gives the distance.
STATIONS = {
    "Paris": ("87686006", "87686667"),
    "Melun": ("87682005",),
    "Montereau": ("87682302",),
    "Sens": ("87683003",),
    "Laroche-Migennes": ("87683268",),
    "Tonnerre": ("87713198",),
    "Montbard": ("87713131",),
    "Dijon": ("87713040",),
    "Beaune": ("87713545",),
    "Chalon-sur-Saône": ("87725002",),
    "Mâcon": ("87725689",),
    "Villefranche-sur-Saône": ("87721332",),
    "Lyon": ("87722025", "87723197"),
}
ROAD = "Car TER"


def table(timetable: zipfile.ZipFile, name: str) -> Iterator[dict[str | Any, str | Any]]:
    """The rows of one table of the timetable."""
    with timetable.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))


def minutes(clock: str) -> int:
    """A time of day in minutes from midnight; past 24 hours is the next day."""
    hour, minute, _ = clock.split(":")
    return int(hour) * 60 + int(minute)


def distances(lists: list[Path]) -> dict[str, float]:
    """The kilometre post of each station on the line from Paris to Marseille by Dijon."""
    posts = {}
    for path in lists:
        for row in json.loads(path.read_text(encoding="utf-8"))["results"]:
            kilometre, metre = row["pk"].split("+")
            posts[row["code_uic"]] = int(kilometre) + int(metre) / 1000
    paris = {"Paris": 0.0}
    return paris | {n: posts[codes[0]] for n, codes in STATIONS.items() if codes[0] in posts}


def trains(path: Path) -> list[dict[str, object]]:
    """Each train of the day that calls at two of the stations or more, by its first call."""
    line = {code: i for i, codes in enumerate(STATIONS.values()) for code in codes}
    calls: defaultdict[str, list[tuple[int, int, int]]] = defaultdict(list)
    kind = {}
    with zipfile.ZipFile(path) as z:
        runs = {
            r["service_id"]
            for r in table(z, "calendar_dates.txt")
            if r["date"] == DAY and r["exception_type"] == "1"
        }
        number = {
            r["trip_id"]: r["trip_headsign"]
            for r in table(z, "trips.txt")
            if r["service_id"] in runs
        }
        for r in table(z, "stop_times.txt"):
            service, _, code = r["stop_id"].removeprefix("StopPoint:OCE").rpartition("-")
            if r["trip_id"] in number and code in line and service != ROAD:
                times = (minutes(r["arrival_time"]), minutes(r["departure_time"]))
                calls[r["trip_id"]].append((line[code], *times))
                kind[r["trip_id"]] = service
    out = {}
    for trip, held in calls.items():
        held.sort(key=lambda call: call[1])
        if len({station for station, _, _ in held}) > 1:
            out[number[trip], tuple(held)] = kind[trip]
    ordered = sorted(out.items(), key=lambda item: item[0][1][0][2])
    return [{"number": n, "service": s, "calls": held} for (n, held), s in ordered]


def main() -> None:
    """Write `paris-lyon-trains.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    posts = distances(sorted(given.sources.glob("gares-*.json")))
    data = {
        "day": f"{DAY[:4]}-{DAY[4:6]}-{DAY[6:]}",
        "station": list(STATIONS),
        "km": [round(posts[name], 1) for name in STATIONS],
        "trains": trains(given.sources / "Export_OpenData_SNCF_GTFS_NewTripId.zip"),
    }
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    (given.out / "paris-lyon-trains.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
