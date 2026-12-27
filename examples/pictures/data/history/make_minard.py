"""Rebuild `minard.json` from HistData's tables and Natural Earth's rivers.

It fetches nothing. Give it a folder holding `HistData/data/`, unpacked from the CRAN source
package, and the two Natural Earth archives that `README.md` beside it lists.
"""

import argparse
import json
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
import rda
import shapes

#: West, south, east and north of the country the march crossed, in degrees.
BOX = (23.0, 52.5, 39.0, 57.0)
ARCHIVES = ("rivers_lake_centerlines.zip", "rivers_europe.zip")


def table(folder: Path, name: str) -> dict[str, list[Any]]:
    """One HistData data frame, a list to each column."""
    return rda.load(folder / "HistData" / "data" / f"{name}.RData")[name]


def inside(part: np.ndarray) -> list[list[list[float]]]:
    """The runs of a line that lie inside `BOX`, to three decimal places."""
    west, south, east, north = BOX
    held = (part[:, 0] >= west) & (part[:, 0] <= east)
    held &= (part[:, 1] >= south) & (part[:, 1] <= north)
    ends = [0, *(np.flatnonzero(np.diff(held)) + 1).tolist(), len(part)]
    runs = [part[a:b] for a, b in pairwise(ends) if held[a] and b - a > 1]
    return [run.round(3).tolist() for run in runs]


def rivers(folder: Path) -> list[dict[str, Any]]:
    """Every river line inside `BOX`, with Natural Earth's name for it."""
    return [
        {"name": name, "line": run}
        for archive in ARCHIVES
        for name, part in shapes.lines(folder / archive)
        for run in inside(part)
    ]


def main() -> None:
    """Write `minard.json` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    troops = table(given.sources, "Minard.troops")
    troops["long"] = [round(x, 3) for x in troops["long"]]
    troops["lat"] = [round(x, 3) for x in troops["lat"]]
    out = {
        "troops": troops,
        "cities": table(given.sources, "Minard.cities"),
        "temperatures": table(given.sources, "Minard.temp"),
        "rivers": rivers(given.sources),
    }
    text = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
    (given.out / "minard.json").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
