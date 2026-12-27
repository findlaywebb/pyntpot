"""Rebuild `jupiter-1610.npz`, `galileo-1610.json` and `moon-2027.npz` from the sources.

It fetches nothing: give it the folder of JPL Horizons answers and the Project Gutenberg text that
`README.md` lists.
"""

import argparse
import json
import re
from pathlib import Path

import numpy as np

#: Jupiter's four large moons by their JPL numbers, inner first.
MOONS = {"501": "Io", "502": "Europa", "503": "Ganymede", "504": "Callisto"}
#: The columns of the Moon's table, after its time, under the names they are kept by.
MOON_COLUMNS = {
    "illuminated_percent": 0,
    "diameter_arcsec": 1,
    "libration_longitude_deg": 2,
    "libration_latitude_deg": 3,
    "subsolar_longitude_deg": 4,
    "subsolar_latitude_deg": 5,
    "pole_angle_deg": 6,
    "distance_au": 8,
    "elongation_deg": 10,
    "phase_angle_deg": 12,
}
#: The months as Horizons writes them.
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
#: The months Galileo's notes run through, by the start of their names.
MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3}
#: How an entry of Galileo's notes begins, in the journal form and in the opening narrative.
ENTRY = re.compile(r"^(Jan\.|Feb\.|March) (\d+)[,.:]")
NARRATIVE = re.compile(r"(?:On the (\d+)th day of January|on January (\d+)th)")


def table(path: Path) -> tuple[np.ndarray, list[list[str]]]:
    """A Horizons CSV answer's times and, for each, its other columns as text."""
    body = path.read_text(encoding="utf-8").split("$$SOE\n")[1].split("$$EOE")[0]
    rows = [line.split(",") for line in body.splitlines()]
    times = []
    for row in rows:
        date, clock = row[0].split()
        year, month, day = date.split("-")
        times.append(f"{year}-{MONTH_NAMES.index(month) + 1:02d}-{day}T{clock}")
    return np.array(times, "datetime64[m]"), [[c.strip() for c in row[3:-1]] for row in rows]


def jupiter(folder: Path) -> dict[str, np.ndarray]:
    """Each moon's offset from Jupiter every hour as seen from Padua, east and north positive."""
    offsets, hours = [], None
    for number in MOONS:
        hours, rows = table(folder / f"j{number}.txt")
        offsets.append([row[:2] for row in rows])
    xy = np.array(offsets, np.float32)
    days, planet = table(folder / "j599.txt")
    values = np.array([row[:3] for row in planet], np.float32)
    return {
        "moon": np.array(list(MOONS.values())),
        "time": np.asarray(hours).astype(str),
        "east_arcsec": xy[:, :, 0],
        "north_arcsec": xy[:, :, 1],
        "day": days.astype("datetime64[D]").astype(str),
        "jupiter_diameter_arcsec": values[:, 0],
        "jupiter_pole_angle_deg": values[:, 1],
    }


def moon_year(path: Path) -> dict[str, np.ndarray]:
    """The Moon's phase, libration and size at 00 UT on each day of the table."""
    days, rows = table(path)
    values = np.array([[row[i] for i in MOON_COLUMNS.values()] for row in rows], np.float64)
    arrays = {name: values[:, i].astype(np.float32) for i, name in enumerate(MOON_COLUMNS)}
    for name in ("libration_longitude_deg", "libration_latitude_deg"):
        arrays[name] = (arrays[name] + 180) % 360 - 180
    arrays["waxing"] = np.array([row[11] == "/T" for row in rows])
    return arrays | {"day": days.astype("datetime64[D]").astype(str)}


def galileo(path: Path) -> list[dict[str, str]]:
    """Galileo's dated notes of January to March 1610, in Carlos's English of 1880."""
    text = path.read_text(encoding="utf-8").replace("\r", "")
    text = text[text.index("On the 7th day of January in the present year") :]
    text = text[: text.index("The fixed star already noticed")]
    entries: list[dict[str, str]] = []
    for block in text.split("\n\n"):
        if not block.strip() or block.startswith(" "):
            continue
        paragraph = " ".join(block.split())
        entry, story = ENTRY.match(paragraph), NARRATIVE.search(paragraph)
        if entry:
            date = f"1610-{MONTHS[entry[1][:3]]:02d}-{int(entry[2]):02d}"
        elif story and (not entries or entries[-1]["date"] < "1610-01-12"):
            date = f"1610-01-{int(story[1] or story[2]):02d}"
        else:
            if entries:
                entries[-1]["text"] += "\n" + paragraph
            continue
        entries.append({"date": date, "text": paragraph})
    return entries


def main() -> None:
    """Write the three files beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    folder, out = given.sources, given.out
    np.savez_compressed(out / "jupiter-1610.npz", allow_pickle=False, **jupiter(folder))
    moon = moon_year(folder / "moon2027.txt")
    np.savez_compressed(out / "moon-2027.npz", allow_pickle=False, **moon)
    notes = json.dumps(galileo(folder / "pg46036.txt"), ensure_ascii=False, indent=1)
    (out / "galileo-1610.json").write_text(notes + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
